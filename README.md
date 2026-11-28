# 🚀 Universal Media Downloader (TikTok, YouTube, Instagram)

Website downloader serbaguna, responsif, dan 100% gratis untuk mengunduh video dan foto dari berbagai media sosial cukup dengan memasukkan link.

---

## 🌟 Fitur Utama
1. **TikTok Downloader:**
   - Video kualitas HD & Standar murni **tanpa watermark**.
   - Ekstrak audio musik (MP3).
   - Mendukung unduhan galeri foto / slide foto TikTok.
2. **YouTube Downloader:**
   - Video kualitas MP4 (HD 1080p, 720p, 480p).
   - Ekstrak audio saja (MP3/M4A).
   - Mendukung YouTube Shorts dan Video reguler.
3. **Instagram Downloader:**
   - Mendukung unduhan Reels, video postingan, dan foto postingan.
   - Mendukung galeri carousel (multi-slide).
4. **Fitur Pengguna:**
   - Deteksi otomatis link platform (icon & badge otomatis menyala).
   - Tombol **Paste** 1-klik dari clipboard perangkat.
   - Direct streaming download (tidak memenuhi disk server).
   - Desain modern, dark mode, dan responsif sempurna di layar HP (Android/iOS) maupun laptop.

---

## 💻 Cara Menjalankan di Komputer Lokal

1. Buka folder `universal-downloader`:
   ```bash
   cd "c:\Users\ASUS\OneDrive\Desktop\SULTENG NAMBASO\universal-downloader"
   ```

2. Jalankan server dengan Python:
   ```bash
   ..\venv_downloader\Scripts\python.exe app.py
   ```

3. Buka browser Anda dan akses:
   👉 **http://localhost:5000**

---

## 🌐 Cara Deploy Live Online (100% Gratis)

Agar website Anda bisa diakses oleh siapa saja di internet (melalui link publik seperti `https://namasitusmu.onrender.com`):

### Opsi 1: Deploy ke Render.com (Gratis & Paling Mudah)
1. Buat akun gratis di [GitHub.com](https://github.com) lalu upload folder `universal-downloader` ini ke repository baru Anda.
2. Buka [Render.com](https://render.com) dan login dengan akun GitHub Anda.
3. Klik **New +** $\rightarrow$ **Web Service**.
4. Pilih repository GitHub Anda tadi.
5. Render akan otomatis mendeteksi:
   - **Environment:** Python
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --workers 2 --threads 4 --timeout 120`
6. Pilih paket **Free ($0/month)** lalu klik **Create Web Service**.
7. Dalam 1-2 menit, website downloader Anda sudah **Live Online** dan memiliki alamat URL HTTPS gratis!

---

### 🍪 Tips Khusus Instagram (Opsional)
Jika ingin mengunduh postingan Instagram yang bersifat sensitif atau memerlukan login:
1. Pasang ekstensi browser seperti *"Get cookies.txt LOCALLY"* di Chrome/Edge.
2. Login ke akun Instagram sekunder/burner di browser, lalu download file `cookies.txt`.
3. Letakkan file `cookies.txt` di dalam folder `universal-downloader/`.
4. Sistem `yt-dlp` akan otomatis membaca cookies tersebut untuk melewati dinding login Instagram.
