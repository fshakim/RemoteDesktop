# Remote Desktop

Kendalikan komputer Linux (X11) atau Windows dari browser HP atau laptop lain.
Perangkat pengendali tidak perlu memasang aplikasi apa pun.

## Fitur

- Layar tampil langsung di browser, dengan tiga pilihan kualitas
- Mouse dan keyboard, termasuk pintasan seperti Ctrl+Shift+T
- Di HP: layar berfungsi sebagai touchpad, plus tombol mouse, scroll, dan zoom
- Koneksi terenkripsi (HTTPS) dan dilindungi password

## Menjalankan

Jalankan di komputer yang **akan dikendalikan**.

**Linux**

```bash
./start.sh
```

**Windows:** pasang [Python 3](https://www.python.org/downloads/), lalu klik dua kali `start.bat`.
Jika Windows Firewall bertanya, izinkan untuk jaringan **Private** saja.

Saat pertama kali, dependensi diunduh otomatis (perlu internet). Setelah itu terminal menampilkan:

```
Buka di browser perangkat lain:
  https://192.168.x.x:8443
Password: xxxxxxxxxx
```

Tekan `Ctrl+C` di terminal untuk berhenti.

## Menyambungkan

1. Sambungkan kedua perangkat ke WiFi yang sama.
2. Buka alamat dari terminal di browser perangkat pengendali. Ketik lengkap dengan `https://`.
3. Browser akan memperingatkan bahwa koneksi "tidak aman" karena sertifikatnya dibuat sendiri.
   Pilih **Lanjutan → Tetap buka**.
4. Masukkan password, lalu **Hubungkan**.

Untuk memastikan yang tersambung memang komputer Anda, cocokkan sidik jari SHA-256 sertifikat
di browser dengan yang tampil di terminal.

### Dari luar rumah

Pasang [Tailscale](https://tailscale.com) di kedua perangkat, lalu buka
`https://IP-tailscale-komputer:8443`. Jangan membuka port ke internet lewat port forwarding.

## Kontrol

Semua opsi ada di ikon **☰**. Ikonnya bisa digeser kalau menutupi sesuatu.

### Di HP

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
| Layar penuh | Di Chrome/Edge desktop, Alt+Tab dan sejenisnya ikut terkirim |
| Putus | Mengakhiri sambungan |

## Opsi server

| Opsi | Bawaan | Keterangan |
|---|---|---|
| `--port 9000` | 8443 | Ganti port |
| `--monitor 2` | 1 | Pilih monitor (0 = semua) |
| `--fps 30` | 20 | Batas frame per detik (1–60) |
| `--host 100.x.x.x` | 0.0.0.0 | Hanya dengarkan di satu alamat, misalnya Tailscale saja |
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
| Gambar lambat | Pilih kualitas **Hemat data**, atau turunkan `--fps`. |

## Batasan

- Belum ada suara, transfer file, atau sinkronisasi clipboard.
- Linux dengan sesi Wayland tidak didukung.
- Di Windows, dialog UAC dan layar kunci tidak bisa dilihat atau dikendalikan. Versi Windows belum diuji.
- Komputer harus sudah login dan server harus sedang berjalan.

## Cara kerja

Server mengambil gambar layar, lalu hanya mengirim bagian yang berubah sebagai JPEG lewat
WebSocket. Browser mengirim balik gerakan mouse, sentuhan, dan ketikan, yang diterapkan server
ke komputer.

| File | Isi |
|---|---|
| `server.py` | Server: tangkapan layar, kontrol input, login, sertifikat |
| `static/index.html` | Halaman pengendali di browser |
| `requirements.txt` | Dependensi Python |
| `start.sh`, `start.bat` | Menyiapkan lingkungan dan menjalankan server |

Lingkungan Python dan sertifikat disimpan di luar folder proyek:

| | Linux | Windows |
|---|---|---|
| Lingkungan Python | `~/.local/share/remotedesktop/venv` | `%LOCALAPPDATA%\remotedesktop\venv` |
| Sertifikat | `~/.config/remotedesktop` | `%APPDATA%\remotedesktop` |
