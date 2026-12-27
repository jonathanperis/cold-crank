# Cold Crank — Studio Overhaul & Adversarial Audit Report (Waves 1–6L)

**Date:** 2026-12-26 / 2026-12-27  
**Branch:** `studio-95-overhaul` (local worktree `/home/dev/.t3/worktrees/cold-crank/main`)  
**Code Checkpoint:** `d78b4d1` (`d78b4d15b04b99085ab81672044e0d93aa064ce2`)  
**Base Commit:** `89e0b9e` (`origin/main` is at `bffd689`: `chore(ci): pin Actions to SHAs, add CodeQL and Renovate preset`)  
**Spend:** `$0.00` (100% local Linux VPS `srv1674161`, Vulkan Lavapipe, zero Mac Mini calls, zero paid APIs)  
**Status:** Paused cleanly on user request during Wave 6M (3/8 auditors completed, 5/8 stopped cleanly; **not pushed** to `origin`).

---

## 1. Executive Summary

Across **13 local commits** (`f4506a2` → `d78b4d1`, **726 files changed**, **`+24,940 / -16,265` lines**), Cold Crank progressed from an early prototype scoring **3.30/10** with **19 `[S0]` blockers** (`89e0b9e`) to a hardened, end-to-end playable, SteamOS-exportable build with **`0 [S0]` blockers** verified across every completed adversarial panel since Wave 6C.

- **All 49 turnaround sheets in `docs/concepts/assets/` remain completely untouched.**
- **Zero AI attribution trailers** appear in any commit on `studio-95-overhaul`.
- **Zero `git push` performed** — `main` remains clean at `bffd689` while `studio-95-overhaul` holds the full verified overhaul locally.

---

## 2. Verified Before vs. After Metrics (`89e0b9e` → `d78b4d1`)

| Pillar | Baseline (`89e0b9e`) | Verified Checkpoint (`d78b4d1`) | Verification Source |
| :--- | :--- | :--- | :--- |
| **Simulation Parity** | Fewer tests, unvalidated v2 saves, O(N²) cliffs | **`53/53` `ALL_TESTS_PASSED`** byte-for-byte on `dotnet == csharpc 0.2.1-alpha` (`M0a PARITY_HASH=0x4D9B97B9BB86F5D7`; native runner `1,189,136 B`) | `tools/verify-m0a.sh` |
| **Sandbox 3-Day Run** | Passive Day-4 victory, fragile balance | `day=4 bld=241 cit=202 starved=1 gel=9 diesel=1059.5 oil=799.6 chem=399.9 steel=1351.8 meals=276.0 morale=74.6 wellRichPct=88.5`; collapse `starved=27` at tick `9000` | `ColdCrank.SimTests` |
| **Native GDExtension** | Host glibc, leaked paths, unguarded C-ABI | `libcoldcrank.so` (`1,437,664 B` / `1.37 MiB`, SHA-256 `fca1def12a8a0d8d3d27b8842fb35ea4c550f69982480e50d229c978d8d6f862`), `GLIBC_2.28`, `relr=0`, `SONAME=[libcoldcrank.so]`, `zmm=33 ymm=45`, `SNIPER_DEBIAN11_DLOPEN_OK` | `tools/build-gdextension-sniper.sh` |
| **Godot 4.7.2 Gates** | No real `push_input` E2E gate | **`11/11` PASS** (`verify-m0b.sh`–`verify-m9.sh` + `verify_e2e_ui_input.gd`), zero `SCRIPT ERROR` / `SHADER ERROR` / `Parse Error` / `Unrecognized UID` / `Can't find file` | Headless test suite |
| **Client Architecture** | Monolithic `main.gd` (`3,855` LOC) | **`278` LOC** (`-92.8%`) across 6 focused controllers (`world_renderer`, `urban_dressing`, `atmosphere_director`, `input_controller`, `hud_coordinator`, `session_persistence`) | `wc -l src/game/scripts/main.gd` |
| **VRAM & Rendering** | `~1,960 MB` VRAM, lossless textures, per-frame FFI thrash | **`348.3 MB` VRAM** (`-82.2%`), **`181` draw calls**, **`520,661` primitives**, **`0` paused FFI uploads** (`PAUSED_FFI_CHECK=ok uploads_delta=0`) | Vulkan Lavapipe (`capture_w6b_vk.gd`) |
| **Assets & Audio** | `49` raw `.glb` incl. dead VFX, `22 kHz` mono cues, QOA loop bug | **`47` runtime `.glb`** (`478,117` tris; `49` dossiers: `47` Approved + `2` Archived shader-replaced VFX), **`7×` `1024px` PBR maps**, **`32` `44.1 kHz` WAVs** (3D voices, pause LPF, `8.000s` circular 4-stem OST) | `verify_m4_headless.gd`, `verify_m9_headless.gd` |
| **Localization (`i18n`)** | Partial EN strings, missing keys | **`570` keys × `4` locales** (`en`, `pt_BR`, `es`, `de`), `265` exported-PCK-safe `SIM_*` keys, **`0` missing**, DejaVu Sans fallback | `tools/assets/build_locales.py --check` |
| **Steam Depot Export** | Staging script only | `PCK_EXCLUDE_VERIFY_OK` (`fmt=v4`, `372` entries, `0` verify hits), `LINUX_EXPORT_SMOKE_OK bridge=verified`, `STEAM_DEPOT_STAGE_OK` (`exported=1`), `depot_manifest.json` `gitDirty: false`, `11/11` license SHA-256 hashes | `tools/package-steam-depot.sh --skip-build` |
| **Licensing Posture** | Dual MIT/Apache + CC BY-NC-SA assets | Split Option A: `MIT OR Apache-2.0` core code, `LICENSE-ASSETS` All Rights Reserved w/ Modding/Workshop/Streaming permission, `CONTRIBUTING.md` CLA, `docs/licenses/` third-party notices | Root & `docs/licenses/` |

---

## 3. Adversarial Audit Progression

| Audit Wave | Commit | Overall Mean | Autonomous Mean | `[S0]` | `[S1]` | `[S2]` | Notes |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| **Baseline (Wave 0)** | `89e0b9e` | `3.30/10` | — | — | — | — | Pre-overhaul baseline |
| **Wave 6A** | `4d2e2c5` | `6.61/10` | — | `19` | `57` | `40` | Post-Waves 1–5 initial audit |
| **Wave 6G** | `b2cd8ff` | `8.18/10` | `8.19/10` | `0` | `23` | `55` | Mid-hardening peak before deeper 6I invariants |
| **Wave 6K** | `add476c` | `7.84/10` | `8.06/10` | `0` | `48` (`46` auto, `2` ext) | `96` | Full 8-agent re-audit baseline prior to Wave 6L |
| **Wave 6M (Partial, 3/8)** | `d78b4d1` | *(incomplete)* | *(incomplete)* | **`0`** | `19` (`11+8` auto, `8` ext)* | `23`* | Stopped cleanly on user request after 3/8 reports |

*\*Counts reflect only the 3 auditors that finished before the stop signal.*

### Wave 6K Full 8-Discipline Breakdown (`add476c`) vs. Partial Wave 6M (`d78b4d1`)

| Discipline | 6K Overall | 6K Auto | 6K `[S0/S1/S2]` | 6M Overall | 6M Auto | 6M `[S0/S1/S2]` | Status |
| :--- | ---: | ---: | :---: | ---: | ---: | :---: | :--- |
| Principal Game Designer | `7.8` | `8.1` | `0 / 5 / 9` | — | — | — | Stopped before report |
| Simulation Architect | `7.7` | `7.5` | `0 / 11 / 17` | **`8.1`** | **`7.9`** | `0 / 8a / 12` | Complete (`+0.4 / +0.4`) |
| C-ABI & Runtime Auditor | `8.6` | `8.5` | `0 / 3 / 9` | — | — | — | Stopped before report |
| Graphics & Client Engineer | `7.7` | `8.1` | `0 / 4 / 16` | — | — | — | Stopped before report |
| UI/UX & Accessibility Lead | `8.1` | `7.9` | `0 / 6 / 14` | — | — | — | Stopped before report |
| Art, TechArt & Audio Lead | `7.3` | `7.7` | `0 / 7 / 9` | — | — | — | Stopped before report |
| QA, Security & Release Lead | `8.3` | `8.7` | `0 / 5a+2e / 14` | **`7.8`** | **`8.4`** | `0 / 5a+3e / 6` | Complete (stricter anti-theater & license audit) |
| Game Producer & Market Critic | `7.2` | `8.0` | `0 / 5 / 8` | **`6.8`** | **`7.9`** | `0 / 6a+5e / 5` | Complete (storefront & third-party notice audit) |

---

## 4. Wave-by-Wave Commit Log (`f4506a2` → `d78b4d1`)

1. **`f4506a2`** — *Wave 1:* Simulation invariants, v3 CRC saves, C-ABI memory/exception safety, baseline ELF build, QOA loop fix, debug cheat gating.
2. **`34fce42`** — *Wave 2A:* BC7/BC5 VRAM diet (`1,960 → 304 MB`), dirty revision counters, 10 Hz interpolation, bridge APIs.
3. **`5056162`** — *Wave 2B:* Client LODs, shadow tuning, HUD batching, decomposition of `main.gd` (`3,855 → 278` LOC) into 6 controllers.
4. **`d3b81c1`** — *Wave 3A:* Minute-0 *First Whiteout* Expedition loop, real citizen mortality/defeat, 2-way FoW, 2D rails, fleet production queues, `CCSV` v4 saves.
5. **`34588d8`** — *Wave 3B:* Title modes & difficulties, 4-step onboarding checklist, Selected-Unit Command Dock, 3D HP/Ammo/Fuel pips, FoW radar blips, deposit tints.
6. **`2b2ab1a`** — *Wave 4:* Steam Deck / gamepad bindings, UI scale (`100%–150%`), colorblind mode, DejaVu fallback fonts, 4 locales, `44.1 kHz` 3D audio + 4-stem adaptive OST.
7. **`4d2e2c5`** — *Wave 5:* Atomic `.tmp/.bak` saves, persistent settings/logs, dynamic `NativeLibrary.TryLoad` Steamworks, `48/48` soak + fuzz tests, real E2E input gate, Linux `--export-release`, hardened CI, Option A licensing.
8. **`a1f5a54`** — *Wave 6B:* Debian 11 `sniper` ABI script, simulation/UI/audio/CI/docs hardening.
9. **`30ce13c`** — *Wave 6D:* Cross-layer hardening across sim, C-ABI, shaders, UI, i18n, CI, and docs.
10. **`b2cd8ff`** — *Wave 6F:* Dual-fluid conservation, shader refinements, exported-PCK `SIM_*` i18n, GDPC v4 checks.
11. **`31b11b8`** — *Wave 6H:* Anti-exploits, fault containment, coaxial pipe piers, 3D blizzard streaks, UI polish.
12. **`add476c`** — *Wave 6J:* Wave 6I hardening, Deck gamepad `ui_accept`/`ui_cancel`, coaxial pipe shadows, HUD/locale/packaging polish.
13. **`d78b4d1`** — *Wave 6L:* Direct-fire `ApplyBuildingDamage`, garrison immunity, single-hit Artillery vs. Bunkers, per-pipe local-temp thaw, training/Militia cleanup, Sandbox SW `boiler5` + `addReserve`, `RegisterMethodWithDefaultLastInt` for M8 difficulty, greenhouse L-bend pipe AABB clearance, organic road shader, pause-frozen `sim_time` VFX, full gamepad `JOY_BUTTON_BACK`/`B` unwind, `>= 32px` hit targets, rivet padding `(26, 26, 20)` + Checklist/System sizing, `570` locale keys, `docs/licenses/` notices, SHA-verified CI export template download, duplicate root `.so` cleanup in `package-steam-depot.sh`, `53/53` SimTests, `11/11` Godot gates, clean-tree depot manifest (`gitDirty: false`).

---

## 5. Prioritized Backlog to Reach `>= 9.5/10` Autonomous

Consolidated directly from the 3 completed Wave 6M adversarial reports (excluding items from the 5 uncompleted Wave 6M agents):

### Simulation (`8 [S1-auto]` from Simulation Architect)
1. **Explicit `AdditiveVolume` tracking** on `DieselReservoir` and `VehicleComponent` (`PipelineNetworkGraph.cs:1098-1105`, `CombatAndDestructionSystem.cs:1214-1222`, `M5WarfareAndDiplomacySystem.cs:97-104`, `SnowplowVehicleSystem.cs:43-50`) — removes both stateless trickle alchemy and permanent Common-Diesel lock-in; add v5 save field with v1–v4 default.
2. **Unified Bunker HP pool** (`CombatAndDestructionSystem.cs:908-914` vs. `M5WarfareAndDiplomacySystem.cs:564`) — route direct fire through `ApplyBuildingDamage` and mirror `BuildingComponent.CurrentHp` into `CombatUnitComponent.CurrentHp`.
3. **Hospital collapse soft-lock** (`CombatAndDestructionSystem.cs:175`, `SimulationWorld.cs:989`, `HospitalAndTrainingSystem.cs:19-23,56-68`) — release `Hospitalized` patients when the last Hospital collapses or is demolished.
4. **Collapsed Housing/Workplace references** (`CombatAndDestructionSystem.cs:90-185`, `CitizenRoutineSystem.cs:256,395,595`) — scrub `HomeEntity`/`WorkplaceEntity` when a structure becomes `BuildingRuined`.
5. **Diplomacy validation & Trench subjugation** (`M5WarfareAndDiplomacySystem.cs:628-722`, `CombatAndDestructionSystem.cs:164-170`) — enforce `factionId == actionKind`, block truce chaining (`TruceRemainingSeconds > 30f` or active convoy), and set `Subjugated` when Trench State's last outpost falls.
6. **`InfiniteFrontierSystem.PopulateProceduralChunk` safety** (`InfiniteFrontierSystem.cs:54-113`) — add `TerrainKind == 1` ridge checks, gate Faction 1/2/3 spawns on `!= Subjugated`, and spawn derelict ruins silently (empty reservoir, zero fire/milestone/SFX burst).
7. **`EntityRegistry` / `SimSaveSerializer` boundary checks** (`EntityRegistry.cs:189-200,212`, `SimSaveSerializer.cs:351`) — check `endPos`/`bodyEndPos` instead of `BaseStream.Length` and reject `alive[i]` for `i >= nextIndex`.
8. **Remaining 6 save pools validation** (`SimSaveSerializer.cs:1209-1222,1271-1282,1387-1422,1511-1526,1562-1565`) — validate `Rubbles`, `CombatUnits`, `CitizenRoutines`, `CitizenProfiles`, `ChemicalFires`, `FactionDiplomacy`, and `Artilleries`.

### UI/UX, Visuals & Product (`6 [S1-auto]` from Game Producer & Market Critic)
1. **Build-dock cost pills painted behind icons** (`src/game/scripts/ui/hud_build_dock.gd:636-698`) — draw pill quads *after* icon textures and bump cost font to `10px`.
2. **Diplomacy drawer overlaps right-edge alerts at `125%`/`150%`** (`src/game/scripts/controllers/hud_coordinator.gd:516-532,1327-1348`; visible in `w6b_02` & `w6b_03`) — autowrap `_diplo_btns`, clamp drawer width to corridor, and assert non-overlap in `verify_e2e_ui_input.gd`.
3. **Title Screen commercial actions** (`hud_coordinator.gd:787-847`, `input_controller.gd:149-150`) — add `Continue`, `Load / Settings`, `Credits / Legal`, and `Quit to Desktop`.
4. **Dramatic `-45°C` blizzard storm wall** (`atmosphere_director.gd:103-163,289-297`, `vfx_spindrift.gdshader:44`, `urban_dressing.gd:46-52`; visible in `w6b_08`) — widen `blizzard_streaks` (`hw = 0.045`, `hh = 0.85`, `~800` count) and drive streetlamp/headlight warmth from `blizzard_factor` even during daytime storms.
5. **Road/snow contrast & Minute-0 deposit readability** (`snow_ground.gdshader:130-198`; visible in `w6b_01`, `w6b_07`) — sharpen plowed road edges/curbs, add contact shadows, and frame oil/ore deposit landmarks inside Minute-0 view.
6. **Minor polish (`[S2]`)** — fix `pt_BR` `UI_SYS_MASTER` (`"Mestre"` → `"Geral"`), normalize Master slider display to `%`, localize `0H/60R`, move RNG seed out of Minute-0 hero banner, shrink `onboarding_panel` height to fit, and clean `docs/assets/bld_dual_factory/README.md:6`.

### QA, Security, Release & Licensing (`5 [S1-auto]` from QA Lead & Producer)
1. **Complete third-party notices & fix LLVM version wording** — add `docs/licenses/GODOT-THIRD-PARTY-NOTICES.txt` (FreeType, ENet, MbedTLS, HarfBuzz/ICU) and `docs/licenses/LLVM-LICENSE.TXT` (or prune broken references in `csharpc-THIRD-PARTY-NOTICES.md`), update `README.md`/`docs/13` to `LLVM 20.1 (csharpc codegen) / clang-lld 18 (sniper cross-link)`, and `chmod 644 docs/licenses/*`.
2. **Generalize `package-steam-depot.sh --release` for `win-x64` & `osx-arm64`** — add PE/Mach-O export & allowlist gates, generalize `linuxBinaryExported` → `binaryExported`, remove dead `.so`/`.dll`/`.dylib` from `export_presets.cfg` `include_filter`, and remove `libstdc++.so.6` from `package-steam-depot.sh:159` `DT_NEEDED` allowlist.
3. **Eliminate remaining Test #53 theater (`Program.cs:2677-2733`)** — exercise `zeroFreeResources` on tank/canteen, check `Citizens.Health` vs. control citizen in chemical fire, assert `CombatUnits.GetRef(bnkT).CurrentHp == cuHp0`, and step `HospitalAndTrainingSystem` with a starved center + idle Militia.
4. **Directional RMB check in `verify_e2e_ui_input.gd:208-218`** — order Soldiers west opposing `HomeEntity` `(0,0)` so `CommutingHome` cannot pass the displacement assertion.
5. **CI export & Python hygiene (`.github/workflows/ci.yml:172,189,311-316`)** — align `XDG_DATA_HOME`, assert `exported=1` on Linux CI, and add `actions/setup-python` or `python` fallback for Windows.

### Disclosed External Commercial Boundaries (`$0.00` Linux Environment Cannot Replace)
1. **Live / Commissioned OST:** Current 4-stem OST is deterministic NumPy DSP synthesis.
2. **Steamworks Partner AppID, Storefront & Live Cloud Sync:** Requires paid Steamworks registration, store capsules/trailer, Deck review, and `ISteamRemoteStorage` live test.
3. **Windows Authenticode & Apple Developer ID Notarization:** Requires CI runner execution and signing certificates.
4. **Physical Hardware GPU Sweeps:** Real Desktop GPU, Steam Deck RDNA2, and Apple M1 Metal frame-time/stutter profiling.
5. **Blind Human Playtesting & Native-Speaker Localization QA** across `en`, `pt_BR`, `es`, and `de`.

---

## 6. Clean Merge & Push Plan (Upon Explicit Approval)

`origin/main` advanced by 1 commit (`bffd689`: `.github/workflows/ci.yml`, `.github/workflows/codeql.yml`, `renovate.json`) after `studio-95-overhaul` branched from `89e0b9e`. When ready to publish:

```bash
# In /home/dev/.t3/worktrees/cold-crank/main
git fetch origin
git rebase origin/main   # Resolve .github/workflows/ci.yml keeping both Wave 6L checks & bffd689 pins/CodeQL/Renovate

# Re-run mandatory verification on the rebased tree
PATH="$HOME/.dotnet11:$PATH" bash tools/verify-m0a.sh
bash tools/build-gdextension-sniper.sh
godot --headless --path src/game --script res://scripts/verify_m4_headless.gd
godot --headless --path src/game --script res://scripts/verify_e2e_ui_input.gd
bash tools/package-steam-depot.sh --skip-build

# Fast-forward main and push only after explicit approval
git -C /home/dev/Projetos/jonathanperis/cold-crank merge --ff-only studio-95-overhaul
git -C /home/dev/Projetos/jonathanperis/cold-crank push origin main
```
