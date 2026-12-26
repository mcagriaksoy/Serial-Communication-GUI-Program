# Contributing to AFCOM

Thank you for your interest in contributing to **AFCOM** (Serial Communication GUI Program)!

## Branching Strategy

This repository follows a **`main` + `develop`** workflow:

- `main`: Always reflects the latest stable release. Changes only enter `main` via a release PR from `develop`.
- `develop`: Active integration branch for upcoming releases. All feature and bug-fix PRs should target `develop`.
- Topic branches: Create short-lived branches from `develop`, e.g. `feat/hex-view`, `fix/baudrate-reset`, `docs/readme`.

## Development Setup

```bash
git clone https://github.com/mcagriaksoy/Serial-Communication-GUI-Program.git
cd Serial-Communication-GUI-Program
git checkout develop

python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt pytest ruff build
```

## Making Changes

1. Create a new branch from `develop`:
   ```bash
   git checkout -b feat/my-feature develop
   ```
2. Make your changes and run the local checks:
   ```bash
   ruff check src test
   pytest -q
   ```
3. Commit with a clear message (e.g. `feat: add XYZ`, `fix: handle empty port list`).
4. Push your branch and open a Pull Request targeting **`develop`**.

## Release Process (Maintainers)

1. Update `APP_VERSION` in `src/constants.py` and `CHANGELOG.md` on `develop`.
2. Open a Pull Request from `develop` to `main` and wait for CI to pass.
3. After merging into `main`, tag the release (must match `APP_VERSION`):
   ```bash
   git checkout main
   git pull origin main
   git tag -a v1.9.3 -m "Release v1.9.3"
   git push origin v1.9.3
   ```
   Pushing the tag triggers the GitHub Release (Windows portable + installer) and PyPI workflows automatically.

## Guidelines

- Follow the [Code of Conduct](CODE_OF_CONDUCT.md).
- Keep pull requests focused and small.
- Add or update unit tests in `test/` when changing core logic.
- Do not edit generated UI files directly without updating the source `.ui`/`.qrc` files and running `python ui/build_ui.py`.
