# CAT BKD -> APK (Flask di dalam aplikasi, via Chaquopy)

Seluruh app Flask (ujian, riwayat, modul belajar) dijalankan di dalam HP.
Tanpa internet, tanpa Termux.

## Cara build (GitHub Actions)
1. Buat repo GitHub baru, upload SEMUA isi folder ini (termasuk folder .github).
2. Tab Actions -> "Build APK" -> Run workflow (atau otomatis saat push ke main).
3. Setelah hijau, unduh artifact `cat-bkd-apk` -> ekstrak -> app-debug.apk -> instal di HP.

## Memperbarui bank soal / materi
- Ganti file di app/src/main/assets/appsrc/ (mis. bank_soal, modul, templates).
- Database bawaan: app/src/main/assets/seed/cat_bkd.db (hanya disalin saat pertama kali
  aplikasi dipasang; riwayat ujian di HP tidak tertimpa saat update).
- Naikkan versionCode di app/build.gradle setiap kali update, lalu push lagi.
