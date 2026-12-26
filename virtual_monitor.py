"""Monitor tambahan: desktop diperluas ke area baru yang gambarnya dikirim ke HP.

Linux (X11): port layar yang kosong (mis. HDMI) diaktifkan dengan xrandr, seolah ada monitor
tercolok. Tidak perlu root, dan pengaturannya hilang sendiri saat logout.
Windows: Windows tidak bisa membuat layar tanpa driver, jadi dipakai monitor kedua yang sudah ada
(monitor fisik atau driver layar virtual).
"""

import ast
import logging
import os
import re
import shutil
import subprocess
import sys
import threading
import time

import mss

log = logging.getLogger("remotedesktop")

# arah letak monitor tambahan -> opsi xrandr
SIDES = {"kanan": "--right-of", "kiri": "--left-of", "atas": "--above", "bawah": "--below"}

# nama mode memuat PID, supaya sisa dari server yang mati paksa bisa dikenali
MODE_NAME = re.compile(r"^rd_(\d+)_\d+x\d+$")
OUTPUT_LINE = re.compile(r"^(\S+) (connected|disconnected)( primary)?(?: (\d+)x(\d+)\+(\d+)\+(\d+))?")


class MonitorError(Exception):
    """Monitor tambahan tidak bisa dibuat; pesannya ditampilkan ke pengguna."""


def monitor_size(screen_width, screen_height, base_height=720):
    """Resolusi mendatar dengan perbandingan sisi mengikuti layar HP."""
    long, short = max(screen_width, screen_height), min(screen_width, screen_height)
    ratio = min(max(long / short, 4 / 3), 2.4) if short > 0 else 16 / 9
    return round(base_height * ratio / 8) * 8, base_height


def xrandr(*args, check=True):
    return subprocess.run(["xrandr", *args], check=check, capture_output=True,
                          text=True, timeout=15).stdout


def parse_outputs(text):
    """Ubah keluaran `xrandr --query` menjadi {nama: keterangan}."""
    outputs, current = {}, None
    for line in text.splitlines():
        match = OUTPUT_LINE.match(line)
        if match:
            name, state, primary, *geometry = match.groups()
            current = outputs[name] = {
                "connected": state == "connected",
                "primary": bool(primary),
                "geometry": tuple(map(int, geometry)) if geometry[0] else None,  # w, h, x, y
                "modes": [],
            }
        elif current is not None and line.startswith("   "):
            current["modes"].append(line.split()[0])
    return outputs


def turn_off(output, mode):
    """Matikan monitor tambahan dan rapikan posisi monitor lain."""
    xrandr("--output", output, "--off", check=False)
    xrandr("--delmode", output, mode, check=False)
    xrandr("--rmmode", mode, check=False)
    # Kalau tadi diletakkan di kiri/atas, monitor lain tergeser dan harus dikembalikan ke 0,0.
    active = {n: o["geometry"] for n, o in parse_outputs(xrandr("--query")).items() if o["geometry"]}
    if not active:
        return
    left = min(g[2] for g in active.values())
    top = min(g[3] for g in active.values())
    if left or top:
        args = []
        for name, (_, _, x, y) in active.items():
            args += ["--output", name, "--pos", f"{x - left}x{y - top}"]
        xrandr(*args, check=False)
    refresh_dock()


_dock_lock = threading.Lock()


def gsettings(*args):
    return subprocess.run(["gsettings", *args], check=True, capture_output=True,
                          text=True, timeout=15).stdout.strip()


def refresh_dock():
    """Plank bisa tetap memakai posisi layar yang lama setelah susunan monitor berubah,
    sehingga dock bergeser. Ubah sebentar pengaturan monitornya agar ia menghitung ulang."""
    if not shutil.which("gsettings") or not shutil.which("plank"):
        return
    with _dock_lock:  # dua penyegaran sekaligus bisa menyimpan nilai sementara sebagai nilai asli
        try:
            docks = ast.literal_eval(gsettings("get", "net.launchpad.plank", "enabled-docks"))
            outputs = parse_outputs(xrandr("--query"))
            names = [n for n, o in outputs.items() if o["connected"] and o["geometry"]]
            primary = next((n for n in names if outputs[n]["primary"]), names[0])
            time.sleep(1)  # beri waktu desktop menerima susunan layar yang baru
            for dock in docks:
                schema = f"net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/{dock}/"
                original = gsettings("get", schema, "monitor")
                temporary = "" if original.strip("'") == primary else primary
                try:
                    gsettings("set", schema, "monitor", temporary)
                    time.sleep(1)
                finally:
                    gsettings("set", schema, "monitor", original)
        except (OSError, subprocess.SubprocessError, ValueError, SyntaxError, IndexError):
            log.warning("Tidak bisa merapikan posisi dock")


def process_alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True


def remove_leftovers():
    """Hapus monitor tambahan milik proses ini atau milik server yang sudah mati."""
    if not sys.platform.startswith("linux"):
        return
    try:
        for name, output in parse_outputs(xrandr("--query")).items():
            if output["connected"]:
                continue
            for mode in output["modes"]:
                match = MODE_NAME.match(mode)
                if match and (int(match[1]) == os.getpid() or not process_alive(int(match[1]))):
                    log.info("Membersihkan monitor tambahan di %s", name)
                    turn_off(name, mode)
    except (OSError, subprocess.SubprocessError):
        log.warning("Tidak bisa memeriksa sisa monitor tambahan")


class VirtualMonitor:
    def __init__(self):
        self.output = self.mode = None

    def create(self, width, height, side="kanan"):
        """Aktifkan monitor tambahan; kembalikan areanya {left, top, width, height}."""
        if sys.platform == "win32":
            return self._existing_windows_monitor()
        try:
            return self._create_x11(width, height, side)
        except (OSError, subprocess.SubprocessError) as error:
            self.remove()
            detail = getattr(error, "stderr", None) or str(error)
            raise MonitorError(f"Gagal membuat monitor tambahan: {detail.strip()[:200]}") from error
        except MonitorError:
            self.remove()
            raise

    def _create_x11(self, width, height, side):
        outputs = parse_outputs(xrandr("--query"))
        free = [n for n, o in outputs.items() if not o["connected"] and not o["geometry"]]
        active = sorted((n for n, o in outputs.items() if o["connected"] and o["geometry"]),
                        key=lambda n: not outputs[n]["primary"])
        if not free or not active:
            raise MonitorError("Tidak ada port layar kosong untuk monitor tambahan.")

        modeline = subprocess.run(["cvt", str(width), str(height), "60"], check=True,
                                  capture_output=True, text=True, timeout=15).stdout
        timings = modeline.split("Modeline", 1)[1].split()[1:]
        self.output, self.mode = free[0], f"rd_{os.getpid()}_{width}x{height}"
        xrandr("--newmode", self.mode, *timings)
        xrandr("--addmode", self.output, self.mode)
        xrandr("--output", self.output, "--mode", self.mode, SIDES.get(side, "--right-of"), active[0])

        geometry = parse_outputs(xrandr("--query"))[self.output]["geometry"]
        if not geometry:
            raise MonitorError("Kartu grafis menolak mengaktifkan monitor tambahan.")
        threading.Thread(target=refresh_dock).start()  # tidak perlu ditunggu HP
        w, h, x, y = geometry
        return {"left": x, "top": y, "width": w, "height": h}

    def _existing_windows_monitor(self):
        with mss.MSS() as sct:
            # monitor utama Windows selalu berada di 0,0
            extras = [m for m in sct.monitors[1:] if (m["left"], m["top"]) != (0, 0)]
        if not extras:
            raise MonitorError("Windows memerlukan monitor kedua atau driver layar virtual.")
        return dict(extras[-1])

    def remove(self):
        if self.output is None:
            return
        try:
            turn_off(self.output, self.mode)
        except (OSError, subprocess.SubprocessError):
            log.warning("Gagal mematikan monitor tambahan", exc_info=True)
        self.output = self.mode = None
