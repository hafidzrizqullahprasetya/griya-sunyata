# Membuat versi yang bisa dimainkan

Griya Sunyata adalah proyek Blueprint saja (tanpa kode C++), dibuat di Unreal Engine 5.8.
Unreal hanya bisa mem-package untuk sistem operasi tempat editornya berjalan:

| Target | Dibuat di | Yang perlu dipasang |
|---|---|---|
| Linux | Linux (laptop Hafidz) | UE 5.8 |
| Windows | PC Windows | UE 5.8 dari Epic Games Launcher |
| macOS | Mac | UE 5.8 dari Epic Games Launcher dan Xcode dari App Store |

Pengaturan packaging sudah tersimpan di `Config/DefaultGame.ini`: konfigurasi Shipping, dua peta yang di-cook (`Lvl_MainMenu` dan `Lvl_GriyaSunyata`), dan folder audio. Tidak perlu diubah lagi.

## 1. Salin proyek

Cukup salin isi ini (sekitar 430 MB):

```
GriyaSunyata.uproject
Config/
Content/
```

Jangan ikut menyalin `Saved/`, `Intermediate/`, `DerivedDataCache/`, dan `Binaries/`. Folder itu dibuat ulang oleh editor dan isinya khusus Linux. `SourceAssets/` dan `Scripts/` hanya perlu untuk mengubah aset, tidak untuk build.

## 2. Windows

1. Buka `GriyaSunyata.uproject` dengan UE 5.8. Pembukaan pertama lama karena shader dikompilasi.
2. Menu **Platforms → Windows → Package Project**, pilih folder tujuan.
3. Hasilnya ada di `<folder tujuan>/Windows/`. Jalankan `GriyaSunyata.exe`.

Lewat terminal (PowerShell), dari folder engine:

```
Engine\Build\BatchFiles\RunUAT.bat BuildCookRun -project="C:\path\GriyaSunyata\GriyaSunyata.uproject" -noP4 -platform=Win64 -clientconfig=Shipping -cook -stage -pak -iostore -compressed -prereqs -archive -archivedirectory="C:\path\GriyaSunyata_Build"
```

Kalau muncul pesan "proyek berkode, perlu Visual Studio", cek bahwa plugin `GameplayStateTree` masih nonaktif di `GriyaSunyata.uproject`.

## 3. macOS

1. Pasang Xcode lalu buka sekali agar komponennya terpasang.
2. Buka `GriyaSunyata.uproject` dengan UE 5.8.
3. Menu **Platforms → Mac → Package Project**.
4. Hasilnya `GriyaSunyata.app`. Aplikasi ini tidak ditandatangani, jadi saat pertama dibuka: klik kanan → **Open**, atau izinkan di **System Settings → Privacy & Security**.

Lewat Terminal:

```
Engine/Build/BatchFiles/RunUAT.sh BuildCookRun -project=/path/GriyaSunyata/GriyaSunyata.uproject -noP4 -platform=Mac -clientconfig=Shipping -cook -stage -pak -iostore -compressed -archive -archivedirectory=/path/GriyaSunyata_Build
```

## 4. Linux

```
Scripts/package_linux.sh
```

Skrip ini mengompilasi semua Blueprint dari proses baru dulu (sekitar 1 menit), baru cook dan package. Kalau ada Blueprint yang error, build berhenti di situ, tidak setelah cook 25 menit. Tutup editor dulu: cook butuh sekitar 6 GB RAM bebas. Hasilnya di `~/UnrealProjects/GriyaSunyata_Build/Linux/`, jalankan `./GriyaSunyata.sh`. Butuh driver GPU dengan Vulkan.

`Config/Linux/LinuxEngine.ini` mematikan precompile shader global saat game dibuka (`r.PSOPrecache.GlobalShaders=0`). Tanpa itu, driver AMD Mesa (RADV) di laptop Hafidz crash beberapa detik setelah menu tampil ("Unimplemented intrinsic store_deref"). Shader material tetap di-precompile. Pengaturan ini hanya berlaku di Linux.

## 5. Installer Windows

Game Unreal tidak bisa berupa satu `.exe`: `GriyaSunyata.exe` adalah peluncur kecil untuk folder `Engine` dan `GriyaSunyata` di sebelahnya. Yang dibagikan adalah installer satu file, dibuat dengan NSIS 3.10 dari `Scripts/installer_windows.nsi`:

```
makensis.exe /DSOURCE=C:\path\GriyaSunyata_Build\Windows /DOUT=C:\path\GriyaSunyata_Build\GriyaSunyata_Setup.exe installer_windows.nsi
```

Hasilnya `GriyaSunyata_Setup.exe` (sekitar 445 MB). Installer memasang untuk pengguna saat ini saja (tanpa hak admin), membuat shortcut di desktop dan Start Menu, dan menyediakan uninstall. File ini tidak ditandatangani, jadi Windows SmartScreen akan memperingatkan: klik **More info**, lalu **Run anyway**.

PC Windows dengan RAM 6 GB butuh sekitar 40 menit untuk cook pertama. Cook berikutnya beberapa menit karena shader sudah di cache.

## 6. Paket macOS

`Scripts/package_mac.sh` menjalankan build di Mac. Cook pertama di MacBook Pro Intel 2015 sekitar 2 jam. Yang perlu diketahui:

- Epic Games Launcher yang baru ("Preview") hanya untuk Apple Silicon. Di Mac Intel pakai launcher lama (universal).
- Xcode 26 tidak membawa compiler shader Metal. Pasang sekali dengan `xcodebuild -downloadComponent MetalToolchain`.
- UAT melaporkan arsip gagal ("Unable to find the expected application ... for achiving") padahal build berhasil. Aplikasinya ada di `Saved/StagedBuilds/Mac/GriyaSunyata-Mac-Shipping.app`.
- DMG dibuat dengan `ditto` (menjaga tanda tangan) lalu `hdiutil create -format UDZO`.
- `DefaultEngine.ini` harus menargetkan `SF_METAL_SM5` dan `SF_METAL_SM6`. Unreal hanya memakai SM6 di Apple M2 ke atas dengan macOS 15+. Mac M1 turun ke SM5, jadi build tanpa SM5 gagal dibuka di M1.

Hasilnya `GriyaSunyata_Mac.dmg` (sekitar 630 MB): aplikasi universal (Intel dan Apple Silicon), tanda tangan ad-hoc, butuh macOS 14 ke atas. Karena tidak ditandatangani Apple, saat pertama dibuka: klik kanan aplikasinya, pilih **Open**, lalu **Open** lagi. Kalau tetap ditolak: **System Settings, Privacy & Security, Open Anyway**.

Mac tempat build dibuat (GPU Intel Iris Pro, Metal 2) ditolak Unreal 5.8 saat membuat perangkat Metal, jadi game tidak jalan di sana. Build ini belum pernah dijalankan di Mac yang didukung.

## Tingkat grafis

Menu **Pengaturan** punya baris **Grafis** dengan empat tingkat. Isinya diatur di `Config/DefaultScalability.ini`.

| Tingkat | Isi | Untuk |
|---|---|---|
| Rendah | Tanpa Lumen, bayangan senter dan berkas cahaya tetap ada, TAA, render 68% | Laptop dengan grafis terintegrasi |
| Sedang | Lumen versi ringan, TAA, render 75% | GPU kelas menengah |
| Tinggi | Lumen penuh dan pantulannya, TSR, render 85% | GPU kuat |
| Ultra | Semua kualitas tertinggi, TSR, render 100% | GPU kelas atas |

Saat pertama dibuka (belum ada pengaturan tersimpan), game mulai dari Rendah dan mengukur FPS-nya sendiri di menu utama, lalu naik satu tingkat selama masih jauh di atas 60 FPS. Tingkat yang lolos langsung disimpan. Kalau layar membatasi FPS (vsync), game tidak akan naik sendiri: naikkan lewat menu.

Terukur di laptop Hafidz (Ryzen dengan Radeon Vega), di game di luar editor pada 1920x1080:

| Pengaturan | Menu utama | Kamar tidur |
|---|---|---|
| Bawaan engine (sebelum optimasi) | sekitar 9 FPS | |
| Rendah | 71 FPS | 68 FPS |

Tingkat lain belum diukur pada 1080p di laptop ini, dan tidak ada tingkat yang pernah diukur di PC lain. Di build Development dan mode `-game`, hasil ukur deteksi tercatat di log sebagai `Grafis 0: 71.4`.

Untuk mencoba tingkat grafis di editor, buka editor dengan `UE_PROFILE=0 Scripts/ue.sh`. Tanpa itu, profil performa di `ue.sh` mengalahkan pengaturan dari game.

## Kontrol

| Aksi | Tombol |
|---|---|
| Jalan | W A S D |
| Lari | Shift kiri. Meter "Tenaga" muncul di bawah layar selama tenaga belum penuh |
| Melihat | Mouse |
| Periksa, ambil, lanjutkan teks | E |
| Senter nyala / mati | F |
| Roda inventaris | Tahan Tab, arahkan mouse ke barang |
| Jeda | Esc |
| Menu | Panah dan Enter, atau mouse |
| Lewati film memuat | Spasi, Enter, atau klik |

Gamepad juga terpetakan (senter di tombol Y), tetapi belum diuji dengan gamepad sungguhan.

## Kredit aset

- Model lengan "FPS Arms" oleh HuskySkullz (Sketchfab), CC BY 4.0. Lihat `SourceAssets/Models/fps_arms_huskyskull/LICENSE.md`.
- Tekstur dan model alam dari Poly Haven, CC0.
- Efek suara, musik, dan suara narator dibuat dengan ElevenLabs.
