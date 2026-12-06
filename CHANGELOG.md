# Changelog

Catatan perubahan rilis Griya Sunyata: The Haunting Room Escape.

## [1.1.0] - 2026-12-06

### Added
- Skrip peluncur mandiri `Scripts/play_demo.sh` untuk menjalankan gim dalam mode `-game` 1920x1080 tanpa membuka jendela editor.
- Skenario uji otomatis menyeluruh di `Scripts/pie_playthrough.py` (80 skenario lulus, mencakup jalur penuh, kasus negatif, checkpoint, dan tiga ending).

### Changed
- Menonaktifkan Ray Tracing, SkinCache, Nanite pada 69 static mesh, serta sekitar 40 plugin engine yang tidak dipakai agar ukuran proyek, waktu cook, dan beban GPU terintegrasi lebih ringan.
- Mengganti target shader Linux dari `SF_VULKAN_SM6` ke `SF_VULKAN_SM5` agar berjalan di lebih banyak GPU Vulkan (termasuk iGPU Vega 7) tanpa mem-package shader SM6 ganda.
- Mendeduplikasi tekstur tangan orang pertama (menghapus 7 tekstur ganda) dan membatasi resolusi tekstur tangan serta langit malam ke 1K-2K.
- Memperbarui profil iGPU di `Scripts/ue.sh` dan membatasi folder cook (`Developers` dan `Collections` dikecualikan).

### Fixed
- Meningkatkan buffer audio ke 2 buffer (48 kHz, 32 kanal maksimal) di Windows, Linux, dan macOS untuk mencegah suara patah atau kresek di headset Bluetooth maupun speaker laptop.
- Menyelaraskan volume 4 SoundClass (`Efek`, `Suasana`, `Suara`, `Musik`) agar puncak narasi tetap di bawah 0 dBFS tanpa clipping, serta mengaktifkan `PLAY_WHEN_SILENT` pada seluruh audio looping.
- Memperbaiki perilaku `BP_Shadow`, pemetaan input `IMC_Horror`, dan detail level `Lvl_GriyaSunyata`.
- Memperbaiki identitas tim pada `README.md` menjadi Kelompok 1 TRPL kelas PL5A1.

## [1.0.1] - 2026-11-27

### Fixed
- Menyertakan shader `SF_METAL_SM5` bersama `SF_METAL_SM6` pada build macOS agar gim dapat dijalankan pada Apple M1.

## [1.0.0] - 2026-11-26

### Added
- Rilis perdana Griya Sunyata: The Haunting Room Escape (Windows, Linux, dan macOS) berisi 4 area, 6 rantai puzzle, inventaris radial 8 slot, 2 autosave checkpoint, dan 3 akhir cerita.
