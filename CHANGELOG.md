# Changelog

All notable changes to HJT FBX+ are documented here. The project follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- The **HJT_Studios** tab always starts with the **HJT Studio** panel (logo, Discord, GitHub and What's New) and the **HJT_Shaders** / **HJT_Import** buttons, also when HJT FBX+ is installed on its own. Its **GitHub** button opens the HJT FBX+ page on **HJT_Import** and the HJT_Shaders page on **HJT_Shaders**. Its **What's New** button shows the HJT FBX+ release notes on **HJT_Import** (fetched from GitHub when they are not there yet).
- When HJT_Shaders is not installed, the **HJT_Shaders** sub tab has an **Install HJT Shaders** button that downloads the latest release from GitHub and installs it (Blender 5.3 or newer, online access on). When it is installed but turned off, the button turns it on instead.

### Changed
- HJT FBX+ now lives in the **HJT_Studios** sidebar tab. With HJT_Shaders installed, the tab has two buttons at the top, **HJT_Shaders** and **HJT_Import**, and HJT FBX+ shows under **HJT_Import**. On its own it shows in HJT_Studios as before.
- The main panel is laid out in three numbered steps: **1 Game** (the game profile), **2 Options** (Bones and Materials, with every other import setting folded inside **All import options**) and **3 Import** (the import buttons and the last result). The "More from HJT Studio" box at the bottom is gone: its links are in the HJT Studio panel at the top of the tab. The Discord button and the version number in the HJT FBX+ panel header are gone for the same reason: the version now shows under the logo while **HJT_Import** is open. The header still shows a new update or "restart" when there is one.

### Fixed
- Meshes that a profile hides (Zenless Zone Zero's hair shadow and outline meshes, lower LODs, collision meshes set to *Hide*) now stay hidden when their collection is switched off and on in the outliner. They were hidden with the eye icon only, which Blender resets when a collection is turned back on, so the hair shadow mesh showed over the hair in the viewport. They are now also disabled in viewports.
- The updater no longer installs over a copy that is a git checkout (a developer copy); update those with git.
- The release notes of the last update check are kept after a restart, also when there is no newer version, so What's New can show them without asking GitHub again.

## [1.7.1] - 2026-12-09

### Fixed
- Meshes that are hidden in the FBX (`Visibility` 0, imported with *Disable in Viewports*) no longer end up lying on the floor after *Center Origin*. Seen on Genshin Impact's Mavuika, whose `HairVat`, `HairEffect_Vat`, `HairEffectMesh`, `EffectMesh` and `EyeStar` lay down while the rest of her stood up. Blender never updates the position of a mesh that is disabled in viewports, so HJT FBX+ now works out where each mesh sits from its parents instead. The meshes stay hidden as the FBX asks.

## [1.7.0] - 2026-11-27

### Added
- **Large scenes** (*Advanced Settings › Engine & Presets › Large Scenes*, Auto by default): environments and maps are split into chunks before import (lower peak memory, a progress step per chunk, and Esc cancels between chunks without leaving half a scene behind). Shared materials and parent empties are merged back after import, so the result is identical to a one-piece import. Files without a rig that have 300+ meshes, 1.5M+ vertices or 150+ MB count as environments. Skinned or animated files are never split.
- While an environment imports, its collection stays hidden in the viewport until materials are built, so all the work is done on the CPU and the GPU draws the scene once at the end.
- **More from HJT Studio** in the sidebar: links to [hjtstudio.com](https://hjtstudio.com/) for models and to [HJT_Shaders](https://github.com/GladiusTyrfing/HJT_Shaders), the sister add-on with game-accurate toon shaders (it shows as installed when it is). A Discord button sits in the panel header.

### Changed
- The sidebar is laid out like HJT_Shaders: *Selected*, *Game profiles* and *Import diagnostics* are sub-panels of the main panel, and a new *Addon* sub-panel (closed by default) holds the version, update check, Discord, website and GitHub links and the log folder.
- *Align Bone Chains* points face bones (brows, lids, lips, eyes, jaw, cheeks, teeth, tongue) straight at the front view, rolled with Z up, instead of copying the head's sideways axis. Hair, ears and other accessories under the head keep following their chains. Animation is re-expressed as before, so nothing moves.

### Fixed
- Extra UV maps were missing on some Zenless Zone Zero models (Robin's ZZZ skin, Storyteller): their exporter stores UV2/UV3 as "specular" and "normal map" UV layers, which Blender's importers skip. They are now imported as normal UV maps (UV0, UV2, UV3), with both engines.
- After *Center Origin*, bones (Arknights: Endfield rigs, for example) were drawn lying on the floor until the model was moved or edit mode was toggled. The armature is now refreshed right away.
- Building materials on scenes with thousands of objects no longer scans every object once per material.

## [1.6.0] - 2026-11-22

### Added
- Reads the hjtstudio.com material JSON format (shader, render type, texture slots and roles, base alpha meaning) as a faithful material source.
- Game detection also uses the shader name from the material JSONs; ZZZ is detected from `miHoYo/Character/Nap...` shaders and from `MAT_<Name>_Body` materials with `<Name>_D/_N/_M/_A` textures.

### Fixed
- ZZZ NPCs such as Tin Master were detected as Generic, so their bone chains were left pointing sideways. *Align Bone Chains: From Profile* now also aligns any rig where most chains are broken, whatever the profile.
- The same texture is no longer added twice to a material when the material JSON and the name rules both find it.

## [1.5.0] - 2026-11-16

### Added
- OBJ import (loose, in archives and in Import Folder) through Blender's built-in OBJ importer, with the up axis detected from the geometry (Z-up rips stand upright).
- Textures for OBJs without a material file: one material named after the model, maps matched by name, and numbered colour variants (`_002_D`, `_003_D`...) added as spare image nodes. `.mtl` texture links are used as faithful sources when present.
- ZZZ profile now recognises NPC textures (`NPC_..._001_D`), so their `_A`/`_M` maps are read as masks instead of transparency.

### Fixed
- Several auxiliary textures of the same kind (e.g. `_A` and `_M` masks) are all kept instead of one being dropped as "ambiguous".
- Images that clashed with ones the importer had loaded keep their own name instead of `.001`.

## [1.4.0] - 2026-11-15

### Added
- **Import Folder**: imports every FBX, UEModel and archive in a folder (one model each, merged UE characters for multi-part folders and archives) and lines them up side by side.
- **Center Origin** (on by default, plus a button for existing models): applies the armature's rotation and scale and puts the origin on the floor under the hips, with every skinned mesh sharing it. Mesh, poses and animation stay exactly in place.
- Punishing: Gray Raven profile: detected from `R2<Name>Md010011` names, reads the DXT5nm (AG) normal maps and the suffix-without-underscore texture names.

## [1.3.0] - 2026-11-13

### Added
- Wuthering Waves profile: detected from `MI_R2T1...Md...` names, reads the packed `_N` (Normal_Roughness_Metallic) map as a two-channel normal and maps WuWa material parameters.

### Changed
- Imports with many animation clips are several times faster: animation curve data is copied through the FBX repair step without being parsed, and *Auto* uses Blender's C++ importer for animation-heavy files (unless a Python-only option is on). 40 clips on a 256-bone rig: 54 s to 11 s.
- Bone chain alignment is faster: the bone tree is built once instead of per bone, and animation keys are re-expressed with numpy. 511-bone character: 2.6 s to 0.5 s.

### Fixed
- UE material JSON: the texture named after the material now wins over FModel's `PM_*` guesses, which often point at a white placeholder, a matcap or an effect texture (wrong colours on Wuthering Waves models).

## [1.2.0] - 2026-11-10

### Added
- UEModel import (`.uemodel`, UEFormat versions 0-10 as exported by FModel), loose or inside ZIP/7Z/RAR, uncompressed, GZIP or ZSTD. Meshes, all UV sets, vertex colors, custom normals, material sections, weights, morph targets and the skeleton, read on the worker thread.
- Characters split into several `.uemodel` files (body, face, hair...) get an *all parts* entry in the archive picker that imports every part onto one shared armature.
- FModel material JSON (`Textures` / `Parameters`) is read as a faithful material source, with UE parameter names mapped to texture slots and engine placeholder textures skipped.

### Changed
- The updater checks every release on github.com/Jideeh1/HJT-FBX-PLUS and offers the highest version, instead of only the release GitHub flags as Latest.
- The import button is now *Import FBX/UEMODEL*, and the sidebar links to hjtstudio.com for more models.
- Extracted models are always deleted when an import finishes and the archive's model list is cleared; the *Clean Up* keep options are gone.

### Fixed
- Clicking import after undoing an import re-imported the previous model instead of opening the file browser.
- Bone chain alignment no longer turns half of a rig vertical. Bones with twist, pad or corrective children now pick the real chain child (on the bone's own axis, largest subtree), and forks and leaves follow their own local axis instead of copying the parent's world direction.
- Re-aligning an aligned rig no longer shrinks root bones each time.

## [1.0.0] - 2026-11-04

First release.

### Import
- Import FBX files (binary 7.x, ASCII 6.x/7.x, FBX 6.x on Blender 4.5+) and ZIP, 7Z and RAR archives containing them, from *File › Import*, the sidebar, a folder scan or drag and drop (Blender 4.1+).
- Import queue with a preview per model: counts, FBX details, detected profile, texture plan (faithful / inferred / missing) and issues.
- Batch import with progress and cancel, one collection per model or per archive, LOD and collision handling, metadata on the collections.
- Both of Blender's importers: the Python importer (`io_scene_fbx`) and the C++ importer (Blender 4.5+), selected automatically or by choice.
- Pre-import repair: exact object mapping through hidden IDs, normalization of exporter quirks, empty animation takes (which make Blender's C++ importer fail), missing sections, ASCII to binary conversion.
- Kept from the FBX: custom normals, tangents/binormals (as attributes), all UV sets, vertex colors, hierarchy, armatures, bind poses, weights, shape keys, in-between shape keys (with drivers), animation clips, LOD groups, custom properties.
- Skinning verification and repair; optional bone-length fitting for game rigs.

### Archives
- Built-in ZIP reader with WinZip AES, ZipCrypto and Shift-JIS/GBK file-name recovery.
- Built-in 7z reader: LZMA, LZMA2, BCJ filters, Delta, Deflate, BZip2, AES-256, encrypted headers, solid blocks, multi-volume.
- RAR4/RAR5 and exotic 7z methods through 7-Zip, UnRAR/WinRAR, The Unarchiver or bsdtar, detected automatically.
- Password handling with clear wrong-password and corruption messages; archive tree browser; extraction to a folder; temporary cache with cleanup policies and a size limit.
- Single-pass extraction from solid archives and external tools for whole batches.

### Textures and materials
- Texture discovery from FBX links and embedded media, Unity material JSON (AssetStudio/AnimeStudio-style exports), profile naming templates and file-name matching, with duplicate-name resolution by folder proximity.
- Color spaces per slot, packed channel maps (ORM, MRA, RMA, metallic-smoothness, HDRP mask), normal-map formats and conventions, tiling/offset.
- Material templates: PBR, Toon, Unlit, Keep FBX Materials and user template materials. Alpha modes, emission, backface culling and vertex colors.
- Rebuild materials, find missing textures and assign textures to slots after import.
- Texture storage: pack, copy to a folder or reference; identical textures shared as one image.

### Game profiles
- Built-in profiles: Generic FBX, Genshin Impact, Honkai: Star Rail, Zenless Zone Zero, Honkai Impact 3rd, AFK Journey.
- Automatic profile detection; profile editor, JSON editing with validation, import/export.
- Every texture and material labeled as faithful, inferred or approximation.

### Diagnostics
- Per-run reports (engine, fixes, timings, materials and texture origins, warnings) with history, clipboard copy and FBX structure dump.

### Compatibility
- Blender 3.6 LTS to 5.2 LTS; one ZIP for the legacy add-on system and the extension platform.
