# Remote Desktop

[English](README.en.md) | **Bahasa Indonesia**

Kendalikan komputer Linux (X11) atau Windows dari browser HP atau laptop lain.
Perangkat pengendali tidak perlu memasang aplikasi apa pun.

## Fitur

- Layar tampil langsung di browser, dengan tiga pilihan kualitas
- Mouse dan keyboard, termasuk pintasan seperti Ctrl+Shift+T
- Di HP: layar berfungsi sebagai touchpad, plus tombol mouse, scroll, dan zoom
- HP bisa dijadikan monitor tambahan
- HP Android bisa disambungkan lewat kabel USB, tanpa WiFi
- Koneksi terenkripsi (HTTPS) dan dilindungi password

## Menjalankan

Server dijalankan di komputer yang **akan dikendalikan**. Ambil dulu kodenya:

```bash
git clone https://github.com/fshakim/RemoteDesktop.git
cd RemoteDesktop
```

Tanpa git, buka halaman GitHub-nya, pilih **Code → Download ZIP**, lalu ekstrak.

### Linux

```bash
./start.sh
```

Jika muncul "Permission denied", jalankan `bash start.sh`.

### Windows

1. Pasang Python 3.9 atau lebih baru dari [python.org](https://www.python.org/downloads/).
   Biarkan **py launcher** tetap tercentang, karena `start.bat` memakainya.
2. Buka folder proyek, lalu klik dua kali `start.bat`.
3. Jika muncul "Windows protected your PC", pilih **More info → Run anyway**.
4. Saat Windows Firewall bertanya, izinkan untuk **Private networks** saja.
5. Pastikan WiFi Anda berstatus **Private**: **Settings → Network & internet → Wi-Fi →**
   (nama WiFi) **→ Network profile type**.

Biarkan jendela hitamnya tetap terbuka. Menutup jendela itu menghentikan server.

Kalau tombol izin firewall terlewat, buka **Windows Security → Firewall & network protection →
Allow an app through firewall**, lalu centang **Private** untuk Python.

Opsi dan password tetap juga bisa dipakai lewat PowerShell:

```powershell
$env:RD_PASSWORD = 'password-sendiri'
.\start.bat --port 9000
```

### Setelah server jalan

Saat pertama kali, dependensi diunduh otomatis (perlu internet). Setelah itu terminal menampilkan:

```
Buka di browser perangkat lain:
  https://192.168.x.x:8443
Password: xxxxxxxxxx
```

Kalau alamat yang tampil tidak bisa dibuka, cek alamat IP WiFi komputer (`ipconfig` di Windows,
`ip -4 addr` di Linux); komputer dengan adapter virtual punya lebih dari satu alamat.

Tekan `Ctrl+C` di terminal untuk berhenti.

## Membuka dari HP

Sambungkan HP ke WiFi yang sama dengan komputer.

### Android (Chrome)

1. Ketik alamat dari terminal, lengkap dengan `https://`.
2. Muncul "Koneksi Anda tidak pribadi": ketuk **Lanjutan → Lanjutkan ke …**.
3. Masukkan password, lalu ketuk **Remote Desktop** atau **Jadikan monitor tambahan**.

Agar mudah dibuka lagi: **⋮ → Tambahkan ke layar utama**.

### iPhone (Safari)

1. Ketik alamat dari terminal, lengkap dengan `https://`.
2. Muncul peringatan: ketuk **Tampilkan Detail → kunjungi situs web ini**.
3. Masukkan password, lalu ketuk **Remote Desktop** atau **Jadikan monitor tambahan**.

iPhone belum diuji. Safari kadang menolak sambungan ke sertifikat buatan sendiri walaupun
halamannya terbuka. Jika itu terjadi, pakai Tailscale (lihat di bawah) dan jalankan server dengan
`--no-tls --host IP-tailscale-komputer`, lalu buka `http://IP-tailscale-komputer:8443`. Lalu lintasnya
tetap dienkripsi oleh Tailscale. Tombol **Layar penuh** tidak berfungsi di iPhone.

### Tips di HP

- Putar HP ke posisi mendatar supaya layar komputer tampil lebih besar.
- Geser jari untuk menggerakkan kursor, ketuk untuk klik (selengkapnya di [Kontrol](#kontrol)).
- Untuk mengetik, buka **☰ → Keyboard**.

## Membuka dari laptop atau PC

Di Windows, Linux, atau Mac, buka alamat yang sama di Chrome, Edge, atau Firefox, lewati peringatan
sertifikat (**Lanjutan → Tetap buka**), lalu masukkan password. Mouse dan keyboard langsung bisa
dipakai.

## Memeriksa sertifikat

Untuk memastikan yang tersambung memang komputer Anda, cocokkan sidik jari SHA-256 sertifikat
di browser dengan yang tampil di terminal.

## Dari luar rumah

Pasang [Tailscale](https://tailscale.com) di kedua perangkat, lalu buka
`https://IP-tailscale-komputer:8443`. Jangan membuka port ke internet lewat port forwarding.

## HP sebagai monitor tambahan

Di halaman login, pilih **Jadikan monitor tambahan**. Desktop komputer diperluas, dan HP
menampilkan area barunya. Geser jendela ke sana dengan mouse komputer seperti ke monitor biasa.

- **Letak monitor tambahan** menentukan arah HP berada: kanan, kiri, atas, atau bawah.
- Resolusinya 720 baris, mendatar, mengikuti bentuk layar HP. Putar HP ke posisi mendatar.
- Menyentuh layar HP berlaku seperti layar sentuh: ketuk = klik di titik itu, tahan = klik kanan,
  geser = scroll, cubit = zoom. Menu **☰** tetap tersedia.
- Pilih **☰ → Putus** untuk selesai. Monitor tambahan hilang dan jendelanya kembali ke layar utama.
  Hal yang sama terjadi kalau sambungan terputus atau server dihentikan.
- Posisi dan ukuran monitor tambahan boleh diubah di pengaturan Display; gambar di HP ikut
  menyesuaikan.
- Kalau memakai dock **Plank**, posisinya dirapikan otomatis setelah susunan layar berubah.

**Linux (X11):** memakai port layar yang kosong (misalnya HDMI) lewat `xrandr`. Perlu program
`xrandr` dan `cvt` (sudah ada di Linux Mint). Tidak semua kartu grafis mengizinkannya; sudah diuji
pada AMD Radeon (driver `amdgpu`).

### Wallpaper dan fullscreen (pasang sekali)

```bash
sudo bash setup-monitor.sh
```

Tanpa ini HP tetap menampilkan area tambahan, tetapi desktop (misalnya Cinnamon) tidak
menganggapnya monitor: latarnya hitam dan aplikasi tidak bisa maximize atau fullscreen di sana.

Saat HP tersambung, butuh beberapa detik sampai monitornya muncul.

Skrip memasang perintah kecil milik root yang hanya bisa menandai port layar eksternal sebagai
"tersambung" atau mengembalikannya, plus aturan `sudo` agar akun Anda boleh menjalankan perintah
itu saja tanpa password. Copot dengan `sudo bash setup-monitor.sh --remove`.

Kalau server dimatikan paksa dan monitor tambahannya tertinggal, jalankan lagi server (sisanya
dibersihkan otomatis) atau logout.

**Windows:** Windows tidak bisa membuat layar tanpa driver. Mode ini hanya menampilkan monitor
kedua yang sudah ada, baik monitor fisik maupun
[driver layar virtual](https://github.com/VirtualDrivers/Virtual-Display-Driver). Belum diuji.

## Lewat kabel USB

Untuk HP Android. Data lewat kabel, jadi tidak perlu WiFi dan biasanya jauh lebih lancar,
terutama sebagai monitor tambahan.

1. **Di HP, sekali saja:** aktifkan **Opsi pengembang** (**Setelan → Tentang ponsel**, ketuk
   **Nomor versi** 7 kali), lalu nyalakan **USB debugging**.
2. Jalankan server dengan `./start.sh --usb` (Windows: `start.bat --usb`).
3. Colok HP, lalu ketuk **Izinkan** pada dialog USB debugging.
4. Di Chrome HP, buka `https://localhost:8443`, lewati peringatan sertifikat, lalu login.

Perlu program `adb`: terpasang bersama Android Studio, atau `sudo apt install adb` di Linux, atau
[SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools) di Windows.
Tambahkan `--host 127.0.0.1` kalau server hanya boleh diakses lewat kabel.

USB debugging memberi komputer akses luas ke HP. Matikan lagi kalau tidak dipakai, dan jangan
pilih "Selalu izinkan" di komputer yang bukan milik Anda. iPhone tidak didukung.

## Kontrol

Semua opsi ada di ikon **☰**. Ikonnya bisa digeser kalau menutupi sesuatu.

### Di HP (mode Remote Desktop)

Kontrol di mode monitor tambahan dijelaskan di [bagiannya](#hp-sebagai-monitor-tambahan).

| Gerakan | Hasil |
|---|---|
| Geser satu jari | Menggerakkan kursor (seperti touchpad) |
| Ketuk | Klik kiri di posisi kursor |
| Tahan | Klik kanan di posisi kursor |
| Tombol **Kiri / Tengah / Kanan** | Klik di posisi kursor |
| Tahan tombol mouse + geser | Drag |
| Tombol **Scroll** aktif + geser | Scroll di posisi kursor; ketuk lagi untuk kembali |
| Cubit dua jari | Zoom sampai 5× |
| Geser dua jari | Menggeser tampilan saat di-zoom |

Saat di-zoom, tampilan otomatis mengikuti kursor.

### Di laptop/PC

Mouse dan keyboard dipakai seperti biasa.

### Menu ☰

| Opsi | Fungsi |
|---|---|
| Kualitas | Tajam, Sedang, atau Hemat data (gambar diperkecil) |
| Keyboard | Memunculkan keyboard HP |
| Tombol mouse | Menyembunyikan atau memunculkan baris tombol di bawah |
| Ctrl, Alt, Shift, Super | Ditahan sampai tombol berikutnya ditekan |
| Esc, Tab, Enter, Del, panah | Tombol yang tidak ada di keyboard HP |
| Reset zoom | Kembali ke ukuran semula |
| Layar penuh | Memenuhi layar; di Chrome/Edge desktop, Alt+Tab dan sejenisnya ikut terkirim |
| Putus | Mengakhiri sambungan |

## Opsi server

| Opsi | Bawaan | Keterangan |
|---|---|---|
| `--port 9000` | 8443 | Ganti port |
| `--monitor 2` | 1 | Pilih monitor (0 = semua) |
| `--fps 20` | 30 | Batas frame per detik (1–60) |
| `--virtual-height 600` | 720 | Tinggi monitor tambahan; makin kecil, tulisan di HP makin besar |
| `--host 100.x.x.x` | 0.0.0.0 | Hanya dengarkan di satu alamat, misalnya Tailscale saja |
| `--usb` | mati | Sambungan lewat kabel untuk HP Android (lihat di atas) |
| `--no-tls` | mati | HTTP biasa; password dan ketikan bisa disadap |

Password berganti setiap kali server dijalankan. Untuk password tetap (minimal 8 karakter):

```bash
RD_PASSWORD='password-sendiri' ./start.sh
```

## Keamanan

- Siapa pun yang punya password bisa mengendalikan penuh komputer ini. Jalankan hanya saat perlu.
- Login dari satu alamat dikunci 1 menit setelah 5 kali salah.
- Hanya satu pengendali aktif; perangkat yang login belakangan mengambil alih.

## Pemecahan masalah

| Masalah | Solusi |
|---|---|
| Halaman tidak terbuka | Pastikan alamatnya diawali `https://` dan kedua perangkat di WiFi yang sama. WiFi tamu biasanya memblokir antarperangkat. |
| Tetap tidak terbuka, firewall Linux aktif | `sudo ufw allow from 192.168.0.0/16 to any port 8443 proto tcp` |
| Tampilan atau kontrol masih versi lama | Muat ulang halaman (menu ⋮ → ↻ di Chrome HP). |
| Port sudah terpakai | Jalankan dengan `--port` lain. |
| Gambar lambat atau tersendat | Pilih kualitas **Hemat data**, pakai WiFi 5 GHz, atau sambungkan lewat **USB tethering** lalu buka alamat IP USB komputer. Di jaringan yang sama, alamat LAN lebih ringan daripada Tailscale. Di laptop Linux, matikan hemat daya WiFi: `sudo iwconfig wlp2s0 power off`. |
| Layar penuh tidak bisa | Buka di Google Chrome. |
| Muncul "Monitor tambahan dimatikan di komputer" | Monitor itu dimatikan lewat pengaturan Display atau program lain. Login lagi dari HP. |
| Monitor tambahan hitam, atau aplikasi tidak bisa fullscreen di sana | Jalankan sekali `sudo bash setup-monitor.sh`, lalu jalankan ulang server. |
| HP tidak terdeteksi lewat kabel | Pastikan server dijalankan dengan `--usb`, USB debugging aktif, dan kabelnya kabel data (bukan hanya pengisi daya). Cek dengan `adb devices`. |
| Internet laptop memakai kuota HP | Itu efek **USB tethering**. Pakai `--usb` sebagai gantinya, karena tidak mengubah jaringan. |

## Batasan

- Belum ada suara, transfer file, atau sinkronisasi clipboard.
- Linux dengan sesi Wayland tidak didukung.
- Di Windows, dialog UAC dan layar kunci tidak bisa dilihat atau dikendalikan. Versi Windows belum diuji.
- Komputer harus sudah login dan server harus sedang berjalan.

## Cara kerja

Server mengambil gambar layar, lalu hanya mengirim bagian yang berubah sebagai JPEG lewat
WebSocket. Browser mengirim balik gerakan mouse, sentuhan, dan ketikan, yang diterapkan server
ke komputer. Saat area besar berubah, gambar dikirim dengan kualitas lebih rendah agar gerakan
lancar, lalu dipertajam setelah layar diam.

| File | Isi |
|---|---|
| `server.py` | Server: tangkapan layar, kontrol input, login, sertifikat |
| `virtual_monitor.py` | Membuat dan menghapus monitor tambahan |
| `setup-monitor.sh` | Pemasangan sekali agar monitor tambahan dikenali desktop |
| `usb_cable.py` | Sambungan lewat kabel USB (`adb reverse`) |
| `static/index.html` | Halaman pengendali di browser |
| `requirements.txt` | Dependensi Python |
| `start.sh`, `start.bat` | Menyiapkan lingkungan dan menjalankan server |

Lingkungan Python dan sertifikat disimpan di luar folder proyek:

| | Linux | Windows |
|---|---|---|
| Lingkungan Python | `~/.local/share/remotedesktop/venv` | `%LOCALAPPDATA%\remotedesktop\venv` |
| Sertifikat | `~/.config/remotedesktop` | `%APPDATA%\remotedesktop` |
