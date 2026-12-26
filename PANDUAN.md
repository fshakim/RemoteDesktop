# Panduan Singkat Remote Desktop

## 1. Di komputer yang dikendalikan

- **Linux:** buka terminal di folder ini, jalankan `./start.sh`
- **Windows:** klik dua kali `start.bat`

Catat **alamat** dan **password** yang muncul.

## 2. Di HP atau laptop

1. Sambungkan ke WiFi yang sama (dari luar rumah: nyalakan Tailscale).
2. Buka alamatnya di browser, **lengkap dengan `https://`**.
3. Muncul peringatan? Pilih **Lanjutan → Tetap buka**.
4. Masukkan password, lalu pilih:
   - **Remote Desktop** untuk mengendalikan komputer, atau
   - **Jadikan monitor tambahan** untuk memakai HP sebagai layar kedua (geser jendela ke sana
     dengan mouse komputer; selesai lewat **☰ → Putus**).

**Sekali saja (Linux):** `sudo bash setup-monitor.sh`, agar monitor tambahan punya wallpaper dan
aplikasi bisa fullscreen di sana.

**Lewat kabel (Android):** jalankan `./start.sh --usb`, colok HP (USB debugging aktif), ketuk
**Izinkan**, lalu buka `https://localhost:8443` di HP.

## 3. Kontrol di HP

| Ingin | Lakukan |
|---|---|
| Menggerakkan kursor | Geser satu jari |
| Klik kiri | Ketuk |
| Klik kanan | Tahan, atau tombol **Kanan** |
| Drag | Tahan tombol **Kiri** sambil geser |
| Scroll | Aktifkan tombol **Scroll**, lalu geser |
| Zoom | Cubit dua jari |
| Mengetik | **☰** → **Keyboard** |
| Keluar | **☰** → **Putus** |

## 4. Selesai

Tekan `Ctrl+C` di terminal komputer yang dikendalikan.

Penjelasan lengkap ada di [README.md](README.md).
