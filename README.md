# Griya Sunyata: The Haunting Room Escape

Game horor escape room first-person, dibuat dengan Unreal Engine 5.8 memakai Blueprint saja (tanpa C++). Prototipe UTS Praktikum Pengembangan Game, Kelompok 4 TRPL kelas PL5A1.

Kamu terjebak di Griya Sunyata, rumah Indis yang selesai dibangun tahun 1928 dan ditinggalkan sejak 1988, saat hujan badai. Berbekal senter, kamu membaca surat dan catatan harian, memecahkan teka-teki dari ruang ke ruang, dan mencari jalan keluar sebelum lonceng tengah malam berdentang. Sementara itu kuntilanak penghuni rumah muncul di lorong dan kamar, dan kewarasanmu terus terkikis.

Panduan di repo ini:

- [Mainkan game](#mainkan-game): unduh build jadi
- Panduan per sistem operasi: [Windows](#windows), [macOS](#macos), [Linux](#linux). Masing-masing berisi cara main, membuka proyek di Unreal, menyalakan MCP, dan memasang agent
- [Hubungkan agent AI](#hubungkan-agent-ai): Claude Code, Codex, Gemini CLI, Cursor, Copilot, dan agent lain yang mendukung MCP

## Mainkan game

Unduh dari halaman [Releases](https://github.com/hafidzrizqullahprasetya/griya-sunyata/releases/latest):

| Sistem | File |
|---|---|
| Windows 10/11 64-bit | `GriyaSunyata_Setup.exe` |
| macOS 14 ke atas (Intel dan Apple Silicon) | `GriyaSunyata_Mac.dmg` |
| Linux x86_64 | `GriyaSunyata_Linux.tar.gz` |

Langkah memasang ada di panduan per OS di bawah. Ketiga file tidak ditandatangani, jadi Windows dan macOS akan memperingatkan saat pertama dibuka.

Status pengujian: build Linux sudah dimainkan sampai tamat. Build Windows dan macOS sudah dibuat tetapi belum pernah dimainkan di mesin lain. Kalau ada masalah, buka [Issue](https://github.com/hafidzrizqullahprasetya/griya-sunyata/issues) dan sebutkan OS serta GPU kamu.

### Kontrol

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
| Lewati film saat memuat | Spasi, Enter, atau klik |

Gamepad sudah dipetakan (senter di tombol Y), tetapi belum diuji dengan gamepad sungguhan.

### Grafis dan progres

Menu **Pengaturan** punya empat tingkat **Grafis**: Rendah, Sedang, Tinggi, Ultra. Saat pertama dibuka, game mulai dari Rendah, mengukur FPS di menu utama, lalu naik satu tingkat selama FPS masih jauh di atas 60. Di laptop pengembang (Ryzen 5 5600G, grafis terintegrasi Vega 7, Linux) tingkat Rendah berjalan sekitar 70 FPS pada 1920x1080. Tingkat lain belum diukur di PC lain. Kalau layar membatasi FPS (vsync), naikkan tingkatnya sendiri lewat menu.

Progres tersimpan otomatis di dua checkpoint (ruang kerja dan lorong). Pilih **Lanjutkan** di menu utama untuk melanjutkan.

## Windows

### Main

1. Unduh `GriyaSunyata_Setup.exe` dari Releases, lalu jalankan.
2. SmartScreen menampilkan "Windows protected your PC" karena file tidak ditandatangani. Klik **More info**, lalu **Run anyway**.
3. Installer memasang untuk akun kamu saja (tanpa hak admin) dan membuat shortcut di desktop dan Start Menu. Uninstall lewat **Settings, Apps**.

### Buka proyek di Unreal

1. Pasang [Epic Games Launcher](https://store.epicgames.com/download), lalu di tab **Unreal Engine, Library** pasang versi **5.8**.
2. Pasang Git (`winget install Git.Git`), lalu clone repo:

   ```powershell
   git clone https://github.com/hafidzrizqullahprasetya/griya-sunyata.git
   cd griya-sunyata
   ```

3. Klik dua kali `GriyaSunyata.uproject`. Pembukaan pertama lama karena shader dikompilasi. Kalau muncul pesan "proyek berkode, perlu Visual Studio", pastikan plugin `GameplayStateTree` masih nonaktif di `GriyaSunyata.uproject`.

### Nyalakan MCP untuk agent

1. Opsional: pasang plugin [VibeUE](https://github.com/kevinpbuckley/VibeUE) dari Fab lewat Epic Games Launcher (**Install to Engine**). Versi Fab sudah terkompilasi. Jangan clone VibeUE ke folder `Plugins/` proyek, karena proyek lalu butuh Visual Studio untuk kompilasi.
2. Tutup editor, lalu buka lewat launcher repo (klik dua kali, atau dari terminal):

   ```powershell
   Scripts\ue.bat
   ```

   Kalau engine tidak di `C:\Program Files\Epic Games\UE_5.8`, set lokasinya dulu: `set UE_ROOT=D:\Epic Games\UE_5.8`.
3. Tunggu sekitar 40 detik sampai server MCP siap di `http://127.0.0.1:8765/mcp`.

### Pasang alat untuk agent (PowerShell)

| Alat | Perintah |
|---|---|
| uv (untuk Blender MCP) | `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` |
| Node.js 20+ (untuk Gemini CLI) | `winget install OpenJS.NodeJS.LTS` |
| Claude Code | `irm https://claude.ai/install.ps1 \| iex` |
| Codex CLI | `powershell -ExecutionPolicy ByPass -c "irm https://chatgpt.com/codex/install.ps1 \| iex"` |
| Gemini CLI | `npm install -g @google/gemini-cli` |
| Blender 5.3 (opsional) | Unduh dari [blender.org](https://www.blender.org/download/) |

Tutup dan buka lagi terminal setelah memasang, supaya PATH terbaca. Lanjutkan ke [Hubungkan agent AI](#hubungkan-agent-ai).

## macOS

### Main

1. Unduh `GriyaSunyata_Mac.dmg` dari Releases, buka, lalu seret aplikasinya ke **Applications**.
2. Buka pertama kali dengan klik kanan aplikasinya, pilih **Open**, lalu **Open** lagi. Kalau masih ditolak: **System Settings, Privacy & Security**, gulir ke bawah, klik **Open Anyway**.
3. Butuh macOS 14 atau lebih baru. Mac dengan GPU lama (Metal 2, misalnya Intel Iris Pro di MacBook Pro 2015) ditolak oleh Unreal 5.8 dan game tidak bisa jalan.

### Buka proyek di Unreal

1. Pasang Xcode dari App Store dan buka sekali supaya komponennya terpasang. Kalau memakai Xcode 26, pasang juga compiler shader Metal: `xcodebuild -downloadComponent MetalToolchain`.
2. Pasang [Epic Games Launcher](https://store.epicgames.com/download), lalu pasang Unreal Engine **5.8**. Launcher baru hanya untuk Apple Silicon; di Mac Intel pakai launcher lama (universal).
3. Pasang alat dasar dengan [Homebrew](https://brew.sh), lalu clone repo:

   ```bash
   brew install git uv node
   git clone https://github.com/hafidzrizqullahprasetya/griya-sunyata.git
   cd griya-sunyata
   ```

4. Klik dua kali `GriyaSunyata.uproject`.

### Nyalakan MCP untuk agent

1. Opsional: pasang VibeUE dari Fab lewat Epic Games Launcher (**Install to Engine**).
2. Tutup editor, lalu buka lewat launcher repo:

   ```bash
   Scripts/ue.sh
   ```

   Lokasi default engine adalah `/Users/Shared/Epic Games/UE_5.8`. Kalau berbeda: `UE_ROOT="/path/UE_5.8" Scripts/ue.sh`.
3. Tunggu sekitar 40 detik sampai server MCP siap di `http://127.0.0.1:8765/mcp`.

### Pasang alat untuk agent

| Alat | Perintah |
|---|---|
| Claude Code | `curl -fsSL https://claude.ai/install.sh \| bash` |
| Codex CLI | `curl -fsSL https://chatgpt.com/codex/install.sh \| sh` |
| Gemini CLI | `brew install gemini-cli` |
| Blender 5.3 (opsional) | Unduh dari [blender.org](https://www.blender.org/download/) |

uv dan Node.js sudah terpasang dari langkah `brew install` di atas. Lanjutkan ke [Hubungkan agent AI](#hubungkan-agent-ai).

## Linux

### Main

```bash
tar xzf GriyaSunyata_Linux.tar.gz
cd GriyaSunyata_Linux
./GriyaSunyata.sh
```

Butuh driver GPU dengan Vulkan (Mesa RADV untuk AMD, driver proprietary untuk NVIDIA). Cek dengan `vulkaninfo --summary` dari paket `vulkan-tools`. Pengaturan dan save game tersimpan di `~/.config/Epic/GriyaSunyata/`.

### Buka proyek di Unreal

1. Unduh Unreal Engine 5.8 untuk Linux dari [unrealengine.com/linux](https://www.unrealengine.com/linux) (perlu akun Epic), lalu ekstrak ke `~/UnrealEngine/UE_5.8`.
2. Naikkan batas inotify, karena editor memantau banyak file:

   ```bash
   echo fs.inotify.max_user_watches=524288 | sudo tee /etc/sysctl.d/90-unreal.conf
   sudo sysctl --system
   ```

3. Clone repo dan buka editor:

   ```bash
   sudo apt install git        # Fedora: sudo dnf install git
   git clone https://github.com/hafidzrizqullahprasetya/griya-sunyata.git
   cd griya-sunyata
   Scripts/ue.sh
   ```

`Scripts/ue.sh` langsung menyalakan server MCP. Pembukaan pertama lama karena shader dikompilasi.

### Nyalakan MCP untuk agent

1. Opsional: pasang VibeUE ke `~/UnrealEngine/UE_5.8/Engine/Plugins/Marketplace/VibeUE` dan kompilasi sesuai [README VibeUE](https://github.com/kevinpbuckley/VibeUE). Tanpa VibeUE, `Scripts/ue.sh` tetap menyalakan tool MCP bawaan Unreal.
2. Buka editor dengan `Scripts/ue.sh`. Variabel yang bisa diatur:

   | Variabel | Default | Fungsi |
   |---|---|---|
   | `UE_ROOT` | `~/UnrealEngine/UE_5.8` | Folder engine |
   | `UE_MCP_PORT` | `8765` | Port server MCP |
   | `UE_PROFILE` | `1` | Profil ringan untuk grafis terintegrasi. Set `0` di GPU kuat, atau saat menguji tingkat Grafis |

3. Tunggu sekitar 40 detik, lalu cek: `nc -z 127.0.0.1 8765 && echo siap`.

Kalau keyboard tidak bisa dipakai di viewport sementara mouse jalan, tutup editor dan buka lagi lewat `Scripts/ue.sh`: script ini melepas input method IBus dari editor.

### Pasang alat untuk agent

| Alat | Perintah |
|---|---|
| uv (untuk Blender MCP) | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Claude Code | `curl -fsSL https://claude.ai/install.sh \| bash` |
| Codex CLI | `curl -fsSL https://chatgpt.com/codex/install.sh \| sh` |
| Gemini CLI | `npm install -g @google/gemini-cli` (butuh Node.js 20+; paket distro sering lebih lama, pakai [nvm](https://github.com/nvm-sh/nvm) atau [fnm](https://github.com/Schniz/fnm)) |
| Blender 5.3 (opsional) | Unduh tarball dari [blender.org](https://www.blender.org/download/) |

Lanjutkan ke [Hubungkan agent AI](#hubungkan-agent-ai).

## Hubungkan agent AI

Proyek ini dikerjakan bersama agent coding yang mengendalikan Unreal Editor dan Blender lewat [MCP](https://modelcontextprotocol.io). Langkah di bagian ini sama untuk Windows, macOS, dan Linux. Repo sudah membawa konfigurasinya:

| Agent | Instruksi proyek | Konfigurasi MCP |
|---|---|---|
| Claude Code | `CLAUDE.md` (mengimpor `AGENTS.md`) | `.mcp.json` |
| Codex CLI | `AGENTS.md` | `.codex/config.toml` |
| Gemini CLI | `AGENTS.md` (lewat `context.fileName`) | `.gemini/settings.json` |
| Cursor, GitHub Copilot, dan lainnya | `AGENTS.md` | Tambahkan sendiri, contohnya di bawah |

Ada dua server MCP:

| Nama | Alamat | Fungsi |
|---|---|---|
| `unreal` | `http://127.0.0.1:8765/mcp` | Server MCP bawaan Unreal 5.8 (plugin ModelContextProtocol dan EditorToolset), ditambah VibeUE kalau terpasang. Agent bisa menjalankan Python di editor, mengedit Blueprint, material, dan widget, serta menjalankan Play In Editor |
| `blender` | `uvx mcp-for-blender` | Menghubungkan agent ke Blender yang sedang terbuka (addon di port 9876) |

Server MCP Unreal hanya menerima koneksi dari komputer yang sama dan tanpa autentikasi. Jalankan agent di komputer yang sama dengan editor.

### Cara lain menyalakan MCP Unreal (tanpa launcher)

Aktifkan plugin **Unreal MCP** dan **Editor Tools** di **Edit, Plugins**, restart editor, lalu di **Edit, Editor Preferences, General, Model Context Protocol** nyalakan **Auto Start Server** dan ubah port ke **8765**. Port default Unreal adalah 8000, sedangkan konfigurasi di repo ini memakai 8765. Panduan resmi: [Unreal MCP in the Unreal Editor](https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor).

### Blender (opsional)

1. Pastikan uv sudah terpasang (`uvx --version`), karena server dijalankan dengan `uvx`.
2. Unduh `addon.py` dari [blender-mcp](https://github.com/ahujasid/blender-mcp), lalu di Blender buka **Edit, Preferences, Add-ons**, menu panah kanan atas, **Install from Disk**.
3. Di viewport tekan N, buka tab **MCP for Blender**, klik **Connect to MCP server**.

Jangan buka Blender dan Unreal bersamaan di PC dengan RAM 16 GB atau kurang.

### Claude Code

Dari folder repo:

```bash
claude
```

Saat pertama dibuka, Claude Code menanyakan apakah server di `.mcp.json` boleh dipakai: setujui. Ketik `/mcp` untuk melihat status `unreal` dan `blender`. `CLAUDE.md` mengimpor `AGENTS.md`, dan juga `CLAUDE.local.md` kalau kamu membuatnya untuk catatan pribadi (file itu tidak di-commit).

Tanpa `.mcp.json`, daftarkan manual:

```bash
claude mcp add --transport http unreal http://127.0.0.1:8765/mcp
claude mcp add blender -e DISABLE_TELEMETRY=true -- uvx mcp-for-blender
```

### Codex CLI

```bash
codex
```

Codex membaca `AGENTS.md` otomatis. `.codex/config.toml` baru dipakai setelah folder ini kamu tandai sebagai trusted saat Codex bertanya. Cek server dengan `/mcp` di dalam Codex.

Atau daftarkan di konfigurasi user (`~/.codex/config.toml`):

```bash
codex mcp add unreal --url http://127.0.0.1:8765/mcp
codex mcp add blender --env DISABLE_TELEMETRY=true -- uvx mcp-for-blender
```

### Gemini CLI

```bash
gemini
```

Gemini CLI membaca `.gemini/settings.json`, yang memuat kedua server dan mengarahkan file konteks ke `AGENTS.md`. Cek dengan `/mcp`.

Atau daftarkan manual:

```bash
gemini mcp add --transport http unreal http://127.0.0.1:8765/mcp
gemini mcp add -e DISABLE_TELEMETRY=true blender uvx mcp-for-blender
```

### Agent lain

Kebanyakan agent lain membaca `AGENTS.md`. Untuk MCP-nya:

Cursor, `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "unreal": { "url": "http://127.0.0.1:8765/mcp" },
    "blender": { "command": "uvx", "args": ["mcp-for-blender"], "env": { "DISABLE_TELEMETRY": "true" } }
  }
}
```

VS Code dengan GitHub Copilot, `.vscode/mcp.json`:

```json
{
  "servers": {
    "unreal": { "type": "http", "url": "http://127.0.0.1:8765/mcp" },
    "blender": { "type": "stdio", "command": "uvx", "args": ["mcp-for-blender"], "env": { "DISABLE_TELEMETRY": "true" } }
  }
}
```

Agent lain yang mendukung MCP: pakai alamat HTTP `http://127.0.0.1:8765/mcp` untuk Unreal dan perintah `uvx mcp-for-blender` untuk Blender.

### Contoh perintah ke agent

- "Jalankan `Scripts/pie_playthrough.py` lewat MCP unreal dan laporkan hasilnya." Target 25 dari 25 cek lolos tanpa runtime error.
- "Jalankan `Scripts/audit_collision.py`." Hasil yang benar `AUDIT OK`.
- "Pindahkan petunjuk UV ke dinding kamar tidur lewat `Scripts/build_graybox.py`, lalu bangun ulang levelnya."
- "Buat model lemari jati 1920-an di Blender dengan gaya `Scripts/blender/build_props.py`, ekspor ke `SourceAssets/Models/custom`, lalu impor ke Unreal."

Beberapa script menyimpan path absolut PC pengembang di baris atasnya (`_HERE`, `ROOT`, `EXPORT_DIR`, `SAVE_FILE`). Minta agent menyesuaikannya dengan lokasi clone kamu sebelum menjalankan script itu.

### Kalau tidak tersambung

| Gejala | Penyebab dan solusi |
|---|---|
| `unreal` gagal konek atau connection refused | Editor belum terbuka, belum 40 detik, atau dibuka tanpa MCP. Buka lewat `Scripts/ue.sh` (Linux, macOS) atau `Scripts\ue.bat` (Windows) |
| `unreal` konek tetapi tool VibeUE tidak ada | VibeUE belum terpasang di engine. Launcher mencetak "VibeUE not installed" saat itu terjadi |
| `blender` gagal konek | Blender belum terbuka, atau server addon belum dinyalakan (tab **MCP for Blender**, **Connect to MCP server**) |
| `uvx: command not found` | uv belum terpasang, atau tidak ada di PATH yang dipakai agent. Pakai path lengkap, misalnya `~/.local/bin/uvx` (Linux, macOS) atau `%USERPROFILE%\.local\bin\uvx.exe` (Windows) |
| Codex tidak memuat `.codex/config.toml` | Folder belum ditandai trusted. Pakai `codex mcp add` di atas |
| Editor sangat lambat saat diuji agent | Editor turun ke sekitar 3 FPS kalau window-nya tidak fokus. Lihat catatan di `AGENTS.md` |

## Struktur repo

| Path | Isi |
|---|---|
| `GriyaSunyata.uproject` | File proyek Unreal |
| `Config/` | Pengaturan engine, input, packaging, dan tingkat grafis (`DefaultScalability.ini`) |
| `Content/GriyaSunyata/` | Semua aset buatan kelompok: peta, Blueprint, UI, audio, model, material |
| `Content/Variant_Horror`, `FirstPerson`, `LevelPrototyping`, `Characters` | Konten template Unreal yang menjadi parent. Jangan dihapus |
| `Scripts/` | Script Python yang membangun level dan aset, script test, packaging, dan launcher `ue.sh` / `ue.bat` |
| `SourceAssets/` | Sumber aset sebelum diimpor: model `.glb`, tekstur, langit HDR, audio mentah, font |
| `AGENTS.md` | Instruksi kerja untuk agent AI: arsitektur, alur puzzle, test, dan jebakan yang sudah ditemui |
| `BUILD.md` | Packaging per OS dan installer Windows |
| `anti-slop/` | Laporan pemeriksaan UI dan teks dalam game |

Level dibangun ulang dari script (`Scripts/build_graybox.py`), bukan diedit manual. Kalau mau mengubah tata letak, ubah script-nya lalu jalankan lagi dari editor. Git LFS tidak diperlukan: tidak ada file di atas 50 MB.

## Tim

Kelompok 4 TRPL, kelas PL5A1:

| Nama | Peran |
|---|---|
| Pralambang Bhayangkara Yhudanto | Ketua kelompok, project lead, audio |
| Hafidz Rizqullah Prasetya | Lead systems programmer |
| Alfiz Desta Ariant Permana | Lead narrative designer |
| Danny Setiawan | Lead technical artist |

Game Design Document: [uts-kelompok/Game_Design_Document.pdf](https://github.com/hafidzrizqullahprasetya/PPG/blob/main/uts-kelompok/Game_Design_Document.pdf).

## Kredit dan lisensi aset

- Model lengan "FPS Arms" oleh HuskySkullz (Sketchfab), CC BY 4.0. Lihat `SourceAssets/Models/fps_arms_huskyskull/LICENSE.md`.
- Model, tekstur, dan langit HDR dari [Poly Haven](https://polyhaven.com), CC0.
- Font TeX Gyre Pagella, TeX Gyre Chorus, dan Latin Modern Mono, GUST Font License. Lihat `SourceAssets/Fonts/README.md`.
- Efek suara, musik, dan suara narator dibuat dengan ElevenLabs.
- Konten template dan engine dari Unreal Engine, mengikuti Unreal Engine EULA.

Kode dan aset buatan kelompok belum diberi lisensi terbuka, jadi hak ciptanya tetap milik Kelompok 4. Aset pihak ketiga di atas mengikuti lisensinya masing-masing.
