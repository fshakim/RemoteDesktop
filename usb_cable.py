"""Sambungan lewat kabel USB untuk HP Android, memakai `adb reverse`.

Port server "muncul" di HP sebagai localhost, sehingga data lewat kabel: tanpa WiFi, dan
koneksi internet komputer tidak berubah. HP harus mengaktifkan USB debugging.
"""

import asyncio
import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path

log = logging.getLogger("remotedesktop")

CHECK_EVERY = 2  # detik


def find_adb():
    """Cari program adb di PATH atau di lokasi Android SDK yang umum."""
    found = shutil.which("adb")
    if found:
        return found
    name = "adb.exe" if sys.platform == "win32" else "adb"
    roots = [os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT"),
             Path.home() / "Android" / "Sdk"]
    if os.environ.get("LOCALAPPDATA"):
        roots.append(Path(os.environ["LOCALAPPDATA"]) / "Android" / "Sdk")
    for root in filter(None, roots):
        candidate = Path(root) / "platform-tools" / name
        if candidate.is_file():
            return str(candidate)
    return None


def parse_devices(text):
    """Ubah keluaran `adb devices` menjadi {nomor seri: status}."""
    devices = {}
    for line in text.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and not parts[0].startswith(("*", "emulator-")):
            devices[parts[0]] = parts[1]
    return devices


class UsbLink:
    def __init__(self, adb, port, url):
        self.adb, self.port, self.url = adb, port, url
        self.states = {}  # nomor seri -> status terakhir yang sudah dilaporkan

    def _run(self, *args):
        return subprocess.run([self.adb, *args], check=True, capture_output=True,
                              text=True, timeout=20).stdout

    def refresh(self):
        """Teruskan port ke setiap HP yang tercolok; laporkan hanya saat ada perubahan."""
        states = {}
        for serial, state in parse_devices(self._run("devices")).items():
            if state == "device":
                try:
                    # diulang tiap kali: terusan hilang kalau mode USB di HP berganti
                    self._run("-s", serial, "reverse", f"tcp:{self.port}", f"tcp:{self.port}")
                    state = "siap"
                except subprocess.SubprocessError:
                    state = "gagal"
            states[serial] = state
            if self.states.get(serial) != state:
                if state == "siap":
                    log.info("HP tersambung lewat kabel. Buka di HP: %s", self.url)
                elif state == "unauthorized":
                    log.info("HP tercolok: ketuk 'Izinkan' pada dialog USB debugging di HP.")
                elif state == "gagal":
                    log.warning("Gagal meneruskan port ke HP lewat adb.")
        self.states = states

    def remove(self):
        for serial, state in self.states.items():
            if state == "siap":
                try:
                    self._run("-s", serial, "reverse", "--remove", f"tcp:{self.port}")
                except (OSError, subprocess.SubprocessError):
                    pass
        self.states = {}

    async def watch(self):
        warned = False
        try:
            while True:
                try:
                    await asyncio.to_thread(self.refresh)
                    warned = False
                except (OSError, subprocess.SubprocessError) as error:
                    if not warned:
                        log.warning("adb tidak bisa dijalankan: %s", error)
                        warned = True
                await asyncio.sleep(CHECK_EVERY)
        finally:
            self.remove()
