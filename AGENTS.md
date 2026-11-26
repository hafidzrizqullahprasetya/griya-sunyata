# Griya Sunyata: catatan untuk agent

Instruksi bersama untuk agent coding (Claude Code, Codex, Gemini CLI, dan lainnya) yang bekerja di repo ini. Cara memasang agent ada di `README.md`, cara package per OS di `BUILD.md`; file ini tidak mengulanginya.

Prototipe game UTS kelompok 4 Praktikum Pengembangan Game: horror escape room first-person, Blueprint saja (tanpa C++), UE 5.8. GDD: `uts-kelompok/Game_Design_Document.pdf` di repo https://github.com/hafidzrizqullahprasetya/PPG.

Path di bawah memakai lokasi di PC pengembang (Linux). Sesuaikan dengan mesinmu: engine lewat `UE_ROOT`, dan beberapa script Blender dan Unreal menyimpan path absolut di baris atasnya (`_HERE`, `ROOT`, `EXPORT_DIR`, `SAVE_FILE`).

## Setup lokal

| Komponen | Lokasi / cara |
|---|---|
| Engine | UE 5.8.4 Installed Build (binary Linux saja), default `~/UnrealEngine/UE_5.8`, atau set `UE_ROOT` |
| Launch editor | `Scripts/ue.sh [uproject]` (Linux, macOS) atau `Scripts\ue.bat` (Windows). Mengaktifkan ModelContextProtocol, EditorToolset, dan VibeUE (kalau terpasang) lewat flag, sengaja di luar `.uproject` supaya anggota tanpa plugin itu tetap bisa membuka proyek. MCP di port **8765** (`UE_MCP_PORT`). Di Linux `ue.sh` memasang profil performa `-execcmds`; `UE_PROFILE=0` melewati profil itu, wajib saat menguji tingkat Grafis. |
| Launch tanpa user | `setsid nohup Scripts/ue.sh > <log> 2>&1 &`, MCP siap setelah sekitar 40 detik |
| VibeUE | Plugin engine di `Engine/Plugins/Marketplace/VibeUE`, source https://github.com/kevinpbuckley/VibeUE |
| Blender | 5.3.0, addon "MCP for Blender" (https://github.com/ahujasid/blender-mcp), server 127.0.0.1:9876 |
| MCP | `unreal` (`http://127.0.0.1:8765/mcp`) dan `blender` (`uvx mcp-for-blender`, `DISABLE_TELEMETRY=true`). Konfigurasi per agent: `.mcp.json` (Claude Code), `.codex/config.toml` (Codex), `.gemini/settings.json` (Gemini CLI). |
| ElevenLabs | Key di `~/.config/elevenlabs/api_key`, dibaca `Scripts/make_audio.py`. Jangan pernah dicetak atau diminta di chat. |

Menyalakan Blender MCP tanpa user: jalankan `blender --python <script>` detached, dengan script yang mendaftarkan timer untuk `scene.blendermcp_use_polyhaven = True` lalu `bpy.ops.blendermcp.start_server()`. Namespace Python Blender tidak bertahan antar panggilan `execute_blender_code`. Tutup Blender setelah selesai (RAM).

## Batas PC pengembang

- Ryzen 5 5600G, iGPU Vega 7, RAM 16 GB. Jangan buka Blender dan Unreal bersamaan. Cook butuh sekitar 6 GB RAM bebas, jadi tutup editor dulu.
- Vega 7 tidak punya `VK_EXT_mesh_shader`, jadi editor hanya SM5: tanpa Nanite dan ray tracing. Project tetap menargetkan SM6 untuk PC lain.
- Editor turun ke 3 FPS kalau window-nya tidak fokus. Saat mengukur atau menguji, tahan input dengan `InputService.inject_action_for("/Game/Input/Actions/IA_Look", 40, 0, 0, 0)`.
- Angka FPS di PIE sekitar 35% lebih pesimis daripada game sungguhan. Ukur di game: `UnrealEditor <uproject> -game -ResX=1920 -ResY=1080 -ForceRes -RenderOffScreen` (tanpa `-ForceRes` hasilnya 1066x600).
- `GameUserSettings.run_hardware_benchmark` membuat editor hang di laptop ini. Jangan dipanggil.
- Profil GPU di PIE: `r.GPUCsvStatsEnabled 1`, lalu `CsvProfile Start`/`Stop`, hasilnya di `Saved/Profiling/CSV`.

## Konten

Semua aset milik kelompok ada di `/Game/GriyaSunyata/`. Konten template (`/Game/Variant_Horror`, `/Game/LevelPrototyping`, `/Game/FirstPerson`) jadi parent, jangan dihapus.

| Folder | Isi utama |
|---|---|
| `Maps` | `Lvl_GriyaSunyata` (game, `EditorStartupMap`), `Lvl_MainMenu` (`GameDefaultMap`) |
| `Blueprints/Core` | `BFL_Griya` (`ShowMessage`, `ShowNote`, `ShowEnding`), `BP_GriyaSave` (slot "Griya"), `BP_GriyaSettings` (slot "Pengaturan"), `BP_MenuGameMode` |
| `Blueprints/Interaction` | `BPI_Interactable`, `BP_InteractableBase`, `BP_Openable`, `BPC_Interaction` (line trace 220 cm, `TryInteract`) |
| `Blueprints/Inventory` | `BPC_Inventory` (default `["Senter"]`, maks 8, auto-combine senter UV), `BP_Pickup` |
| `Blueprints/Player` | `BP_GriyaCharacter` (child `BP_HorrorCharacter`), `BPC_Sanity`, `BPC_Midnight` (1200 s, 23:30 ke 00:00), `BPC_Hands`, `BPC_Sound`, `BPC_TorchBob`, `BPC_Tutorial`, `BP_InsanityFX` |
| `Blueprints/Puzzles` | `BP_CombinationLock` + `BP_LockDial`, `BP_UVClue`, `BP_FuseBox`, `BP_Radio`, `BP_Checkpoint`, `BP_Shadow` (kuntilanak), `BP_Lightning`, `BP_EscapeTrigger` |
| `UI` | `WBP_InteractionHUD`, `WBP_Menu` (menu utama, pause, settings, film loading), `WBP_InventoryWheel`, `WBP_InvSlot`, font di `UI/Fonts` |
| `Audio` | `SFX/S_*`, `VO/VO_*`, `Music/M_*`, sound class `SC_Griya_Efek/Suasana/Suara/Musik`, `MIX_Griya`, `MIX_Griya_Narasi` |

Alur puzzle: surat, kunci laci, koper 1928 (Senter UV + Kunci Kamar), pintu kamar, petunjuk UV "104.2", sekring, fuse box, radio 104.2 ("07:35"), jam 0735, Kunci Brankas, brankas, Kunci Gerbang, gerbang, trigger halaman. Checkpoint `SAVE_RuangKerja` (Index 1) dan `SAVE_Lorong` (Index 2).

## Script (`Scripts/`)

Level dibangun ulang dari script, bukan diedit manual. Ubah script-nya, lalu jalankan lagi.

| Script | Jalan di | Fungsi |
|---|---|---|
| `build_graybox.py` | Unreal | Level game dan semua helper (`openable`, `pickup`, `prop`, `custom`, `build_forest`, `build_rain`, `build_audio`, `build_shots`, `SHADOW_SPOTS`, `ACTORS`). Hanya membangun di `__main__`, aman di-import. |
| `build_menu_level.py` | Unreal | Membangun ulang `Lvl_MainMenu` dari builder yang sama. Jalankan setiap kali tampilan level berubah. |
| `build_settings.py`, `build_graphics.py`, `build_loading.py`, `build_stamina.py`, `build_menu_shade.py` | Unreal | Panel settings, tingkat Grafis, film loading, meter Tenaga, shade menu |
| `setup_hands.py`, `setup_torch.py`, `build_arm_material.py`, `build_hand_anims.py` | Unreal | Tangan, senter, `M_Griya_Arm`, animasi `A_FP_*` (jalankan saat PIE berhenti) |
| `import_outdoor.py`, `import_audio.py` | Unreal | Impor model/tekstur/material luar ruang; impor audio + volume per class (`CLASS_VOLUME`, `WAVE_VOLUME`) |
| `blender/build_props.py`, `build_outdoor.py`, `build_books.py`, `pose_fps_arms.py`, `render_icons.py`, `convert_sky.py` | Blender headless | Model ke `SourceAssets/Models/custom/<name>.glb`, ikon, langit |
| `make_audio.py` | Python sistem | Generate audio ElevenLabs (`list`, `<names>`, `remix <names>`, `audition`). Take mentah di `SourceAssets/Audio/raw`. |
| `make_pictures.py`, `make_rain_texture.py`, `make_gown_texture.py` | Python sistem | Tekstur potret dan jam, hujan, gaun |
| `pie_playthrough.py`, `audit_collision.py` | Unreal | Test (lihat di bawah) |
| `package_linux.sh`, `package_mac.sh`, `installer_windows.nsi` | | Packaging, lihat `BUILD.md` |

Model Blender masuk ke Unreal di `/Game/GriyaSunyata/Models/custom/<name>/StaticMeshes/<name>`. Mapping sumbu Blender ke Unreal adalah (x, -y, z). Sebelum export mesh mirip terrain, cek arah face di Blender (`polygon.normal.z > 0`).

## Test

- `Scripts/pie_playthrough.py`: `exec` lewat MCP, lalu `await run()`. Target 25/25 dan 0 runtime error. `saves()` menguji checkpoint (18 cek). `start_pie()` menghapus `Saved/SaveGames/Griya.sav` kecuali `keep_save=True`. Tekanan dial butuh jeda 0.18 s.
- `Scripts/audit_collision.py` harus `AUDIT OK`.
- Cek Blueprint cepat sebelum cook: `UnrealEditor-Cmd <uproject> -run=CompileAllBlueprints -unattended -nullrhi` (sekitar 1 menit).
- Sesi PIE panjang berakhir "Hilang Akal". Bekukan dengan `SanityState.set_component_tick_enabled(False)`.
- Gerakan foliage diukur dengan diff dua `capture_image`; grain sendiri sudah sekitar 0.5%. Setelah `viewmode unlit`, kembalikan `viewmode lit`.
- Bersihkan setelah test: hapus `Saved/SaveGames/Pengaturan.sav` (user mulai dari 100%), kembalikan `Saved/Config/LinuxEditor/GameUserSettings.ini` yang ditimpa run `-game`.
- Game Shipping tidak menulis log. Info crash ada di `~/.config/Epic/GriyaSunyata/Saved/Crashes`.

## Arahan desain

- Era: rumah Indis dibangun tahun 1920-an, ditinggalkan 1988. Tidak boleh ada benda yang lebih baru dari 1988. Surat 1988 pakai ejaan modern, halaman diary lama boleh ejaan Van Ophuijsen (oe, tj, dj, j).
- Visual harus detail dan suasana horornya terasa. Untuk model, user minta dibuat di Blender, bukan bentuk blob.
- Cahaya rumah redup, sumber utama senter yang dipegang sejak awal (F).
- Kuntilanak: rambut panjang, gaun putih dengan noda darah. Sering muncul, berdiri atau berjalan lalu hilang menembus dinding, sesekali jumpscare di depan atau saat pemain berbalik. Default `RollMin/RollMax/Cooldown` harus 0/9/20.
- Narator: Eyang `tX4zpyB6s34no1FgD0Mm` (speed 0.86, treatment `elder()`). Radio: BonaErwin `GmkWJneRwj7Dm7KM5NPf` + `radio()`. Angka ditulis dengan kata. Cek ucapan dengan ElevenLabs speech-to-text (`scribe_v1`). Agent tidak bisa mendengar, jadi tawarkan perintah `ffplay` dengan path lengkap supaya user menilai sendiri.
- Musik harus punya melodi jelas (music box, gamelan, biola). Prompt "no melody" pernah ditolak karena hasilnya cuma dengung.
- UI dan teks dalam game memakai skill antislop. Laporan gate di `anti-slop/gate-NNN-YYYY-MM-DD.md`.
- Windows dibagikan sebagai installer `.exe` satu file, bukan zip.
- Web play (Pixel Streaming) sudah dihapus atas permintaan user. Jangan ditawarkan lagi kecuali user minta.
- Kredit wajib di laporan: Poly Haven (CC0), "FPS Arms" oleh HuskySkullz di Sketchfab (CC BY 4.0, `SourceAssets/Models/fps_arms_huskyskull/LICENSE.md`), ElevenLabs.

## Gotcha

Blueprint lewat VibeUE (`execute_python_code`):
- Alur aman: `build_graph` berisi node saja, `get_node_pins`, `connect_nodes` satu per satu, `compile_blueprint`.
- Interface call butuh target bertipe interface: pasang `SPAWN K2Node_DynamicCast|Cast To BPI_Interactable` sebelum `FUNC BPI_Interactable_C::<Fn>`.
- `Create Widget` dan node "SPAWN ..." lain dibuat dengan `BS.create_node_by_key`, bukan di `build_graph`.
- Tipe komponen untuk `add_component` pakai akhiran `_C`. `unreal.Rotator` selalu pakai keyword (urutan posisinya roll, pitch, yaw).
- BlueprintService gagal diam-diam selama PIE. Hentikan PIE dulu.
- Jangan tambah node EnhancedInputAction di child Blueprint untuk action yang sudah di-bind parent (IA_Look, IA_MouseLook, IA_Move, IA_Jump, IA_Sprint). Handler-nya bisa bentrok dan menggantikan handler parent tanpa pesan. Poll controller saja.
- Mengubah parameter fungsi (`remove_function_parameter` + `add_function_parameter(is_array=True)`) tidak bertahan setelah reload. Oper array lewat member variable. Setelah mengubah signature, cek `get_function_parameters`. Compile yang lolos di sesi bisa gagal saat reload atau cook; perbaiki dengan compile + save dari proses baru (`UnrealEditor-Cmd <uproject> -run=pythonscript -script=...`).
- Exec pin pada `DoesSaveGameExist`/`LoadGameFromSlot`/`CreateSaveGameObject` yang tidak tersambung dibuang compiler, hanya dengan warning.
- `BS.set_component_property` tidak bisa mengubah komponen warisan atau attach parent/socket. Lakukan dengan node di BeginPlay. Struct PostProcess per instance tidak terbawa ke PIE; set di Blueprint dengan `BS.set_component_property(bp, comp, "Settings", "<export text>")`.
- `Box` di `WBP_Menu` bukan variable dan tidak bisa dijadikan variable dari Python. Sembunyikan child-nya. `WidgetService.reparent_widget` mereset slot (padding, alignment).

Unreal Python dan PIE:
- Struct dari `get_editor_property` yang diubah ikut menulis ke sumbernya. Salin lewat `export_text()`/`import_text()` dulu.
- `set_editor_property` pada komponen actor di PIE menjalankan ulang construction script (attachment hilang, HUD dobel, intro muncul lagi). Pakai setter atau edit Blueprint-nya.
- `AssetImportTask` membuka Content Browser di atas viewport PIE. `unreal.WidgetLibrary.set_input_mode_game_only(PC, False)` mengembalikan fokus.
- `inject_key` arrow/Enter lewat game input, bukan navigasi UMG, dan tidak mengaktifkan tombol UMG. Klik tombol diuji lewat `on_clicked.broadcast()`. `inject_action_for` maksimal 60 s. `SetKeyboardFocus` di BeginPlay butuh delay sekitar 0.2 s. Di editor Esc menghentikan PIE, jadi pause diuji dengan P.
- `EditorAssetLibrary.does_asset_exist` dan BlueprintService tidak memberi hasil berguna selama PIE.

Material:
- Cek `MaterialNodeService.get_material_diagnostics(path)` (`bIsCompiledOk`). `compile_material` selalu mengembalikan True walau gagal. Hindari `list_expressions` (output sangat besar).
- Material untuk skeletal mesh butuh `set_base_material_usage(mat, MATUSAGE_SKELETAL_MESH)`. `PreSkinnedPosition` harus lewat `VertexInterpolator`.
- Membangun ulang `M_Griya_Arm` memutus OverrideMaterials `Arms` dan dua pin Set Material (`MI_Griya_Body`). Pasang ulang keduanya.
- Impor glTF menyalakan Nanite (SM5 lalu menampilkan proxy kasar): matikan. Reimport `.glb` butuh `StaticMeshEditorSubsystem.set_nanite_settings(sm, s, True)` supaya rebuild.
- Lampu: set radius sebagai property setelah mobility (`_setup_light`). Radius 1000 lama terlalu mahal.

Editor dan shell:
- Kalau keyboard mati di editor sementara mouse jalan, relaunch lewat `Scripts/ue.sh` (sudah memasang `XMODIFIERS=@im=none`). Jangan `ibus restart` saat editor terbuka: editor freeze lalu tertutup.
- `pkill -f`/`pgrep -f <pattern>` ikut mengenai shell agent sendiri. Pakai `kill $(pgrep -x UnrealGame-Linu)` atau pola dengan bracket (`'dist/[i]ndex.js'`).
- zsh tidak punya `/dev/tcp`. Tunggu port dengan `nc -z`.
- TaskStop pada Bash background ikut membunuh proses anaknya kecuali dijalankan dengan `setsid nohup`.
