# 13 — Technical Architecture (`csharpc 0.2.1-alpha` AOT + GDExtension + Godot 4.7.2)

This document translates the **12 Design Invariants** ([09-match-arc-and-foundation-matrix.md](09-match-arc-and-foundation-matrix.md)), Art Direction ([10](10-art-direction-and-camera.md)), HUD/UX ([11](11-ux-controls-and-hud.md)), and Audio ([12](12-audio-and-soundscape.md)) into the implemented runtime architecture compiled natively via **[`csharpc 0.2.1-alpha`](https://github.com/jonathanperis/csharpc)** (Roslyn + LLVM 18).

---

## 1. Core Architectural Decisions

| Decision | Choice | Technical Rationale |
| :--- | :--- | :--- |
| **Native C# Compiler** | **`csharpc 0.2.1-alpha` (Roslyn + LLVM 18 `-O2` LTO)** | Compiles **100% of game C#** directly to native machine code (`NativeLib=Shared`), producing compact libraries (`1.37 MiB` Linux `.so`) with zero Mono/CoreCLR dependency at runtime |
| **Visual Engine & UI** | **Godot 4.7.2 Standard (pure C++, no Mono/.NET)** | Loads native C# via **GDExtension (C-ABI)**; drives `MultiMeshInstance3D` LOD buckets, `.gdshader` (Vulkan/Metal), responsive HUD, and 5-bus `AudioServer` |
| **ECS Model** | **Custom Sparse-Set SoA ECS (100% AOT-safe)** | Unmanaged structs in dense arrays + generational `uint32` `EntityId` (12-bit generation / 20-bit index), **zero reflection**, zero external ECS deps |
| **Decoupled Simulation** | **`ColdCrank.Simulation` (pure C# — zero Godot)** | All rules, climate, fluids, shifts, combat, and AI run headless, verified with **byte-for-byte differential parity** (`53/53` tests, `dotnet == csharpc 0.2.1-alpha`, `M0a` `PARITY_HASH=0x4D9B97B9BB86F5D7`) |
| **Simulation Rate** | **Fixed `10 Hz` Timestep + `60+ FPS` Interpolation** | At `4×` speed only `40 ticks/s` execute, scaling smoothly past `5,000` citizens and streamed chunks via deterministic spatial hash grids |
| **Steam Targets** | **`linux-x64` (`GLIBC_2.28`, `relr=0`) · `win-x64` · `osx-arm64`** | Linux sniper cross-link verified in `debian:11`; Windows PE and macOS Mach-O verified via GitHub Actions matrix |
| **Assets & Audio (`$0.00`)** | **`47` runtime `.glb` + `7`× `1024px` DXT5/RGTC_RG PBR maps + `32` `44.1 kHz` WAVs** | Option A 5-view studio pipeline (`49` dossiers in [`docs/assets/INDEX.md`](assets/INDEX.md); `part_fire_plume`/`part_smoke_puff` archived as shader-replaced VFX), BC7/BC5 `.import`s (`vram_mb=348.3`, `draws=181`, `prims=520,661` on Vulkan Lavapipe), `5`-bus audio w/ `352,800`-sample circular OST stems |

---

## 2. Project Layout & Runtime Boundary

```text
cold-crank/
├── docs/                          # GDD (01–13) + studio dossiers (assets/) + concepts/
├── src/
│   ├── ColdCrank.Simulation/      # Pure C# (.NET / csharpc) — ZERO Godot references
│   │   ├── Core/                  # SimulationWorld, TickClock (10 Hz), CommandQueue, SimSaveSerializer (v1–v4)
│   │   ├── Ecs/                   # Generational sparse-set EntityRegistry & ComponentPool<T>
│   │   ├── Data/                  # BuildingCatalog, LocalizationTable (allowlisted UTF-8 TSV)
│   │   ├── World/                 # ChunkManager (64×64), Surface/Thermal/Visibility grids
│   │   ├── Networks/              # PipelineNetworkGraph (spatial bucketed), NavigationGrid (FlowField + A*)
│   │   ├── Components/            # Unmanaged blittable structs
│   │   ├── Systems/               # Deterministic 10 Hz systems (fluid, thermal, combat, rivals, diplomacy)
│   │   └── Snapshots/             # Flat RenderBuffers & AudioEvent queues
│   ├── ColdCrank.GdExtension/     # NativeLib=Shared via Csharpc.Sdk
│   │   ├── EntryPoint.cs          # [UnmanagedCallersOnly] coldcrank_gdextension_init
│   │   ├── GdNativeAbi.cs         # Null-checked GDExtension C-ABI bindings + safe destructors
│   │   ├── SimBridgeNode.cs       # Lock-guarded generational handles, dirty revisions, Okabe-Ito overlays
│   │   └── Platform/              # IPlatformServices (NullPlatformServices / dynamic NativeLibrary.TryLoad Steamworks)
│   ├── ColdCrank.SimTests/        # Zero-reflection parity runner (53/53 tests, soak + v1–v4 fixtures + fuzz)
│   └── game/                      # Godot 4.7.2 Standard project
│       ├── bin/                   # coldcrank.gdextension + libcoldcrank.so / .dylib / .dll
│       ├── scripts/               # main.gd (278 LOC) + 6 modular controllers + batched UI widgets + 11 verify_*.gd gates
│       ├── scenes/                # main.tscn (exact 4.0m GroundMesh subdivisions, Lookdev v4 Sky IBL)
│       ├── shaders/               # brutalist_pbr, snow_ground, cold_vignette, vfx_*, unit_status_bar
│       └── assets/                # 47 runtime .glb, 7× 1024px PBR maps, 32 WAVs, Barlow + DejaVu fallback fonts
└── ColdCrank.sln
```

### Runtime Flow (`Godot 4.7.2` ↔ `csharpc 0.2.1-alpha` C-ABI)

```mermaid
flowchart LR
    Sim["ColdCrank.Simulation<br/>(Pure C# · Sparse-Set SoA)"] --> Build["csharpc 0.2.1-alpha -O2<br/>(NativeLib=Shared · LLVM 18 LTO)"]
    Ext["ColdCrank.GdExtension<br/>([UnmanagedCallersOnly] C-ABI)"] --> Build
    Build --> Lib["libcoldcrank.so (GLIBC 2.28, relr=0)<br/>libcoldcrank.dylib (osx-arm64)<br/>coldcrank.dll (win-x64)"]
    Lib -->|"GDExtension C-ABI"| Godot["Godot 4.7.2 Standard<br/>MultiMesh LODs · Shaders · 5-Bus Audio"]
    Sim --> Tests["ColdCrank.SimTests<br/>53/53 dotnet == csharpc native"]
```

- **GDScript (`src/game/scripts/`):** Thin UI/camera/scene glue split into `main.gd` (`278` LOC) and 6 controllers (`world_renderer.gd`, `urban_dressing.gd`, `atmosphere_director.gd`, `input_controller.gd`, `hud_coordinator.gd`, `session_persistence.gd`). Zero simulation rules in GDScript.
- **Godot → Simulation:** Issues validated commands (`PlaceBuilding`, `DemolishBuilding`, `GarrisonBunker`, `QueueVehicleProduction`, `OrderArtilleryFireMission`, `IssueDiplomacyAction`, `SetDistrictPolicy`). All float inputs reject `NaN`/`±Infinity`.
- **Simulation → Godot:** Exposes dirty-revision-gated flat arrays (`GetRenderRevisions`, `MultiMesh` buffers trimmed cleanly to written count, `FillOverlayRgba8` with Okabe-Ito colorblind palette, packed FoW radar contacts, numeric `AlertKind` entries, and `AudioEvent` queues).

---

## 3. AOT-Safe C# Invariants (`csharpc 0.2.1-alpha`)

1. **Zero Runtime Reflection / Emit:** All serialization (`SimSaveSerializer` v1–v4), entity registration, and tests are explicit static code compatible with closed-world AOT.
2. **Unmanaged Hot-Path Structs:** Contiguous arrays maximize LLVM 18 auto-vectorization and eliminate GC spikes during 10-day soaks and `5,000`-citizen scaling.
3. **Hardened C-ABI Boundary:** Every `[UnmanagedCallersOnly]` entry catches managed exceptions, logs via allocation-safe ASCII fallbacks, sets `Faulted` cleanly, verifies `Variant` types and null pointers on both `CallMethod` and `PtrCallMethod` (`117` registered methods), uses `try/finally` around packed-array destructors, and manages instance slots with lock-guarded generational handles.
4. **Deterministic Math:** Replaces OS-divergent `MathF.Atan2` with algebraic octants and standardizes `MathF.Floor` across negative quadrants.

---

## 4. Spatial Grids, Fluid Solver & Navigation

1. **Procedural `64×64` Chunks:** Seed-deterministic rings (`Zone 0 → 1 → 2+`) with `SurfaceGrid` (`SnowDepth`, `RubbleLevel`, `SpilledDiesel`, `FireIntensity`, `RoadTier`, `TerrainKind`), `ThermalGrid`, and 3-layer `VisibilityGrid` (`OpticalMask`, `RadarMask`, `SmokeDensity`).
2. **Segment Fluid Solver (`PipelineNetworkGraph`):** Spatial-bucketed (`8`-tile cells) dirty-cached graph solving `Critical → Normal → Low` priority passes with Common vs. Additive separation (symmetric vehicle/consumer anti-dilution, zero fluid alchemy/vaporization), per-pipe local-temperature thaw, Valve gelification at `<= -25°C`, and real pipe-connected Crude/Chemical transport.
3. **Two-Level Navigation (`NavigationGrid`):** Split `BuildingVersion` vs. throttled `SurfaceCostVersion` invalidation; growable indexed binary heap; ridge/rubble-aware sub-goal projection; cached citizen flow fields + bounded A* for vehicles and 2D rail graphs.

---

## 5. Portable Versioned Saves (`CCSV` v4)

- **Format v4:** Header `CCSV` + `featureMask` + `seed` + 12-bit generational `EntityRegistry` + plane-separated deterministic RLE chunks + full Wave 3 state (`CCW4`: `TerrainKind`, game mode/difficulty, 4-slot `DualFactory` queues, unit stances/garrisons, diplomacy cooldowns, `CriticalExposureSeconds`) + CRC32 trailer + exact EOF check.
- **Backward Compatibility & Hardening:** Tested v1, v2, and v3 loaders remain active with strict stream-length pre-checks, finite-float validation, duplicate `EntityId`/`ChunkCoord` rejection, and cross-pool invariant validation.
- **Atomic Disk Writes:** `user://saves/slot_1..3.ccsv` + rolling `autosave_1..3.ccsv` use `.tmp → flush → .bak rotation (with rollback) → rename`, atomic `.meta.json`, `.bak` recovery fallback, and atomic `settings.cfg` / `achievements.cfg`.

---

## 6. Cross-Platform Packaging & Steamworks Integration

| OS | Target | Native Artifact | Verification Notes |
| :--- | :--- | :--- | :--- |
| **Linux / SteamOS** | `linux-x64` | `libcoldcrank.so` (`1.37 MiB`) | Built via `tools/build-gdextension-sniper.sh` (`debian:11` sysroot, `GLIBC_2.28`, `relr=0`, `zmm=33 ymm=45`, `SONAME=[libcoldcrank.so]`, live `debian:11` `dlopen` verified; `DT_NEEDED` allowlist enforced) |
| **macOS** | `osx-arm64` | `libcoldcrank.dylib` | Built & audited on GitHub Actions `macos-15` (Apple Developer ID signing/notarization external) |
| **Windows** | `win-x64` | `coldcrank.dll` | Built & PE DLL-allowlist audited on GitHub Actions `windows-latest` |

- **`IPlatformServices` & Steamworks:** `SteamPlatformServices` probes `libsteam_api` dynamically via `NativeLibrary.TryLoad` (`SteamAPI_InitFlat`/`Init`, `ISteamUserStats` `v013`/`v012`), mirroring `SteamAppId`, running callbacks, freeing on failure, and falling back cleanly to `user://achievements.cfg` offline. Spacewar `480` is rejected in `--release`.
- **Localization (`i18n`):** `src/game/localization/strings.csv` ships `570` keys across `en`, `pt_BR`, `es`, and `de` (`0` missing translations) with generated `SimLocaleKeys.SIM_KEYS` (`265` keys, kept inside exported PCKs where Godot strips raw CSV sources), DejaVu Sans / DejaVu Sans Bold glyph fallback, and allowlisted UTF-8 TSV injection scrubbing inside `LocalizationTable`. Third-party runtime/compiler/font notices live in [`docs/licenses/`](licenses/) and `src/game/assets/fonts/` and are staged into every depot.
