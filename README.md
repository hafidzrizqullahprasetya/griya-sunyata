# Griya Sunyata: The Haunting Room Escape

Game horor escape room first-person, dibuat dengan Unreal Engine 5.8 memakai Blueprint saja (tanpa C++). Prototipe UTS Praktikum Pengembangan Game, Kelompok 4 TRPL kelas PL5A1.

Kamu terjebak di Griya Sunyata, rumah Indis yang selesai dibangun tahun 1928 dan ditinggalkan sejak 1988, saat hujan badai. Berbekal senter, kamu membaca surat dan catatan harian, memecahkan teka-teki dari ruang ke ruang, dan mencari jalan keluar sebelum lonceng tengah malam berdentang. Sementara itu kuntilanak penghuni rumah muncul di lorong dan kamar, dan kewarasanmu terus terkikis.

Isi repo ini:

- [Mainkan game](#mainkan-game): unduh build jadi untuk Windows, Linux, atau macOS
- [Buka proyek di Unreal](#buka-proyek-di-unreal): untuk mengubah level, Blueprint, atau aset
- [Pakai agent AI](#pakai-agent-ai-claude-code-codex-gemini-cli-dll): Claude Code, Codex, Gemini CLI, dan agent lain yang mendukung MCP

## Mainkan game

Unduh dari halaman [Releases](https://github.com/hafidzrizqullahprasetya/griya-sunyata/releases/latest).

| Sistem | File | Cara memasang |
|---|---|---|
| Windows 10/11 64-bit | `GriyaSunyata_Setup.exe` | Jalankan installer. SmartScreen akan memperingatkan karena file tidak ditandatangani: klik **More info**, lalu **Run anyway**. Installer memasang untuk akun kamu saja (tanpa hak admin) dan membuat shortcut di desktop dan Start Menu. |
| Linux x86_64 | `GriyaSunyata_Linux.tar.gz` | `tar xzf GriyaSunyata_Linux.tar.gz`, lalu `cd GriyaSunyata_Linux && ./GriyaSunyata.sh`. Butuh driver GPU dengan Vulkan. |
| macOS 14 ke atas | `GriyaSunyata_Mac.dmg` | Buka DMG dan seret aplikasinya ke Applications. Karena tidak ditandatangani Apple, buka pertama kali dengan klik kanan, **Open**, lalu **Open** lagi. Kalau masih ditolak: **System Settings, Privacy & Security, Open Anyway**. |

Status pengujian: build Linux sudah dimainkan sampai tamat. Build Windows dan macOS sudah dibuat tetapi belum pernah dimainkan di mesin lain. Mac dengan GPU lama (Metal 2, misalnya Intel Iris Pro) ditolak oleh Unreal 5.8. Kalau ada masalah, buka [Issue](https://github.com/hafidzrizqullahprasetya/griya-sunyata/issues) dan sebutkan OS serta GPU kamu.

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

### Grafis

Menu **Pengaturan** punya empat tingkat **Grafis**: Rendah, Sedang, Tinggi, Ultra. Saat pertama dibuka, game mulai dari Rendah, mengukur FPS di menu utama, lalu naik satu tingkat selama FPS masih jauh di atas 60. Di laptop pengembang (Ryzen 5 5600G, grafis terintegrasi Vega 7) tingkat Rendah berjalan sekitar 70 FPS pada 1920x1080. Tingkat lain belum diukur di PC lain. Kalau layar membatasi FPS (vsync), naikkan tingkatnya sendiri lewat menu.

Progres tersimpan otomatis di dua checkpoint (ruang kerja dan lorong). Pilih **Lanjutkan** di menu utama untuk melanjutkan.

## Buka proyek di Unreal

### Yang perlu dipasang

| Kebutuhan | Keterangan |
|---|---|
| Unreal Engine 5.8 | Dari Epic Games Launcher (Windows, macOS) atau Installed Build (Linux). Proyek dibuat di 5.8.4 |
| Git | Untuk clone repo. Git LFS tidak diperlukan: tidak ada file di atas 50 MB |
| Blender 5.3 | Opsional, hanya untuk membangun ulang model dari `Scripts/blender/` |
| Python 3 | Opsional, untuk script tekstur dan audio di `Scripts/` |

### Langkah

```bash
git clone https://github.com/hafidzrizqullahprasetya/griya-sunyata.git
cd griya-sunyata
```

Lalu buka `GriyaSunyata.uproject` dengan UE 5.8. Pembukaan pertama memakan waktu lama karena shader dikompilasi. Peta awal editor adalah `Lvl_GriyaSunyata`; game dimulai dari `Lvl_MainMenu`. Tekan **Play** untuk mencoba di editor.

Di Linux, `Scripts/ue.sh` membuka editor sekaligus menyalakan server MCP untuk agent (lihat bagian berikutnya). Lokasi engine diatur lewat `UE_ROOT`:

```bash
UE_ROOT=~/UnrealEngine/UE_5.8 Scripts/ue.sh
```

Cara membuat build per OS (Windows, macOS, Linux, installer) ada di [BUILD.md](BUILD.md).

### Struktur repo

| Path | Isi |
|---|---|
| `GriyaSunyata.uproject` | File proyek Unreal |
| `Config/` | Pengaturan engine, input, packaging, dan tingkat grafis (`DefaultScalability.ini`) |
| `Content/GriyaSunyata/` | Semua aset buatan kelompok: peta, Blueprint, UI, audio, model, material |
| `Content/Variant_Horror`, `FirstPerson`, `LevelPrototyping`, `Characters` | Konten template Unreal yang menjadi parent. Jangan dihapus |
| `Scripts/` | Script Python yang membangun level dan aset, script test, packaging, dan `ue.sh` |
| `SourceAssets/` | Sumber aset sebelum diimpor: model `.glb`, tekstur, langit HDR, audio mentah, font |
| `AGENTS.md` | Instruksi kerja untuk agent AI: arsitektur, alur puzzle, test, dan jebakan yang sudah ditemui |
| `BUILD.md` | Packaging per OS |
| `anti-slop/` | Laporan pemeriksaan UI dan teks dalam game |

Level dibangun ulang dari script (`Scripts/build_graybox.py`), bukan diedit manual. Kalau mau mengubah tata letak, ubah script-nya lalu jalankan lagi dari editor.

## Pakai agent AI (Claude Code, Codex, Gemini CLI, dll)

Proyek ini dikerjakan bersama agent coding yang mengendalikan Unreal Editor dan Blender lewat [MCP](https://modelcontextprotocol.io). Repo sudah membawa konfigurasinya:

| Agent | Instruksi proyek | Konfigurasi MCP |
|---|---|---|
| Claude Code | `CLAUDE.md` (mengimpor `AGENTS.md`) | `.mcp.json` |
| Codex CLI | `AGENTS.md` | `.codex/config.toml` |
| Gemini CLI | `AGENTS.md` (lewat `context.fileName`) | `.gemini/settings.json` |
| Cursor, GitHub Copilot, dan lainnya | `AGENTS.md` | Tambahkan sendiri, contohnya di bawah |

Ada dua server MCP:

| Nama | Alamat | Fungsi |
|---|---|---|
| `unreal` | `http://127.0.0.1:8765/mcp` | Server MCP bawaan Unreal 5.8 (plugin ModelContextProtocol dan EditorToolset) ditambah VibeUE. Agent bisa menjalankan Python di editor, mengedit Blueprint, material, widget, dan menjalankan Play In Editor |
| `blender` | `uvx mcp-for-blender` | Menghubungkan agent ke Blender yang sedang terbuka (addon di port 9876) |

### 1. Siapkan Unreal Editor

1. Pasang plugin [VibeUE](https://github.com/kevinpbuckley/VibeUE) ke folder engine `Engine/Plugins/Marketplace/VibeUE`. Plugin ini opsional, tetapi banyak catatan di `AGENTS.md` memakai layanannya (BlueprintService, WidgetService, MaterialNodeService).
2. Buka editor dengan server MCP menyala. Plugin sengaja tidak dicantumkan di `.uproject`, supaya anggota yang tidak memakai agent tetap bisa membuka proyek tanpa plugin tambahan.

   Linux:

   ```bash
   Scripts/ue.sh
   ```

   Windows (PowerShell, dari folder engine):

   ```powershell
   Engine\Binaries\Win64\UnrealEditor.exe C:\path\griya-sunyata\GriyaSunyata.uproject -EnablePlugins=ModelContextProtocol,EditorToolset,VibeUE -ModelContextProtocolStartServer -ModelContextProtocolPort=8765
   ```

   Cara lain: aktifkan plugin **Unreal MCP** dan **Editor Tools** di **Edit, Plugins**, restart editor, lalu nyalakan servernya. Panduan resmi: [Unreal MCP in the Unreal Editor](https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor).
3. Tunggu sekitar 40 detik sampai server siap. Port harus sama dengan konfigurasi agent (8765). Kalau kamu mengganti port lewat `UE_MCP_PORT`, ubah juga ketiga file konfigurasi.

### 2. Siapkan Blender (opsional)

1. Pasang [uv](https://docs.astral.sh/uv/), karena server dijalankan dengan `uvx`.
2. Unduh `addon.py` dari [blender-mcp](https://github.com/ahujasid/blender-mcp), lalu di Blender buka **Edit, Preferences, Add-ons, Install from Disk**.
3. Di viewport tekan N, buka tab **MCP for Blender**, klik **Connect to MCP server**.

Jangan buka Blender dan Unreal bersamaan di PC dengan RAM 16 GB atau kurang.

### 3. Hubungkan agent

Jalankan agent dari folder root repo ini, supaya instruksi dan konfigurasi proyek terbaca.

#### Claude Code

```bash
claude
```

Saat pertama dibuka, Claude Code menanyakan apakah server di `.mcp.json` boleh dipakai: setujui. Ketik `/mcp` untuk melihat status `unreal` dan `blender`. `CLAUDE.md` mengimpor `AGENTS.md`, dan juga `CLAUDE.local.md` kalau kamu membuatnya untuk catatan pribadi (file itu tidak di-commit).

Tanpa `.mcp.json`, daftarkan manual:

```bash
claude mcp add --transport http unreal http://127.0.0.1:8765/mcp
claude mcp add blender -e DISABLE_TELEMETRY=true -- uvx mcp-for-blender
```

#### Codex CLI

```bash
codex
```

Codex membaca `AGENTS.md` otomatis. `.codex/config.toml` baru dipakai setelah folder ini kamu tandai sebagai trusted saat Codex bertanya. Cek server dengan `/mcp` di dalam Codex.

Atau daftarkan di konfigurasi user (`~/.codex/config.toml`):

```bash
codex mcp add unreal --url http://127.0.0.1:8765/mcp
codex mcp add blender --env DISABLE_TELEMETRY=true -- uvx mcp-for-blender
```

#### Gemini CLI

```bash
gemini
```

Gemini CLI membaca `.gemini/settings.json`, yang memuat kedua server dan mengarahkan file konteks ke `AGENTS.md`. Cek dengan `/mcp`.

Atau daftarkan manual:

```bash
gemini mcp add --transport http unreal http://127.0.0.1:8765/mcp
gemini mcp add -e DISABLE_TELEMETRY=true blender uvx mcp-for-blender
```

#### Agent lain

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

### 4. Contoh perintah ke agent

- "Jalankan `Scripts/pie_playthrough.py` lewat MCP unreal dan laporkan hasilnya." Target 25 dari 25 cek lolos tanpa runtime error.
- "Jalankan `Scripts/audit_collision.py`." Hasil yang benar `AUDIT OK`.
- "Pindahkan petunjuk UV ke dinding kamar tidur lewat `Scripts/build_graybox.py`, lalu bangun ulang levelnya."
- "Buat model lemari jati 1920-an di Blender dengan gaya `Scripts/blender/build_props.py`, ekspor ke `SourceAssets/Models/custom`, lalu impor ke Unreal."

### Kalau tidak tersambung

| Gejala | Penyebab dan solusi |
|---|---|
| `unreal` gagal konek atau connection refused | Editor belum terbuka, belum 40 detik, atau dibuka tanpa flag MCP. Buka lewat `Scripts/ue.sh` atau perintah Windows di atas |
| `blender` gagal konek | Blender belum terbuka, atau server addon belum dinyalakan (tab **MCP for Blender**, **Connect to MCP server**) |
| `uvx: command not found` | uv belum terpasang, atau tidak ada di PATH yang dipakai agent. Pakai path lengkap, misalnya `~/.local/bin/uvx` |
| Codex tidak memuat `.codex/config.toml` | Folder belum ditandai trusted. Pakai `codex mcp add` di atas |
| Editor sangat lambat saat diuji agent | Editor turun ke sekitar 3 FPS kalau window-nya tidak fokus. Lihat catatan di `AGENTS.md` |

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
