# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- `develop` + `main` branching workflow documented in `CONTRIBUTING.md`.
- GitHub Actions CI workflow (`.github/workflows/ci.yml`) running `ruff`, `pytest`, and package build checks.
- Dependabot configuration (`.github/dependabot.yml`) targeting `develop`.
- GitHub issue templates, pull request template, `CODE_OF_CONDUCT.md`, `SECURITY.md`, and `CHANGELOG.md`.
- `.pre-commit-config.yaml` and expanded unit tests for `serial_worker` and `actions`.
- Quick Scripts (macro) bar with 4 persistent slots, multi-line command execution, and non-blocking `#delay <ms>` support.

### Changed
- Consolidated packaging metadata (`AFCOM`) and tool configuration into `pyproject.toml` and removed `setup.py`.

### Removed
- Obsolete and duplicate files (`gitignore`, `Serial-Communication-GUI-Program.pyproject.user`, `src/icon.ico`, `img/icon.ico`, `src/Conversion_script.txt`, `ui/Convert_All.bat`).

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
