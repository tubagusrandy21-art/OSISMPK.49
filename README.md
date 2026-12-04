# Website OSIS MPK 49 Jakarta — Digital Hub (Starter)

Aplikasi Flask + SQLite untuk menjalankan prototipe website OSIS MPK 49:
- Beranda, Profil, Program Kerja, Agenda kalender bulanan, Prestasi, Berita, Galeri, KORASLAN
- Login dan role: admin, humas, pengurus, siswa
- Dashboard pengurus, tugas/progres proker, dokumentasi
- Upload galeri (menunggu moderasi), berita, agenda, prestasi
- Form aspirasi KORASLAN dengan kode pelacakan
- CMS sederhana untuk profil dan informasi utama

## Menjalankan di Windows (lokal)
1. Ekstrak ZIP ke folder yang mudah ditemukan, misalnya `Documents\OSIS-MPK-49-Digital-Hub`.
2. Instal Python 3.11+ dari https://www.python.org/downloads/ (centang **Add Python to PATH**).
3. Klik dua kali `run_windows.bat`. Pertama kali aplikasi membuat virtual environment dan memasang paket. Saat server tampil di terminal, tekan `Ctrl+C` untuk menghentikannya sementara.
4. Buka file `.env` dan ganti `SECRET_KEY` dengan string acak yang panjang. Jangan bagikan nilai ini.
5. Buka folder proyek di VS Code, lalu **Terminal → New Terminal**. Jalankan ` .\.venv\Scripts\python create_admin.py` (tanpa spasi di awal perintah) dan masukkan username, nama, serta password minimal 12 karakter.
6. Jalankan kembali `run_windows.bat`.
7. Buka alamat lokal yang ditampilkan, biasanya `http://127.0.0.1:5000`, lalu login.

## Catatan keamanan penting
- Ini versi starter untuk pengembangan dan uji coba. CSRF sudah diaktifkan. Jangan langsung gunakan untuk data sensitif atau publik tanpa audit keamanan, persetujuan sekolah, pembatasan spam, dan peninjauan keamanan.
- Ganti `SECRET_KEY` melalui environment variable sebelum deployment.
- SQLite dan folder `uploads/` tersimpan di komputer/server. Pada hosting serverless/ephemeral, data dapat hilang; perlu database dan object storage persisten.
- File galeri masuk antrean moderasi. Foto dan video yang disetujui dapat ditampilkan; jangan unggah data pribadi, foto siswa tanpa izin, atau dokumen internal.
- Buat backup database dan uploads secara berkala.
- Admin dapat membuat akun pengurus/humas/siswa dari dashboard.
- Untuk produksi perlu HTTPS, proteksi rate-limit/CSRF yang lebih kuat, validasi MIME/virus upload, dan kebijakan privasi sekolah.

## Struktur
- `app.py`: aplikasi dan routes
- `templates/`: tampilan HTML
- `static/`: CSS
- `uploads/`: dibuat otomatis saat aplikasi berjalan
- `instance/`: database dibuat otomatis

## Deploy
Aplikasi ini menggunakan Flask + SQLite + filesystem upload. Cloudflare Pages bukan host Flask tradisional. Cloudflare Workers memerlukan adaptasi khusus dan database/storage seperti D1/R2; jangan mengunggah ZIP ini sebagai static site. Untuk hosting publik, pilih host yang menjalankan Python dan menyediakan database serta storage persisten, atau lakukan migrasi terencana ke Cloudflare Workers + D1/R2.

PEMBARUAN DESAIN (PORTAL SEKOLAH)
- Beranda diperbarui dengan identitas portal OSIS MPK 49, banner utama, akses cepat layanan, agenda, berita, kompetensi keahlian, dan ajakan KORASLAN.
- Navigasi dan footer diperbarui agar lebih menyerupai portal institusi pendidikan modern, dengan desain orisinal yang terinspirasi struktur situs SMK Negeri 49 Jakarta.
- Palet warna biru sekolah, putih, dan aksen emas; layout responsif untuk desktop dan ponsel.
- Fitur backend dan rute website dipertahankan.
- Tidak menyertakan logo/foto resmi sekolah; silakan tambahkan aset resmi setelah memperoleh izin.

CATATAN PEMBARUAN
Jika Anda sudah mengisi data di versi sebelumnya, backup file `osis49.db` dan folder `static/uploads` terlebih dahulu. Setelah ekstrak versi desain baru, salin kedua item tersebut ke folder proyek baru agar data dan unggahan tetap terbawa.

## Upgrade Motion & Navigation (November 2026)
Versi ini menyempurnakan navigasi Profil dengan panel pilihan (Profil Sekolah, Profil OSIS MPK, Profil Website), animasi reveal saat scroll, transisi halaman, micro-interactions, menu mobile, dan dukungan `prefers-reduced-motion`.

### Memasang upgrade desain tanpa kehilangan data
Jika website sudah berjalan dan memiliki database/unggahan, hentikan server dengan Ctrl+C. Ekstrak ZIP ini di folder terpisah, lalu salin hanya file berikut ke folder proyek lama dan pilih Replace:
- `templates/base.html`
- `templates/profil.html`
- `static/style.css`

Jangan menimpa `osis49.db`, folder `static/uploads`, atau file `.env`. Jalankan kembali website seperti biasa. Untuk melihat CSS baru, gunakan Ctrl+F5 pada browser.


## Paket desain yang diperbarui
Paket ini telah dirapikan dengan palet biru tua, putih, dan aksen emas yang lebih terbatas, tipografi sistem, komponen dengan sudut lebih sederhana, serta elemen dekoratif hero yang dikurangi. Struktur route Flask dan nama template dipertahankan.

Folder virtual environment (`.venv`) dan file rahasia `.env` tidak disertakan. Setelah mengekstrak ZIP:
1. Buat atau salin file `.env` lokal dari `.env.example`.
2. Isi `SECRET_KEY` dengan nilai acak yang kuat dan jangan bagikan file `.env`.
3. Jalankan `run_windows.bat` untuk membuat ulang virtual environment dan memasang dependensi.
