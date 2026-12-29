# AFCOM Client

<p align="center">
  <img src="img/icon.png" width="120" alt="AFCOM Client logo">
</p>

<h3 align="center">A fast, cross-platform serial (COM port) terminal for Windows, Linux and macOS.</h3>

<p align="center">
  <a href="https://github.com/mcagriaksoy/Serial-Communication-GUI-Program/releases/latest">
    <img src="https://img.shields.io/github/v/release/mcagriaksoy/Serial-Communication-GUI-Program?sort=semver&color=2f81f7&label=release" alt="Latest release">
  </a>
  <a href="https://pypi.org/project/AFCOM/">
    <img src="https://img.shields.io/pypi/v/AFCOM?color=2f81f7&label=PyPI" alt="PyPI version">
  </a>
  <a href="#license">
    <img src="https://img.shields.io/badge/license-GPL--3.0-2f81f7" alt="GPL-3.0 license">
  </a>
  <a href="https://github.com/mcagriaksoy/Serial-Communication-GUI-Program/actions/workflows/ci.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/mcagriaksoy/Serial-Communication-GUI-Program/ci.yml?branch=develop&label=CI" alt="CI status">
  </a>
  <a href="https://github.com/mcagriaksoy/Serial-Communication-GUI-Program/actions/workflows/release.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/mcagriaksoy/Serial-Communication-GUI-Program/release.yml?label=release%20build" alt="Release build status">
  </a>
  <a href="https://github.com/mcagriaksoy/Serial-Communication-GUI-Program/issues">
    <img src="https://img.shields.io/github/issues/mcagriaksoy/Serial-Communication-GUI-Program" alt="Issues">
  </a>
</p>

<p align="center">
  <a href="https://github.com/mcagriaksoy/Serial-Communication-GUI-Program/releases/latest">
    <img src="https://img.shields.io/badge/Download-Windows_installer-2f81f7?style=for-the-badge&logo=windows" alt="Download for Windows">
  </a>
  <a href="https://pypi.org/project/AFCOM/">
    <img src="https://img.shields.io/badge/Install_from-PyPI-2f81f7?style=for-the-badge&logo=pypi&logoColor=white" alt="Install from PyPI">
  </a>
</p>

![AFCOM Client main window](img/screenshot-dark.png)

**AFCOM** is a desktop serial communication client for talking to
microcontrollers, sensors, modems, development boards and any other device that
exposes a serial interface. Scan ports, configure every common line setting,
watch incoming data with ANSI colours, and send commands — all from a clean
native Qt interface.

> Formerly known as **Serial Communication GUI Program**.

## Highlights

- **Cross-platform** — Windows, Linux and macOS; automatic COM/tty port discovery.
- **Complete serial configuration** — baud rate, data bits, parity, stop bits, flow control, timeout and line ending.
- **Real terminal** — scrollable output with ANSI colour support and optional timestamps.
- **Live statistics** — RX/TX byte counters and connected-device details.
- **Comfortable sending** — Enter to send (including empty line endings), auto-clear on send, `↑`/`↓` command history and clickable suggestion chips.
- **Save your logs** — write terminal output to a text file at any time.
- **Make it yours** — dark/light themes, English/Turkish UI, terminal font and size.
- **Distraction-free mode** — Basic View hides the configuration panel.
- **Quick Scripts & drag-and-drop Flow** — one-click reusable scripts with multi-line commands, non-blocking `#delay <ms>`, and a visual Sequence Builder (`▶ Flow`) to chain scripts, delays, custom sends and terminal clears (with optional repeat loop).
- **Independent terminal theme** — toggle the terminal between light and dark directly from the header (`☀` / `☾`), regardless of the app theme.
- **No telemetry, no account, no cloud** — everything runs locally.

## Screenshots

| Dark theme | Light theme |
| --- | --- |
| ![AFCOM dark theme](img/screenshot-dark.png) | ![AFCOM light theme](img/screenshot-light.png) |

| Preferences | Basic View |
| --- | --- |
| ![AFCOM preferences](img/screenshot-preferences.png) | ![AFCOM basic view](img/screenshot-basic-view.png) |

<p align="center">
  <img src="img/screenshot-turkish.png" alt="AFCOM Turkish interface" width="820">
  <br>
  <em>English and Turkish interfaces are included.</em>
</p>

## Quick Scripts & Flow (Sequence Builder)

Unlike basic serial terminals that only send one manual line at a time, **AFCOM**
includes reusable **Quick Scripts** and a drag-and-drop **Flow / Sequence Builder**
right above the send box — ideal for board bring-up, AT command sequences, sensor
polling, and repeatable hardware tests.

### Quick Scripts (one-click macros)

- **Left-click** a filled script button (e.g. `Status`, `Reset`) to send it immediately using the active line ending and encoding.
- **Left-click** an empty dashed slot (or **`+`**) to create a new script — add as many slots as you need.
- **Right-click** any slot to **Run**, **Edit…**, **Clear**, or **Delete slot**.
- All scripts are saved automatically in your user `settings.json`.

Scripts support **multiple lines**, `# comment` lines, and **non-blocking delays** (`#delay <ms>`, up to 60 seconds):

```text
# Reboot module and check readiness
AT+RST
#delay 1000
AT+STATUS?
#delay 250
AT+TELEMETRY=ON
```

### Flow / Sequence Builder (`▶ Flow`)

Click **`▶ Flow`** (aligned directly above **`Send`**) to chain scripts and
built-in actions like puzzle blocks:

<p align="center">
  <img src="img/screenshot-sequence.png" alt="AFCOM Sequence Builder (Flow)" width="680">
</p>

- **Available Blocks** — pick any of your saved Quick Scripts, plus built-in blocks:
  - **Delay (`ms`)** — non-blocking pause (up to `60 000 ms`)
  - **Send text** — inline custom command without creating a script slot
  - **Clear terminal** — clears the screen between test cycles
- **Drag to reorder** — arrange steps freely by dragging them inside the sequence list. Double-click a **Delay** or **Send** step to edit it.
- **Repeat (loop)** — optionally loop the entire sequence continuously until you click **■ Stop** or disconnect.
- **Export JSON** — save all Quick Scripts, the current step order and the repeat setting to one file.
- **Import JSON** — load a backup into the editor. **Save** applies it, **Close** discards unsaved
  changes, and **Run** saves and starts the Flow. Importing alone sends nothing to the port.
- **Safe execution** — runs asynchronously on Qt timers so the UI never freezes, and stops automatically if the serial port disconnects.

## Install

### Windows (recommended)

Download the latest build from
[**GitHub Releases**](https://github.com/mcagriaksoy/Serial-Communication-GUI-Program/releases/latest):

| File | Description |
| --- | --- |
| `AFCOM_Client_v1.x.x_win64_setup.exe` | Per-user installer — Start Menu shortcut, optional desktop shortcut, clean uninstall |
| `AFCOM_v1.x.x_portable_win64.exe` | Portable single-file executable — no installation required |

The installer does **not** require administrator rights. Windows 10 or newer is
recommended; Windows 11 is fully supported.

### PyPI (Windows, Linux and macOS)

```bash
pip install afcom
afcom
```

`AFCOM` is a pure-Python package. On Linux you may need the system Qt/Tk
libraries that ship with your distribution; PySide6 wheels bundle Qt itself.

### Run from source

Requirements: **Python 3.9+**, `pip`.

The easiest way is to use the bundled launcher scripts (they create `.venv/`
and install dependencies automatically):

```bash
git clone https://github.com/mcagriaksoy/Serial-Communication-GUI-Program.git
cd Serial-Communication-GUI-Program

# Linux / macOS
./run.sh

# Windows
run.bat
```

Or run manually inside a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

On Linux, if the application cannot create a window, install the usual Qt/X11
runtime packages for your distribution (for example `libxcb-cursor0` on recent
Debian/Ubuntu releases).

### Linux desktop entry (optional)

The repository ships `afcom.desktop` so GNOME/KDE docks and launchers show the
AFCOM name and icon. For the current user:

```bash
mkdir -p ~/.local/share/applications ~/.local/share/icons/hicolor/512x512/apps
cp afcom.desktop ~/.local/share/applications/
cp img/icon.png ~/.local/share/icons/hicolor/512x512/apps/afcom.png
update-desktop-database ~/.local/share/applications 2>/dev/null || true
```

`Exec=afcom` assumes the `afcom` command from `pip install afcom` (or
`pip install -e .`) is on your `PATH`. When running from a source checkout,
edit `Exec=` in `~/.local/share/applications/afcom.desktop` to use `/path/to/run.sh`
instead. Remove both files to uninstall the entry.

## Quick start

1. Connect your device and click **⟳ Scan ports**.
2. Select the port and match the serial settings to your device.
3. Click **Connect**. The status dot turns green when the port is open.
4. Type a command in the send box and press **Enter** (or click **Send**).
5. Incoming data appears in the terminal. Use **File → Save As…** to keep a log.

### Serial settings

| Setting | Options / notes |
| --- | --- |
| Baud rate | 110 … 921600 (115200 is selected by default) |
| Data bits | 5, 6, 7, 8 |
| Parity | None, Even, Odd, Mark, Space |
| Stop bits | 1, 1.5, 2 |
| Flow control | None, XON/XOFF, RTS/CTS, DSR/DTR |
| Timeout | 0.1 – 5 seconds |
| Line ending | None, LF, CR, CRLF (appended when sending) |

If you are unsure about your device's settings, start with **115200 8-N-1, no
flow control** — the most common configuration for development boards.

### Keyboard shortcuts

| Shortcut | Action |
| --- | --- |
| `Enter` in the send box | Send the current data (or line ending if empty) |
| `↑` / `↓` in the send box | Navigate previously sent commands |
| `Ctrl+Enter` | Send (from the Send button shortcut) |
| `Ctrl+A` | Select all terminal text |
| `Ctrl+C` | Copy selected terminal text |

## Using the terminal

- **ANSI colours** are rendered, so coloured firmware logs remain readable.
- **Timestamps** can be enabled in **Settings → Preferences** to prefix received lines.
- **Clear** empties the on-screen terminal; **Edit → Clear Buffers** also clears the send box.
- **Connection → Reset Terminal** clears both buffers and resets the RX/TX counters.
- **View → Basic View** hides the side panel for a wider terminal.
- **Help → Check for Updates** compares your version with the latest GitHub tag.
- **Help → Legal** shows license and third-party library notices.
- Preferences are stored per user:
  - Windows: `%APPDATA%\AFCOM\settings.json`
  - macOS: `~/Library/Application Support/AFCOM/settings.json`
  - Linux: `~/.config/afcom/settings.json`

## Troubleshooting

**No ports are listed.** Reconnect the device, install its USB-serial driver
(CH340, CP210x, FTDI, etc.) and click **Scan ports** again. On Linux, make sure
your user is in the `dialout` group:

```bash
sudo usermod -aG dialout "$USER"
# log out and back in, then reconnect the device
```

**The port is busy.** Close any other terminal application using the device.
Only one program can own a serial port at a time.

**Garbled or missing output.** The baud rate, data bits, parity or stop bits do
not match the device. Check the device documentation and reconnect.

**Connection drops unexpectedly.** Some adapters are sensitive to flow control.
Try **Flow: None**, a longer timeout, or a different USB cable/port.

**`pip install afcom` installs an old version.** Upgrade explicitly:

```bash
python -m pip install --upgrade afcom
```

## Development

New contributors are welcome! Here is everything you need to get started in a
few minutes.

### Branch workflow

- **`main`** — stable releases only (updated via release PR from `develop`).
- **`develop`** — active integration branch. Base all feature/fix branches here
  and open pull requests against **`develop`**.

```bash
git checkout develop
git checkout -b feat/your-feature
```

### Project structure

```text
main.py                  Application entry point
pyproject.toml           Packaging (AFCOM), pytest and ruff config
run.sh / run.bat         One-step local launchers (.venv bootstrap)
src/
  app.py                 QApplication bootstrap
  main_window.py         Main window controller
  serial_worker.py       Background serial reader (QThread)
  serial_ports.py        Cross-platform port discovery
  settings_store.py      JSON preferences
  settings_dialog.py     Preferences dialog
  theme.py               Adwaita-inspired light/dark palettes
  translations.py        English / Turkish strings
  actions.py             Menu actions (save, about, help, legal, updates)
  ansi.py                ANSI colour → HTML
  ui_loader.py           Loads / regenerates Qt Designer UI modules
  constants.py           Metadata, paths, version (single source of truth)
ui/
  *.ui                   Qt Designer layouts (source of truth)
  theme.qss              Central stylesheet template
  icon.ico               Application icon (bundled into resources_rc.py)
  build_ui.py            Regenerate the Python UI modules
test/                    Headless pytest unit tests
installer/afcom.iss      Inno Setup installer script
scripts/build_windows.py PyInstaller release build helper
```

The `ui/*.ui` files are the single source of truth. Edit them in Qt Designer
(or manually) and regenerate the Python modules with:

```bash
python ui/build_ui.py
```

At startup the application also regenerates any `.ui` file that is newer than
its generated `.py` equivalent, so you normally do not need to run this by hand.

### Checks & Tests

```bash
pip install -r requirements.txt pytest ruff build
ruff check src test     # syntax & basic error checks
pytest -q               # unit tests (headless, no hardware needed)
python -m build         # verify sdist/wheel build
```

Optional git hooks via `pre-commit`:

```bash
pip install pre-commit
pre-commit install
```

### Build a standalone executable

```bash
pip install -r requirements.txt pyinstaller
pyinstaller main.spec
```

For the versioned Windows release build:

```bash
python scripts/build_windows.py
# -> dist/AFCOM_v<version>_portable_win64.exe
```

On Windows, compile the installer with Inno Setup after the portable build:

```powershell
ISCC.exe /DVersion=1.x.x `
  /DSourceExe=dist\AFCOM_v1.x.x_portable_win64.exe `
  /DOutputDir=release-artifacts installer\afcom.iss
```

## Releasing

Releases are driven by version tags on `main`. The single source of truth is
`APP_VERSION` in [`src/constants.py`](src/constants.py), and it must match the
tag without the leading `v`.

```bash
# 1. Bump APP_VERSION and CHANGELOG.md on develop, then open a PR: develop -> main
# 2. After merging to main, tag the release commit and push the tag
git checkout main
git pull origin main
git tag -a v1.x.x -m "Release v1.x.x"
git push origin v1.x.x
```

Pushing a `v*` tag runs two GitHub Actions workflows:

- **[`release.yml`](.github/workflows/release.yml)** — verifies the tag, builds
  the Windows portable executable with PyInstaller and the per-user installer
  with Inno Setup, then publishes both to a GitHub Release.
- **[`publish-pypi.yml`](.github/workflows/publish-pypi.yml)** — builds the
  sdist/wheel and publishes **AFCOM** to PyPI with Trusted Publishing (OIDC).
  If the version already exists on PyPI, publishing is skipped safely.

Every released executable receives a signed **build-provenance attestation**:

```bash
gh attestation verify AFCOM_v1.x.x_portable_win64.exe \
  --repo mcagriaksoy/Serial-Communication-GUI-Program
```

## Compatibility

| Platform | Installer / executable | PyPI package | Source |
| --- | --- | --- | --- |
| Windows 10/11 (x64) | ✅ portable + installer | ✅ | ✅ |
| Linux (x64) | — | ✅ `pip install afcom` | ✅ |
| macOS (Intel/Apple Silicon) | — | ✅ `pip install afcom` | ✅ |

Serial hardware support depends on the operating system drivers. Common USB
adapters (CH340, CP210x, FTDI, PL2303) work through their standard drivers.

## Contributing

Contributions, bug reports and feature requests are welcome.

- Read [CONTRIBUTING.md](CONTRIBUTING.md) and our [Code of Conduct](CODE_OF_CONDUCT.md)
- Report bugs or suggest features via [GitHub Issues](https://github.com/mcagriaksoy/Serial-Communication-GUI-Program/issues)
- Security issues? See [SECURITY.md](SECURITY.md)
- Windows binary signing policy: [CODE_SIGNING.md](CODE_SIGNING.md)
- Track release history in [CHANGELOG.md](CHANGELOG.md)
- Target pull requests to **`develop`** and make sure `ruff check src test` and `pytest -q` pass

## License

Released under the [GNU General Public License v3.0](LICENSE) by
[@mcagriaksoy](https://github.com/mcagriaksoy).

AFCOM uses Qt for Python (PySide6), licensed under LGPLv3.

## Support the project

<a href="https://www.buymeacoffee.com/mcagriaksoy">
  <img src="https://img.shields.io/badge/-buy_me_a_coffee-gray?logo=buy-me-a-coffee" alt="Buy Me A Coffee">
</a>

---

<p align="center">Made for engineers, makers and anyone who still loves a good serial port.</p>
