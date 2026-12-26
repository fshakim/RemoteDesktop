# Remote Desktop

Server Python (aiohttp) yang mengirim layar ke browser dan menerima input balik.
Target: Linux X11 dan Windows, diakses lewat LAN atau Tailscale. Dokumentasi pengguna ada di
`README.md`. Teks antarmuka, komentar, dan dokumentasi ditulis dalam bahasa Indonesia.

## Struktur

- `server.py`: seluruh backend (`Capturer`, `InputInjector`, `Server`)
- `virtual_monitor.py`: monitor tambahan (xrandr di Linux)
- `setup-monitor.sh`: memasang helper root + aturan sudo (dijalankan pengguna, sekali)
- `usb_cable.py`: sambungan kabel USB (`--usb`, `adb reverse`)
- `static/index.html`: seluruh frontend (HTML, CSS, JS dalam satu file, tanpa build step)
- `start.sh`, `start.bat`: membuat venv di luar folder proyek lalu menjalankan server

## Menjalankan

```bash
./start.sh                                  # password acak, port 8443
RD_PASSWORD='minimal8karakter' ./start.sh
./start.sh --usb                            # tambah sambungan kabel untuk HP Android
```

- Perubahan `server.py` perlu restart server.
- `static/index.html` dibaca ulang tiap permintaan. Versinya berupa hash isi file; halaman yang
  usang ditolak saat login dan memuat ulang sendiri.

## Menguji

Belum ada file uji di repo.

- **Jangan menguji input di display asli (`:0`)**, karena mouse dan keyboard pengguna ikut
  bergerak. Pakai X server virtual (Xvfb) dengan `DISPLAY` terpisah dan port lain.
- Uji sentuhan bisa memakai Chrome headless lewat Playwright dan `Input.dispatchTouchEvent`.

## Hal yang mudah salah

- Objek `mss` hanya boleh dipakai di thread yang membuatnya (executor satu thread per sesi).
- Di X11, huruf dikirim lewat XTEST (`_press_x11`), bukan `pynput` biasa, agar pintasan
  window manager bereaksi.
- CapsLock sengaja tidak diteruskan.
- Di Windows, pintasan dengan huruf kapital memakai virtual key (`_shortcut_key_windows`).
- Tombol menu memakai `onPress` (pointerup), bukan `click`: di pengujian, ketukan pertama
  setelah geseran tidak memunculkan `click`.
- Layar sentuh bersifat relatif (touchpad): sentuhan tidak boleh memindahkan kursor.
  Mouse di desktop bersifat absolut.
- `Capturer` menurunkan kualitas saat area besar berubah, lalu mengirim ulang area itu setelah
  diam (`MOTION_*`, `SHARPEN_AFTER`).
- Tangkapan layar tidak memuat kursor; posisinya dikirim terpisah oleh `track_cursor`.
- Mode monitor tambahan mengubah susunan layar asli. Di Xvfb pakai `VirtualMonitor` tiruan;
  uji nyata hanya dengan persetujuan pengguna dan pemulihan otomatis. Proses pengaman cadangan
  (`setsid ... sleep`) **wajib dimatikan setelah uji**, kalau tidak ia mematikan monitor yang
  sedang dipakai pengguna.
- Susunan layar bisa berubah saat tersambung; `watch_layout` memperbarui `region` atau menutup sesi.
- Muffin mengabaikan output berstatus "disconnected" (tanpa wallpaper/fullscreen). Karena itu
  port dipaksa lewat `/sys/class/drm/*/status` memakai helper; harus selalu dikembalikan
  (`release_connector`, catatan `forced-connector` untuk server yang mati paksa).
- Plank menyimpan posisi layar lama setelah susunan monitor berubah; `refresh_dock` memaksanya
  menghitung ulang (mengubah sebentar kunci gsettings `monitor`).
- Di mode monitor, sentuhan bersifat absolut (layar sentuh), bukan touchpad.
- Sesi dijalankan bergiliran (`session_lock`) agar monitor lama dihapus sebelum yang baru dibuat.
- Versi Windows belum pernah diuji.
