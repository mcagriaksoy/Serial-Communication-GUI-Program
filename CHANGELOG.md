# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Import and export Quick Scripts, Flow steps and the repeat setting as a JSON backup.
- Press `Ctrl+1` through `Ctrl+4` to run one of the first four Quick Scripts or edit an empty slot.
- Optional **Preferences** setting to append received serial data to a log file while connected.
- Linux `.desktop` entry (`afcom.desktop`) and README installation snippet for proper taskbar icon and app name.

## [1.9.3] - 2026-12-27

### Added
- `develop` + `main` branching workflow documented in `CONTRIBUTING.md`.
- GitHub Actions CI workflow (`.github/workflows/ci.yml`) running `ruff`, `pytest`, and package build checks.
- Dependabot configuration (`.github/dependabot.yml`) targeting `develop`.
- GitHub issue templates, pull request template, `CODE_OF_CONDUCT.md`, `SECURITY.md`, and `CHANGELOG.md`.
- `.pre-commit-config.yaml` and expanded unit tests for `serial_worker`, `actions`, and `macros`.
- Quick Scripts (macro) bar with dynamic `+` slot creation, multi-line command execution, and non-blocking `#delay <ms>` support (capped at 60 s).
- Drag-and-drop **Sequence Builder (`▶ Flow`)** with `Delay`, `Send text`, `Clear terminal`, and optional repeat loop.
- Expanded `PreferencesDialog` (terminal theme, max lines, auto-scroll, line wrap, encoding, timestamp format, remember port/baud, local echo, restore defaults).
- Independent terminal light/dark theme toggle (`☀` / `☾`) in the terminal header.

### Changed
- Consolidated packaging metadata (`AFCOM`) and tool configuration into `pyproject.toml` and removed `setup.py`.
- Replaced AFCOM logo (`img/icon.png`, `ui/icon.ico`) with the new **AF** icon and refreshed `README.md` + screenshots.
- Fixed Light theme terminal palette (`#ffffff` / `#1e1e1e`), blurry About icon, duplicate Help title, and added Turkish Help content.
- Hardened `check_for_updates` (size limit, schema validation, HTML escaping), added `SerialReader` chunk batching, and preferred venv Python in `ui_loader`.
- Silenced harmless Linux XDG Desktop Portal warning when running from source.

### Removed
- Obsolete and duplicate files (`gitignore`, `Serial-Communication-GUI-Program.pyproject.user`, `Serial-Communication-GUI-Program.pyproject`, `.prettierrc`, `src/icon.ico`, `img/icon.ico`, `src/Conversion_script.txt`, `ui/Convert_All.bat`, `ui/config.ui`, `ui/resource/play.svg`, and tracked `src/settings.json`).

## [1.9.2] - 2026-12-02

### Changed
- Updated UI theme, ANSI handling, translations, main window actions, and screenshots.
- Expanded unit tests in `test/test_main.py`.

## [1.9.1] - 2026-10-30

### Changed
- Refreshed `README.md` and application screenshots.

## [1.9.0] - 2026-10-18

### Added
- Modernized GNOME/Adwaita-inspired UI and modularized `src/` codebase.
- Automated GitHub Release (Windows portable + Inno Setup installer) and PyPI Trusted Publishing workflows.
