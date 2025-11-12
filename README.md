# 🛒 E-Commerce System

Sistem E-Commerce sederhana yang dibuat dengan Flask (Python) dan MySQL. Sistem ini memiliki fitur lengkap untuk admin dan user dengan interface yang modern dan responsif.

## 📋 Daftar Isi

- [Fitur Utama](#-fitur-utama)
- [Persyaratan Sistem](#-persyaratan-sistem)
- [Panduan Instalasi](#-panduan-instalasi)
- [Cara Menjalankan](#-cara-menjalankan)
- [Panduan Penggunaan](#-panduan-penggunaan)
- [Struktur Database](#-struktur-database)
- [API Endpoints](#-api-endpoints)
- [Troubleshooting](#-troubleshooting)

## 🌟 Fitur Utama

### 👤 **Fitur User:**
- ✅ **Registrasi & Login** - Sistem autentikasi dengan JWT
- ✅ **Profil User** - Upload foto profil, data personal, riwayat transaksi
- ✅ **Katalog Produk** - Browse produk dengan filter kategori
- ✅ **Detail Produk** - Informasi lengkap, varian produk, review
- ✅ **Keranjang Belanja** - Add to cart, update quantity
- ✅ **Checkout** - Multiple alamat, metode pembayaran (COD/Transfer)
- ✅ **Upload Bukti Transfer** - Upload bukti pembayaran
- ✅ **Riwayat Pesanan** - Track status pesanan
- ✅ **Review Produk** - Rating dan komentar

### 🔧 **Fitur Admin:**
- ✅ **Dashboard Analytics** - Statistik penjualan, grafik revenue
- ✅ **Manajemen Produk** - CRUD produk, upload gambar, varian
- ✅ **Manajemen User** - Kelola akun user
- ✅ **Manajemen Pesanan** - Update status, lihat detail
- ✅ **Manajemen Kategori** - CRUD kategori produk
- ✅ **Reports & Analytics** - Laporan penjualan per produk
- ✅ **Export Excel** - Export laporan ke CSV/Excel

## 💻 Persyaratan Sistem

### **Software yang Dibutuhkan:**
1. **Python 3.8+** (Bahasa pemrograman utama)
2. **Laragon** (Web server lokal dengan MySQL)
3. **Web Browser** (Chrome, Firefox, Edge, dll)
4. **Text Editor** (VS Code, Notepad++, dll) - *Opsional*

### **Spesifikasi Minimum:**
- **OS:** Windows 7/8/10/11
- **RAM:** 4GB (Recommended 8GB)
- **Storage:** 2GB free space
- **Internet:** Untuk download dependencies

## 🚀 Panduan Instalasi

### **Langkah 1: Install Python**

1. **Download Python:**
   - Kunjungi: https://www.python.org/downloads/
   - Download Python versi terbaru (3.8+)
   - Pilih "Windows installer (64-bit)" untuk Windows 64-bit

2. **Install Python:**
   - Jalankan file installer yang sudah didownload
   - ⚠️ **PENTING:** Centang "Add Python to PATH" di bagian bawah
   - Klik "Install Now"
   - Tunggu proses instalasi selesai

3. **Verifikasi Instalasi:**
   ```bash
   # Buka Command Prompt (CMD) dan ketik:
   python --version
   # Seharusnya muncul: Python 3.x.x
   
   pip --version
   # Seharusnya muncul: pip x.x.x
   ```

### **Langkah 2: Install Laragon**

1. **Download Laragon:**
   - Kunjungi: https://laragon.org/download/
   - Download "Laragon Full" (sudah include MySQL, PHP, dll)

2. **Install Laragon:**
   - Jalankan installer Laragon
   - Ikuti wizard instalasi (Next > Next > Install)
   - Setelah selesai, jalankan Laragon

3. **Start Services:**
   - Buka Laragon
   - Klik "Start All" untuk menjalankan Apache dan MySQL
   - Pastikan status Apache dan MySQL berwarna hijau

4. **Akses Database:**
   - Klik "Database" di Laragon
   - Pilih "Open" untuk membuka HeidiSQL/phpMyAdmin
   - **Default MySQL:**
     - Host: `localhost`
     - Port: `3306`
     - Username: `root`
     - Password: *(kosong)*

### **Langkah 3: Setup Database**

1. **Buat Database:**
   - Buka HeidiSQL atau phpMyAdmin
   - Buat database baru dengan nama: `ecommerce_db`
   ```sql
   CREATE DATABASE ecommerce_db;
   ```

2. **Verifikasi Database:**
   - Pastikan database `ecommerce_db` sudah terbuat
   - Database akan otomatis diisi tabel saat aplikasi pertama kali dijalankan

### **Langkah 4: Download & Setup Project**

1. **Download Project:**
   - Download file project e-commerce
   - Extract ke folder yang mudah diakses (misal: `C:\laragon\www\e-commerce`)

2. **Install Dependencies:**
   ```bash
   # Buka Command Prompt di folder project
   cd C:\laragon\www\e-commerce
   
   # Install semua library yang dibutuhkan
   pip install flask flask-sqlalchemy pymysql werkzeug
   ```

3. **Konfigurasi Database:**
   - Buka file `app.py`
   - Pastikan konfigurasi database sudah benar:
   ```python
   app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/ecommerce_db'
   ```

## 🏃‍♂️ Cara Menjalankan

### **Langkah 1: Pastikan Laragon Berjalan**
```bash
# Buka Laragon dan pastikan:
✅ Apache: Started (hijau)
✅ MySQL: Started (hijau)
```

### **Langkah 2: Jalankan Aplikasi**
```bash
# Buka Command Prompt di folder project
cd C:\laragon\www\e-commerce

# Jalankan aplikasi
python app.py
```

### **Langkah 3: Akses Website**
- Buka browser dan kunjungi: **http://localhost:5000**
- Atau: **http://127.0.0.1:5000**

### **Langkah 4: Login Admin**
```
Username: admin
Password: admin123
URL Admin: http://localhost:5000/admin
```

## 📖 Panduan Penggunaan

### **Untuk User:**

1. **Registrasi Akun Baru:**
   - Klik "Register" di halaman utama
   - Isi form: Username, Email, Password
   - Klik "Register"

2. **Login:**
   - Klik "Login"
   - Masukkan username dan password
   - Klik "Login"

3. **Belanja:**
   - Browse produk di halaman utama
   - Klik produk untuk melihat detail
   - Pilih varian (jika ada)
   - Klik "Add to Cart"
   - Klik icon keranjang untuk checkout

4. **Checkout:**
   - Isi alamat pengiriman
   - Pilih metode pembayaran (COD/Transfer)
   - Jika Transfer: Upload bukti pembayaran
   - Klik "Place Order"

5. **Kelola Profil:**
   - Klik "Profil" di menu
   - Upload foto profil
   - Isi data personal
   - Lihat riwayat transaksi

### **Untuk Admin:**

1. **Login Admin:**
   - Kunjungi: http://localhost:5000/admin
   - Username: `admin`, Password: `admin123`

2. **Dashboard:**
   - Lihat statistik penjualan
   - Grafik revenue dan orders
   - Recent orders

3. **Kelola Produk:**
   - Klik "Products" di sidebar
   - Tambah produk baru dengan "Add Product"
   - Upload gambar produk
   - Tambah varian produk (warna, ukuran, dll)

4. **Kelola Pesanan:**
   - Klik "Orders" di sidebar
   - Update status pesanan
   - Lihat detail pesanan dan bukti transfer

5. **Export Laporan:**
   - Klik "Reports & Analytics"
   - Lihat laporan penjualan per produk
   - Klik "Export Excel" untuk download

## 🗄️ Struktur Database

### **Tabel Utama:**
- `user` - Data user dan admin
- `product` - Data produk
- `category` - Kategori produk
- `order` - Data pesanan
- `order_item` - Item dalam pesanan
- `product_variation` - Varian produk
- `user_address` - Alamat user
- `cart` - Keranjang belanja
- `product_review` - Review produk

## 🔌 API Endpoints

### **Authentication:**
- `POST /api/register` - Registrasi user
- `POST /api/login` - Login user/admin

### **Products:**
- `GET /api/products` - List semua produk
- `GET /api/product/<id>` - Detail produk
- `POST /api/admin/products` - Tambah produk (admin)

### **Orders:**
- `POST /api/checkout` - Buat pesanan baru
- `GET /api/admin/orders` - List pesanan (admin)
- `PUT /api/admin/orders/<id>` - Update status (admin)

### **Reports:**
- `GET /api/admin/dashboard` - Data dashboard
- `GET /api/admin/sales-report` - Laporan penjualan

## 🔧 Troubleshooting

### **Problem 1: Python tidak dikenali**
```bash
Error: 'python' is not recognized as an internal or external command
```
**Solusi:**
- Reinstall Python dan pastikan centang "Add Python to PATH"
- Atau tambah Python ke PATH secara manual

### **Problem 2: MySQL Connection Error**
```bash
Error: (2003, "Can't connect to MySQL server")
```
**Solusi:**
- Pastikan Laragon berjalan dan MySQL status hijau
- Restart Laragon
- Cek konfigurasi database di `app.py`

### **Problem 3: Port 5000 sudah digunakan**
```bash
Error: Address already in use
```
**Solusi:**
- Ganti port di `app.py`: `app.run(debug=True, port=5001)`
- Atau matikan aplikasi lain yang menggunakan port 5000

### **Problem 4: Module tidak ditemukan**
```bash
ModuleNotFoundError: No module named 'flask'
```
**Solusi:**
```bash
pip install flask flask-sqlalchemy pymysql werkzeug
```

### **Problem 5: Database tidak terbuat**
**Solusi:**
- Buka HeidiSQL/phpMyAdmin
- Buat database manual: `CREATE DATABASE ecommerce_db;`
- Restart aplikasi

### **Problem 6: Gambar tidak muncul**
**Solusi:**
- Pastikan folder `static/uploads` ada
- Cek permission folder
- Upload ulang gambar

## 📞 Support

Jika mengalami masalah:

1. **Cek log error** di Command Prompt saat menjalankan `python app.py`
2. **Pastikan semua service berjalan:**
   - Laragon: Apache & MySQL hijau
   - Python: Versi 3.8+
   - Database: `ecommerce_db` exists
3. **Restart semua service:**
   - Tutup aplikasi (Ctrl+C di CMD)
   - Restart Laragon
   - Jalankan ulang `python app.py`

## 🎯 Tips Penggunaan

### **Untuk Development:**
- Gunakan `debug=True` untuk melihat error detail
- Backup database secara berkala
- Test fitur di browser incognito untuk simulasi user baru

### **Untuk Production:**
- Ganti `SECRET_KEY` dengan key yang aman
- Set `debug=False`
- Gunakan web server production (Apache/Nginx)
- Gunakan database production (bukan localhost)

### **Untuk Demo:**
- Buat beberapa produk sample
- Buat beberapa user test
- Test semua fitur dari registrasi hingga checkout

---

## 🚀 Selamat Menggunakan E-Commerce System!

Sistem ini siap digunakan untuk:
- **Toko Online** - Jual produk secara online
- **Learning Project** - Belajar web development
- **Portfolio** - Showcase kemampuan programming
- **Bisnis Kecil** - Sistem penjualan sederhana

**Happy Coding!** 🎉
