# Cold Crank

**Dieselpunk Arctic City Builder & Real-Time Strategy** — 100% original IP inspired by brutalist 1920s–1950s industrial engineering: riveted steel, heavy concrete, diesel logistics, deep snow, and black smoke.

> **Current Status:** Complete end-to-end vertical slice & hardened production architecture (`M0a → M9` + Studio Overhaul Waves 1–5):
> - **Simulation & Parity:** **`53/53` deterministic tests** passing byte-for-byte on **`dotnet == csharpc 0.2.1-alpha`** (LLVM 18 AOT, zero runtime Mono/.NET dependency, zero reflection; `M0a` `PARITY_HASH=0x4D9B97B9BB86F5D7`; `1,189,136` B native test runner).
> - **Godot Client (`4.7.2-stable`):** **`11/11` headless gates** (`m0b → m9` + real `push_input` UI/Input E2E gate), `6`-controller modular client (`main.gd` = `278` LOC), **`348.3 MB` VRAM** (`BC7/BC5` + Meshoptimizer LODs + shadow proxies), **`181` total draw calls** (`520,661` primitives, Vulkan Lavapipe), **`0` paused FFI uploads**, SteamOS sniper cross-link (`1,437,664` B / `1.37 MiB`, `GLIBC_2.28`, `relr=0`, `zmm=33 ymm=45`, `SONAME=[libcoldcrank.so]`).
> - **Assets & Audio (`$0.00` pipeline):** **`47` runtime `.glb` hero/modular meshes** (`478,117` tris; `49` documented studio dossiers in [`docs/assets/INDEX.md`](docs/assets/INDEX.md): `47` Approved + `2` Archived shader-replaced VFX), **`7`× `1024px` DXT5/RGTC_RG PBR detail maps**, **`32` deterministic `44.1 kHz` WAVs** (Butterworth-filtered mechanical foley, pause LPF, exact `8.000s` circular 4-stem adaptive industrial OST).
> - **UX, Accessibility & Packaging:** Live Title Screen with **3 modes** (*Expedition — First Whiteout*, *Skirmish — Frontier*, *Sandbox Metropolis*) + **3 difficulties** (*Standard / Harsh / Ironman*), 4-step onboarding checklist, Selected-Unit Command Dock, 3D HP/Ammo/Fuel unit pips, true 2-way Fog of War, **`570` keys × 4 locales** (`en`, `pt_BR`, `es`, `de`, incl. exported-PCK-safe `SimLocaleKeys` for `265` `SIM_*` keys), DejaVu Sans fallback font chain, Steam Deck / Gamepad bindings (`JOY_BUTTON_BACK` pause / layered `JOY_BUTTON_B` unwind), UI scale (`100%–150%`), display mode / VSync toggles, colorblind palette toggle, atomic CRC-verified `CCSV` v4 saves, dynamic `NativeLibrary.TryLoad` Steamworks bindings (zero Spacewar `480` fallback), and real Linux/SteamOS `--export-release` staging with GDPC v4 PCK exclusion verification and full third-party notices in [`docs/licenses/`](docs/licenses/).
>
> *Docs language note:* `docs/01`–`docs/12` are preserved historical PT-BR design baselines; `README.md`, `docs/13-technical-architecture-ecs.md`, `docs/assets/`, code, UI copy, and commits are canonical English.

---

## Core Pillars

1. **Infinite Procedural Frontier:** Continuous `64×64` chunk streaming across escalating Zone `0 → 1 → 2+` deposits and tactical ice ridges.
2. **Individual Citizen Logistics:** Every citizen is simulated individually (2×12h shifts, body temp, hunger, morale, hospital recovery, training, and real mortality). Drafting soldiers pulls real hands out of industry.
3. **Same-Map Combined-Arms RTS:** Infantry squads, snowplows, rubble tractors, half-tracks, medium tanks, self-propelled artillery, and 2D-rail armored trains share the exact same streets, cover, smoke, and fog of war.
4. **Total Structural Destruction:** Every structure degrades across 3 integrity bands (*Intact / Damaged / Critical*), leaks fuel when damaged, collapses into tactical rubble, and resolves via Blueprints (*Reconstruct / Cannibalize / Fortify*).

---

## Build & Verify (Linux / macOS / Windows)

```bash
# 1. Deterministic C# simulation parity (dotnet == csharpc 0.2.1-alpha, 53/53 tests)
bash tools/verify-m0a.sh

# 2. Native GDExtension shared library + C-ABI dlopen & ELF portability audit
bash tools/build-gdextension.sh

# 3. Godot 4.7.2-stable headless gates (M0b–M9 + real UI/Input E2E)
godot --headless --path src/game --import
for g in verify_m0b_headless.gd verify_m1_headless.gd verify_m2_headless.gd \
         verify_m3_headless.gd verify_m4_headless.gd verify_m5_headless.gd \
         verify_m6_headless.gd verify_m7_headless.gd verify_m8_headless.gd \
         verify_m9_headless.gd verify_e2e_ui_input.gd; do
  godot --headless --path src/game --script "res://scripts/$g"
done

# 4. Stage Steam depot (runs real --export-release when 4.7.2 Linux templates are installed)
bash tools/package-steam-depot.sh --skip-build
```

For Steam Linux Runtime 3.0 (`sniper`, `GLIBC <= 2.31`) verification notes, see [`tools/build-gdextension-sniper.sh`](tools/build-gdextension-sniper.sh).

### Known External Release Boundaries

The following items depend on external hardware, licensing, or commercial accounts outside this `$0.00` Linux build environment and are intentionally disclosed rather than simulated:
- **OST Instrumentation:** Current `44.1 kHz` 4-stem adaptive soundtrack is deterministically synthesized via NumPy Butterworth/additive DSP (no live recorded cello/brass session yet).
- **Steamworks SDK & Cloud I/O:** Dynamic `NativeLibrary.TryLoad` bindings for `libsteam_api` are wired cleanly with offline `user://` fallbacks; no commercial Steam AppID, depot upload, or live `ISteamRemoteStorage` Cloud test has been run yet (Spacewar `480` is rejected in `--release`).
- **Platform Binaries & Signing:** Linux/SteamOS (`linux-x64`, `GLIBC_2.28`, `relr=0`) is built and smoke-tested locally; `win-x64` PE clean-PATH checks and `osx-arm64` Apple Developer ID signing/notarization run on GitHub Actions CI runners when triggered.
- **GPU & Human Playtesting:** Visual/VRAM telemetry runs locally on Vulkan Lavapipe; native Apple M1 / Steam Deck RDNA2 frame-time sweeps and external human playtesting remain pre-launch tasks.

---

## Design & Architecture Documentation

| Document | Scope |
| :--- | :--- |
| [`docs/01-pillars-and-loop.md`](docs/01-pillars-and-loop.md) | Identity, pillars, core loop, and strategic tensions |
| [`docs/02-resources-and-buildings.md`](docs/02-resources-and-buildings.md) | Cold-climate diesel chemistry, unified pipelines, valves, and deposits |
| [`docs/03-destruction-and-combat.md`](docs/03-destruction-and-combat.md) | Same-map RTS combat, ruins, blueprints, and chemical fires |
| [`docs/04-citizens-and-workforce.md`](docs/04-citizens-and-workforce.md) | 2×12h shift routine, traits, thoughts, mortality, and growth |
| [`docs/05-building-tree.md`](docs/05-building-tree.md) | Tier 1–3 progression, dual factories, and road hierarchy |
| [`docs/06-rival-factions-and-units.md`](docs/06-rival-factions-and-units.md) | Nomads, Trench State, Rail Consortium, diplomacy, and unit roster |
| [`docs/07-climate-and-visibility.md`](docs/07-climate-and-visibility.md) | Thermal tiers, Cold Crank, procedural forecast, and 2-way FoW |
| [`docs/08-command-and-urban-combat.md`](docs/08-command-and-urban-combat.md) | Tactical pause, district policies, alarms, and integrity bands |
| [`docs/09-match-arc-and-foundation-matrix.md`](docs/09-match-arc-and-foundation-matrix.md) | Minute-0 First Whiteout arc, victory/defeat, and invariants |
| [`docs/10-art-direction-and-camera.md`](docs/10-art-direction-and-camera.md) | Art direction, Option A 5-view pipeline, camera, and palettes |
| [`docs/11-ux-controls-and-hud.md`](docs/11-ux-controls-and-hud.md) | Brutalist HUD layout, hybrid controls, Steam Deck, and F1–F5 overlays |
| [`docs/12-audio-and-soundscape.md`](docs/12-audio-and-soundscape.md) | 44.1 kHz mechanical foley, 3D voices, pause LPF, and 4-stem OST |
| [`docs/13-technical-architecture-ecs.md`](docs/13-technical-architecture-ecs.md) | `csharpc` LLVM 18 AOT ECS, C-ABI bridge, v4 saves, and CI matrix |

---

## License

Cold Crank uses a split license model (see [`LICENSE`](LICENSE) and [`CONTRIBUTING.md`](CONTRIBUTING.md)):
- **Core engine source code:** Dual-licensed under [`MIT`](LICENSE-MIT) OR [`Apache-2.0`](LICENSE-APACHE) (at your option).
- **Game assets, `tools/assets/` pipeline, audio, concept art, dossiers, and design lore:** Proprietary / **All Rights Reserved** with explicit permission for non-commercial modding, Steam Workshop, and streaming/content creation. See [`LICENSE-ASSETS`](LICENSE-ASSETS).
- **Third-party notices:** Barlow Condensed (`src/game/assets/fonts/OFL.txt`), DejaVu Sans (`src/game/assets/fonts/DejaVu-LICENSE.txt`), and engine/runtime/compiler notices in [`docs/licenses/`](docs/licenses/) (`GODOT-LICENSE.txt`, `csharpc-THIRD-PARTY-NOTICES.md`, `dotnet-runtime-LICENSE.TXT`, `dotnet-runtime-THIRD-PARTY-NOTICES.TXT`, `roslyn-LICENSE.TXT`).
