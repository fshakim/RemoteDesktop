#!/usr/bin/env python3
"""Remote desktop untuk jaringan lokal: layar dikirim ke browser, input dikirim balik."""

import argparse
import asyncio
import atexit
import concurrent.futures
import datetime
import hashlib
import hmac
import io
import ipaddress
import json
import logging
import os
import secrets
import signal
import socket
import ssl
import struct
import sys
import time
from pathlib import Path

if sys.platform == "win32":
    # Tanpa ini, Windows dengan penskalaan layar (125%, 150%) memberi koordinat yang meleset.
    import ctypes

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        pass

import mss
from aiohttp import WSCloseCode, WSMsgType, web
from PIL import Image, ImageChops
from pynput import keyboard, mouse

from usb_cable import UsbLink, find_adb
from virtual_monitor import MonitorError, VirtualMonitor, monitor_size, remove_leftovers

log = logging.getLogger("remotedesktop")

STATIC_DIR = Path(__file__).resolve().parent / "static"

# nama preset -> (kualitas JPEG, skala gambar)
PRESETS = {"tajam": (85, 1.0), "sedang": (65, 1.0), "hemat": (45, 0.6)}

MAX_FAILURES = 5
LOCKOUT_SECONDS = 60
MAX_FRAMES_IN_FLIGHT = 2

# Saat area besar berubah (jendela diseret, video), kirim lebih ringan agar gerakan lancar,
# lalu pertajam lagi setelah layar diam.
MOTION_AREA = 0.15      # bagian layar
MOTION_QUALITY = 35
SHARPEN_AFTER = 0.25    # detik

# event.key dari browser -> nama atribut pynput.keyboard.Key
# CapsLock sengaja tidak ada: huruf yang dikirim browser sudah memperhitungkannya.
SPECIAL_KEYS = {
    "Alt": "alt", "AltGraph": "alt_gr", "ArrowDown": "down", "ArrowLeft": "left",
    "ArrowRight": "right", "ArrowUp": "up", "Backspace": "backspace",
    "ContextMenu": "menu", "Control": "ctrl",
    "Delete": "delete", "End": "end", "Enter": "enter", "Escape": "esc",
    "Home": "home", "Insert": "insert", "Meta": "cmd", "NumLock": "num_lock",
    "PageDown": "page_down", "PageUp": "page_up", "Pause": "pause",
    "PrintScreen": "print_screen", "ScrollLock": "scroll_lock", "Shift": "shift",
    "Tab": "tab", " ": "space",
    **{f"F{n}": f"f{n}" for n in range(1, 13)},
}


def resolve_key(name):
    """Ubah nama tombol browser menjadi tombol pynput, atau None jika tak dikenal."""
    if name in SPECIAL_KEYS:
        return getattr(keyboard.Key, SPECIAL_KEYS[name], None)
    if len(name) == 1 and name.isprintable():
        return keyboard.KeyCode.from_char(name)
    return None


class Capturer:
    """Ambil layar dan hasilkan JPEG hanya untuk bagian yang berubah.

    Semua method grab/close harus dipanggil dari thread yang sama (syarat mss).
    """

    def __init__(self, region):
        self.region = region  # {left, top, width, height}
        self.quality, self.scale = PRESETS["sedang"]
        self.sct = None
        self.previous = None
        self.rough = None  # area yang terakhir dikirim dengan kualitas rendah
        self.changed_at = 0.0

    def set_preset(self, name):
        self.quality, self.scale = PRESETS[name]
        self.previous = None  # paksa kirim satu frame penuh

    def grab(self):
        if self.sct is None:
            self.sct = mss.MSS()
        quality, scale = self.quality, self.scale
        shot = self.sct.grab(self.region)
        image = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        if scale != 1.0:
            size = (round(image.width * scale), round(image.height * scale))
            image = image.resize(size, Image.BILINEAR)

        previous = self.previous
        if previous is None or previous.size != image.size:
            box = (0, 0, image.width, image.height)
            self.rough = None
        else:
            box = ImageChops.difference(previous, image).getbbox()
            if box is None:
                if self.rough is None or time.monotonic() - self.changed_at < SHARPEN_AFTER:
                    return None
                box, self.rough = self.rough, None
            else:
                self.changed_at = time.monotonic()
                area = (box[2] - box[0]) * (box[3] - box[1])
                if area > MOTION_AREA * image.width * image.height and quality > MOTION_QUALITY:
                    quality = MOTION_QUALITY
                    old = self.rough or box
                    self.rough = (min(old[0], box[0]), min(old[1], box[1]),
                                  max(old[2], box[2]), max(old[3], box[3]))
        self.previous = image

        buffer = io.BytesIO()
        image.crop(box).save(buffer, "JPEG", quality=quality)
        # header: posisi potongan (x, y) dan ukuran layar penuh (w, h)
        header = struct.pack("<HHHH", box[0], box[1], image.width, image.height)
        return header + buffer.getvalue()

    def close(self):
        if self.sct is not None:
            self.sct.close()
            self.sct = None


class InputInjector:
    """Terapkan event mouse/keyboard dari browser ke komputer ini."""

    BUTTONS = {0: mouse.Button.left, 1: mouse.Button.middle, 2: mouse.Button.right}

    def __init__(self, monitor):
        self.monitor = monitor
        self.mouse = mouse.Controller()
        self.keyboard = keyboard.Controller()
        self.held_keys = {}
        self.held_buttons = set()
        self.xdisplay = None
        if sys.platform.startswith("linux"):
            from Xlib.display import Display

            self.xdisplay = Display()

    def _holding(self, *names):
        keys = [getattr(keyboard.Key, name) for name in names]
        return any(held in keys for held in self.held_keys.values())

    def _press(self, name):
        """Tekan satu tombol; kembalikan objek yang harus dilepas nanti (atau None)."""
        key = resolve_key(name)
        if key is None:
            return None
        if isinstance(key, keyboard.KeyCode):
            if self.xdisplay is not None:
                return self._press_x11(name, key)
            if sys.platform == "win32":
                key = self._shortcut_key_windows(name, key)
        self.keyboard.press(key)
        return key

    def _press_x11(self, char, fallback):
        # Lewat XTEST (kode tombol asli) agar pintasan window manager ikut bereaksi.
        keysym = ord(char) if ord(char) < 256 else 0x01000000 | ord(char)
        code = self.xdisplay.keysym_to_keycode(keysym)
        levels = [self.xdisplay.keycode_to_keysym(code, i) for i in (0, 1)] if code else []
        if keysym not in levels:  # karakter di luar layout keyboard komputer ini
            self.keyboard.press(fallback)
            return fallback

        key = keyboard.KeyCode.from_vk(keysym)
        need_shift = levels[0] != keysym
        shift_held = self._holding("shift", "shift_r")
        add_shift = need_shift and not shift_held
        # Shift dari perangkat pengendali bisa beda layout; jangan diganggu saat pintasan.
        drop_shift = shift_held and not need_shift and not self._holding("ctrl", "alt", "cmd")
        if add_shift:
            self.keyboard.press(keyboard.Key.shift)
        elif drop_shift:
            self.keyboard.release(keyboard.Key.shift)
        self.keyboard.press(key)
        if add_shift:
            self.keyboard.release(keyboard.Key.shift)
        elif drop_shift:
            self.keyboard.press(keyboard.Key.shift)
        return key

    def _shortcut_key_windows(self, char, key):
        # Tanpa ini pynput mengirim huruf kapital sebagai Unicode, sehingga Ctrl+Shift+T gagal.
        if not self._holding("ctrl", "alt", "cmd") or self._holding("alt_gr"):
            return key
        import ctypes

        code = ctypes.windll.user32.VkKeyScanW(ctypes.c_wchar(char))
        return key if code == -1 else keyboard.KeyCode.from_vk(code & 0xFF)

    def _move(self, event):
        # x dan y dikirim sebagai pecahan 0..1 agar tidak tergantung skala gambar
        x = min(max(float(event["x"]), 0.0), 1.0)
        y = min(max(float(event["y"]), 0.0), 1.0)
        self.mouse.position = (
            self.monitor["left"] + round(x * (self.monitor["width"] - 1)),
            self.monitor["top"] + round(y * (self.monitor["height"] - 1)),
        )

    def handle(self, event):
        kind = event.get("t")
        if kind == "move":
            self._move(event)
        elif kind == "button":
            button = self.BUTTONS.get(event.get("b"))
            if button is None:
                return
            if "x" in event:  # tanpa posisi: klik di tempat kursor sekarang
                self._move(event)
            if event.get("down"):
                self.mouse.press(button)
                self.held_buttons.add(button)
            elif button in self.held_buttons:
                self.mouse.release(button)
                self.held_buttons.discard(button)
        elif kind == "nudge":  # gerak relatif, sebagai pecahan ukuran layar
            x, y = self.mouse.position
            left, top = self.monitor["left"], self.monitor["top"]
            width, height = self.monitor["width"], self.monitor["height"]
            self.mouse.position = (
                min(max(x + round(float(event["dx"]) * width), left), left + width - 1),
                min(max(y + round(float(event["dy"]) * height), top), top + height - 1),
            )
        elif kind == "scroll":
            dx = min(max(int(event.get("dx", 0)), -20), 20)
            dy = min(max(int(event.get("dy", 0)), -20), 20)
            self.mouse.scroll(dx, dy)
        elif kind == "key":
            # "id" = tombol fisik, supaya yang dilepas sama dengan yang ditekan
            # walau Shift sudah dilepas lebih dulu.
            key_id = str(event.get("id") or event.get("key"))
            if event.get("down"):
                if key_id in self.held_keys:  # auto-repeat
                    self.keyboard.press(self.held_keys[key_id])
                else:
                    key = self._press(str(event.get("key", "")))
                    if key is not None:
                        self.held_keys[key_id] = key
            else:
                key = self.held_keys.pop(key_id, None)
                if key is not None:
                    self.keyboard.release(key)
        elif kind == "text":
            for char in str(event.get("text", ""))[:2000]:
                key = self._press({"\n": "Enter", "\t": "Tab"}.get(char, char))
                if key is not None:
                    self.keyboard.release(key)
        elif kind == "release":
            self.release_all()

    def release_all(self):
        """Lepaskan semua yang masih tertahan agar tidak macet setelah putus."""
        for key in self.held_keys.values():
            self.keyboard.release(key)
        for button in self.held_buttons:
            self.mouse.release(button)
        self.held_keys.clear()
        self.held_buttons.clear()

    def close(self):
        self.release_all()
        if self.xdisplay is not None:
            self.xdisplay.close()


def load_page():
    """Baca halaman web dan tempelkan nomor versinya (hash isi file)."""
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    version = hashlib.sha256(html.encode()).hexdigest()[:12]
    return html.replace("__VERSION__", version), version


class Server:
    def __init__(self, password, monitor_index, fps, virtual_height=720):
        self.password = password
        self.virtual_height = virtual_height
        self.session_lock = asyncio.Lock()
        self.monitor_index = monitor_index
        self.fps = fps
        self.failures = {}  # ip -> (jumlah gagal, waktu gagal terakhir)
        self.active = None  # websocket pengendali saat ini

    def check_password(self, ip, attempt):
        """Kembalikan None jika diterima, atau pesan penolakan."""
        count, last = self.failures.get(ip, (0, 0.0))
        if count >= MAX_FAILURES:
            if time.monotonic() - last < LOCKOUT_SECONDS:
                return "Terlalu banyak percobaan. Tunggu satu menit."
            count = 0
        if hmac.compare_digest(attempt.encode(), self.password.encode()):
            self.failures.pop(ip, None)
            return None
        self.failures[ip] = (count + 1, time.monotonic())
        return "Password salah."

    async def index(self, request):
        log.info("Halaman dibuka dari %s", request.remote)
        return web.Response(text=load_page()[0], content_type="text/html",
                            headers={"Cache-Control": "no-store"})

    async def websocket(self, request):
        # Tolak halaman situs lain yang mencoba membuka koneksi lewat browser korban.
        origin = request.headers.get("Origin")
        if origin and origin.split("://", 1)[-1] != request.host:
            raise web.HTTPForbidden(text="origin ditolak")

        # compress=False: JPEG sudah terkompresi, mengompres lagi hanya menambah jeda
        ws = web.WebSocketResponse(heartbeat=20, max_msg_size=64 * 1024, compress=False)
        await ws.prepare(request)

        try:
            first = await ws.receive_json(timeout=15)
            attempt = str(first["password"])
            version = first.get("version")
        except (asyncio.TimeoutError, TypeError, ValueError, KeyError):
            await ws.close()
            return ws

        error = self.check_password(request.remote, attempt)
        if error:
            log.warning("Login ditolak dari %s", request.remote)
            await ws.send_json({"error": error})
            await ws.close()
            return ws

        # Halaman yang terbuka sejak sebelum aplikasi diperbarui masih menjalankan kode lama.
        if version != load_page()[1]:
            log.info("Halaman usang di %s, diminta memuat ulang", request.remote)
            await ws.send_json({"error": "Halaman ini versi lama. Muat ulang (refresh) dulu.",
                                "reload": True})
            await ws.close()
            return ws

        if self.active is not None and not self.active.closed:
            old = self.active
            await old.send_json({"error": "Diambil alih oleh perangkat lain."})
            await old.close()
        self.active = ws
        # Tunggu sesi lama selesai beres-beres sebelum yang baru mengubah pengaturan layar.
        async with self.session_lock:
            if ws.closed:
                return ws
            log.info("Terhubung: %s (%.160s)", request.remote, request.headers.get("User-Agent", "?"))
            try:
                if first.get("mode") == "monitor":
                    await self.monitor_session(ws, first)
                else:
                    region = self.current_monitor()
                    await self.session(ws, region, self.current_monitor)
            finally:
                log.info("Terputus: %s", request.remote)
        return ws

    def current_monitor(self):
        with mss.MSS() as sct:
            monitors = sct.monitors
            return dict(monitors[min(self.monitor_index, len(monitors) - 1)])

    async def monitor_session(self, ws, hello):
        """HP menjadi monitor tambahan: buat layarnya, kirim gambarnya, lalu hapus lagi."""
        loop = asyncio.get_running_loop()
        virtual = VirtualMonitor()
        try:
            try:
                size = monitor_size(int(hello.get("width", 0)), int(hello.get("height", 0)),
                                    self.virtual_height)
                region = await loop.run_in_executor(None, virtual.create, *size,
                                                    str(hello.get("side")))
            except (MonitorError, TypeError, ValueError, OverflowError) as error:
                log.warning("Monitor tambahan gagal: %s", error)
                await ws.send_json({"error": str(error)})
                await ws.close()
                return
            log.info("Monitor tambahan %(width)sx%(height)s di posisi %(left)s,%(top)s", region)
            if not getattr(virtual, "recognized", True):
                log.info("Untuk wallpaper & fullscreen di monitor tambahan: "
                         "sudo bash setup-monitor.sh")
                await ws.send_json({"notice": "Wallpaper dan fullscreen di monitor ini belum aktif. "
                                              "Di komputer, jalankan sekali: sudo bash setup-monitor.sh"})
            await self.session(ws, region, virtual.region, extra_monitor=True)
        finally:
            virtual.remove()

    async def session(self, ws, region, locate, extra_monitor=False):
        """Layani satu pengendali. locate() mengembalikan area layar terkini (None = hilang)."""
        loop = asyncio.get_running_loop()
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        capturer = Capturer(region)
        injector = InputInjector(region)
        # Browser membalas "ack" tiap frame; ini mencegah antrean menumpuk di WiFi lambat.
        slots = asyncio.Semaphore(MAX_FRAMES_IN_FLIGHT)
        unacked = 0
        failing = False

        async def watch_layout():
            # Susunan layar bisa berubah saat tersambung (pengaturan Display, monitor dicabut).
            missing = 0
            while not ws.closed:
                await asyncio.sleep(1)
                try:
                    current = await loop.run_in_executor(None, locate)
                except Exception:
                    continue
                if current is None:
                    missing += 1
                    if missing >= 2:  # sekali bisa saja karena layar sedang diatur ulang
                        log.info("Monitor tambahan dimatikan dari luar aplikasi")
                        await ws.send_json({"error": "Monitor tambahan dimatikan di komputer. "
                                                     "Sambungkan lagi."})
                        await ws.close()
                    continue
                missing = 0
                if current != region:
                    log.info("Susunan layar berubah: %(width)sx%(height)s di %(left)s,%(top)s", current)
                    region.update(current)  # dipakai bersama oleh capturer dan injector

        async def stream():
            nonlocal unacked, failing
            while not ws.closed:
                await slots.acquire()
                started = loop.time()
                try:
                    frame = await loop.run_in_executor(executor, capturer.grab)
                    failing = False
                except Exception:
                    if not failing:  # cukup sekali, jangan banjiri terminal
                        log.warning("Gagal mengambil layar, dicoba lagi", exc_info=True)
                    failing = True
                    frame = None
                    await asyncio.sleep(1)
                if frame is None:
                    slots.release()
                else:
                    unacked += 1
                    await ws.send_bytes(frame)
                await asyncio.sleep(max(0.0, 1 / self.fps - (loop.time() - started)))

        async def track_cursor():
            # tangkapan layar tidak memuat kursor, jadi posisinya dikirim terpisah
            last = None
            monitor = injector.monitor
            while not ws.closed:
                x, y = injector.mouse.position
                if (x, y) != last:
                    last = (x, y)
                    fx = (x - monitor["left"]) / (monitor["width"] - 1)
                    fy = (y - monitor["top"]) / (monitor["height"] - 1)
                    if extra_monitor and not (0 <= fx <= 1 and 0 <= fy <= 1):
                        position = None  # kursor sedang di layar lain
                    else:
                        position = [min(max(fx, 0), 1), min(max(fy, 0), 1)]
                    await ws.send_json({"cursor": position})
                await asyncio.sleep(1 / 60)

        await ws.send_json({"ok": True})
        streamer = asyncio.create_task(stream())
        tracker = asyncio.create_task(track_cursor())
        watcher = asyncio.create_task(watch_layout())
        try:
            async for message in ws:
                if message.type != WSMsgType.TEXT:
                    continue
                try:
                    event = json.loads(message.data)
                    kind = event.get("t")
                    if kind == "ack":
                        if unacked:
                            unacked -= 1
                            slots.release()
                    elif kind == "quality":
                        capturer.set_preset(event.get("name"))
                    elif ws is self.active:
                        injector.handle(event)
                except Exception:
                    # satu event rusak tidak boleh memutus sesi
                    log.warning("Event diabaikan: %.200s", message.data, exc_info=True)
        finally:
            streamer.cancel()
            tracker.cancel()
            watcher.cancel()
            await asyncio.gather(streamer, tracker, watcher, return_exceptions=True)
            injector.close()
            await loop.run_in_executor(executor, capturer.close)
            executor.shutdown(wait=False)

    async def on_shutdown(self, app):
        if self.active is not None and not self.active.closed:
            await self.active.close(code=WSCloseCode.GOING_AWAY)

    def build_app(self):
        app = web.Application()
        app.router.add_get("/", self.index)
        app.router.add_get("/ws", self.websocket)
        app.on_shutdown.append(self.on_shutdown)
        return app


def lan_address():
    """Alamat IP komputer ini di jaringan lokal (tidak mengirim data apa pun)."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("10.255.255.255", 1))
            return probe.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def config_dir():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA", Path.home())
    else:
        base = os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")
    path = Path(base) / "remotedesktop"
    path.mkdir(parents=True, exist_ok=True)
    return path


def ensure_certificate(address):
    """Buat sertifikat self-signed sekali, lalu pakai ulang."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    cert_path = config_dir() / "cert.pem"
    key_path = config_dir() / "key.pem"
    now = datetime.datetime.now(datetime.timezone.utc)

    if cert_path.exists() and key_path.exists():
        cert = x509.load_pem_x509_certificate(cert_path.read_bytes())
        if cert.not_valid_after_utc > now:
            return cert_path, key_path, cert.fingerprint(hashes.SHA256())

    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "remotedesktop")])
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=825))
        .add_extension(
            x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(address))]),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    descriptor = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ))
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return cert_path, key_path, cert.fingerprint(hashes.SHA256())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="0.0.0.0", help="alamat yang didengarkan")
    parser.add_argument("--port", type=int, default=8443)
    parser.add_argument("--monitor", type=int, default=1, help="1 = monitor pertama, 0 = semua")
    parser.add_argument("--fps", type=int, default=30, help="batas frame per detik (1-60)")
    parser.add_argument("--virtual-height", type=int, default=720,
                        help="tinggi monitor tambahan; makin kecil, tulisan di HP makin besar")
    parser.add_argument("--usb", action="store_true",
                        help="sambungkan HP Android lewat kabel USB (perlu adb & USB debugging)")
    parser.add_argument("--no-tls", action="store_true",
                        help="pakai HTTP biasa (password & ketikan bisa disadap)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")

    if os.environ.get("XDG_SESSION_TYPE") == "wayland":
        sys.exit("Sesi Wayland belum didukung. Login memakai sesi X11/Xorg.")
    with mss.MSS() as sct:
        if not 0 <= args.monitor < len(sct.monitors):
            sys.exit(f"Monitor {args.monitor} tidak ada (tersedia 0-{len(sct.monitors) - 1}).")

    adb = find_adb() if args.usb else None
    if args.usb:
        if not adb:
            sys.exit("adb tidak ditemukan. Linux: sudo apt install adb. "
                     "Windows: pasang Android SDK Platform-Tools.")
        if args.host not in ("0.0.0.0", "127.0.0.1"):
            sys.exit("--usb tidak bisa digabung dengan --host selain 127.0.0.1.")

    password = os.environ.get("RD_PASSWORD")
    if password and len(password) < 8:
        sys.exit("RD_PASSWORD minimal 8 karakter.")
    if not password:
        alphabet = "abcdefghjkmnpqrstuvwxyz23456789"
        password = "".join(secrets.choice(alphabet) for _ in range(10))

    address = lan_address() if args.host == "0.0.0.0" else args.host
    context = None
    fingerprint = None
    if not args.no_tls:
        cert_path, key_path, fingerprint = ensure_certificate(address)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert_path, key_path)

    scheme = "http" if args.no_tls else "https"
    print("\n  Buka di browser perangkat lain:")
    print(f"    {scheme}://{address}:{args.port}")
    print(f"  Password: {password}")
    if fingerprint:
        print(f"  Sidik jari sertifikat (SHA-256): {fingerprint.hex(':').upper()}")
    usb_url = f"{scheme}://localhost:{args.port}"
    if adb:
        print(f"\n  Lewat kabel USB: colok HP, lalu buka di HP {usb_url}")
    print("  Tekan Ctrl+C untuk berhenti.\n", flush=True)

    server = Server(password, args.monitor, min(max(args.fps, 1), 60),
                    min(max(args.virtual_height, 480), 2160))
    # monitor tambahan tidak boleh tertinggal kalau server mati atau terminalnya ditutup
    remove_leftovers()
    atexit.register(remove_leftovers)
    if hasattr(signal, "SIGHUP"):
        signal.signal(signal.SIGHUP, signal.default_int_handler)
    app = server.build_app()
    if adb:
        link = UsbLink(adb, args.port, usb_url)

        async def usb_context(_app):
            task = asyncio.create_task(link.watch())
            yield
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

        app.cleanup_ctx.append(usb_context)
    try:
        web.run_app(app, host=args.host, port=args.port,
                    ssl_context=context, print=None, access_log=None)
    except OSError as error:
        sys.exit(f"Tidak bisa membuka port {args.port}: {error}. Coba --port lain.")


if __name__ == "__main__":
    main()
