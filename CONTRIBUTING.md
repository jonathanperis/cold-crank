# Contributing to Cold Crank

Thanks for contributing! Cold Crank is proprietary (**All Rights Reserved**, with modding and content-creation permissions — see [`LICENSE`](LICENSE)).

## Contributor License Agreement (CLA)

By submitting a pull request, patch, issue attachment, or other contribution to this repository, you confirm that:

1. You own the rights to your contribution (or have full permission from the copyright holder to submit it).
2. You grant Jonathan Peris a perpetual, worldwide, non-exclusive, sublicensable, royalty-free, irrevocable license to use, modify, distribute, and incorporate your contribution into Cold Crank and its commercial releases, while retaining your underlying copyright.

## Development Workflow

- Verify C# deterministic parity: `bash tools/verify-m0a.sh`
- Build native GDExtension (host / SteamOS sniper `GLIBC <= 2.31`): `bash tools/build-gdextension.sh` · `bash tools/build-gdextension-sniper.sh`
- Run Godot headless gates (11 gates): `godot --headless --path src/game --script res://scripts/verify_m0b_headless.gd` (through `verify_m9_headless.gd` and `verify_e2e_ui_input.gd`)
- Stage depot: `bash tools/package-steam-depot.sh --skip-build`
- Keep `docs/concepts/assets/*` untouched (legacy turnaround sheets validated by `verify_m4_headless.gd`).
