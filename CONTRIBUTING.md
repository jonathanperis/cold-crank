# Contributing to Cold Crank

Thanks for contributing! Cold Crank uses a split license model (see [`LICENSE`](LICENSE) and [`LICENSE-ASSETS`](LICENSE-ASSETS)).

## Contributor License Agreement (CLA)

By submitting a pull request, patch, issue attachment, or other contribution to this repository, you confirm that:

1. You own the rights to your contribution (or have full permission from the copyright holder to submit it).
2. For **Core Engine Source Code** (under `MIT OR Apache-2.0`), you grant Jonathan Peris and recipients a perpetual, worldwide, non-exclusive, royalty-free, irrevocable license under MIT and Apache-2.0 to use, modify, distribute, and sublicense the contribution (including in commercial Steam releases).
3. For **Game Assets, Docs, and `tools/assets/`** (under `LICENSE-ASSETS`), you grant Jonathan Peris a perpetual, worldwide, non-exclusive, sublicensable, royalty-free, irrevocable license to use, modify, distribute, and incorporate your contribution into Cold Crank and its commercial releases, while retaining your underlying copyright.

## Development Workflow

- Verify C# deterministic parity: `bash tools/verify-m0a.sh`
- Build native GDExtension (host / SteamOS sniper `GLIBC <= 2.31`): `bash tools/build-gdextension.sh` · `bash tools/build-gdextension-sniper.sh`
- Run Godot headless gates (11 gates): `godot --headless --path src/game --script res://scripts/verify_m0b_headless.gd` (through `verify_m9_headless.gd` and `verify_e2e_ui_input.gd`)
- Stage depot: `bash tools/package-steam-depot.sh --skip-build`
- Keep `docs/concepts/assets/*` untouched (legacy turnaround sheets validated by `verify_m4_headless.gd`).
