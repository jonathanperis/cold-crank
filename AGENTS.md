# Cold Crank — Workspace Agent Rules

## Asset Review & Approval Gate (Strict 1-by-1)

- Track all 49 assets in [`docs/assets/INDEX.md`](docs/assets/INDEX.md). Work on **one asset (`N`) at a time**.
- **Never** create, edit, copy, or generate concepts, meshes, or dossier folders for Asset `N+1` until the user gives explicit green light on Asset `N`.
- On explicit green light: update `docs/assets/INDEX.md` and `docs/assets/<asset_id>/README.md` to **Approved**, run `verify_m4_headless.gd`, prune unused files, commit (no AI attribution), and push before starting the next asset.

## Canonical Per-Asset Repo Dossier

Every reviewed asset lives durably under `docs/assets/<asset_id>/` (never only in chat or scratch folders):

- `01_concept_alone.jpg` — isolated 3/4 hero concept art on an arctic studio backdrop
- `02_concept_integrated.jpg` — in-world RTS courtyard/context concept art
- `03_turnaround_angles.jpg` — copy of `docs/concepts/assets/<asset_id>_turnaround.jpg`
- `04_real_render_3d.png` — real Godot 4.7.2 Metal 4.0 isolated turntable render (`1920×1080`, `4× MSAA + FXAA + 16× Aniso + debanding`)
- `README.md` — Name, Why It Exists, What It Does, exact simulation specs from C# catalogs, projection/bake metrics, and honest visual audit

## Hard Scope & Render Guardrails

- **Isolated single-asset renders only during asset review:** Use `tools/assets/render_asset_turntable.gd`. Do **not** run `capture_v6.gd` or full-world/in-game renders unless explicitly requested.
- **`$0.00` default asset spend:** Use Blender 5.3.0 + built-in `image-generator` (Option A multi-view projection). Never spend `fal.ai` or paid API credits, and never invoke `request_secret` / print `FAL_KEY`, without explicit upfront user approval after stating unit and total cost.
- **Keep legacy turnarounds untouched:** Never modify or delete `docs/concepts/assets/*` (`verify_m4_headless.gd` validates all 49 turnaround references).
- **Language & i18n:** All game text, asset dossiers, docs, and commits are written in **English** while keeping translation/i18n support intact.

## Technical, Hygiene & Git Invariants

- **Clean extracted textures & Godot UID cache:** Whenever replacing a `.glb` texture source, search `src/`, `tools/`, and `docs/` with `rg`, delete orphaned extracted textures + `.import` files in `src/game/assets/meshes/` (covering both `<stem>_{diffuse,normal,orm}*` and `<stem>_texture_*`), and remove `src/game/.godot/uid_cache.bin` plus matching `src/game/.godot/imported/<stem>*` caches before reimporting (confirm zero `Unrecognized UID` / `Can't find file` errors on subsequent scan).
- **Fix before presenting (zero deferrable nuances):** During the 360° visual audit, if *any* fixable visual gap vs. `01_concept_alone.jpg` / `03_turnaround_angles.jpg` appears (snow drift thickness, perspective flange/bezel clearance, dial readability, sheen, bore tint, weathering), fix it at the source and re-render **before** presenting the asset for review. Never present a known fixable gap as an `"Honest minor nuance"` waiting for the user to ask you to fix it.
- **Full-360° check before review:** Alongside `04_real_render_3d.png`, render a scratch `yaw=180` (`-X` flank) check via `render_asset_turntable.gd` into temp/scratch storage so hidden back-side projection artifacts never reach user review uninspected.
- **Portable scripts:** Never hardcode user-home, conversation-ID, or `.t3/` scratch paths in committed `tools/` scripts (use CLI args or `tempfile.gettempdir()`).
- **Mandatory Godot verification:** Always run `godot --headless --path src/game --script res://scripts/verify_m4_headless.gd` and confirm `M4_GODOT_VERIFY_OK` with zero missing-resource errors before committing.
- **Git commits:** Never commit or push unapproved work. Stage deletions explicitly with `git add -A -- <paths>` (never rely on shell globs for deleted files) and verify `git status --short` is empty after committing. Never add `Co-authored-by`, `"Generated with ..."`, or agent session link trailers.

## 3D Production Runbook

For any asset build, Option A 5-view texture projection, turntable audit, or approval commit, activate the workspace skill [`studio-hero-asset-pipeline`](.agents/skills/studio-hero-asset-pipeline/SKILL.md).
