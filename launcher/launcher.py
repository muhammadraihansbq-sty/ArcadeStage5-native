"""
AS5 PC Launcher - Initial D Edition
A light, pit-wall inspired launcher for Initial D Arcade Stage 5.
"""
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import tkinter.font as tkfont
try:
    import winreg
except ImportError:  # non-Windows dev/analysis runs
    winreg = None
from datetime import datetime, timezone
from pathlib import Path
from tkinter import filedialog, messagebox

if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
else:
    APP_DIR = Path(__file__).resolve().parent

APP_VERSION = "0.3.8.3"


def _cli_option(name):
    """Value of --name=value or --name value in this launch's arguments."""
    argv = sys.argv[1:]
    prefix = name + "="
    for index, arg in enumerate(argv):
        if arg == name:
            return argv[index + 1] if index + 1 < len(argv) else ""
        if arg.startswith(prefix):
            return arg[len(prefix):]
    return ""


CLI_ARGS = sys.argv[1:]
DATA_ARG = _cli_option("--data")
GAME_ARG = _cli_option("--game")
PREPARE_MODE = "--prepare" in CLI_ARGS
PLAY_MODE = "--play" in CLI_ARGS
NO_UPDATE_CHECK = "--no-update-check" in CLI_ARGS
RECOMPLAUNCHER = os.environ.get("RECOMPLAUNCHER") == "1"
UPDATES_DISABLED = RECOMPLAUNCHER or NO_UPDATE_CHECK
_DATA_PATH = DATA_ARG or os.environ.get("RECOMPLAUNCHER_DATA", "")
DATA_MODE = bool(_DATA_PATH)
DATA_DIR = (Path(_DATA_PATH) if DATA_MODE
            else Path(os.environ.get("LOCALAPPDATA", str(APP_DIR))) / "AS5Launcher")
try:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
except OSError:
    pass
CONFIG_PATH = DATA_DIR / "launcher_config.json"
UPDATE_REPO = "muhammadraihansbq-sty/ArcadeStage5-native"
UPDATE_API_URL = "https://api.github.com/repos/%s/releases/latest" % UPDATE_REPO
UPDATE_RELEASES_URL = "https://github.com/%s/releases" % UPDATE_REPO
UPDATE_LATEST_URL = "https://github.com/%s/releases/latest" % UPDATE_REPO
UPDATE_DIR = DATA_DIR / "update"
LOADER_PATH = APP_DIR / "loader.exe"
ICON_PATH = Path(getattr(sys, "_MEIPASS", str(APP_DIR))) / "icon.ico"
DEFAULT_PORT_DIR = DATA_DIR / "InitialD5"
BUILD_MARKER = ".as5-port.json"
WIN_W, WIN_H = 1060, 660


def _version_parts(value):
    """Extract a dotted numeric version such as 0.3.8 from a tag/name."""
    match = re.search(r"\d+(?:\.\d+)*", str(value or ""))
    if not match:
        return ()
    return tuple(int(part) for part in match.group(0).split("."))


def _version_text(value):
    parts = _version_parts(value)
    return ".".join(str(part) for part in parts) if parts else ""


def _is_newer_version(candidate, current=APP_VERSION):
    left = _version_parts(candidate)
    right = _version_parts(current)
    width = max(len(left), len(right))
    left += (0,) * (width - len(left))
    right += (0,) * (width - len(right))
    return left > right


def _update_request(url, accept="application/vnd.github+json"):
    return urllib.request.Request(url, headers={
        "User-Agent": "AS5Launcher/%s" % APP_VERSION,
        "Accept": accept,
    })


def _normalise_release_assets(assets):
    normalised = []
    for asset in assets or []:
        if not isinstance(asset, dict):
            continue
        url = asset.get("browser_download_url") or asset.get("url") or ""
        name = asset.get("name") or ""
        if url and name:
            normalised.append({
                "name": name,
                "url": url,
                "size": asset.get("size"),
                "digest": asset.get("digest") or "",
            })
    return normalised


def _select_update_asset(assets, version):
    """Prefer this release's portable Windows zip, then a legacy Setup exe."""
    version = _version_text(version)
    exact_zip = "AS5Launcher-Port-%s-Windows-x64.zip" % version if version else ""
    exact_setup = "AS5Launcher-Port-Setup-%s.exe" % version if version else ""

    def score(asset):
        name = str(asset.get("name", ""))
        lower = name.lower()
        if exact_zip and lower == exact_zip.lower():
            return 0
        if exact_setup and lower == exact_setup.lower():
            return 1
        if "as5launcher" in lower and lower.endswith(".zip"):
            return 2
        if "setup" in lower and lower.endswith(".exe"):
            return 3
        if "as5launcher" in lower and lower.endswith(".exe"):
            return 4
        if lower.endswith(".exe"):
            return 5
        return 99

    usable = [asset for asset in (assets or [])
              if score(asset) < 99
              and str(asset.get("url", "")).startswith("https://")]
    return min(usable, key=score) if usable else None


def _fetch_latest_release_from_web():
    """Fallback used when the GitHub REST API is unavailable/rate limited."""
    with urllib.request.urlopen(
            _update_request(UPDATE_LATEST_URL, accept="text/html"),
            timeout=20) as response:
        final_url = response.geturl()
    marker = "/releases/tag/"
    if marker not in final_url:
        return {"error": "no-release", "html_url": UPDATE_RELEASES_URL}
    tag = urllib.parse.unquote(
        final_url.rstrip("/").split(marker, 1)[1].split("/")[0])
    version = _version_text(tag)
    expanded_url = "https://github.com/%s/releases/expanded_assets/%s" % (
        UPDATE_REPO, urllib.parse.quote(tag, safe=""))
    with urllib.request.urlopen(
            _update_request(expanded_url, accept="text/html"),
            timeout=20) as response:
        page = response.read().decode("utf-8", "replace")
    assets = []
    for href_match in re.finditer(r'href="([^"]+)"', page):
        href = html.unescape(href_match.group(1))
        if "/releases/download/" not in href:
            continue
        name = urllib.parse.unquote(href.rstrip("/").rsplit("/", 1)[-1])
        assets.append({
            "name": name,
            "url": urllib.parse.urljoin("https://github.com", href),
            "size": None,
            "digest": "",
        })
    return {
        "tag_name": tag,
        "version": version,
        "name": version,
        "body": "",
        "html_url": "https://github.com/%s/releases/tag/%s" % (
            UPDATE_REPO, urllib.parse.quote(tag, safe="")),
        "assets": assets,
    }


def fetch_latest_release():
    """Return the latest GitHub release, or an error/no-release result."""
    try:
        with urllib.request.urlopen(_update_request(UPDATE_API_URL),
                                    timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return {"error": "no-release", "html_url": UPDATE_RELEASES_URL}
        if exc.code not in (403, 429):
            raise
        return _fetch_latest_release_from_web()
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return _fetch_latest_release_from_web()

    tag = str(payload.get("tag_name") or "")
    return {
        "tag_name": tag,
        "version": _version_text(payload.get("tag_name")),
        "name": payload.get("name") or tag,
        "body": payload.get("body") or "",
        "html_url": payload.get("html_url") or UPDATE_RELEASES_URL,
        "assets": _normalise_release_assets(payload.get("assets")),
    }


def download_update_asset(asset, destination, progress=None, cancelled=None):
    """Download an update asset, checking its published size/hash if present."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".part")
    expected_size = asset.get("size")
    try:
        expected_size = int(expected_size) if expected_size else None
    except (TypeError, ValueError):
        expected_size = None
    digest = hashlib.sha256()
    downloaded = 0
    total = expected_size or 0
    try:
        with urllib.request.urlopen(
                _update_request(asset["url"], accept="*/*"),
                timeout=60) as response, \
                temporary.open("wb") as output:
            header_total = response.headers.get("Content-Length")
            if header_total:
                try:
                    total = int(header_total)
                except ValueError:
                    pass
            if progress:
                progress(downloaded, total)
            while True:
                if cancelled is not None and cancelled.is_set():
                    raise InterruptedError("Update download cancelled")
                chunk = response.read(128 * 1024)
                if not chunk:
                    break
                output.write(chunk)
                digest.update(chunk)
                downloaded += len(chunk)
                if progress:
                    progress(downloaded, total)
        expected_digest = str(asset.get("digest") or "").strip()
        if expected_digest.lower().startswith("sha256:"):
            expected_digest = expected_digest.split(":", 1)[1].strip().upper()
            if expected_digest and digest.hexdigest().upper() != expected_digest:
                raise ValueError("Downloaded installer SHA-256 does not match the release")
        if expected_size and downloaded != expected_size:
            raise ValueError("Downloaded installer is incomplete")
        temporary.replace(destination)
    except Exception:
        try:
            if temporary.exists():
                temporary.unlink()
        except OSError:
            pass
        raise
    return destination


def _powershell_quote(value):
    return "'" + str(value).replace("'", "''") + "'"


def _resolve_linuxloader_dir():
    """Packaged layout first; fall back to the repo layout for dev runs."""
    for cand in (APP_DIR / "linuxloader", APP_DIR.parent / "linuxloader"):
        try:
            if (cand / "runtime" / "linuxloader.exe").exists():
                return cand
        except OSError:
            continue
    return APP_DIR / "linuxloader"


LINUXLOADER_DIR = _resolve_linuxloader_dir()
LINUXLOADER_PATH = LINUXLOADER_DIR / "runtime" / "linuxloader.exe"
INSTALL_LINUXLOADER_INI = LINUXLOADER_DIR / "linuxloader.ini"
INSTALL_CONTROLS_INI = LINUXLOADER_DIR / "controls.ini"
# With --data (or RECOMPLAUNCHER_DATA) everything the launcher writes lives in
# the one data folder, and the loader reads its INI and controls from there.
LINUXLOADER_INI = (DATA_DIR / "linuxloader.ini") if DATA_MODE else INSTALL_LINUXLOADER_INI
CONTROLS_INI = (DATA_DIR / "controls.ini") if DATA_MODE else INSTALL_CONTROLS_INI

# The loader reads linuxloader.ini key names case-sensitively (see
# ll-src/src/loader/config/config.c), so settings RecompLauncher edits use the
# names it really reads. Only display keys are renamed: their template values
# are the loader's own defaults, so nothing changes until a player picks one.
LOADER_KEY_NAMES = {
    "width": "WIDTH",
    "height": "HEIGHT",
    "fullscreen": "FULLSCREEN",
    "border_enabled": "BORDER_ENABLED",
    "display_index": "DISPLAY_INDEX",
    "white_border_percentage": "WHITE_BORDER_PERCENTAGE",
    "black_border_percentage": "BLACK_BORDER_PERCENTAGE",
    "keep_aspect_ratio": "KEEP_ASPECT_RATIO",
    "scaling_filter": "SCALING_FILTER",
    "hide_cursor": "HIDE_CURSOR",
    "fps_limiter_enabled": "FPS_LIMITER_ENABLED",
    "fps_target": "FPS_TARGET",
    "fps_overlay_enabled": "FPS_OVERLAY_ENABLED",
    "fps_overlay_position": "FPS_OVERLAY_POSITION",
}


def _seed_ini(target, template):
    """Copy a template INI, or add its missing keys, without losing values.

    The file may already exist because a setting was written first, so an
    existing file is merged: sections and keys it lacks are appended, and
    everything already in it stays as the player left it.
    """
    try:
        if not template.is_file():
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        wanted = template.read_text(
            encoding="utf-8-sig", errors="replace").splitlines()
        if not target.exists():
            target.write_text("\n".join(wanted) + "\n", encoding="utf-8")
            return
        lines = target.read_text(
            encoding="utf-8-sig", errors="replace").splitlines()

        def bounds(name):
            start = None
            for index, line in enumerate(lines):
                text = line.strip()
                if not (text.startswith("[") and text.endswith("]")):
                    continue
                if start is not None:
                    return start, index
                if text[1:-1].strip().lower() == name:
                    start = index
            return (start, len(lines)) if start is not None else None

        section = ""
        header = ""
        changed = False
        for line in wanted:
            text = line.strip()
            if text.startswith("[") and text.endswith("]"):
                section = text[1:-1].strip().lower()
                header = text
                continue
            if "=" not in text or text.startswith(("#", ";")):
                continue
            key = text.partition("=")[0].strip()
            found = bounds(section)
            if found is None:
                lines.extend(["", header or "[%s]" % section, line])
                changed = True
                continue
            start, end = found
            present = set()
            for entry in lines[start + 1:end]:
                if "=" in entry and not entry.strip().startswith(("#", ";")):
                    present.add(entry.partition("=")[0].strip().lower())
            if key.lower() in present:
                continue
            lines.insert(end, line)
            changed = True
        if changed:
            target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError:
        pass


def _normalise_loader_keys(path):
    """Rename the settings keys to the exact names the loader reads."""
    try:
        lines = Path(path).read_text(
            encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        return
    section = ""
    seen = set()
    for line in lines:
        text = line.strip()
        if text.startswith("[") and text.endswith("]"):
            section = text[1:-1].strip().lower()
        elif "=" in line and not text.startswith(("#", ";")):
            seen.add((section, line.partition("=")[0].strip()))
    changed = False
    section = ""
    for index, line in enumerate(lines):
        text = line.strip()
        if text.startswith("[") and text.endswith("]"):
            section = text[1:-1].strip().lower()
            continue
        if "=" not in line or text.startswith(("#", ";")):
            continue
        key, sep, value = line.partition("=")
        key = key.strip()
        wanted = LOADER_KEY_NAMES.get(key.lower())
        if not wanted or key == wanted:
            continue
        if (section, wanted) in seen:
            continue
        lines[index] = "%s %s %s" % (wanted, sep.strip(), value.strip())
        seen.add((section, wanted))
        changed = True
    if changed:
        try:
            Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
        except OSError:
            pass


def seed_data_files():
    """First-use copies of the loader files under the data folder."""
    if not DATA_MODE:
        return
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
    except OSError:
        return
    _seed_ini(LINUXLOADER_INI, INSTALL_LINUXLOADER_INI)
    _seed_ini(CONTROLS_INI, INSTALL_CONTROLS_INI)
    _normalise_loader_keys(LINUXLOADER_INI)


def ensure_gpu_preference():
    """Ask Windows to run the launcher/loader on the high-performance GPU.

    On hybrid (Intel + NVIDIA) laptops the loader otherwise falls back to the
    integrated GPU, which produces black strips/artifacts in ID5. This is a
    per-user setting, so it needs no administrator rights.
    """
    if os.name != "nt" or winreg is None:
        return
    paths = (
        LINUXLOADER_PATH,
        APP_DIR / "AS5Launcher.exe",
        Path(sys.executable),
    )
    try:
        with winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\DirectX\UserGpuPreferences",
                0, winreg.KEY_WRITE) as key:
            for path in paths:
                try:
                    resolved = str(Path(path).resolve())
                    if Path(resolved).exists():
                        winreg.SetValueEx(
                            key, resolved, 0, winreg.REG_SZ,
                            "GpuPreference=2;")
                except OSError:
                    continue
    except OSError:
        pass


SUPPORTED_SHA256 = {
    "id5.elf": ["5BEF53F3B9FD38E3B27D450866468301626515B17D01C77E3C720A42F33CB6AD"],
}
REQUIRED = ["id5.elf", "drive.elf", "picodaemon", "initialD.ini", "renderer.ini", "lib", "data"]
SRAM_SIZE = 0x40000

CARD_SIZE = 1354
CARD_MAGIC = 0x5210
CARD_MAGIC_OFFSET = 20
CARD_NAME_OFFSET = 180
CARD_NAME_BYTES = 12
CARD_RANK_OFFSET = 103
CARD_COUNT_OFFSET = 106
CARD_POINTS_OFFSET = 132
CAR_BASES = [196, 292, 388]
CAR_TUNE_OFFSET = 4
CARD_PATTERN = "InidCrd*.crd"
SAVE_BACKUP_DIR = "save-backup"
MAX_DPOINTS = 999999

# Race timer removal ("variant3"): multi-site patch on the port's id5.elf.
# Every site is display-only (RET the setter, or NOP the draw call) except the
# first, which freezes the time-left counter so the race never ends on time.
#  0x262665  29 fb -> 90x2   freeze the countdown counter (cRace::checkTimeLeft)
#  0x089778  53     -> c3     hide the timer label (setTopBar_DispTimeLeft)
#  0x089832  56     -> c3     hide the timer label (setTopBar_TimeLeft)
#  0x089DC1  e8..   -> 90x5   updateTimer: NOP setCounterDraw2 call (no number)
#  0x089DFB  e8..   -> 90x5   updateTimer: NOP setCounterDraw2_Color call
#  0x0358E2/0x035826/0x038228/0x036BE8  cAcro2DLeftBlock time setters (HUD)
#  0x07CD76/0x07CDF6  cAcroResult total-time setters (result screen)
#  0x07FDA2..0x08033A  cAcroResultTA time/diff setters (result screen)
#  0x0652F4..0x06616A  cAcroEventResult TA time setters (event result)
#  0x038396  55     -> c3     RET cAcro2DLeftBlock::tick (kills all HUD digits)
#  0x089384/0x08940E/0x089127  NOP setPatternListDraw2 (TIME LEFT label)
# The ten per-frame draw sites used by the older 62-site patch stay original
# and are only normalised, so ports built by launcher 0.3.5 and earlier are
# upgraded in place instead of being rejected as unknown.
TIMER_PATCHES = (
    (0x262665, bytes.fromhex("29 fb"), bytes.fromhex("90 90")),
    (0x089778, b"\x53", b"\xc3"),
    (0x089832, b"\x56", b"\xc3"),
    (0x089DC1, bytes.fromhex("e8 0a 89 fd ff"), b"\x90" * 5),
    (0x089DFB, bytes.fromhex("e8 0a 88 fd ff"), b"\x90" * 5),
    (0x0358E2, b"\x55", b"\xc3"),
    (0x035826, b"\x55", b"\xc3"),
    (0x038228, b"\x55", b"\xc3"),
    (0x036BE8, b"\x53", b"\xc3"),
    (0x07CD76, b"\x8b", b"\xc3"),
    (0x07CDF6, b"\x53", b"\xc3"),
    (0x07FDA2, b"\x53", b"\xc3"),
    (0x080102, b"\x55", b"\xc3"),
    (0x0803EA, b"\x83", b"\xc3"),
    (0x080416, b"\x83", b"\xc3"),
    (0x07F9D8, b"\x83", b"\xc3"),
    (0x080220, b"\x55", b"\xc3"),
    (0x07FDFE, b"\x55", b"\xc3"),
    (0x07F9B4, b"\x83", b"\xc3"),
    (0x07FC78, b"\x53", b"\xc3"),
    (0x07FC3A, b"\x53", b"\xc3"),
    (0x07FB38, b"\x53", b"\xc3"),
    (0x08033A, b"\x53", b"\xc3"),
    (0x0652F4, b"\x55", b"\xc3"),
    (0x06598E, b"\x55", b"\xc3"),
    (0x065396, b"\x83", b"\xc3"),
    (0x06616A, b"\x55", b"\xc3"),
    # RET cAcro2DLeftBlock::tick: one function kills every in-race digit.
    (0x038396, b"\x55", b"\xc3"),
    # TIME LEFT label patterns in TopBar::start x2 and TopBar::tick x1.
    (0x089384, bytes.fromhex("e8 cf 8d fd ff"), b"\x90" * 5),
    (0x08940E, bytes.fromhex("e8 45 8d fd ff"), b"\x90" * 5),
    (0x089127, bytes.fromhex("e8 2c 90 fd ff"), b"\x90" * 5),
    # 2DRightBlock setters, replay status, countdown digits.
    (0x035566, b"\x55", b"\xc3"),
    (0x035316, b"\x55", b"\xc3"),
    (0x07C7C9, bytes.fromhex("e8 02 5f fe ff"), b"\x90" * 5),
    (0x3D05BE, bytes.fromhex("e8 0d 21 c9 ff"), b"\x90" * 5),
    (0x3D05FC, bytes.fromhex("e8 cf 20 c9 ff"), b"\x90" * 5),
    (0x3D064F, bytes.fromhex("e8 7c 20 c9 ff"), b"\x90" * 5),
    (0x3D06A1, bytes.fromhex("e8 2a 20 c9 ff"), b"\x90" * 5),
    (0x3D076E, bytes.fromhex("e8 5d 1f c9 ff"), b"\x90" * 5),
    (0x3D07B0, bytes.fromhex("e8 1b 1f c9 ff"), b"\x90" * 5),
    (0x3D0807, bytes.fromhex("e8 c4 1e c9 ff"), b"\x90" * 5),
    (0x3D0861, bytes.fromhex("e8 6a 1e c9 ff"), b"\x90" * 5),
    (0x3D0FBD, bytes.fromhex("e8 0e 17 c9 ff"), b"\x90" * 5),
    (0x3D100D, bytes.fromhex("e8 be 16 c9 ff"), b"\x90" * 5),
    (0x3D6696, bytes.fromhex("e8 35 c0 c8 ff"), b"\x90" * 5),
    (0x3D69EC, bytes.fromhex("e8 df bc c8 ff"), b"\x90" * 5),
    (0x3D6A3F, bytes.fromhex("e8 8c bc c8 ff"), b"\x90" * 5),
    (0x3D6A99, bytes.fromhex("e8 32 bc c8 ff"), b"\x90" * 5),
    (0x4087F0, bytes.fromhex("e8 db 9e c5 ff"), b"\x90" * 5),
    (0x408A09, bytes.fromhex("e8 c2 9c c5 ff"), b"\x90" * 5),
    (0x408D74, bytes.fromhex("e8 57 99 c5 ff"), b"\x90" * 5),
    (0x408DC7, bytes.fromhex("e8 04 99 c5 ff"), b"\x90" * 5),
    (0x408E21, bytes.fromhex("e8 aa 98 c5 ff"), b"\x90" * 5),
    (0x408FB4, bytes.fromhex("e8 17 97 c5 ff"), b"\x90" * 5),
    (0x40900B, bytes.fromhex("e8 c0 96 c5 ff"), b"\x90" * 5),
    (0x409062, bytes.fromhex("e8 69 96 c5 ff"), b"\x90" * 5),
)
# Sites patched by the old 62-site layout only. They are restored to their
# original bytes before the final patch is applied.
LEGACY_TIMER_PATCHES = (
    (0x089463, bytes.fromhex("e8 68 92 fd ff"), b"\x90" * 5),
    (0x0894A1, bytes.fromhex("e8 64 91 fd ff"), b"\x90" * 5),
    (0x0384C4, bytes.fromhex("e8 07 a2 02 00"), b"\x90" * 5),
    (0x0385EC, bytes.fromhex("e8 df a0 02 00"), b"\x90" * 5),
    (0x0386FD, bytes.fromhex("e8 ce 9f 02 00"), b"\x90" * 5),
    (0x03889A, bytes.fromhex("e8 31 9e 02 00"), b"\x90" * 5),
    (0x0388FD, bytes.fromhex("e8 ce 9d 02 00"), b"\x90" * 5),
    (0x038954, bytes.fromhex("e8 77 9d 02 00"), b"\x90" * 5),
    (0x0389B9, bytes.fromhex("e8 12 9d 02 00"), b"\x90" * 5),
    (0x0389E1, bytes.fromhex("e8 ea 9c 02 00"), b"\x90" * 5),
)
# Mode select used to auto-advance before Enter could be pressed. The actual
# conditional jump is `jge 0x7f` at file offset 0x378BA3 (VA 0x83C0BA3).
# Replacing that 2-byte instruction keeps the following `xor ebx,ebx` intact.
MODESELECT_PATCH = (0x378BA3, bytes.fromhex("7d 7f"), bytes.fromhex("90 90"))
# Acceleration coefficient table: 16 floats at file offset 0x997B20
# (VA 0x89DFB20). cMoriCar::execMoriCar at 0x08178C2D uses it as the only
# per-car multiplier when adding throttle to longitudinal speed. Doubling the
# table doubles acceleration from a standstill without touching top speed.
ACCEL_PATCH = (
    0x997B20,
    bytes.fromhex("77be7f3f77be7f3f20636e3f39d6753f9a99793fa4707d3f"
                  "f6287c3fa4707d3faaf1623f9318643fa4707d3f"
                  "a4707d3fa4707d3fa4707d3f1da7843f2406813f"),
    bytes.fromhex("77beff3f77beff3f2063ee3f39d6f53f9a99f93fa470fd3f"
                  "f628fc3fa470fd3faaf1e23f9318e43fa470fd3f"
                  "a470fd3fa470fd3fa470fd3f1da7044024060140"),
)
FINAL_PATCHES = TIMER_PATCHES + (MODESELECT_PATCH, ACCEL_PATCH)
# 0.3.5/0.3.6 patched one byte too late: 7f 31 at 0x378BA4 became 90 90,
# turning `jge 7f` into `jge 90` and corrupting the instruction stream.
BAD_MODESELECT_OFFSET = 0x378BA4
BAD_MODESELECT_BYTES = bytes.fromhex("90 90")
BAD_MODESELECT_ORIG = bytes.fromhex("7f 31")
TIMER_PATCHED_SHA256 = "F5DD6283C37E70FF802DB70D9C909B948174CF19A615BD583DB700E57F6D09E1"
TIMER_OLD_OFFSET = 0x4CB8CE
TIMER_OLD_ORIG = bytes.fromhex("8b 44 24 04 8b 50 4c 31 c0 85 d2 74 08 31 c0 83 fa 01 0f 94 c0 c3")
TIMER_OLD_PATCH = bytes.fromhex("b8 01 00 00 00 c3")


# ---------------------------------------------------------------------------
# Palette / type - calm slate surfaces with muted rose and sand accents.
# ---------------------------------------------------------------------------
BG = "#0d1927"
RAIL_BG = "#111f30"
CARD_BG = "#152538"
CARD_HI = "#1b3046"
LINE = "#29425d"
LINE_SOFT = "#203650"
TEXT = "#e7eef6"
TEXT_DIM = "#a9bdd1"
TEXT_MUTED = "#8ba0b6"
BLUE = "#63a4dc"
BLUE_DEEP = "#8abde9"
BLUE_SOFT = "#3a5d80"
RED = "#e08a82"
RED_DEEP = "#f2b0a9"
RED_GLOW = "#dd837b"
# In-progress accents share the blue family; success is green, errors red.
GOLD = BLUE
GOLD_DIM = "#7fa3c2"
GREEN = "#6cc79e"
INK = "#2f6fa8"

FONT_UI = "Segoe UI"
FONT_DISPLAY = "Segoe UI Semibold"
FONT_TITLE = "Bahnschrift SemiBold"
FONT_MONO = "Consolas"
FONT_JP = "Yu Gothic UI"

DEFAULT_KEYS = {
    "Steer left": "Left", "Steer right": "Right", "Accelerate": "Up",
    "Brake": "Down", "Shift up": "u", "Shift down": "d", "Start": "Return",
    "Coin": "c", "Service": "BackSpace", "View": "v", "Music": "m",
}


def _first_existing(*paths):
    for p in paths:
        try:
            if p.exists():
                return p
        except OSError:
            continue
    return None


def load_config():
    cfg = {"game_dir": "", "source_dir": "",
           "keys": dict(DEFAULT_KEYS), "extra_hashes": {},
           "controls_schema": 0, "update_notify": True}
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            cfg.update(data)
    except (OSError, ValueError):
        pass
    if not isinstance(cfg.get("keys"), dict):
        cfg["keys"] = dict(DEFAULT_KEYS)
    if not isinstance(cfg.get("extra_hashes"), dict):
        cfg["extra_hashes"] = {}
    cfg["update_notify"] = bool(cfg.get("update_notify", True))
    return cfg


def save_config(cfg):
    try:
        CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    except OSError:
        pass


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def known_id5_hashes(cfg):
    """SHA-256 values accepted for id5.elf, including user-registered ones."""
    known = {h.upper() for h in SUPPORTED_SHA256["id5.elf"]}
    known |= {h.upper() for h in cfg.get("extra_hashes", {}).get("id5.elf", [])}
    return known


def _patch_site_table():
    """All known patch sites as offset -> (original, accepted patched bytes).

    Offsets shared by the current and legacy layouts agree on the original
    bytes but may accept different patched bytes. This lets the launcher
    recognise, upgrade, and re-patch any image it produced before.
    """
    table = {}
    for offset, orig, patch in (TIMER_PATCHES + LEGACY_TIMER_PATCHES
                                + (MODESELECT_PATCH, ACCEL_PATCH)):
        entry = table.get(offset)
        if entry is None:
            table[offset] = [orig, [patch]]
        else:
            if entry[0] != orig:
                raise AssertionError("Patch sites disagree at 0x%X" % offset)
            if patch not in entry[1]:
                entry[1].append(patch)
    return {off: (orig, tuple(patches)) for off, (orig, patches) in table.items()}


_PATCH_SITE_TABLE = _patch_site_table()


def _normalize_bad_modeselect(data):
    """Undo the off-by-one mode-select patch shipped before 0.3.8.

    Returns True when bytes were restored. The bad patch left `7d 90 90 db`
    where the dump has `7d 7f 31 db`; only that exact shape is touched.
    """
    off = BAD_MODESELECT_OFFSET
    if (len(data) >= off + 7 and data[off:off + 2] == BAD_MODESELECT_BYTES
            and data[off - 1] == 0x7D and data[off + 2] == 0xDB):
        data[off:off + 2] = BAD_MODESELECT_ORIG
        return True
    return False


def classify_id5_elf(path, known):
    """Return (state, sha256) for an id5.elf image.

    "source" means the file still matches a supported dump byte-for-byte.
    "patched" means the final timer + mode-select patch is applied.
    "partial" means a recognised older/partial patch; the launcher completes
    it on launch. None means the file is not recognised or a site is damaged.
    """
    try:
        data = Path(path).read_bytes()
    except OSError:
        return None, ""
    digest = hashlib.sha256(data).hexdigest().upper()
    if digest in known:
        return "source", digest

    # Normalise every known patch site back to its original bytes. A file is
    # recognised only when each site is exactly original or one of the patched
    # variants and the normalised image hashes to a supported dump.
    normalized = bytearray(data)
    touched = _normalize_bad_modeselect(normalized)
    for offset, (orig, patches) in _PATCH_SITE_TABLE.items():
        current = bytes(normalized[offset:offset + len(orig)])
        if current == orig:
            continue
        if current in patches:
            normalized[offset:offset + len(orig)] = orig
            touched = True
        else:
            return None, digest

    end_old = TIMER_OLD_OFFSET + len(TIMER_OLD_PATCH)
    if len(normalized) >= end_old:
        current = bytes(normalized[TIMER_OLD_OFFSET:end_old])
        if current == TIMER_OLD_PATCH:
            normalized[TIMER_OLD_OFFSET:end_old] = TIMER_OLD_ORIG[:len(TIMER_OLD_PATCH)]
            touched = True

    if touched and hashlib.sha256(normalized).hexdigest().upper() in known:
        final = all(data[offset:offset + len(patch)] == patch
                    for offset, orig, patch in FINAL_PATCHES)
        return ("patched" if final else "partial"), digest
    return None, digest


def apply_timer_patch(path):
    """Normalise a supported id5.elf, apply the final patch, return its hash."""
    path = Path(path)
    data = bytearray(path.read_bytes())

    # Fix the off-by-one mode-select patch from older launchers first.
    _normalize_bad_modeselect(data)

    # Revert legacy single-function patch if present.
    end_old = TIMER_OLD_OFFSET + len(TIMER_OLD_PATCH)
    if len(data) >= end_old and data[TIMER_OLD_OFFSET:end_old] == TIMER_OLD_PATCH:
        data[TIMER_OLD_OFFSET:end_old] = TIMER_OLD_ORIG[:len(TIMER_OLD_PATCH)]

    # Normalise every recognised older/partial site back to the dump bytes, so
    # the result is deterministic no matter which previous patch produced it.
    for offset, (orig, patches) in _PATCH_SITE_TABLE.items():
        current = bytes(data[offset:offset + len(orig)])
        if current == orig:
            continue
        if current in patches:
            data[offset:offset + len(orig)] = orig
        else:
            raise ValueError("Unexpected bytes at patch offset 0x%X" % offset)

    # Apply the final timer + mode-select patches.
    for offset, orig, patch in FINAL_PATCHES:
        if data[offset:offset + len(patch)] == patch:
            continue
        if data[offset:offset + len(orig)] != orig:
            raise ValueError("Unexpected bytes at patch offset 0x%X" % offset)
        data[offset:offset + len(patch)] = patch

    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise
    return hashlib.sha256(data).hexdigest().upper()


def ensure_timer_patch(game_dir, cfg):
    """Apply or complete the display patch (timer + mode select)."""
    elf = Path(game_dir) / "id5.elf"
    known = known_id5_hashes(cfg)
    state, digest = classify_id5_elf(elf, known)
    try:
        with open(elf, "rb") as handle:
            handle.seek(TIMER_OLD_OFFSET)
            legacy = handle.read(len(TIMER_OLD_PATCH)) == TIMER_OLD_PATCH
    except OSError:
        legacy = False
    if state in ("source", "partial") or legacy:
        apply_timer_patch(elf)
        data = elf.read_bytes()
        for offset, orig, patch in FINAL_PATCHES:
            if data[offset:offset + len(patch)] != patch:
                raise ValueError("id5.elf did not keep the display patch")
        return hashlib.sha256(data).hexdigest().upper()
    if state == "patched":
        return digest
    raise ValueError("id5.elf is not a supported dump or its patch is damaged")


def find_dump_root(folder):
    """Accept either the dump root or its single parent folder."""
    base = Path(folder)
    if (base / "id5.elf").exists():
        return base
    try:
        for child in base.iterdir():
            try:
                if child.is_dir() and (child / "id5.elf").exists():
                    return child
            except OSError:
                continue
    except OSError:
        pass
    return base


def dump_dir_candidates():
    """Default places where the launcher looks for a game dump."""
    if DATA_MODE:
        return (DATA_DIR / "dump", APP_DIR / "dump")
    return (APP_DIR / "dump", DATA_DIR / "dump")


def default_dump_dir(create=False):
    """Return the preferred dump folder, optionally creating it."""
    for cand in dump_dir_candidates():
        try:
            if cand.is_dir():
                return cand
        except OSError:
            pass
    preferred = APP_DIR / "dump"
    if not create:
        return preferred
    for cand in (preferred, DATA_DIR / "dump"):
        try:
            cand.mkdir(parents=True, exist_ok=True)
            return cand
        except OSError:
            continue
    return preferred


def detect_source_dir(current=""):
    """Find the untouched game dump the user already owns."""
    if current:
        root = find_dump_root(current)
        if (root / "id5.elf").exists():
            return str(root)
    bases = ((APP_DIR, DATA_DIR) if DATA_MODE else
             (APP_DIR, DATA_DIR, APP_DIR.parent, APP_DIR.parent.parent,
              Path.cwd()))
    for base in bases:
        for name in ("dump", "original"):
            cand = base / name
            try:
                if not cand.is_dir():
                    continue
            except OSError:
                continue
            root = find_dump_root(cand)
            if (root / "id5.elf").exists():
                return str(root)
    return current


def detect_port_dir(current=""):
    """Find a previously built port, otherwise suggest LocalAppData."""
    if current and (Path(current) / "id5.elf").exists():
        return current
    candidates = (DEFAULT_PORT_DIR,) if DATA_MODE else (
        DEFAULT_PORT_DIR,
        APP_DIR / "InitialD5",
        APP_DIR.parent / "InitialD5",
    )
    for cand in candidates:
        try:
            if (cand / "id5.elf").exists():
                return str(cand)
        except OSError:
            continue
    return str(DEFAULT_PORT_DIR)


def human_size(num_bytes):
    value = float(max(0, num_bytes))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return ("%.1f %s" % (value, unit)) if unit != "B" else ("%d B" % value)
        value /= 1024.0


def same_path(a, b):
    try:
        return Path(a).resolve() == Path(b).resolve()
    except OSError:
        return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def is_within(child, parent):
    try:
        Path(child).resolve().relative_to(Path(parent).resolve())
        return True
    except (OSError, ValueError):
        return False


def scan_tree(root):
    """Return (files, total_bytes) without following links or junctions."""
    files = []
    total = 0
    root = Path(root)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not Path(dirpath, d).is_symlink()]
        for name in filenames:
            path = Path(dirpath, name)
            try:
                if path.is_symlink() or not path.is_file():
                    continue
                files.append(path)
                total += path.stat().st_size
            except OSError:
                continue
    return files, total


def free_space(path):
    """Free bytes on the drive that will hold *path* (works before mkdir)."""
    target = Path(path)
    while True:
        try:
            return shutil.disk_usage(str(target)).free
        except OSError:
            parent = target.parent
            if parent == target:
                return 0
            target = parent


def read_card(path):
    """Inspect one ID5 card and report whether it is safe to auto-load.

    The emulated card reader only checks the file size, so an abandoned or
    half-written card can pass the loader check and crash the game. A finished
    card has the 0x5210 header, a driver name and a garage entry.
    """
    path = Path(path)
    info = {"path": path, "valid": False, "reason": "missing",
            "name": "", "points": 0, "rank": 0, "cars": 0, "size": 0}
    try:
        info["size"] = path.stat().st_size
        if info["size"] != CARD_SIZE:
            info["reason"] = "incomplete card (%d of %d bytes)" % (
                info["size"], CARD_SIZE)
            return info
        with open(path, "rb") as handle:
            data = handle.read(CARD_SIZE)
    except OSError as exc:
        info["reason"] = "cannot read card (%s)" % exc
        return info

    if len(data) < CARD_SIZE:
        info["reason"] = "incomplete card (%d of %d bytes)" % (
            len(data), CARD_SIZE)
        return info
    if int.from_bytes(data[CARD_MAGIC_OFFSET:CARD_MAGIC_OFFSET + 2], "little") != CARD_MAGIC:
        info["reason"] = "blank or unfinished card"
        return info

    raw_name = data[CARD_NAME_OFFSET:CARD_NAME_OFFSET + CARD_NAME_BYTES]
    raw_name = raw_name.split(b"\x00", 1)[0]
    if not raw_name:
        info["reason"] = "driver name not saved yet"
        return info
    name = ""
    for encoding in ("cp932", "shift_jis", "latin-1"):
        try:
            name = raw_name.decode(encoding).strip()
            break
        except UnicodeDecodeError:
            continue
    if not name:
        info["reason"] = "driver name is not readable"
        return info
    name = unicodedata.normalize("NFKC", name)

    cars = data[CARD_COUNT_OFFSET]
    if not 1 <= cars <= 3:
        info["reason"] = "garage data not saved yet"
        return info
    points = int.from_bytes(data[CARD_POINTS_OFFSET:CARD_POINTS_OFFSET + 4], "little")
    if points > 99999999:
        info["reason"] = "points data is corrupt"
        return info

    info.update(valid=True, reason="", name=name, points=points,
                rank=data[CARD_RANK_OFFSET], cars=cars)
    return info


def tune_card(path, mode="MT"):
    """Unlock every upgrade for all cars on the card and keep max D-Points.

    mode "MT": Full Tune MT (FF FF)
    mode "AT": Full Tune AT (FF 7F)
    """
    path = Path(path)
    mode = str(mode).upper()
    if mode not in ("MT", "AT"):
        raise ValueError("tune mode must be MT or AT")
    info = read_card(path)
    if not info["valid"]:
        raise ValueError("cannot tune an invalid card")

    tune_bytes = b"\xff\xff" if mode == "MT" else b"\xff\x7f"

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = path.parent / SAVE_BACKUP_DIR / ("fulltune-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, backup / path.name)

    data = bytearray(path.read_bytes())
    data[CARD_POINTS_OFFSET:CARD_POINTS_OFFSET + 4] = MAX_DPOINTS.to_bytes(4, "little")
    for i in range(info["cars"]):
        base = CAR_BASES[i]
        off = base + CAR_TUNE_OFFSET
        data[off:off + 2] = tune_bytes

    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise

    check = read_card(path)
    written = path.read_bytes()
    kept = all(written[CAR_BASES[i] + CAR_TUNE_OFFSET:
                      CAR_BASES[i] + CAR_TUNE_OFFSET + 2] == tune_bytes
               for i in range(info["cars"]))
    if not check["valid"] or check["points"] != MAX_DPOINTS or not kept:
        shutil.copy2(backup / path.name, path)
        raise ValueError("the card could not be verified after tuning")
    return info["name"], check["points"], backup


def set_card_points(path, points=MAX_DPOINTS):
    """Set D-Points on a valid card, keeping a backup of the original.

    Only a complete card is touched. The write is atomic and read back, so a
    failed update cannot leave a half-written card behind.
    """
    info = read_card(path)
    if not info["valid"]:
        raise ValueError("card is not safe to edit: %s" % info["reason"])
    path = Path(path)
    points = int(points)
    if not 0 <= points <= 99999999:
        raise ValueError("D-Points value is out of range")
    if info["points"] == points:
        return info["name"], points, None

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = path.parent / SAVE_BACKUP_DIR / ("tune-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, backup / path.name)

    data = bytearray(path.read_bytes())
    data[CARD_POINTS_OFFSET:CARD_POINTS_OFFSET + 4] = points.to_bytes(4, "little")
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise

    check = read_card(path)
    if not check["valid"] or check["points"] != points:
        shutil.copy2(backup / path.name, path)
        raise ValueError("the card could not be verified after editing")
    return info["name"], points, backup


AFS_MAGIC = b"AFS\x00"
AFS_ALIGN = 0x800
BGM_SLOT_COUNT = 14
CUSTOM_BGM_ORIGINAL = "inid5.afs.original"


def _afs_align(value, boundary=AFS_ALIGN):
    return (value + boundary - 1) // boundary * boundary


def read_afs_toc(path):
    """Return the (offset, size) pairs from an AFS table of contents."""
    import struct
    with open(path, "rb") as handle:
        header = handle.read(8)
        if len(header) != 8 or header[:4] != AFS_MAGIC:
            raise ValueError("not an AFS archive")
        count = struct.unpack_from("<I", header, 4)[0]
        if count <= 0 or count > 1_000_000:
            raise ValueError("invalid AFS entry count")
        raw = handle.read(count * 8)
        if len(raw) != count * 8:
            raise ValueError("truncated AFS table of contents")
    return [struct.unpack_from("<II", raw, i * 8) for i in range(count)]


def validate_adx(path):
    """Check the CRI ADX header before it is written into the archive."""
    path = Path(path)
    if not path.is_file():
        raise ValueError("the ADX file does not exist")
    size = path.stat().st_size
    if size <= 0x800:
        raise ValueError("the ADX file is too small")
    with open(path, "rb") as handle:
        header = handle.read(0x40)
    if len(header) < 0x20 or int.from_bytes(header[0:2], "big") != 0x8000:
        raise ValueError("not a CRI ADX file (missing 0x8000 signature)")
    header_size = int.from_bytes(header[2:4], "big")
    channels = header[7]
    rate = int.from_bytes(header[8:12], "big")
    samples = int.from_bytes(header[12:16], "big")
    if not 0x100 <= header_size <= 0x1000 or header_size % 4:
        raise ValueError("unsupported ADX header size")
    # CRI puts the (c)CRI marker two bytes before the declared header size.
    with open(path, "rb") as handle:
        handle.seek(header_size - 2)
        if handle.read(6) != b"(c)CRI":
            raise ValueError("ADX header marker is missing")
    if not 1 <= channels <= 8:
        raise ValueError("ADX channel count is not supported")
    if not 4000 <= rate <= 96000:
        raise ValueError("ADX sample rate looks invalid")
    if samples <= 0:
        raise ValueError("ADX file contains no samples")
    return {"size": size, "channels": channels, "rate": rate, "samples": samples}


def inspect_wav(path):
    """Return format information for a PCM WAV file the launcher can encode."""
    import wave
    path = Path(path)
    try:
        with wave.open(str(path), "rb") as handle:
            channels = handle.getnchannels()
            width = handle.getsampwidth()
            rate = handle.getframerate()
            samples = handle.getnframes()
            compression = handle.getcomptype()
    except (OSError, EOFError, wave.Error) as exc:
        raise ValueError("not a readable WAV file (%s)" % exc)
    if compression != "NONE":
        raise ValueError("compressed WAV files are not supported; use 16-bit PCM")
    if width != 2:
        raise ValueError("WAV must be 16-bit PCM (not %d-bit)" % (width * 8))
    if not 1 <= channels <= 2:
        raise ValueError("WAV must be mono or stereo")
    if not 4000 <= rate <= 96000:
        raise ValueError("WAV sample rate is not supported")
    if samples <= 0:
        raise ValueError("WAV file contains no audio")
    return {"size": path.stat().st_size, "channels": channels,
            "rate": rate, "samples": samples}


def load_wav_pcm(path):
    """Read a 16-bit PCM WAV into per-channel integer sample lists."""
    import array
    import wave
    try:
        with wave.open(str(path), "rb") as handle:
            channels = handle.getnchannels()
            width = handle.getsampwidth()
            rate = handle.getframerate()
            frames = handle.readframes(handle.getnframes())
    except (OSError, EOFError, wave.Error) as exc:
        raise ValueError("could not read the WAV file (%s)" % exc)
    if width != 2:
        raise ValueError("WAV must be 16-bit PCM")
    samples = array.array("h")
    samples.frombytes(frames)
    if sys.byteorder != "little":
        samples.byteswap()
    if channels == 1:
        return [samples], rate
    if channels == 2:
        return [samples[0::2], samples[1::2]], rate
    raise ValueError("WAV must be mono or stereo")


def _adx_coefs(rate, cutoff=500):
    import math
    a = math.sqrt(2.0) - math.cos(2.0 * math.pi * cutoff / rate)
    b = math.sqrt(2.0) - 1.0
    c = (a - math.sqrt((a + b) * (a - b))) / b
    return int(c * 8192), int(c * c * -4096)


def encode_adx(channels, rate, samples, cutoff=500, progress=None,
               template=None):
    """Encode signed 16-bit PCM channels to a CRI ADX v4 ADPCM file.

    When a template ADX is supplied, its header is reused and only the
    length-dependent fields are updated. ID5 BGM tracks carry extra loop
    metadata whose layout varies per track; copying it is much safer than
    inventing a header from scratch.
    """
    import struct
    if not channels or len(channels) > 8:
        raise ValueError("channels must be 1..8")
    if any(len(ch) != samples for ch in channels):
        raise ValueError("channel lengths differ")
    if samples <= 0:
        raise ValueError("no samples")
    nch = len(channels)
    c1, c2 = _adx_coefs(rate, cutoff)
    blocks = (samples + 31) // 32
    data = bytearray()
    hist = [[ch[0], ch[0]] for ch in channels]
    for b in range(blocks):
        for c, ch in enumerate(channels):
            block = ch[b * 32:(b + 1) * 32]
            h1, h2 = hist[c]
            max_abs = 0
            for sample in block:
                pred = (c1 * h1 + c2 * h2) >> 12
                residual = sample - pred
                if abs(residual) > max_abs:
                    max_abs = abs(residual)
                h2, h1 = h1, sample
            scale = max(1, min(0x1000, (max_abs + 6) // 7))
            h1, h2 = hist[c]
            nibbles = []
            for sample in block:
                pred = (c1 * h1 + c2 * h2) >> 12
                q = int(round((sample - pred) / scale))
                if q > 7:
                    q = 7
                elif q < -8:
                    q = -8
                s = q * scale + pred
                if s > 32767:
                    s = 32767
                elif s < -32768:
                    s = -32768
                nibbles.append(q & 0xF)
                h2, h1 = h1, s
            hist[c] = [h1, h2]
            while len(nibbles) < 32:
                nibbles.append(0)
            packed = bytearray(16)
            for i in range(0, 32, 2):
                packed[i // 2] = (nibbles[i] << 4) | nibbles[i + 1]
            data += struct.pack(">H", scale - 1) + packed
        if progress and (b & 0xFF) == 0:
            progress(b, blocks)

    block_bytes = 18 * nch
    stream_bytes = blocks * block_bytes

    if template is not None:
        template = Path(template)
        raw = template.read_bytes()
        hsize = int.from_bytes(raw[2:4], "big")
        if not 0x100 <= hsize <= 0x1000 or hsize % 4 or len(raw) <= hsize + 4:
            raise ValueError("invalid ADX template header")
        start = hsize + 4
        header = bytearray(raw[:start])
        # Loop points in the ID5 header are sample positions, and the ADPCM
        # decoder can only loop on 32-sample block boundaries. Scale by the
        # sample ratio and snap to a block, otherwise a loop lands inside a
        # block and the decoded audio turns into crackling.
        old_samples = max(1, struct.unpack_from(">I", header, 12)[0])
        ratio = float(samples) / float(old_samples)
        old_loop = struct.unpack_from(">HHIII", header, 0x20)

        def loop_point(value):
            return min(samples, int(value * ratio) // 32 * 32)

        struct.pack_into(">HHIII", header, 0x20,
                         old_loop[0], old_loop[1], old_loop[2],
                         loop_point(old_loop[3]), loop_point(old_loop[4]))
        old_tail = struct.unpack_from(">II", header, 0x30)
        struct.pack_into(">II", header, 0x30, samples,
                         max(0, int(old_tail[1] * ratio)))
    else:
        hsize = 0x800
        start = hsize + 4
        header = bytearray(start)
        struct.pack_into(">H", header, 0, 0x8000)
        struct.pack_into(">H", header, 2, hsize)
        header[4] = 3
        header[5] = 0x12
        header[6] = 4
        struct.pack_into(">H", header, 16, cutoff)
        struct.pack_into(">H", header, 18, 0x0400)
        struct.pack_into(">HHIII", header, 0x20,
                         0, 1, 1, 0, stream_bytes)
        struct.pack_into(">II", header, 0x30, samples,
                         hsize + 4 + stream_bytes)

    header[7] = nch
    struct.pack_into(">I", header, 8, rate)
    struct.pack_into(">I", header, 12, samples)
    for i, ch in enumerate(channels):
        struct.pack_into(">hh", header, 0x18 + i * 4, ch[0], ch[0])
    header[start - 6:start] = b"(c)CRI"
    if progress:
        progress(blocks, blocks)
    return bytes(header) + bytes(data)


def convert_wav_to_adx(wav_path, adx_path, progress=None, template=None):
    """Convert a 16-bit PCM WAV file to a CRI ADX file."""
    channels, rate = load_wav_pcm(wav_path)
    samples = len(channels[0])
    data = encode_adx(channels, rate, samples, progress=progress,
                      template=template)
    out = Path(adx_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, out)
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise
    meta = validate_adx(out)
    return out, meta


def rebuild_afs_entry(src, dst, index, replacement, progress=None):
    """Copy an AFS archive with one entry replaced, keeping every offset aligned."""
    import struct
    src, dst, replacement = Path(src), Path(dst), Path(replacement)
    entries = read_afs_toc(src)
    count = len(entries)
    if not 0 <= index < count:
        raise ValueError("BGM slot is outside the archive")
    new_size = replacement.stat().st_size
    sizes = [size for _, size in entries]
    sizes[index] = new_size
    start = _afs_align(8 + count * 8)
    offsets = []
    cursor = start
    for size in sizes:
        offsets.append(cursor)
        cursor = _afs_align(cursor + size)
    total = src.stat().st_size
    copied = 0
    tmp = dst.with_name(dst.name + ".tmp")
    try:
        with open(src, "rb") as reader, open(tmp, "wb") as writer:
            writer.write(AFS_MAGIC)
            writer.write(struct.pack("<I", count))
            for offset, size in zip(offsets, sizes):
                writer.write(struct.pack("<II", offset, size))
            writer.write(b"\x00" * (start - writer.tell()))
            for i, (old_offset, old_size) in enumerate(entries):
                if i == index:
                    with open(replacement, "rb") as item:
                        while True:
                            chunk = item.read(8 << 20)
                            if not chunk:
                                break
                            writer.write(chunk)
                    copied += new_size
                else:
                    reader.seek(old_offset)
                    left = old_size
                    while left:
                        chunk = reader.read(min(left, 8 << 20))
                        if not chunk:
                            raise ValueError("truncated source AFS archive")
                        writer.write(chunk)
                        left -= len(chunk)
                        copied += len(chunk)
                pad = offsets[i + 1] - writer.tell() if i + 1 < len(offsets) else 0
                if pad < 0:
                    raise ValueError("AFS layout underflow")
                writer.write(b"\x00" * pad)
                if progress:
                    progress(copied, total)
            expected = offsets[-1] + sizes[-1]
            writer.truncate(expected)
        tmp.replace(dst)
    except Exception:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise
    return count, expected


def extract_afs_entry(archive, index, destination):
    """Copy one AFS entry out, e.g. to use as an ADX header template."""
    archive = Path(archive)
    entries = read_afs_toc(archive)
    if not 0 <= index < len(entries):
        raise ValueError("AFS entry is outside the archive")
    offset, size = entries[index]
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_name(destination.name + ".tmp")
    with open(archive, "rb") as reader, open(tmp, "wb") as writer:
        reader.seek(offset)
        left = size
        while left:
            chunk = reader.read(min(left, 8 << 20))
            if not chunk:
                raise ValueError("truncated AFS archive")
            writer.write(chunk)
            left -= len(chunk)
    tmp.replace(destination)
    return destination


def custom_music_status(game_dir):
    """Inspect the port's audio archive and its pristine backup."""
    sound = Path(game_dir) / "data" / "SOUND"
    afs = sound / "inid5.afs"
    original = sound / CUSTOM_BGM_ORIGINAL
    info = {"sound": sound, "afs": afs, "original": original,
            "ready": afs.is_file(), "has_original": original.is_file(),
            "size": 0, "count": 0, "error": ""}
    if info["ready"]:
        try:
            info["size"] = afs.stat().st_size
            info["count"] = len(read_afs_toc(afs))
        except (OSError, ValueError) as exc:
            info["error"] = str(exc)
    return info


def inject_custom_bgm(game_dir, slot, adx_path, progress=None):
    """Replace one BGM entry, keeping a pristine archive for one-click restore."""
    status = custom_music_status(game_dir)
    if not status["ready"] and not status["has_original"]:
        raise ValueError("data\\SOUND\\inid5.afs was not found in the port")
    if not 0 <= slot < BGM_SLOT_COUNT:
        raise ValueError("BGM slot must be between 1 and %d" % BGM_SLOT_COUNT)
    adx = Path(adx_path)
    validate_adx(adx)

    afs = status["afs"]
    original = status["original"]
    fresh = False
    if not original.exists():
        if not afs.exists():
            raise ValueError("the audio archive is missing")
        os.replace(afs, original)
        fresh = True
        source = original
    else:
        source = afs if afs.exists() else original

    out = status["sound"] / "inid5.afs.new"
    try:
        count, size = rebuild_afs_entry(source, out, slot, adx, progress)
        check = read_afs_toc(out)
        if len(check) != count or check[slot][1] != adx.stat().st_size:
            raise ValueError("the rebuilt archive did not keep the new BGM")
        os.replace(out, afs)
    except Exception:
        try:
            out.unlink()
        except OSError:
            pass
        if fresh and not afs.exists() and original.exists():
            try:
                os.replace(original, afs)
            except OSError:
                pass
        raise
    return status["sound"], adx.stat().st_size, status["original"]


def restore_custom_bgm(game_dir):
    """Put the untouched AFS archive back and remove the injected BGM."""
    status = custom_music_status(game_dir)
    if not status["has_original"]:
        return False
    if status["afs"].exists():
        status["afs"].unlink()
    os.replace(status["original"], status["afs"])
    return True


def scan_saves(game_dir):
    """Return card/save status for a built port."""
    game = Path(game_dir)
    cards = []
    try:
        for path in sorted(game.glob(CARD_PATTERN)):
            if path.is_file():
                cards.append(read_card(path))
    except OSError:
        pass
    return {
        "cards": cards,
        "good": [card for card in cards if card["valid"]],
        "bad": [card for card in cards if not card["valid"]],
        "sram": (game / "sram.bin").is_file(),
        "eeprom": (game / "eeprom.bin").is_file(),
    }


def quarantine_invalid_cards(game_dir):
    """Move unfinished cards out of the loader's reach before launching.

    The Linux Loader trusts the card size and crashes when the content is only
    half-written. Backing the file up keeps it inspectable while letting the
    game boot and offer a fresh card.
    """
    game = Path(game_dir)
    bad = scan_saves(game)["bad"]
    if not bad:
        return []
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = game / SAVE_BACKUP_DIR / ("invalid-" + stamp)
    moved = []
    for card in bad:
        path = card["path"]
        try:
            backup.mkdir(parents=True, exist_ok=True)
            shutil.move(str(path), str(backup / path.name))
            moved.append(path.name)
            continue
        except OSError:
            pass
        try:
            path.rename(path.with_name(path.name + ".bad"))
            moved.append(path.name)
        except OSError:
            pass
    return moved


def reset_save_files(game_dir):
    """Back up and remove progress files so the game starts from zero."""
    game = Path(game_dir)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = game / SAVE_BACKUP_DIR / ("reset-" + stamp)
    targets = []
    for name in ("sram.bin", "eeprom.bin"):
        path = game / name
        if path.is_file():
            targets.append(path)
    try:
        targets.extend(path for path in sorted(game.glob(CARD_PATTERN))
                       if path.is_file())
    except OSError:
        pass

    moved = []
    for path in targets:
        try:
            backup.mkdir(parents=True, exist_ok=True)
            shutil.move(str(path), str(backup / path.name))
            moved.append(path.name)
        except OSError:
            pass

    try:
        sram = game / "sram.bin"
        if not sram.exists():
            sram.write_bytes(b"\x00" * SRAM_SIZE)
    except OSError:
        pass
    return moved, backup


class BuildCancelled(Exception):
    pass


def enable_dpi_awareness():
    """Use physical pixels so Windows display scaling cannot clip the window."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        try:
            # 1 = system DPI aware. The layout is pinned to 96 DPI below, so the
            # window stays 1060x640 on every scaling setting.
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def _set_dark_caption(window):
    if sys.platform != "win32":
        return
    try:
        import ctypes
        hwnd = window.winfo_id()
        parent = ctypes.windll.user32.GetParent(hwnd)
        targets = [t for t in (parent, hwnd) if t]
        for target in targets:
            dark = ctypes.c_int(1)
            result = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                target, 20, ctypes.byref(dark), ctypes.sizeof(dark))
            if result != 0:
                result = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    target, 19, ctypes.byref(dark), ctypes.sizeof(dark))
            if result != 0:
                continue
            # Windows 11: paint the caption and text in the launcher colours.
            try:
                caption = ctypes.c_uint(0x0027190D)
                text = ctypes.c_uint(0x00F6EEE7)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    target, 35, ctypes.byref(caption), ctypes.sizeof(caption))
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    target, 36, ctypes.byref(text), ctypes.sizeof(text))
            except Exception:
                pass
    except Exception:
        pass


def apply_dark_titlebar(window):
    """Force the dark Windows title bar to match the navy theme."""
    _set_dark_caption(window)
    try:
        # Re-apply after the window is mapped; the frame can be recreated then.
        window.after(180, lambda: _set_dark_caption(window))
    except Exception:
        pass


def _rr_points(x1, y1, x2, y2, r):
    return [
        x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
        x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
        x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
    ]


def rounded_rect(canvas, x1, y1, x2, y2, r, **kw):
    return canvas.create_polygon(_rr_points(x1, y1, x2, y2, r),
                                 smooth=True, splinesteps=24, **kw)


class TextButton(tk.Label):
    """Flat text button used inside cards and pills."""

    def __init__(self, master, text, command, fg=TEXT_DIM, hover=BLUE,
                 bg=CARD_HI, font=(FONT_MONO, 8, "bold"), padx=10, pady=6,
                 **kw):
        super().__init__(master, text=text, fg=fg, bg=bg, font=font,
                         cursor="hand2", padx=padx, pady=pady, **kw)
        self.command = command
        self._fg = fg
        self._hover = hover
        self.bind("<Enter>", lambda e: self.config(fg=self._hover))
        self.bind("<Leave>", lambda e: self.config(fg=self._fg))
        self.bind("<Button-1>", lambda e: self.command())


class SkewButton(tk.Canvas):
    """Rounded flat button used across the launcher."""

    STYLES = {
        "primary": {
            "fill": INK, "hover": "#3a80bd", "press": "#276090",
            "text": "#ffffff", "sub": "#d4e5f4", "border": INK,
            "hover_text": "#ffffff", "hover_border": "#3a80bd",
        },
        "gold": {
            "fill": INK, "hover": "#3a80bd", "press": "#276090",
            "text": "#ffffff", "sub": "#d4e5f4", "border": INK,
            "hover_text": "#ffffff", "hover_border": "#3a80bd",
        },
        "ghost": {
            "fill": CARD_BG, "hover": CARD_HI, "press": "#24405e",
            "text": TEXT_DIM, "sub": TEXT_MUTED, "border": LINE,
            "hover_text": BLUE, "hover_border": BLUE_SOFT,
        },
        "danger": {
            "fill": CARD_BG, "hover": CARD_HI, "press": "#24405e",
            "text": RED, "sub": TEXT_MUTED, "border": LINE,
            "hover_text": RED_DEEP, "hover_border": "#6b3a42",
        },
    }

    def __init__(self, master, text, command, width=320, height=48,
                 style="primary", text_size=12, bg=CARD_BG, **kwargs):
        self.w, self.h = width, height
        super().__init__(master, width=width, height=height, bg=bg,
                         highlightthickness=0, **kwargs)
        self.command = command
        self.style = style
        self.enabled = True
        self.hover = False
        self._pressed = False

        self.shape = rounded_rect(self, 1, 1, width - 1, height - 1, 9,
                                  fill=CARD_HI, outline=LINE, width=1)
        self.label = self.create_text(width / 2, height / 2, text=text, fill="#000",
                                      font=(FONT_UI, text_size, "bold"))
        self.sub_label = self.create_text(width / 2, height / 2 + 11, text="",
                                          fill="#333", font=(FONT_UI, 7))

        self.bind("<Button-1>", self._on_click)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<Destroy>", lambda e: setattr(self, "_alive", False))
        self._alive = True
        self._paint()

    def _set_hover(self, value):
        if self.enabled:
            self.hover = value
            self._paint()

    def _on_click(self, event):
        if self.enabled:
            self._pressed = True
            self._paint()

    def _on_release(self, event):
        was_pressed = self._pressed
        self._pressed = False
        self._paint()
        if was_pressed and self.enabled:
            self.command()

    def _layout(self):
        has_sub = bool(self.itemcget(self.sub_label, "text"))
        y = self.h / 2 - (6 if has_sub else 0)
        self.coords(self.label, self.w / 2, y)
        self.coords(self.sub_label, self.w / 2, self.h / 2 + 10)

    def _paint(self):
        c = self.STYLES.get(self.style, self.STYLES["primary"])
        if not self.enabled:
            fill, border, txt, sub = CARD_HI, LINE_SOFT, "#7f94a8", "#6d8298"
        else:
            fill = c["fill"]
            border = c["border"]
            txt = c["text"]
            sub = c["sub"]
            if self.hover:
                fill = c["hover"]
                border = c["hover_border"]
                txt = c["hover_text"]
            if self._pressed:
                fill = c["press"]

        self.itemconfig(self.shape, fill=fill, outline=border)
        self.itemconfig(self.label, fill=txt)
        self.itemconfig(self.sub_label, fill=sub)
        self.config(cursor="hand2" if self.enabled else "arrow")
        self._layout()

    def set(self, text=None, sub_text=None, enabled=None, style=None):
        if text is not None:
            self.itemconfig(self.label, text=text)
        if sub_text is not None:
            self.itemconfig(self.sub_label, text=sub_text)
        if enabled is not None:
            self.enabled = enabled
        if style is not None:
            self.style = style
        self._paint()


class HeroCanvas(tk.Canvas):
    """Rail hero: big title, watermark and drifting speed lines."""

    def __init__(self, master, width=360, height=178, **kw):
        super().__init__(master, width=width, height=height, bg=RAIL_BG,
                         highlightthickness=0, **kw)
        self.w, self.h = width, height
        self._lines = []
        self._alive = True
        self.bind("<Destroy>", lambda e: setattr(self, "_alive", False))
        self._draw_static()
        self._animate()

    def _draw_static(self):
        self.delete("all")
        self._lines = []
        w, h = self.w, self.h
        self.create_rectangle(0, 0, w, h, fill=RAIL_BG, outline="")
        self.create_text(w - 8, -34, text="5", anchor="ne",
                         font=(FONT_TITLE, 150, "bold"), fill="#0e1219")
        for i in range(-2, 12):
            x = i * 40
            item = self.create_line(x, h, x + 110, 0, fill="#180c11", width=2)
            self._lines.append([item, x])
        self.create_rectangle(0, 0, 4, h, fill=RED, outline="")
        self.create_text(24, 18, text="PC PORT // WINDOWS", anchor="w",
                         font=(FONT_MONO, 7, "bold"), fill=RED)
        self.create_text(24, 52, text="INITIAL ", anchor="w",
                         font=(FONT_TITLE, 30, "bold"), fill=TEXT)
        self.create_text(24 + 168, 52, text="D", anchor="w",
                         font=(FONT_TITLE, 30, "bold"), fill=RED)
        self.create_line(24, 74, 148, 74, fill=GOLD, width=3)
        self.create_line(148, 74, 178, 74, fill=GOLD, width=1)
        self.create_text(24, 92, text="ARCADE STAGE 5", anchor="w",
                         font=(FONT_DISPLAY, 11, "bold"), fill=TEXT_DIM)
        self.create_text(24, 110, text="頭文字D", anchor="w",
                         font=(FONT_JP, 9), fill=TEXT_MUTED)
        self.create_text(24, 132, text="GUNMA  //  AKINA  //  60 FPS", anchor="w",
                         font=(FONT_MONO, 7, "bold"), fill=GOLD_DIM)

    def _animate(self):
        if not self._alive:
            return
        for entry in self._lines:
            item, x = entry
            x += 2
            if x > self.w + 40:
                x = -160
            entry[1] = x
            self.coords(item, x, self.h, x + 110, 0)
        self.after(60, self._animate)


class StatusChip(tk.Canvas):
    """Small tinted state pill shown in the masthead."""

    TINTS = {
        GREEN: ("#153a2c", "#2b604a", "#7ed6ac"),
        RED: ("#3a2323", "#6b3a37", "#ef9a92"),
        RED_GLOW: ("#3a2323", "#6b3a37", "#ef9a92"),
        BLUE: ("#18344f", "#2f567c", "#8abde9"),
        TEXT_MUTED: ("#1a2a3c", "#2a4058", "#8ba0b6"),
    }

    def __init__(self, master, bg=BG):
        super().__init__(master, width=170, height=28, bg=bg,
                         highlightthickness=0, cursor="arrow")
        self._fill, border, text_color = self.TINTS[TEXT_MUTED]
        self._bg_item = rounded_rect(self, 1, 1, 169, 27, 14,
                                     fill=self._fill, outline=border, width=1)
        self._dot = self.create_oval(12, 11, 18, 17, fill=TEXT_MUTED, outline="")
        self._text = self.create_text(25, 14, text="SYSTEM CHECK", anchor="w",
                                      font=(FONT_MONO, 7, "bold"), fill=text_color)
        self._color = TEXT_MUTED

    def set(self, text, color):
        self._color = color
        fill, border, text_color = self.TINTS.get(
            color, self.TINTS[TEXT_MUTED])
        self.itemconfig(self._dot, fill=text_color)
        self.itemconfig(self._text, text=text, fill=text_color)
        self.itemconfig(self._bg_item, fill=fill, outline=border)
        bbox = self.bbox(self._text)
        width = (bbox[2] + 16) if bbox else 170
        width = max(90, width)
        self.config(width=width)
        self.coords(self._bg_item, *_rr_points(1, 1, width - 1, 27, 14))


class ActionRow(tk.Frame):
    """Quiet tool row: label left, small key hint right, hairline below."""

    def __init__(self, master, text, command, note="", bg=CARD_BG, **kw):
        super().__init__(master, bg=bg, cursor="hand2", **kw)
        self._bg = bg
        self.command = command
        self.label = tk.Label(self, text=text, bg=bg, fg=TEXT_DIM,
                              font=(FONT_UI, 9), anchor="w")
        self.label.pack(side="left", padx=(0, 8), pady=2)
        self.note_label = tk.Label(self, text=note, bg=CARD_HI, fg=TEXT_MUTED,
                                   font=(FONT_MONO, 7), padx=6, pady=1)
        self.note_label.pack(side="right", padx=(4, 0), pady=2)
        self.line = tk.Frame(self, bg=LINE_SOFT, height=1)
        self.line.pack(side="bottom", fill="x")
        self._parts = (self, self.label)
        for widget in self._parts:
            widget.bind("<Enter>", self._enter)
            widget.bind("<Leave>", self._leave)
            widget.bind("<Button-1>", self._click)
        self.note_label.bind("<Button-1>", self._click)

    def _enter(self, event=None):
        for widget in self._parts:
            widget.config(bg=CARD_HI)
        self.label.config(fg=TEXT)

    def _leave(self, event=None):
        for widget in self._parts:
            widget.config(bg=self._bg)
        self.label.config(fg=TEXT_DIM)

    def _click(self, event=None):
        self.command()


class StatusRow(tk.Frame):
    """One line of the rail system-status readout."""

    def __init__(self, master, label, **kw):
        super().__init__(master, bg=RAIL_BG, **kw)
        self.dot = tk.Canvas(self, width=10, height=10, bg=RAIL_BG,
                             highlightthickness=0)
        self.dot.pack(side="left", pady=1)
        self.dot.create_oval(2, 2, 8, 8, fill=TEXT_MUTED, outline="")
        tk.Label(self, text=label, bg=RAIL_BG, fg=TEXT_MUTED,
                 font=(FONT_MONO, 7, "bold")).pack(side="left", padx=(8, 0))
        self.value = tk.Label(self, text="--", bg=RAIL_BG, fg=TEXT_MUTED,
                              font=(FONT_MONO, 7, "bold"), anchor="e")
        self.value.pack(side="right")

    def set(self, text, color):
        self.dot.delete("all")
        self.dot.create_oval(2, 2, 8, 8, fill=color, outline="")
        self.value.config(text=text, fg=color)


class QuickTile(tk.Frame):
    """Keycap-style shortcut used in the launcher's bottom action bar."""

    def __init__(self, master, note, label, command, width=80, height=58, **kw):
        super().__init__(master, bg=CARD_BG, width=width, height=height,
                         cursor="hand2", highlightthickness=1,
                         highlightbackground=LINE, **kw)
        self.pack_propagate(False)
        self.command = command
        self.note = tk.Label(self, text=note, bg=CARD_BG, fg=GOLD,
                             font=(FONT_MONO, 9, "bold"))
        self.note.pack(pady=(9, 0))
        self.label = tk.Label(self, text=label, bg=CARD_BG, fg=TEXT_MUTED,
                              font=(FONT_MONO, 6, "bold"))
        self.label.pack()
        self._parts = (self, self.note, self.label)
        for widget in self._parts:
            widget.bind("<Enter>", self._enter)
            widget.bind("<Leave>", self._leave)
            widget.bind("<Button-1>", self._click)

    def _enter(self, event=None):
        self.config(bg=CARD_HI, highlightbackground=RED_DEEP)
        for widget in self._parts[1:]:
            widget.config(bg=CARD_HI)
        self.label.config(fg=TEXT)

    def _leave(self, event=None):
        self.config(bg=CARD_BG, highlightbackground=LINE)
        for widget in self._parts[1:]:
            widget.config(bg=CARD_BG)
        self.label.config(fg=TEXT_MUTED)

    def _click(self, event=None):
        self.command()


class Card(tk.Frame):
    """Hairline panel with a numbered, editorial section header."""

    def __init__(self, master, title, subtitle="", step="", **kw):
        super().__init__(master, bg=CARD_BG, highlightthickness=1,
                         highlightbackground=LINE, **kw)
        inner = tk.Frame(self, bg=CARD_BG)
        inner.pack(fill="both", expand=True, padx=16, pady=(9, 10))
        head = tk.Frame(inner, bg=CARD_BG)
        head.pack(fill="x")
        if step:
            tk.Label(head, text=step, bg=CARD_BG, fg=BLUE,
                     font=(FONT_MONO, 8, "bold")).pack(side="left")
        tk.Label(head, text=title, bg=CARD_BG, fg=TEXT,
                 font=(FONT_DISPLAY, 10)).pack(side="left",
                                               padx=(9 if step else 0, 0))
        self.head = head
        self.subtitle_label = None
        if subtitle:
            self.subtitle_label = tk.Label(
                head, text=subtitle, bg=CARD_BG, fg=TEXT_MUTED,
                font=(FONT_MONO, 7))
            self.subtitle_label.pack(side="right")
        self.body = tk.Frame(inner, bg=CARD_BG)
        self.body.pack(fill="both", expand=True, pady=(8, 0))


class FieldRow(tk.Frame):
    """Caption + address field with an inline browse action."""

    def __init__(self, master, caption, hint, var, browse_cmd, open_cmd=None,
                 **kw):
        super().__init__(master, bg=CARD_BG, **kw)
        top = tk.Frame(self, bg=CARD_BG)
        top.pack(fill="x")
        tk.Label(top, text=caption, bg=CARD_BG, fg=TEXT_DIM,
                 font=(FONT_MONO, 7, "bold")).pack(side="left")
        tk.Label(top, text=hint, bg=CARD_BG, fg=TEXT_MUTED,
                 font=(FONT_MONO, 7)).pack(side="right")
        box = tk.Frame(self, bg=CARD_HI, highlightthickness=1,
                       highlightbackground=LINE)
        box.pack(fill="x", pady=(5, 0))
        self.entry = tk.Entry(box, textvariable=var, bg=CARD_HI, fg=TEXT,
                              insertbackground=BLUE, relief="flat",
                              font=(FONT_MONO, 9), highlightthickness=0)
        self.entry.pack(side="left", fill="x", expand=True, ipady=5, padx=(11, 4))
        browse = TextButton(box, "BROWSE", browse_cmd, fg=TEXT_DIM,
                            hover=BLUE, bg=CARD_HI, font=(FONT_MONO, 7, "bold"))
        browse.pack(side="right", padx=(0, 4), pady=3)
        if open_cmd is not None:
            opener = TextButton(box, "OPEN", open_cmd, fg=TEXT_DIM,
                                hover=BLUE, bg=CARD_HI,
                                font=(FONT_MONO, 7, "bold"))
            opener.pack(side="right", padx=(0, 2), pady=3)
        self.entry.bind("<FocusIn>", lambda e: box.config(highlightbackground=BLUE))
        self.entry.bind("<FocusOut>", lambda e: box.config(highlightbackground=LINE))


class HashDisplay(tk.Frame):
    """Compact SHA-256 panel with copy action."""

    def __init__(self, master, **kw):
        super().__init__(master, bg=CARD_HI, highlightthickness=1,
                         highlightbackground=LINE, **kw)
        top = tk.Frame(self, bg=CARD_HI)
        top.pack(fill="x", padx=(10, 6), pady=(6, 0))
        tk.Label(top, text="SHA-256", bg=CARD_HI, fg=TEXT_MUTED,
                 font=(FONT_UI, 7, "bold")).pack(side="left")
        self.copy_btn = TextButton(self, "COPY", self._copy, fg=TEXT_MUTED,
                                   hover=BLUE, bg=CARD_HI,
                                   font=(FONT_UI, 7, "bold"))
        self.copy_btn.pack(side="right", padx=(0, 4), pady=2)
        self.value = tk.Label(self, text="Not verified yet.", bg=CARD_HI,
                              fg=TEXT_MUTED,
                              font=(FONT_MONO, 7), anchor="w", justify="left",
                              wraplength=330)
        self.value.pack(fill="x", padx=10, pady=(2, 6))
        self._hash = ""

    def set_hash(self, value):
        self._hash = value or ""
        self.value.config(text=value if value else "—", fg=TEXT_DIM if value else TEXT_MUTED)

    def _copy(self):
        if not self._hash:
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(self._hash)
            self.copy_btn.config(text="COPIED")
            self.after(1200, lambda: self.copy_btn.config(text="COPY"))
        except tk.TclError:
            pass


class TachoBar(tk.Canvas):
    """Hairline progress bar used for build and verification progress."""

    def __init__(self, master, width=700, height=4, bg=BG, **kw):
        super().__init__(master, width=width, height=height, bg=bg,
                         highlightthickness=0, **kw)
        self.w, self.h = width, height
        self.value = 0.0
        self._target = 0.0
        self._alive = True
        self._track = None
        self._fill = None
        self.bind("<Destroy>", lambda e: setattr(self, "_alive", False))
        self.bind("<Configure>", lambda e: self._build())
        self._build()

    def _build(self):
        if not self._alive:
            return
        self.delete("all")
        width = max(100, self.winfo_width() or self.w)
        self._track = rounded_rect(self, 0, 1, width - 1, self.h - 1, 2,
                                   fill=LINE_SOFT, outline="")
        self._fill = rounded_rect(self, 0, 1, 1, self.h - 1, 2,
                                  fill=BLUE, outline="")
        self._paint()

    def set_value(self, value, animate=True):
        self._target = max(0.0, min(1.0, float(value)))
        if animate:
            self._tick()
        else:
            self.value = self._target
            self._paint()

    def _tick(self):
        if not self._alive:
            return
        delta = self._target - self.value
        if abs(delta) < 0.01:
            self.value = self._target
            self._paint()
            return
        self.value += delta * 0.3
        self._paint()
        self.after(30, self._tick)

    def _paint(self):
        if not self._fill:
            return
        width = max(100, self.winfo_width() or self.w)
        fill_w = max(0, int(round(self.value * (width - 2))))
        if fill_w < 4:
            self.itemconfig(self._fill, state="hidden")
            return
        self.itemconfig(self._fill, state="normal")
        self.coords(self._fill, *_rr_points(0, 1, fill_w, self.h - 1, 2))
        color = GREEN if self.value >= 0.999 else BLUE
        self.itemconfig(self._fill, fill=color)


class StatusPanel(tk.Frame):
    """One-line status readout with a coloured dot."""

    def __init__(self, master, bg=CARD_BG, **kw):
        super().__init__(master, bg=bg, **kw)
        self._bg = bg
        self.dot = tk.Canvas(self, width=12, height=12, bg=bg,
                             highlightthickness=0)
        self.dot.pack(side="left", pady=6)
        self.dot.create_oval(2, 2, 10, 10, fill=TEXT_MUTED, outline="")
        text_frame = tk.Frame(self, bg=bg)
        text_frame.pack(side="left", fill="x", expand=True, padx=(8, 0))
        self.msg = tk.Label(text_frame, text="STANDBY", bg=bg, fg=TEXT_MUTED,
                            font=(FONT_MONO, 8, "bold"), anchor="w")
        self.msg.pack(fill="x")
        self.detail = tk.Label(text_frame, text="", bg=bg, fg=TEXT_MUTED,
                               font=(FONT_UI, 8), anchor="w")
        self.detail.pack(fill="x")

    @staticmethod
    def _trim(text, limit):
        text = text or ""
        return text if len(text) <= limit else text[:limit - 1] + "…"

    def _paint(self, color, msg, detail=""):
        self.dot.delete("all")
        self.dot.create_oval(2, 2, 10, 10, fill=color, outline="")
        self.msg.config(text=self._trim(msg, 32), fg=color)
        self.detail.config(text=self._trim(detail, 46))

    def set_idle(self):
        self._paint(TEXT_MUTED, "STANDBY", "Ready when you are.")

    def set_verifying(self):
        self._paint(GOLD, "VERIFYING...", "Hashing id5.elf and checking saves.")

    def set_building(self, detail=""):
        self._paint(GOLD, "BUILDING PORT", detail)

    def set_ok(self, text="VERIFIED", detail=""):
        self._paint(GREEN, text, detail)

    def set_error(self, text):
        self._paint(RED, text, "")

    def set_running(self, test_mode=False):
        self._paint(GREEN, "TEST MODE RUNNING" if test_mode else "ENGINE RUNNING",
                    "Close the game window to return to the launcher.")

    def set_checking_update(self):
        self._paint(GOLD, "CHECKING UPDATE...",
                    "Asking GitHub Releases for the latest version.")

    def set_downloading_update(self, detail=""):
        self._paint(GOLD, "DOWNLOADING UPDATE", detail)

    def set_installing_update(self):
        self._paint(GOLD, "INSTALLING UPDATE",
                    "The launcher will close, update, and reopen.")

    def set_update_ready(self, version):
        self._paint(GREEN, "UPDATE AVAILABLE",
                    "Click UPDATE to install v%s." % _version_text(version))


# ---------------------------------------------------------------------------
# Keyboard controls (schema 2: friendly WASD-free layout)
#
# Friendly defaults: arrows steer / gas / brake, U/D gear up/down, C or 5
# coin, Enter start, Backspace service/back, V view, M music, F7 card.
# ---------------------------------------------------------------------------
def keysym_to_token(keysym):
    """Map a Tk keysym to a Linux Loader controls.ini token."""
    if not keysym:
        return ""
    special = {
        "Return": "KEY_Return", "KP_Enter": "KEY_KP_Enter",
        "Escape": "KEY_Escape", "BackSpace": "KEY_Backspace",
        "space": "KEY_Space", "Tab": "KEY_Tab",
        "Left": "KEY_Left", "Right": "KEY_Right",
        "Up": "KEY_Up", "Down": "KEY_Down",
        "Prior": "KEY_Prior", "Next": "KEY_Next",
        "Home": "KEY_Home", "End": "KEY_End",
        "Delete": "KEY_Delete", "Insert": "KEY_Insert",
        "comma": "KEY_,", "period": "KEY_.", "minus": "KEY_-",
        "equal": "KEY_=", "slash": "KEY_/", "backslash": "KEY_\\",
        "semicolon": "KEY_;", "apostrophe": "KEY_'",
        "bracketleft": "KEY_[", "bracketright": "KEY_]",
        "grave": "KEY_`",
    }
    if keysym in special:
        return special[keysym]
    if len(keysym) == 1:
        return "KEY_" + keysym.upper()
    if re.fullmatch(r"[Ff]([1-9]|1[0-2])", keysym):
        return "KEY_" + keysym.upper()
    return ""


def token_label(token):
    """Human label for a controls.ini token, for the controls window."""
    token = (token or "").strip()
    if not token:
        return "—"
    labels = {
        "KEY_Return": "ENTER", "KEY_KP_Enter": "KP ENTER",
        "KEY_Backspace": "BACKSPACE", "KEY_Escape": "ESC",
        "KEY_Space": "SPACE", "KEY_Tab": "TAB",
        "KEY_Left": "←", "KEY_Right": "→",
        "KEY_Up": "↑", "KEY_Down": "↓",
        "KEY_Home": "HOME", "KEY_End": "END",
        "KEY_Delete": "DEL", "KEY_Insert": "INS",
        "KEY_Prior": "PGUP", "KEY_Next": "PGDN",
    }
    if token in labels:
        return labels[token]
    if token.startswith("KEY_"):
        return token[4:].upper()
    if token.startswith("GC0_BUTTON_"):
        return "PAD " + token[len("GC0_BUTTON_"):].replace("_", " ")
    if token.startswith("JOY0_BUTTON_"):
        return "JOY " + token[len("JOY0_BUTTON_"):]
    return token


def get_ini_value(path, section, key):
    """Read one key from an ini-style file (case-insensitive sections)."""
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    current = ""
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            current = stripped[1:-1].strip().lower()
            continue
        if current == section.lower() and "=" in line and not stripped.startswith("#"):
            name, _, value = line.partition("=")
            if name.strip().lower() == key.lower():
                return value.strip()
    return ""


def first_token(value):
    """First comma-separated token of an ini value."""
    if not value:
        return ""
    return value.split(",")[0].strip()


def _ini_lines(path):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def _write_ini_line(lines, section, key, new_value):
    """Replace (or insert) one ini key inside its section. Returns (lines, changed)."""
    current = ""
    target_idx = None
    insert_idx = None
    section_end = None
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if current == section.lower() and section_end is None:
                section_end = i
            current = stripped[1:-1].strip().lower()
            if current == section.lower():
                insert_idx = i + 1
            continue
        if current == section.lower() and "=" in line and not stripped.startswith("#"):
            name = line.partition("=")[0].strip()
            if name.lower() == key.lower():
                target_idx = i
    if section_end is None:
        section_end = len(lines)
    new_line = "%s = %s" % (key, new_value)
    if target_idx is not None:
        if lines[target_idx].strip() == new_line:
            return lines, False
        lines[target_idx] = new_line
        return lines, True
    if insert_idx is None:
        if lines and lines[-1].strip():
            lines.append("")
        lines.append("[%s]" % section)
        lines.append(new_line)
    else:
        lines.insert(section_end if section_end is not None else insert_idx, new_line)
    return lines, True


def set_ini_key(path, section, key, token):
    """Set an ini key, replacing only its keyboard tokens.

    Gamepad/mouse tokens already on the line are kept, so rebinding a key
    never breaks controller play. Returns True when the file changed.
    """
    return set_ini_keyboard_tokens(path, section, key, [token])


def set_ini_keyboard_tokens(path, section, key, tokens):
    """Replace the KEY_* tokens of one binding, keeping the rest intact."""
    path = Path(path)
    lines = _ini_lines(path)
    current = ""
    old_value = ""
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            current = stripped[1:-1].strip().lower()
            continue
        if current == section.lower() and "=" in line and not stripped.startswith("#"):
            name, _, value = line.partition("=")
            if name.strip().lower() == key.lower():
                old_value = value.strip()
    kept = [t.strip() for t in old_value.split(",")
            if t.strip() and not t.strip().upper().startswith("KEY_")]
    new_tokens = [t for t in tokens if t]
    merged = new_tokens + kept
    new_value = ", ".join(merged)
    if new_value == old_value and old_value:
        return False
    lines, changed = _write_ini_line(lines, section, key, new_value)
    if changed:
        try:
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        except OSError:
            return False
    return changed


# Friendly keyboard defaults (schema 2). Only the first KEY_* token of each
# binding is replaced; gamepad bindings in controls.ini are preserved.
CONTROL_KEYBOARD_DEFAULTS = {
    ("Common", "P1_Coin"): "KEY_C",
    ("Common", "P1_Start"): "KEY_Return",
    ("Common", "P1_Service"): "KEY_Backspace",
    ("Common", "Test"): "KEY_T",
    ("Driving", "P1_Steer_Left"): "KEY_Left",
    ("Driving", "P1_Steer_Right"): "KEY_Right",
    ("Driving", "P1_Gas_Digital"): "KEY_Up",
    ("Driving", "P1_Brake_Digital"): "KEY_Down",
    ("Driving", "GearUp"): "KEY_U",
    ("Driving", "GearDown"): "KEY_D",
    ("Driving", "ViewChange"): "KEY_V",
    ("Driving", "MusicChange"): "KEY_M",
}

# Rows shown in the Keyboard Controls window: (caption, section, key, extras).
CONTROL_ROWS = [
    ("Insert coin", "Common", "P1_Coin", ("KEY_5",)),
    ("Start / confirm", "Common", "P1_Start", ("KEY_Space", "KEY_1")),
    ("Service / back", "Common", "P1_Service", ()),
    ("Test button", "Common", "Test", ("KEY_F1",)),
    ("Steer left", "Driving", "P1_Steer_Left", ()),
    ("Steer right", "Driving", "P1_Steer_Right", ()),
    ("Accelerate", "Driving", "P1_Gas_Digital", ()),
    ("Brake", "Driving", "P1_Brake_Digital", ()),
    ("Gear up", "Driving", "GearUp", ()),
    ("Gear down", "Driving", "GearDown", ()),
    ("View change", "Driving", "ViewChange", ()),
    ("Music change", "Driving", "MusicChange", ()),
    ("Exit game", "Common", "ExitGame", ()),
]


def apply_default_controls(path):
    """Apply the friendly keyboard defaults once. Returns True if changed."""
    path = Path(path)
    if not path.is_file():
        return False
    changed = False
    for (section, key), token in CONTROL_KEYBOARD_DEFAULTS.items():
        current = first_token(get_ini_value(path, section, key))
        if current.upper() != token.upper():
            if set_ini_keyboard_tokens(path, section, key, [token]):
                changed = True
    return changed


class ControlsWindow(tk.Toplevel):
    """Rebind the keyboard keys; gamepad bindings are always kept."""

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.path = app.controls_ini_path
        self.rows = {}
        self._capturing = None
        self.title("INITIAL D  |  KEYBOARD CONTROLS")
        self.configure(bg=BG)
        try:
            self.iconbitmap(default=str(ICON_PATH))
        except Exception:
            pass
        self.geometry("560x650")
        self.resizable(False, False)
        self.transient(app)
        self.grab_set()
        self.update_idletasks()
        self.geometry("+%d+%d" % (
            app.winfo_x() + (app.winfo_width() - 560) // 2,
            app.winfo_y() + (app.winfo_height() - 650) // 2,
        ))
        self._build()
        self.update_idletasks()
        apply_dark_titlebar(self)
        self.bind("<Escape>", lambda e: self._cancel() if self._capturing else self.destroy())
        self.bind("<KeyPress>", self._on_key)

    def _build(self):
        head = tk.Frame(self, bg=BG)
        head.pack(fill="x", padx=28, pady=(22, 0))
        tk.Label(head, text="///  INPUT MAPPING", bg=BG, fg=BLUE,
                 font=(FONT_MONO, 7, "bold")).pack(anchor="w")
        tk.Label(head, text="KEYBOARD CONTROLS", bg=BG, fg=TEXT,
                 font=(FONT_DISPLAY, 18)).pack(anchor="w", pady=(2, 0))
        tk.Label(head, text="Click a key, then press a new one. Gamepad bindings are kept.",
                 bg=BG, fg=TEXT_DIM, font=(FONT_UI, 9)).pack(anchor="w", pady=(2, 0))
        tk.Label(head, text=str(self.path), bg=BG, fg=TEXT_MUTED,
                 font=(FONT_MONO, 7)).pack(anchor="w", pady=(4, 0))

        box = tk.Frame(self, bg=CARD_BG, highlightthickness=1,
                       highlightbackground=LINE)
        box.pack(fill="x", padx=28, pady=(14, 0))
        for caption, section, key, extras in CONTROL_ROWS:
            row = tk.Frame(box, bg=CARD_BG)
            row.pack(fill="x", padx=14, pady=3)
            tk.Label(row, text=caption, bg=CARD_BG, fg=TEXT_DIM,
                     font=(FONT_UI, 9), anchor="w").pack(side="left")
            value = first_token(get_ini_value(self.path, section, key))
            btn = tk.Label(row, text=token_label(value), bg=CARD_HI, fg=GOLD,
                           font=(FONT_MONO, 8, "bold"), cursor="hand2",
                           padx=10, pady=3, width=12, anchor="center")
            btn.pack(side="right")
            btn.bind("<Button-1>",
                     lambda e, s=section, k=key, x=extras, b=btn: self._begin(s, k, x, b))
            btn.bind("<Enter>", lambda e, b=btn: b.config(fg=BLUE))
            btn.bind("<Leave>", lambda e, b=btn: b.config(fg=GOLD))
            self.rows[(section, key)] = btn

        tk.Label(self, text="↑ ↓ ← → are also menu navigation. Rebinding them changes menu movement too.",
                 bg=BG, fg=TEXT_MUTED, font=(FONT_UI, 8), wraplength=510,
                 justify="left", anchor="w").pack(fill="x", padx=28, pady=(10, 0))
        self.flash_var = tk.StringVar(value="Changes apply the next time you launch the game.")
        tk.Label(self, textvariable=self.flash_var, bg=BG, fg=TEXT_DIM,
                 font=(FONT_UI, 8), anchor="w").pack(fill="x", padx=28, pady=(4, 0))

        buttons = tk.Frame(self, bg=BG)
        buttons.pack(side="bottom", fill="x", padx=28, pady=(10, 18))
        SkewButton(buttons, "RESET DEFAULTS", self._reset,
                   width=170, height=40, style="gold", text_size=10, bg=BG).pack(side="left")
        SkewButton(buttons, "OPEN FILE", self._open_file,
                   width=140, height=40, style="ghost", text_size=10, bg=BG).pack(
            side="left", padx=(10, 0))
        SkewButton(buttons, "CLOSE", self.destroy,
                   width=120, height=40, style="danger", text_size=10, bg=BG).pack(side="right")

    def _begin(self, section, key, extras, button):
        self._cancel()
        self._capturing = (section, key, extras, button)
        button.config(text="PRESS A KEY…", fg=BLUE)
        self.flash_var.set("Press a key for %s — ESC cancels." % key.replace("_", " "))

    def _end_hover(self, button, section, key):
        value = first_token(get_ini_value(self.path, section, key))
        button.config(text=token_label(value), fg=GOLD)

    def _cancel(self):
        if self._capturing:
            section, key, extras, button = self._capturing
            self._capturing = None
            self._end_hover(button, section, key)
            self.flash_var.set("Rebind cancelled.")

    def _flash(self, text):
        self.flash_var.set(text)
        self.after(3000, lambda: self.flash_var.set(
            "Changes apply the next time you launch the game."))

    def _on_key(self, event):
        if not self._capturing:
            return
        if event.keysym == "Escape":
            self._cancel()
            return "break"
        token = keysym_to_token(event.keysym)
        if not token:
            self.flash_var.set("That key cannot be used. Press a letter, number, arrow or F-key.")
            return "break"
        section, key, extras, button = self._capturing
        self._capturing = None
        set_ini_keyboard_tokens(self.path, section, key, [token])
        self._end_hover(button, section, key)
        self._flash("%s is now %s." % (key.replace("_", " "), token_label(token)))
        return "break"

    def _backup(self):
        try:
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            dest = self.path.with_name(self.path.name + "." + stamp + ".bak")
            shutil.copy2(self.path, dest)
            return dest
        except OSError:
            return None

    def _reset(self):
        self._backup()
        for (section, key), token in CONTROL_KEYBOARD_DEFAULTS.items():
            set_ini_keyboard_tokens(self.path, section, key, [token])
            if (section, key) in self.rows:
                self.rows[(section, key)].config(text=token_label(token))
        self._flash("Default PC bindings restored. Gamepad bindings were kept.")

    def _open_file(self):
        try:
            os.startfile(self.path)
        except OSError:
            messagebox.showinfo("OPEN FILE", "Could not open:\n%s" % self.path)


class MusicWindow(tk.Toplevel):
    """Replace one race BGM in the port's AFS archive."""

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self._busy = False
        self._last_progress = 0.0
        self.title("INITIAL D  |  CUSTOM MUSIC")
        self.configure(bg=BG)
        try:
            self.iconbitmap(default=str(ICON_PATH))
        except Exception:
            pass
        self.geometry("620x580")
        self.resizable(False, False)
        self.transient(app)
        self.grab_set()
        self.update_idletasks()
        self.geometry("+%d+%d" % (
            app.winfo_x() + (app.winfo_width() - 620) // 2,
            app.winfo_y() + (app.winfo_height() - 580) // 2,
        ))
        self._build()
        self.update_idletasks()
        apply_dark_titlebar(self)
        self.protocol("WM_DELETE_WINDOW", self._close)
        self._refresh()

    def _build(self):
        head = tk.Frame(self, bg=BG)
        head.pack(fill="x", padx=28, pady=(22, 0))
        tk.Label(head, text="///  SOUND  ·  RACE BGM", bg=BG, fg=BLUE,
                 font=(FONT_MONO, 7, "bold")).pack(anchor="w")
        tk.Label(head, text="CUSTOM MUSIC", bg=BG, fg=TEXT,
                 font=(FONT_DISPLAY, 18)).pack(anchor="w", pady=(2, 0))
        tk.Label(head, text="Replace a race BGM with a CRI ADX file or a 16-bit PCM "
                            "WAV. WAV files are converted on this PC.",
                 bg=BG, fg=TEXT_DIM, font=(FONT_UI, 9),
                 wraplength=550, justify="left").pack(anchor="w", pady=(2, 0))

        source = tk.Frame(self, bg=CARD_BG, highlightthickness=1,
                          highlightbackground=LINE)
        source.pack(fill="x", padx=28, pady=(14, 0))
        tk.Label(source, text="01 · AUDIO FILE", bg=CARD_BG, fg=TEXT,
                 font=(FONT_DISPLAY, 10)).pack(anchor="w", padx=14, pady=(10, 4))
        row = tk.Frame(source, bg=CARD_BG)
        row.pack(fill="x", padx=14, pady=(0, 12))
        self.adx_var = tk.StringVar(value="")
        tk.Entry(row, textvariable=self.adx_var, bg=CARD_HI, fg=TEXT,
                 insertbackground=BLUE, relief="flat", font=(FONT_MONO, 8),
                 highlightthickness=1, highlightbackground=LINE).pack(
            side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
        TextButton(row, "CHOOSE FILE", self._choose, fg=GOLD, hover=BLUE,
                   bg=CARD_HI).pack(side="right")

        slot_row = tk.Frame(source, bg=CARD_BG)
        slot_row.pack(fill="x", padx=14, pady=(0, 12))
        tk.Label(slot_row, text="BGM SLOT", bg=CARD_BG, fg=TEXT_DIM,
                 font=(FONT_MONO, 7, "bold")).pack(side="left")
        self.slot_var = tk.IntVar(value=1)
        tk.Spinbox(slot_row, from_=1, to=BGM_SLOT_COUNT, width=4,
                   textvariable=self.slot_var, justify="center",
                   bg=CARD_HI, fg=TEXT, buttonbackground=CARD_HI,
                   insertbackground=BLUE, relief="flat",
                   font=(FONT_MONO, 9, "bold")).pack(side="left", padx=(8, 8))
        tk.Label(slot_row, text="race BGM 1–%d in data\\SOUND\\inid5.afs" % BGM_SLOT_COUNT,
                 bg=CARD_BG, fg=TEXT_MUTED, font=(FONT_UI, 8)).pack(side="left")

        archive = tk.Frame(self, bg=CARD_BG, highlightthickness=1,
                           highlightbackground=LINE)
        archive.pack(fill="x", padx=28, pady=(10, 0))
        tk.Label(archive, text="02 · PORT ARCHIVE", bg=CARD_BG, fg=TEXT,
                 font=(FONT_DISPLAY, 10)).pack(anchor="w", padx=14, pady=(10, 4))
        self.archive_var = tk.StringVar(value="Checking the port...")
        tk.Label(archive, textvariable=self.archive_var, bg=CARD_BG, fg=TEXT_DIM,
                 font=(FONT_UI, 8), anchor="w", justify="left",
                 wraplength=540).pack(fill="x", padx=14)
        self.progress = tk.Canvas(archive, height=8, bg=CARD_BG,
                                  highlightthickness=0)
        self.progress.pack(fill="x", padx=14, pady=(8, 0))
        self._progress_item = self.progress.create_rectangle(
            0, 1, 0, 7, fill=GOLD, outline="")
        buttons = tk.Frame(archive, bg=CARD_BG)
        buttons.pack(fill="x", padx=14, pady=(8, 12))
        self.apply_btn = SkewButton(buttons, "INJECT BGM", self._apply,
                                    width=180, height=38, style="gold",
                                    text_size=10, bg=CARD_BG)
        self.apply_btn.pack(side="left")
        self.restore_btn = TextButton(buttons, "RESTORE ORIGINAL", self._restore,
                                      fg=RED_GLOW, hover=RED, bg=CARD_HI)
        self.restore_btn.pack(side="left", padx=(10, 0))
        TextButton(buttons, "OPEN SOUND FOLDER", self._open_folder,
                   fg=TEXT_DIM, hover=BLUE, bg=CARD_HI).pack(
            side="right")

        self.log_var = tk.StringVar(
            value="Pick a .adx or .wav file. The source dump is never touched.")
        tk.Label(self, textvariable=self.log_var, bg=BG, fg=TEXT_MUTED,
                 font=(FONT_UI, 8), wraplength=560, justify="left",
                 anchor="w").pack(fill="x", padx=28, pady=(10, 0))

        note = tk.Frame(self, bg=BG)
        note.pack(fill="x", padx=28, pady=(8, 0))
        for text in ("First injection renames the archive to inid5.afs.original (no copy).",
                     "Every later injection builds from the current archive and keeps that backup.",
                     "RESTORE ORIGINAL puts the untouched archive back instantly."):
            tk.Label(note, text="·  " + text, bg=BG, fg=TEXT_MUTED,
                     font=(FONT_UI, 7), anchor="w").pack(fill="x")

        SkewButton(self, "CLOSE", self._close, width=140, height=38,
                   style="ghost", text_size=9, bg=BG).pack(
            side="bottom", anchor="e", padx=28, pady=(8, 18))
        self.bind("<Escape>", lambda event: self._close())

    def _refresh(self):
        port = self.app.game_var.get().strip()
        if not port or not (Path(port) / "id5.elf").exists():
            self.archive_var.set("Build the port first. Custom music edits the port copy only.")
            self.apply_btn.set(enabled=False, style="ghost")
            self.restore_btn.config(fg=TEXT_MUTED)
            return
        info = custom_music_status(port)
        if not info["ready"] and not info["has_original"]:
            self.archive_var.set("Archive not found:\n" + str(info["afs"]))
            self.apply_btn.set(enabled=False, style="ghost")
            return
        parts = []
        if info["ready"]:
            parts.append("inid5.afs  ·  %s  ·  %d entries" % (
                human_size(info["size"]), info["count"]))
        else:
            parts.append("inid5.afs is missing; the original backup can be restored.")
        if info["has_original"]:
            parts.append("Original backup present (inid5.afs.original).")
        else:
            parts.append("No backup yet; the first injection creates it.")
        if info["error"]:
            parts.append("Archive error: " + info["error"])
        self.archive_var.set("\n".join(parts))
        self.apply_btn.set(enabled=not self._busy, style="gold")
        self.restore_btn.config(fg=RED_GLOW if info["has_original"] else TEXT_MUTED)

    def _choose(self):
        path = filedialog.askopenfilename(
            title="Choose a music file",
            filetypes=(("Supported audio", "*.adx *.wav"),
                       ("CRI ADX audio", "*.adx"),
                       ("16-bit PCM WAV", "*.wav"),
                       ("All files", "*.*")))
        if path:
            self.adx_var.set(path)

    def _open_folder(self):
        port = self.app.game_var.get().strip()
        folder = Path(port) / "data" / "SOUND" if port else None
        if not folder or not folder.exists():
            messagebox.showinfo("SOUND FOLDER", "Build the port first.")
            return
        try:
            os.startfile(str(folder))
        except OSError as exc:
            messagebox.showinfo("SOUND FOLDER", "Could not open:\n%s" % exc)

    def _set_busy(self, busy, message=""):
        self._busy = busy
        self.apply_btn.set(enabled=not busy, style="ghost" if busy else "gold")
        self.restore_btn.config(fg=TEXT_MUTED if busy else RED_GLOW)
        if message:
            self.log_var.set(message)

    def _set_progress(self, done, total, label="Rebuilding the archive"):
        width = max(1, self.progress.winfo_width())
        fraction = min(1.0, done / float(total)) if total else 1.0
        self.progress.coords(self._progress_item, 0, 1, int(width * fraction), 7)
        now = time.monotonic()
        if now - self._last_progress > 0.15:
            self._last_progress = now
            self.log_var.set("%s... %d%%" % (label, int(fraction * 100)))

    def _apply(self):
        if self._busy:
            return
        port = self.app.game_var.get().strip()
        source = self.adx_var.get().strip()
        if not port or not (Path(port) / "id5.elf").exists():
            messagebox.showinfo("CUSTOM MUSIC", "Build the port first.")
            return
        if self.app._running:
            messagebox.showinfo("CUSTOM MUSIC",
                                "Close the game before changing its audio archive.")
            return
        if not source:
            messagebox.showinfo("CUSTOM MUSIC", "Choose a .wav or .adx file first.")
            return
        source = Path(source)
        if not source.is_file():
            messagebox.showerror("CUSTOM MUSIC", "The selected file does not exist.")
            return
        suffix = source.suffix.lower()
        try:
            if suffix == ".adx":
                meta = validate_adx(source)
                kind = "CRI ADX"
            elif suffix == ".wav":
                meta = inspect_wav(source)
                kind = "16-bit PCM WAV"
            else:
                raise ValueError("choose a .wav or .adx file")
        except ValueError as exc:
            messagebox.showerror("CUSTOM MUSIC", "This file cannot be used:\n\n%s" % exc)
            return
        slot = max(1, min(BGM_SLOT_COUNT, int(self.slot_var.get())))
        duration = meta["samples"] / float(meta["rate"])
        conversion = ("\n\nIt will be converted to CRI ADX on this PC." if suffix == ".wav"
                      else "")
        if not messagebox.askyesno(
                "INJECT BGM",
                "Replace BGM slot %d with:\n\n%s\n\n"
                "%s · %d channel(s) · %d Hz · %.1f s%s\n\n"
                "The first injection renames the original archive; RESTORE ORIGINAL "
                "puts it back. Continue?" % (
                    slot, source.name, kind, meta["channels"], meta["rate"],
                    duration, conversion)):
            return
        self._set_busy(True, "Preparing the audio file...")
        self.progress.coords(self._progress_item, 0, 1, 0, 7)

        def worker():
            def progress(done, total):
                try:
                    self.after(0, self._set_progress, done, total)
                except Exception:
                    pass

            def encode_progress(done, total):
                try:
                    self.after(0, self._set_progress, done, total,
                               "Encoding WAV to ADX")
                except Exception:
                    pass

            try:
                target = source
                if suffix == ".wav":
                    target = DATA_DIR / "music" / ("slot-%02d.adx" % slot)
                    status = custom_music_status(port)
                    base = status["original"] if status["has_original"] else status["afs"]
                    if not base.is_file():
                        raise ValueError("the original audio archive is missing")
                    template = DATA_DIR / "music" / ("slot-%02d-template.adx" % slot)
                    extract_afs_entry(base, slot - 1, template)
                    target, _ = convert_wav_to_adx(
                        source, target, encode_progress, template=template)
                sound, size, backup = inject_custom_bgm(
                    port, slot - 1, target, progress)
            except Exception as exc:
                self.after(0, self._done_error, exc)
                return
            self.after(0, self._done_ok, slot, size, sound, backup, target)

        threading.Thread(target=worker, daemon=True).start()

    def _done_ok(self, slot, size, sound, backup, target):
        self._set_busy(False, "BGM slot %d updated (%s). Start the game to hear it." % (
            slot, human_size(size)))
        self.progress.coords(self._progress_item, 0, 1, self.progress.winfo_width(), 7)
        self._refresh()
        messagebox.showinfo(
            "CUSTOM MUSIC",
            "BGM slot %d replaced with %s.\n\nADX file:\n%s\n\nBackup:\n%s\n\n"
            "Start the game and select that BGM during race setup." % (
                slot, human_size(size), target, backup))

    def _done_error(self, exc):
        self._set_busy(False, "The archive was not changed: %s" % exc)
        self.progress.coords(self._progress_item, 0, 1, 0, 7)
        self._refresh()
        messagebox.showerror("CUSTOM MUSIC", "Could not inject the BGM:\n\n%s" % exc)

    def _restore(self):
        if self._busy:
            return
        port = self.app.game_var.get().strip()
        if not port:
            return
        info = custom_music_status(port)
        if not info["has_original"]:
            messagebox.showinfo("RESTORE ORIGINAL", "No original archive backup exists yet.")
            return
        if not messagebox.askyesno(
                "RESTORE ORIGINAL",
                "Put the untouched inid5.afs back?\n\n"
                "All custom BGM entries will be removed."):
            return
        try:
            restore_custom_bgm(port)
        except OSError as exc:
            messagebox.showerror("RESTORE ORIGINAL", "Could not restore:\n%s" % exc)
            return
        self._refresh()
        self.log_var.set("Original archive restored.")
        messagebox.showinfo("RESTORE ORIGINAL", "The untouched inid5.afs is back in place.")

    def _close(self):
        if self._busy:
            messagebox.showinfo("CUSTOM MUSIC", "Wait for the archive rebuild to finish.")
            return
        self.destroy()


class GarageWindow(tk.Toplevel):
    """Explain the tuning flow and apply a full tune to a finished card."""

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("INITIAL D  |  GARAGE / FULL TUNE")
        self.configure(bg=BG)
        try:
            self.iconbitmap(default=str(ICON_PATH))
        except Exception:
            pass
        self.geometry("640x620")
        self.resizable(False, False)
        self.transient(app)
        self.grab_set()
        self.update_idletasks()
        self.geometry("+%d+%d" % (
            app.winfo_x() + (app.winfo_width() - 640) // 2,
            app.winfo_y() + (app.winfo_height() - 620) // 2,
        ))
        self._build()
        self.update_idletasks()
        apply_dark_titlebar(self)
        self.bind("<Escape>", lambda event: self.destroy())
        self._refresh()

    def _build(self):
        head = tk.Frame(self, bg=BG)
        head.pack(fill="x", padx=28, pady=(22, 0))
        tk.Label(head, text="///  GARAGE  ·  TUNING", bg=BG, fg=BLUE,
                 font=(FONT_MONO, 7, "bold")).pack(anchor="w")
        tk.Label(head, text="FULL TUNE + MAX POINTS", bg=BG, fg=TEXT,
                 font=(FONT_DISPLAY, 18)).pack(anchor="w", pady=(2, 0))
        tk.Label(head, text="Unlock every upgrade for every car on a finished card "
                            "while keeping 999,999 D-Points to spend.",
                 bg=BG, fg=TEXT_DIM, font=(FONT_UI, 9),
                 wraplength=570, justify="left").pack(anchor="w", pady=(2, 0))

        card = tk.Frame(self, bg=CARD_BG, highlightthickness=1,
                        highlightbackground=LINE)
        card.pack(fill="x", padx=28, pady=(14, 0))
        tk.Label(card, text="01 · CARD STATUS", bg=CARD_BG, fg=TEXT,
                 font=(FONT_DISPLAY, 10)).pack(anchor="w", padx=14, pady=(10, 4))
        self.card_var = tk.StringVar(value="Checking the port...")
        tk.Label(card, textvariable=self.card_var, bg=CARD_BG, fg=TEXT_DIM,
                 font=(FONT_UI, 9), anchor="w", justify="left",
                 wraplength=540).pack(fill="x", padx=14, pady=(0, 10))

        steps = tk.Frame(self, bg=CARD_BG, highlightthickness=1,
                         highlightbackground=LINE)
        steps.pack(fill="x", padx=28, pady=(10, 0))
        tk.Label(steps, text="02 · HOW TO REACH THE UPGRADE MENU", bg=CARD_BG, fg=TEXT,
                 font=(FONT_DISPLAY, 10)).pack(anchor="w", padx=14, pady=(10, 4))
        for line in (
                "1. Insert a coin with C (or 5) and press ENTER.",
                "2. Load your card, then choose the GARAGE option.",
                "3. Select the car and confirm with ENTER to enter tuning.",
                "4. BACKSPACE acts as the brake/back key in menus; if the game "
                "shows a BACK option, select it with the arrows."):
            tk.Label(steps, text=line, bg=CARD_BG, fg=TEXT_DIM,
                     font=(FONT_UI, 9), anchor="w", justify="left",
                     wraplength=540).pack(fill="x", padx=14)
        tk.Frame(steps, bg=CARD_BG, height=6).pack(fill="x")

        keys = tk.Frame(self, bg=CARD_BG, highlightthickness=1,
                        highlightbackground=LINE)
        keys.pack(fill="x", padx=28, pady=(10, 0))
        tk.Label(keys, text="03 · QUICK KEYS", bg=CARD_BG, fg=TEXT,
                 font=(FONT_DISPLAY, 10)).pack(anchor="w", padx=14, pady=(10, 4))
        quick = tk.Frame(keys, bg=CARD_BG)
        quick.pack(fill="x", padx=14, pady=(0, 10))
        quick.grid_columnconfigure(0, weight=1)
        quick.grid_columnconfigure(1, weight=1)
        quick.grid_columnconfigure(2, weight=1)
        for row_idx, trio in enumerate((
                (("↑ ↓", "GAS / BRAKE"), ("← →", "STEER"), ("U / D", "GEAR")),
                (("C / 5", "COIN"), ("ENTER", "CONFIRM"), ("BACKSPACE", "BACK")),
        )):
            for col_idx, (key, label) in enumerate(trio):
                cell = tk.Frame(quick, bg=CARD_BG)
                cell.grid(row=row_idx, column=col_idx, sticky="w", pady=2)
                tk.Label(cell, text=key, bg=CARD_BG, fg=GOLD,
                         font=(FONT_MONO, 8, "bold")).pack(side="left")
                tk.Label(cell, text=label, bg=CARD_BG, fg=TEXT_MUTED,
                         font=(FONT_MONO, 6)).pack(side="left", padx=(5, 0))

        buttons = tk.Frame(self, bg=BG)
        buttons.pack(side="bottom", fill="x", padx=28, pady=(12, 18))
        SkewButton(buttons, "FULL TUNE · MT", lambda: self._tune("MT"),
                   width=170, height=42, style="gold", text_size=11, bg=BG).pack(side="left")
        SkewButton(buttons, "FULL TUNE · AT", lambda: self._tune("AT"),
                   width=170, height=42, style="gold", text_size=11, bg=BG).pack(
            side="left", padx=(10, 0))
        TextButton(buttons, "OPEN CONTROLS", self._controls,
                   fg=TEXT_DIM, hover=BLUE, bg=CARD_HI).pack(side="left", padx=(14, 0))
        SkewButton(buttons, "CLOSE", self.destroy,
                   width=120, height=42, style="ghost", text_size=10, bg=BG).pack(side="right")

    def _refresh(self):
        port = self.app.game_var.get().strip()
        if not port or not (Path(port) / "id5.elf").exists():
            self.card_var.set("Build the port first. Full tune edits a finished card in the port.")
            return
        saves = scan_saves(port)
        good = saves["good"]
        if good:
            card = good[0]
            self.card_var.set("%s · %s D-Points · %d car(s)" % (
                card["name"], format(card["points"], ","), card["cars"]))
        elif saves["bad"]:
            self.card_var.set("No finished card yet (%s). Finish a race through "
                              "GAME OVER and let the card eject, then tune it here."
                              % saves["bad"][0]["reason"])
        else:
            self.card_var.set("No ID card found in the port yet. Create one in-game first.")

    def _tune(self, mode):
        if self.app._running:
            messagebox.showinfo("FULL TUNE", "Close the game before tuning the card.")
            return
        port = self.app.game_var.get().strip()
        if not port or not (Path(port) / "id5.elf").exists():
            messagebox.showinfo("FULL TUNE", "Build the port first.")
            return
        saves = scan_saves(port)
        if not saves["good"]:
            messagebox.showinfo("FULL TUNE", "No finished card to tune yet.")
            return
        card = saves["good"][0]
        tune_label = "MT (FF FF)" if mode == "MT" else "AT (FF 7F)"
        if not messagebox.askyesno(
                "FULL TUNE " + mode,
                "Unlock every upgrade for %s's cars (%s) and set 999,999 D-Points?\n\n"
                "A backup is saved in save-backup\\fulltune-... first." % (
                    card["name"], tune_label)):
            return
        try:
            name, points, backup = tune_card(card["path"], mode)
        except (OSError, ValueError) as exc:
            messagebox.showerror("FULL TUNE", "Could not tune the card:\n%s" % exc)
            return
        self._refresh()
        self.app.status.set_ok(
            "GARAGE READY",
            "Start the game, open GARAGE / TUNING, and check the unlocked upgrades.")
        self.app._refresh_save_info()
        messagebox.showinfo(
            "FULL TUNE " + mode,
            "%s's card now has every upgrade unlocked and %s D-Points.\n\n"
            "Backup:\n%s\n\n"
            "Start the game, open GARAGE / TUNING, then close the game normally "
            "so the card is saved." % (
                name, format(points, ","), backup))

    def _controls(self):
        self.app.open_controls()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        # Keep the 96-DPI geometry/pixel layout even on scaled desktops.
        try:
            self.tk.call("tk", "scaling", 96.0 / 72.0)
        except tk.TclError:
            pass
        if not RECOMPLAUNCHER:
            ensure_gpu_preference()
        seed_data_files()
        self.cfg = load_config()
        detected_source = detect_source_dir(self.cfg.get("source_dir", ""))
        detected_port = detect_port_dir(self.cfg.get("game_dir", ""))
        if detected_source and detected_source != self.cfg.get("source_dir"):
            self.cfg["source_dir"] = detected_source
        if detected_port and detected_port != self.cfg.get("game_dir"):
            self.cfg["game_dir"] = detected_port
        save_config(self.cfg)

        # Schema 2 moved coin to C/5 and gears to U/D. Migrate
        # existing controls.ini once; later rebinds are left alone.
        try:
            schema = int(self.cfg.get("controls_schema", 0))
        except (TypeError, ValueError):
            schema = 0
        if schema < 2 and apply_default_controls(self.controls_ini_path):
            self.cfg["controls_schema"] = 2
            save_config(self.cfg)

        self.verified = False
        self._verifying = False
        self._building = False
        self._build_cancel = False
        self._build_phase = ""
        self._build_source = None
        self._build_target = None
        self._verify_target = None
        self._source_size = None
        self._running = False
        self._game_proc = None
        self._pending_action = None
        self._controls_window = None
        self._music_window = None
        self._garage_window = None
        self._checking_update = False
        self._downloading_update = False
        self._installing_update = False
        self._available_update = None
        self._update_cancel = threading.Event()
        self._update_auto_checked = False

        self.title("INITIAL D ARCADE STAGE 5  |  PC LAUNCHER")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.geometry("%dx%d" % (WIN_W, WIN_H))
        try:
            self.iconbitmap(default=str(ICON_PATH))
        except Exception:
            pass

        self._build()
        self._center()
        self._dark_titlebar()
        self._refresh_state()
        self.status.set_idle()
        self.bind("<F5>", lambda e: self._on_main())
        self.bind("<F1>", lambda e: self._launch_test())
        self.bind("<F2>", lambda e: self.open_controls())
        self.bind("<F8>", lambda e: self.open_music())
        self.bind("<F9>", lambda e: self.open_garage())
        self.bind("<F6>", lambda e: self._check_for_update())
        self.bind("<Escape>", self._on_escape)
        self.protocol("WM_DELETE_WINDOW", self._on_escape)
        if self._source_ready() and self._source_size is None:
            self.after(400, lambda: self._measure_source(
                self.source_var.get().strip()))
        if not UPDATES_DISABLED and self.cfg.get("update_notify", True):
            self.after(1800, self._auto_check_update)

    @property
    def controls_ini_path(self):
        return CONTROLS_INI

    def _center(self):
        self.update_idletasks()
        w, h = WIN_W, WIN_H
        x = max(0, (self.winfo_screenwidth() - w) // 2)
        y = max(0, (self.winfo_screenheight() - h) // 2 - 20)
        self.geometry("%dx%d+%d+%d" % (w, h, x, y))

    def _dark_titlebar(self):
        apply_dark_titlebar(self)

    def _build(self):
        # ---- Masthead ------------------------------------------------------
        top = tk.Frame(self, bg=CARD_BG, height=54)
        top.pack(fill="x")
        top.pack_propagate(False)

        brand = tk.Frame(top, bg=CARD_BG)
        brand.pack(side="left", padx=26)
        mark = tk.Canvas(brand, width=26, height=26, bg=CARD_BG,
                         highlightthickness=0)
        mark.pack(side="left", pady=14)
        rounded_rect(mark, 1, 1, 25, 25, 7, fill=BLUE, outline="")
        mark.create_text(13, 13, text="D", fill=BG,
                         font=(FONT_TITLE, 13, "bold"))
        words = tk.Frame(brand, bg=CARD_BG)
        words.pack(side="left", padx=(10, 0))
        tk.Label(words, text="INITIAL D", bg=CARD_BG, fg=TEXT,
                 font=(FONT_TITLE, 15, "bold")).pack(anchor="w")
        tk.Label(words, text="ARCADE STAGE 5  ·  PC PORT", bg=CARD_BG,
                 fg=TEXT_MUTED, font=(FONT_MONO, 7)).pack(anchor="w")

        self.chip = StatusChip(top, bg=CARD_BG)
        self.chip.pack(side="right", padx=(14, 26))
        tk.Label(top, text="v%s" % APP_VERSION, bg=CARD_BG, fg=TEXT_MUTED,
                 font=(FONT_MONO, 7)).pack(side="right")
        tk.Frame(self, bg=LINE, height=1).pack(fill="x")

        # In-app update banner (hidden until a newer release is detected).
        self.update_banner = tk.Frame(self, bg=CARD_HI,
                                      highlightthickness=1,
                                      highlightbackground=GREEN)
        self.update_banner_var = tk.StringVar()
        tk.Label(self.update_banner, text="●", bg=CARD_HI, fg=GREEN,
                 font=(FONT_UI, 10, "bold")).pack(side="left",
                                                  padx=(18, 8), pady=6)
        tk.Label(self.update_banner, textvariable=self.update_banner_var,
                 bg=CARD_HI, fg=TEXT, font=(FONT_UI, 9),
                 anchor="w").pack(side="left", fill="x", expand=True)
        self.banner_install = TextButton(
            self.update_banner, "INSTALL NOW", self._install_from_banner,
            fg=GREEN, hover=TEXT, bg=CARD_HI,
            font=(FONT_MONO, 8, "bold"), padx=10, pady=4)
        self.banner_install.pack(side="left", padx=(8, 4))
        self.banner_later = TextButton(
            self.update_banner, "×", self._hide_update_banner,
            fg=TEXT_MUTED, hover=TEXT, bg=CARD_HI,
            font=(FONT_UI, 12), padx=10, pady=2)
        self.banner_later.pack(side="left", padx=(0, 14))
        self.update_banner.pack_forget()

        # ---- Hero: current state + primary actions -------------------------
        hero = tk.Frame(self, bg=BG)
        hero.pack(fill="x", padx=26, pady=(12, 4))
        words = tk.Frame(hero, bg=BG)
        words.pack(side="left", fill="x", expand=True)
        tk.Label(words, text="PIT WALL  ·  LIVE STATUS", bg=BG, fg=BLUE,
                 font=(FONT_MONO, 7, "bold")).pack(anchor="w")
        self.headline_var = tk.StringVar(value="System check")
        tk.Label(words, textvariable=self.headline_var, bg=BG, fg=TEXT,
                 font=(FONT_TITLE, 22, "bold")).pack(anchor="w", pady=(1, 0))
        self.subhead_var = tk.StringVar(
            value="Point the launcher at your game folder, verify the files, then start the engine.")
        tk.Label(words, textvariable=self.subhead_var, bg=BG, fg=TEXT_DIM,
                 font=(FONT_UI, 9), wraplength=510,
                 justify="left").pack(anchor="w", pady=(1, 0))

        actions = tk.Frame(hero, bg=BG)
        actions.pack(side="right", anchor="s")
        tk.Label(actions, text="UTILITIES", bg=BG, fg=TEXT_MUTED,
                 font=(FONT_MONO, 7, "bold")).pack(anchor="e", pady=(0, 5))
        action_row = tk.Frame(actions, bg=BG)
        action_row.pack(anchor="e")
        self.verify_btn = SkewButton(action_row, "CHECK FILES",
                                     lambda: self._start_verify(None),
                                     width=116, height=42, style="ghost",
                                     text_size=9, bg=BG)
        self.verify_btn.pack(side="right", padx=(0, 8))
        self.test_btn = SkewButton(action_row, "TEST MODE", self._launch_test,
                                   width=116, height=42, style="ghost",
                                   text_size=9, bg=BG)
        self.test_btn.pack(side="right", padx=(0, 8))
        self.update_btn = SkewButton(action_row, "UPDATE", self._check_for_update,
                                     width=116, height=42, style="ghost",
                                     text_size=9, bg=BG)
        self.update_btn.pack(side="right", padx=(0, 8))

        self.tacho = TachoBar(self, width=1008, height=4, bg=BG)
        self.tacho.pack(fill="x", padx=26, pady=(6, 8))

        # ---- Bottom action strip (packed before content) ------------------
        bottom = tk.Frame(self, bg=CARD_BG, height=62)
        bottom.pack(side="bottom", fill="x")
        bottom.pack_propagate(False)
        tk.Frame(self, bg=LINE, height=1).pack(side="bottom", fill="x")

        self.status = StatusPanel(bottom, bg=CARD_BG)
        self.status.place(x=26, rely=0.5, anchor="w")

        self.main_btn = SkewButton(bottom, "VERIFY FILES", self._on_main,
                                   width=300, height=48, style="gold",
                                   text_size=11, bg=CARD_BG)
        self.main_btn.place(relx=0.5, rely=0.5, anchor="center")

        hints = tk.Frame(bottom, bg=CARD_BG)
        hints.place(relx=1.0, x=-26, rely=0.5, anchor="e")
        for key, label in (("F5", "Start"), ("F1", "Test"),
                           ("F2", "Controls"), ("Esc", "Close")):
            tk.Label(hints, text=key, bg=CARD_HI, fg=TEXT_DIM,
                     font=(FONT_MONO, 7, "bold"), padx=5,
                     pady=1).pack(side="left")
            tk.Label(hints, text=label, bg=CARD_BG, fg=TEXT_MUTED,
                     font=(FONT_UI, 7)).pack(side="left", padx=(4, 10))

        # ---- Two-column workspace: aligned 2x2 grid ------------------------
        content = tk.Frame(self, bg=BG)
        content.pack(fill="both", expand=True, padx=26, pady=(0, 8))
        content.grid_columnconfigure(0, weight=5, uniform="cards")
        content.grid_columnconfigure(1, weight=4, uniform="cards")
        content.grid_rowconfigure(0, weight=0)
        content.grid_rowconfigure(1, weight=1)

        self.source_var = tk.StringVar(value=self.cfg.get("source_dir", ""))
        self.game_var = tk.StringVar(value=self.cfg.get("game_dir", str(DEFAULT_PORT_DIR)))
        self.source_var.trace_add("write", lambda *_: self._on_source_changed())
        self.game_var.trace_add("write", lambda *_: self._invalidate())

        files = Card(content, "Game files", "source + playable copy", step="01")
        files.grid(row=0, column=0, sticky="nsew", padx=(0, 16), pady=(0, 4))
        FieldRow(files.body, "SOURCE DUMP", "id5.elf + data", self.source_var,
                 self._browse_source, open_cmd=self._open_source).pack(fill="x")
        FieldRow(files.body, "PORT FOLDER", "playable copy", self.game_var,
                 self._browse_port).pack(fill="x", pady=(8, 0))
        self.build_info_var = tk.StringVar(
            value="Select the original game folder to build the port.")
        tk.Label(files.body, textvariable=self.build_info_var, bg=CARD_BG,
                 fg=TEXT_MUTED, font=(FONT_UI, 8), anchor="w", justify="left",
                 wraplength=480).pack(fill="x", pady=(8, 0))

        files_footer = tk.Frame(files.body, bg=CARD_BG)
        files_footer.pack(side="bottom", fill="x", pady=(8, 0))
        self.loader_note = tk.Label(files_footer, text="Linux Loader ready",
                                    bg=CARD_BG, fg=GREEN,
                                    font=(FONT_MONO, 7))
        self.loader_note.pack(side="left")
        self.build_btn = TextButton(files_footer, "BUILD PORT",
                                    self._start_build_clicked, fg=BLUE_DEEP,
                                    hover=BLUE, bg=CARD_HI,
                                    font=(FONT_MONO, 7, "bold"), padx=12,
                                    pady=5, highlightthickness=1,
                                    highlightbackground=LINE)
        self.build_btn.pack(side="right")

        keys = Card(content, "Controls", "keyboard", step="03")
        keys.grid(row=1, column=0, sticky="nsew", padx=(0, 16), pady=(4, 0))
        key_grid = tk.Frame(keys.body, bg=CARD_BG)
        key_grid.pack(fill="x")
        key_grid.grid_columnconfigure(0, weight=1, uniform="keys")
        key_grid.grid_columnconfigure(1, weight=1, uniform="keys")
        key_rows = [
            ("← →", "Steer"), ("↑ ↓", "Gas / brake"),
            ("U / D", "Gear"), ("C / 5", "Coin"),
            ("Enter", "Start"), ("Bksp", "Back"),
            ("V", "View"), ("M", "Music"),
            ("F7", "Card"), ("T", "Test"),
        ]
        for index, (key, label) in enumerate(key_rows):
            cell = tk.Frame(key_grid, bg=CARD_BG)
            cell.grid(row=index // 2, column=index % 2, sticky="w", pady=2,
                      padx=(0 if index % 2 == 0 else 16, 0))
            tk.Label(cell, text=key, bg=CARD_BG, fg=TEXT,
                     font=(FONT_MONO, 8, "bold"), width=6,
                     anchor="w").pack(side="left")
            tk.Label(cell, text=label, bg=CARD_BG, fg=TEXT_MUTED,
                     font=(FONT_UI, 8)).pack(side="left", padx=(4, 0))

        session = Card(content, "Session", "card + checksum", step="02")
        session.grid(row=0, column=1, sticky="nsew", pady=(0, 4))
        tk.Label(session.body, text="ID CARD", bg=CARD_BG, fg=TEXT_MUTED,
                 font=(FONT_MONO, 7, "bold"), anchor="w").pack(fill="x")
        self.save_info_var = tk.StringVar(value="Checking save files...")
        self.save_info_label = tk.Label(
            session.body, textvariable=self.save_info_var, bg=CARD_BG,
            fg=TEXT_MUTED, font=(FONT_UI, 10, "bold"), anchor="w",
            justify="left", wraplength=370)
        self.save_info_label.pack(fill="x", pady=(3, 0))
        self.save_detail_var = tk.StringVar(value="")
        tk.Label(session.body, textvariable=self.save_detail_var, bg=CARD_BG,
                 fg=TEXT_MUTED, font=(FONT_UI, 8), anchor="w", justify="left",
                 wraplength=370).pack(fill="x", pady=(3, 0))

        save_buttons = tk.Frame(session.body, bg=CARD_BG)
        save_buttons.pack(fill="x", pady=(8, 0))
        self.max_btn = TextButton(save_buttons, "FULL TUNE", self._max_points,
                                  fg=BLUE_DEEP, hover=BLUE, bg=CARD_HI,
                                  font=(FONT_MONO, 7, "bold"), padx=10,
                                  pady=4, highlightthickness=1,
                                  highlightbackground=LINE)
        self.max_btn.pack(side="left")
        self.reset_btn = TextButton(save_buttons, "RESET SAVES",
                                    self._reset_saves, fg=RED_GLOW, hover=RED,
                                    bg=CARD_HI, font=(FONT_MONO, 7, "bold"),
                                    padx=10, pady=4, highlightthickness=1,
                                    highlightbackground=LINE)
        self.reset_btn.pack(side="right")

        tk.Frame(session.body, bg=LINE_SOFT, height=1).pack(fill="x",
                                                            pady=(9, 8))
        self.hash_display = HashDisplay(session.body)
        self.hash_display.pack(fill="x")

        tools = Card(content, "Tools", "shortcuts", step="04")
        tools.grid(row=1, column=1, sticky="nsew", pady=(4, 0))
        ActionRow(tools.body, "Custom music", self.open_music, note="F8").pack(fill="x")
        ActionRow(tools.body, "Garage / full tune", self.open_garage, note="F9").pack(fill="x")
        ActionRow(tools.body, "Keyboard controls", self.open_controls, note="F2").pack(fill="x")
        ActionRow(tools.body, "Open port folder", self._open_game_folder,
                  note="OPEN").pack(fill="x")
        tk.Label(tools.body, text="Changes save automatically.", bg=CARD_BG,
                 fg=TEXT_MUTED, font=(FONT_UI, 7), anchor="w").pack(
            side="bottom", fill="x", pady=(1, 0))

    def _on_source_changed(self):
        self._source_size = None
        self._invalidate()

    def _browse_source(self):
        initial = self.source_var.get().strip()
        if not initial or not Path(initial).is_dir():
            dump = default_dump_dir()
            initial = str(dump if dump.is_dir() else APP_DIR)
        folder = filedialog.askdirectory(
            initialdir=initial,
            title="Select the original Initial D5 dump folder (contains id5.elf)")
        if not folder:
            return
        previous_source = self.cfg.get("source_dir", "")
        folder = str(find_dump_root(folder))
        self.source_var.set(folder)
        port = self.game_var.get().strip()
        if (not port or same_path(port, folder)
                or (previous_source and same_path(port, previous_source))):
            self.game_var.set(str(DEFAULT_PORT_DIR))
        self._source_size = None
        self._invalidate()
        self._measure_source(folder)

    def _open_source(self):
        current = self.source_var.get().strip()
        folder = find_dump_root(current) if current else None
        if folder is None or not folder.is_dir():
            if current and Path(current).is_dir():
                folder = Path(current)
            else:
                folder = default_dump_dir(create=True)
        try:
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(str(folder))
        except OSError as exc:
            messagebox.showerror(
                "SOURCE DUMP", "Could not open the folder:\n\n%s" % exc)
            return
        if not (folder / "id5.elf").exists():
            messagebox.showinfo(
                "SOURCE DUMP",
                "Put the original game dump in this folder.\n\n"
                "It must contain id5.elf and the data folder at the top "
                "level. Then click BROWSE and select this folder.\n\n%s"
                % folder)

    def _measure_source(self, folder):
        def worker():
            try:
                _, total = scan_tree(folder)
            except OSError:
                return

            def apply():
                if self.source_var.get().strip() == folder:
                    self._source_size = total
                    self._refresh_build_info()

            try:
                self.after(0, apply)
            except Exception:
                pass

        threading.Thread(target=worker, daemon=True).start()

    def _browse_port(self):
        folder = filedialog.askdirectory(
            title="Select where the playable port should be built (needs free space)")
        if folder:
            self.game_var.set(folder)

    def _on_escape(self, event=None):
        if self._building:
            self._build_cancel = True
            self.status.set_error("CANCELLING BUILD...")
            self._set_headline("Cancelling build", "Finishing the current file, then stopping.")
            return "break"
        if self._installing_update:
            self.status.set_installing_update()
            return "break"
        if self._downloading_update:
            self._update_cancel.set()
            self.status.set_error("CANCELLING UPDATE...")
            self._set_headline(
                "Cancelling update", "Stopping the download safely.")
            return "break"
        if self._checking_update:
            self.status.set_checking_update()
            return "break"
        self.destroy()
        return "break"

    def _set_chip(self, text, color):
        self.chip.set(text, color)

    def _set_headline(self, title, subtitle=None):
        self.headline_var.set(title)
        if subtitle is not None:
            self.subhead_var.set(subtitle)

    def _source_ready(self):
        source = self.source_var.get().strip()
        return bool(source) and (find_dump_root(source) / "id5.elf").exists()

    def _port_ready(self):
        port = self.game_var.get().strip()
        source = self.source_var.get().strip()
        if not port or not (Path(port) / "id5.elf").exists():
            return False
        if source and same_path(port, source):
            return False
        marker = Path(port) / BUILD_MARKER
        if marker.exists():
            try:
                state = json.loads(marker.read_text(encoding="utf-8")).get("state")
                if state and state != "ready":
                    return False
            except (OSError, ValueError):
                pass
        return True

    def _refresh_rail(self):
        if not hasattr(self, "loader_note"):
            return
        loader_ok = LINUXLOADER_PATH.exists() or LOADER_PATH.exists()
        self.loader_note.config(
            text="Linux Loader ready" if loader_ok else "Linux Loader missing",
            fg=GREEN if loader_ok else RED)
    def _refresh_save_info(self):
        if not hasattr(self, "save_info_var"):
            return
        port = self.game_var.get().strip()
        if not port or not (Path(port) / "id5.elf").exists():
            self.save_info_var.set("No port built yet.")
            self.save_info_label.config(fg=TEXT_MUTED)
            self.save_detail_var.set(
                "Save and ID-card status appears after the port is built.")
            if hasattr(self, "rail_save"):
                self.rail_save.set("--", TEXT_MUTED)
            return

        saves = scan_saves(port)
        good, bad = saves["good"], saves["bad"]
        if good and bad:
            card = good[0]
            summary = "%s  ·  %s pts" % (card["name"], format(card["points"], ","))
            self.save_info_var.set(
                "CARD READY  ·  " + summary + "  ·  %d unfinished" % len(bad))
            self.save_info_label.config(fg=GREEN)
            self.save_detail_var.set(
                "The valid card auto-loads. Unfinished cards are moved to "
                "save-backup before launch.")
            if hasattr(self, "rail_save"):
                self.rail_save.set("RECOVERY", GOLD)
        elif good:
            card = good[0]
            extra = "  +%d more" % (len(good) - 1) if len(good) > 1 else ""
            summary = "%s  ·  %s pts" % (card["name"], format(card["points"], ","))
            self.save_info_var.set("CARD READY  ·  " + summary + extra)
            self.save_info_label.config(fg=GREEN)
            self.save_detail_var.set(
                "Auto-loads at boot. Finish every run through GAME OVER and let the "
                "card eject so the save is complete.")
            if hasattr(self, "rail_save"):
                self.rail_save.set("CARD READY", GREEN)
        elif bad:
            self.save_info_var.set("CARD NEEDS RECOVERY  ·  " + bad[0]["reason"])
            self.save_info_label.config(fg=RED)
            self.save_detail_var.set(
                "The unfinished card is moved to save-backup before launch. "
                "Use RESET SAVES for a clean start.")
            if hasattr(self, "rail_save"):
                self.rail_save.set("RECOVERY", GOLD)
        elif saves["sram"] or saves["eeprom"]:
            self.save_info_var.set("NO CARD  ·  progress files present")
            self.save_info_label.config(fg=TEXT_MUTED)
            self.save_detail_var.set(
                "Create a card in-game and finish the GAME OVER eject to save it.")
            if hasattr(self, "rail_save"):
                self.rail_save.set("NO CARD", TEXT_MUTED)
        else:
            self.save_info_var.set("NO CARD YET")
            self.save_info_label.config(fg=TEXT_MUTED)
            self.save_detail_var.set(
                "Create a card in-game and finish the GAME OVER eject to save it.")
            if hasattr(self, "rail_save"):
                self.rail_save.set("NO CARD", TEXT_MUTED)

    def _set_build_button(self, text, color):
        self.build_btn.config(text=text, fg=color)

    def _refresh_build_info(self):
        if not hasattr(self, "build_info_var"):
            return
        if self._building:
            return
        if self._source_ready():
            if self._source_size is None:
                self.build_info_var.set("Measuring source folder...")
            else:
                port = self.game_var.get().strip() or str(DEFAULT_PORT_DIR)
                self.build_info_var.set("Source %s · free on target %s" % (
                    human_size(self._source_size), human_size(free_space(port))))
        else:
            self.build_info_var.set(
                "Choose the folder with id5.elf, or use the dump folder (OPEN).")

    def _refresh_state(self):
        if not hasattr(self, "main_btn"):
            return
        self._refresh_rail()
        self._refresh_save_info()
        self._refresh_build_info()
        busy = (self._building or self._verifying or self._running or
                self._checking_update or self._downloading_update or
                self._installing_update)
        if hasattr(self, "verify_btn"):
            self.verify_btn.set(enabled=not busy)
            self.test_btn.set(enabled=(not busy) and self._port_ready())
        if hasattr(self, "update_btn"):
            if UPDATES_DISABLED:
                self.update_btn.set(
                    text="AUTO-UPDATED" if RECOMPLAUNCHER else "UPDATE OFF",
                    enabled=not busy)
            elif self._available_update:
                self.update_btn.set(
                    text="UPDATE v%s" % self._available_update.get("version", ""),
                    enabled=not busy)
            else:
                self.update_btn.set(text="UPDATE", enabled=not busy)

        if self._installing_update:
            self._set_chip("UPDATING", GOLD)
            self.update_btn.set(text="INSTALLING...", enabled=False)
            self.main_btn.set("INSTALLING UPDATE...",
                              sub_text="LAUNCHER WILL REOPEN",
                              enabled=False, style="ghost")
            return
        if self._checking_update:
            self._set_chip("CHECKING UPDATE", GOLD)
            self.update_btn.set(text="CHECKING...", enabled=False)
            self.main_btn.set("CHECKING UPDATE...",
                              sub_text="GITHUB RELEASES",
                              enabled=False, style="ghost")
            return
        if self._downloading_update:
            self._set_chip("DOWNLOADING UPDATE", GOLD)
            self.update_btn.set(text="DOWNLOADING...", enabled=False)
            self.main_btn.set("DOWNLOADING UPDATE...",
                              sub_text="PLEASE WAIT",
                              enabled=False, style="ghost")
            return
        if self._building:
            self._set_chip("BUILDING", GOLD)
            self._set_headline(
                "Building port",
                "Copying your dump and applying the stable config. ESC cancels.")
            self.main_btn.set("BUILDING...", sub_text="PLEASE WAIT",
                             enabled=False, style="ghost")
            self._set_build_button("BUILDING...", TEXT_MUTED)
            return
        if self._verifying:
            self._set_chip("VERIFYING", GOLD)
            self.main_btn.set("VERIFYING...", sub_text="CHECKING FILES",
                             enabled=False, style="ghost")
            return
        if self._running:
            self._set_chip("RUNNING", GREEN)
            self.main_btn.set("ENGINE RUNNING", sub_text="CLOSE THE GAME TO STOP",
                             enabled=False, style="ghost")
            return

        source_ok = self._source_ready()
        port_ok = self._port_ready()
        if source_ok and not port_ok:
            self._set_build_button("BUILD PORT", BLUE_DEEP)
        else:
            self._set_build_button("BUILD PORT", TEXT_MUTED)

        if self.verified and port_ok:
            self._set_chip("READY", GREEN)
            self._set_headline(
                "Ready to race",
                "Port verified. Timer off, mode select fixed, and your card auto-loads.")
            self.main_btn.set("START ENGINE", sub_text="PRESS TO IGNITE",
                             enabled=True, style="gold")
        elif port_ok:
            self._set_chip("PORT FOUND", GOLD)
            self._set_headline(
                "Port found",
                "Start the engine, or run a standalone file check first.")
            self.main_btn.set("START ENGINE", sub_text="CHECK + LAUNCH",
                             enabled=True, style="gold")
        elif source_ok:
            self._set_chip("SOURCE READY", GOLD)
            self._set_headline(
                "Ready to build",
                "The launcher will copy your original files and apply the stable config.")
            self.main_btn.set("BUILD PORT", sub_text="COPY + PATCH ORIGINAL FILES",
                             enabled=True, style="gold")
        else:
            self._set_chip("NO SOURCE", TEXT_MUTED)
            self._set_headline(
                "Choose your game dump",
                "Point at the untouched folder that contains id5.elf.")
            self.main_btn.set("VERIFY FILES", sub_text="SELECT A SOURCE FIRST",
                             enabled=False, style="ghost")

    def _invalidate(self):
        self.verified = False
        if hasattr(self, "main_btn"):
            self._refresh_state()

    def _on_main(self):
        if (self._building or self._verifying or self._running or
                self._checking_update or self._downloading_update or
                self._installing_update):
            return
        if not self._port_ready():
            if self._source_ready():
                self._start_build_clicked()
            else:
                messagebox.showinfo(
                    "NO PORT",
                    "Build the port first.\n\n"
                    "Pick your original dump in SOURCE DUMP, then click BUILD PORT.")
            return
        if self.verified:
            self.play()
        else:
            self._start_verify(self.play)

    def _launch_test(self):
        if (self._building or self._verifying or self._running or
                self._checking_update or self._downloading_update or
                self._installing_update):
            return
        if not self._port_ready():
            messagebox.showinfo("NO PORT", "Build the port first, then open TEST MODE.")
            return
        if self.verified:
            self.play(test_mode=True)
        else:
            self._start_verify(lambda: self.play(test_mode=True))

    # --- automatic update notification -------------------------------------
    def _auto_check_update(self):
        """Silently check GitHub once at startup; notify only for new releases."""
        if self._update_auto_checked or UPDATES_DISABLED:
            return
        self._update_auto_checked = True
        if (self._building or self._verifying or self._running or
                self._update_busy()):
            return
        threading.Thread(target=self._auto_check_worker, daemon=True).start()

    def _auto_check_worker(self):
        try:
            release = fetch_latest_release()
        except Exception:
            release = None
        try:
            self.after(0, self._auto_check_done, release)
        except Exception:
            pass

    def _auto_check_done(self, release):
        version = _version_text((release or {}).get("version") or
                                (release or {}).get("tag_name"))
        if not version or not _is_newer_version(version):
            return
        release["version"] = version
        self._available_update = release
        self._refresh_state()
        self.status.set_update_ready(version)
        self._set_chip("UPDATE AVAILABLE", GREEN)
        self._set_headline(
            "Update available",
            "Version v%s is published on GitHub. Click UPDATE to install."
            % version)
        if (self._building or self._verifying or self._running or
                self._update_busy()):
            return
        self._show_update_banner(release)

    def _show_update_banner(self, release):
        """Show the update notice inside the launcher window."""
        version = _version_text(release.get("version"))
        self._available_update = release
        self.update_banner_var.set(
            "NEW LAUNCHER VERSION  ·  v%s is available (installed v%s)."
            % (version, APP_VERSION))
        if not self.update_banner.winfo_ismapped():
            self.update_banner.pack(fill="x", before=self.tacho)

    def _hide_update_banner(self):
        self.update_banner.pack_forget()

    def _install_from_banner(self):
        release = self._available_update
        if not release:
            return
        self._hide_update_banner()
        self._refresh_state()
        self._start_update_download(release)

    def _update_busy(self):
        return (self._checking_update or self._downloading_update or
                self._installing_update)

    def _show_updates_disabled(self):
        """Explain why this launch never checks for or installs updates."""
        if RECOMPLAUNCHER:
            text = "RecompLauncher keeps this up to date."
            detail = ("Install and update this game from your RecompLauncher "
                      "library.")
        else:
            text = "Update checks are off for this launch."
            detail = ("Start the launcher without --no-update-check to check "
                      "GitHub Releases.")
        self.status.set_ok("UPDATES OFF")
        self._set_chip("UPDATES OFF", TEXT_MUTED)
        self._set_headline(text, detail)
        messagebox.showinfo("UPDATE", text + "\n\n" + detail)

    def _check_for_update(self):
        if UPDATES_DISABLED:
            self._show_updates_disabled()
            return
        if (self._building or self._verifying or self._running or
                self._update_busy()):
            return
        if (self._available_update and
                _is_newer_version(self._available_update.get("version"))):
            self._offer_update(self._available_update)
            return
        self._checking_update = True
        self._available_update = None
        self._set_chip("CHECKING UPDATE", GOLD)
        self._set_headline(
            "Checking for updates",
            "Asking GitHub Releases for the latest launcher version.")
        self.status.set_checking_update()
        self.tacho.set_value(0.08)
        self._refresh_state()
        threading.Thread(target=self._update_check_worker, daemon=True).start()

    def _update_check_worker(self):
        try:
            release = fetch_latest_release()
            error = None
        except Exception as exc:  # network, HTTP, decode, and fallback errors
            release = None
            error = exc
        try:
            self.after(0, self._update_check_done, release, error)
        except Exception:
            pass

    def _update_check_done(self, release, error):
        self._checking_update = False
        self.tacho.set_value(0.0, animate=False)
        if error is not None:
            self._available_update = None
            self._refresh_state()
            self.status.set_error("UPDATE CHECK FAILED")
            self._set_chip("ERROR", RED)
            self._set_headline(
                "Update check failed",
                "Check the internet connection, then click UPDATE again.")
            messagebox.showerror(
                "UPDATE",
                "Could not check GitHub Releases.\n\n%s\n\n"
                "Check the internet connection and try UPDATE again." % error)
            return

        if (release or {}).get("error") == "no-release":
            self._available_update = None
            self._refresh_state()
            self.status.set_error("NO UPDATE RELEASE")
            self._set_chip("NO RELEASE", GOLD)
            self._set_headline(
                "No update release yet",
                "The GitHub repository does not have a published release yet.")
            messagebox.showinfo(
                "UPDATE",
                "No GitHub release has been published yet.\n\n"
                "Publish a release with the Setup package, then click UPDATE "
                "again.")
            return

        version = _version_text((release or {}).get("version") or
                                (release or {}).get("tag_name"))
        if not version or not _is_newer_version(version):
            self._available_update = None
            self._refresh_state()
            self.status.set_ok(
                "UP TO DATE", "Launcher v%s is the latest version." % APP_VERSION)
            self._set_chip("UP TO DATE", GREEN)
            self._set_headline(
                "You're up to date",
                "Launcher v%s is the latest published version." % APP_VERSION)
            messagebox.showinfo(
                "UPDATE",
                "You're up to date.\n\nInstalled version: v%s\n"
                "Latest published version: v%s" % (APP_VERSION, version or APP_VERSION))
            return

        release["version"] = version
        self._available_update = release
        self._refresh_state()
        self.status.set_update_ready(version)
        self._offer_update(release)

    def _offer_update(self, release):
        version = _version_text(release.get("version"))
        body = re.sub(r"\s+", " ", str(release.get("body") or "")).strip()
        if len(body) > 700:
            body = body[:697].rstrip() + "..."
        message = "Version v%s is available (installed: v%s).\n" % (
            version, APP_VERSION)
        if body:
            message += "\nRelease notes:\n%s\n" % body
        message += ("\nDownload and install it now?\n"
                    "The launcher will close, install the update, and reopen.")
        if messagebox.askyesno("UPDATE AVAILABLE", message):
            self._start_update_download(release)
        else:
            self.status.set_update_ready(version)
            self._set_chip("UPDATE READY", GREEN)
            self._set_headline(
                "Update available",
                "Click UPDATE v%s when you are ready to install it." % version)

    def _start_update_download(self, release):
        version = _version_text(release.get("version"))
        asset = _select_update_asset(release.get("assets"), version)
        if asset is None:
            self._refresh_state()
            self.status.set_error("UPDATE PACKAGE MISSING")
            self._set_chip("NO PACKAGE", RED)
            self._set_headline(
                "Update package missing",
                "This GitHub release does not contain a portable package.")
            if messagebox.askyesno(
                    "UPDATE PACKAGE MISSING",
                    "Version v%s is available, but its GitHub release does not "
                    "contain an AS5Launcher asset.\n\nOpen the release page in "
                    "your browser?" % version):
                webbrowser.open_new(release.get("html_url") or UPDATE_RELEASES_URL)
            return

        self._set_chip("DOWNLOADING UPDATE", GOLD)
        self._set_headline(
            "Downloading update v%s" % version,
            "Please keep the launcher open until the download finishes.")
        self.status.set_downloading_update("Preparing download...")
        self._downloading_update = True
        self._update_cancel.clear()
        self.tacho.set_value(0.0)
        self._refresh_state()
        threading.Thread(
            target=self._update_download_worker, args=(asset,),
            daemon=True).start()

    def _queue_update_progress(self, downloaded, total):
        try:
            self.after(0, self._update_progress, downloaded, total)
        except Exception:
            pass

    def _update_progress(self, downloaded, total):
        if not self._downloading_update:
            return
        try:
            if total:
                self.tacho.set_value(min(1.0, downloaded / float(total)))
                detail = "%s / %s · %d%%" % (
                    human_size(downloaded), human_size(total),
                    int(100 * downloaded / float(total)))
            else:
                detail = "%s downloaded" % human_size(downloaded)
            self.status.set_downloading_update(detail)
            self._set_headline("Downloading update", detail)
        except tk.TclError:
            pass

    def _update_download_worker(self, asset):
        destination = UPDATE_DIR / Path(asset["name"]).name
        try:
            path = download_update_asset(
                asset, destination,
                progress=self._queue_update_progress,
                cancelled=self._update_cancel)
            error = None
        except Exception as exc:
            path = None
            error = exc
        try:
            self.after(0, self._update_download_done, path, error)
        except Exception:
            pass

    def _update_download_done(self, path, error):
        self._downloading_update = False
        if isinstance(error, InterruptedError):
            self.tacho.set_value(0.0, animate=False)
            self._refresh_state()
            self.status.set_idle()
            self._set_headline(
                "Update cancelled",
                "The partially downloaded installer was discarded.")
            return
        if error is not None:
            self.tacho.set_value(0.0, animate=False)
            self._refresh_state()
            self.status.set_error("UPDATE DOWNLOAD FAILED")
            self._set_chip("ERROR", RED)
            self._set_headline(
                "Update download failed",
                "The installer was not downloaded completely. Try UPDATE again.")
            messagebox.showerror(
                "UPDATE DOWNLOAD FAILED",
                "The update could not be downloaded.\n\n%s\n\n"
                "Check the internet connection and try UPDATE again." % error)
            return
        self._apply_update(Path(path))

    def _apply_update(self, package):
        version = _version_text((self._available_update or {}).get("version"))
        portable = Path(package).suffix.lower() == ".zip"
        self._installing_update = True
        self._set_chip("UPDATING", GOLD)
        self._set_headline(
            "Installing update v%s" % version,
            "The launcher will close, copy the new files, and reopen."
            if portable else
            "The launcher will close, run Setup silently, and reopen.")
        self.status.set_installing_update()
        self.tacho.set_value(1.0)
        self._refresh_state()
        started = (self._spawn_portable_update(Path(package)) if portable
                   else self._spawn_update_installer(Path(package)))
        if not started:
            self._installing_update = False
            self._refresh_state()
            self.status.set_error("UPDATE HELPER FAILED")
            self._set_chip("ERROR", RED)
            self._set_headline(
                "Update helper failed",
                "Install the downloaded package manually to finish updating.")
            messagebox.showerror(
                "UPDATE",
                "The update was downloaded, but the automatic install "
                "could not be started.\n\nRun this file manually:\n%s" % package)
            return
        self.after(300, self._close_for_update)

    def _spawn_update_installer(self, installer):
        """Wait for this process to exit, run Inno silently, then relaunch."""
        try:
            UPDATE_DIR.mkdir(parents=True, exist_ok=True)
            launcher_path = APP_DIR / "AS5Launcher.exe"
            script_path = UPDATE_DIR / "apply-update.ps1"
            script = "\n".join([
                "$ErrorActionPreference = 'SilentlyContinue'",
                "Wait-Process -Id %d -Timeout 30 -ErrorAction SilentlyContinue" % os.getpid(),
                "Start-Sleep -Milliseconds 750",
                "$setupArgs = '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR=\"' + "
                + _powershell_quote(str(APP_DIR)) + "+ '\"'",
                "Start-Process -FilePath %s -ArgumentList $setupArgs -Wait" % _powershell_quote(str(installer)),
                "if (Test-Path -LiteralPath %s) { Start-Process -FilePath %s }" % (
                    _powershell_quote(str(launcher_path)),
                    _powershell_quote(str(launcher_path))),
                "",
            ])
            script_path.write_text(script, encoding="utf-8")
            subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-WindowStyle", "Hidden", "-File", str(script_path)],
                cwd=str(APP_DIR), stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return True
        except OSError:
            return False

    def _spawn_portable_update(self, archive):
        """Wait for this process to exit, unpack the new build over it, relaunch."""
        try:
            UPDATE_DIR.mkdir(parents=True, exist_ok=True)
            launcher_path = APP_DIR / "AS5Launcher.exe"
            stage = UPDATE_DIR / "unpacked"
            script_path = UPDATE_DIR / "apply-update.ps1"
            script = "\n".join([
                "$ErrorActionPreference = 'Stop'",
                "Wait-Process -Id %d -Timeout 60 -ErrorAction SilentlyContinue" % os.getpid(),
                "Start-Sleep -Milliseconds 750",
                "$stage = %s" % _powershell_quote(str(stage)),
                "if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }",
                "Expand-Archive -LiteralPath %s -DestinationPath $stage -Force" % _powershell_quote(str(archive)),
                "$exe = Get-ChildItem -LiteralPath $stage -Recurse -Filter 'AS5Launcher.exe' | Select-Object -First 1",
                "if ($exe) { Copy-Item -Path (Join-Path -Path $exe.DirectoryName -ChildPath '*') -Destination %s -Recurse -Force }" % _powershell_quote(str(APP_DIR)),
                "if (Test-Path -LiteralPath %s) { Start-Process -FilePath %s }" % (
                    _powershell_quote(str(launcher_path)),
                    _powershell_quote(str(launcher_path))),
                "",
            ])
            script_path.write_text(script, encoding="utf-8")
            subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-WindowStyle", "Hidden", "-File", str(script_path)],
                cwd=str(APP_DIR), stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return True
        except OSError:
            return False

    def _close_for_update(self):
        try:
            self.destroy()
        except tk.TclError:
            pass

    def _start_build_clicked(self):
        if (self._building or self._verifying or self._running or
                self._checking_update or self._downloading_update or
                self._installing_update):
            return
        source = find_dump_root(self.source_var.get().strip())
        port = Path(self.game_var.get().strip())
        if not (source / "id5.elf").exists():
            messagebox.showinfo(
                "SOURCE DUMP",
                "Select the original game folder first.\n"
                "It must contain id5.elf (the dump root, not a subfolder).")
            return
        if same_path(port, source):
            messagebox.showinfo(
                "PORT FOLDER",
                "The port folder cannot be the source folder.\n"
                "Choose a different folder for the playable copy.")
            return
        if is_within(port, source):
            messagebox.showinfo(
                "PORT FOLDER",
                "The port folder cannot be inside the source dump.\n"
                "Choose a folder outside the dump.")
            return
        files, total = scan_tree(source)
        free = free_space(port)
        if free < total:
            messagebox.showerror(
                "NOT ENOUGH SPACE",
                "The port needs about %s but only %s is free on that drive.\n\n"
                "Pick another drive or free up space, then build again." % (
                    human_size(total), human_size(free)))
            return
        self.cfg["source_dir"] = str(source)
        self.cfg["game_dir"] = str(port)
        save_config(self.cfg)
        self._start_build(source, port)

    def _start_build(self, source, port):
        self._build_cancel = False
        self._building = True
        self.verified = False
        self._build_source = source
        self._build_target = port
        self._set_chip("BUILDING", GOLD)
        self._set_headline("BUILDING PORT", "Copying your dump and applying the stable config. ESC cancels.")
        self.tacho.set_value(0.0)
        self.status.set_building("Preparing...")
        self._refresh_state()
        threading.Thread(target=self._build_worker, args=(source, port),
                         daemon=True).start()

    def _build_phase_ui(self, phase, detail, value):
        self._build_phase = phase
        self.tacho.set_value(value)
        self._set_headline(phase.title(), detail)
        self.status.set_building(detail)

    def _build_progress(self, copied, total, name):
        if total:
            self.tacho.set_value(copied / float(total))
        self.status.set_building("Copying %s" % name)

    def _build_worker(self, source, port):
        ui = lambda fn, *a: self.after(0, fn, *a)
        try:
            ui(self._build_phase_ui, "PREPARING", "Hashing the source id5.elf...", 0.02)
            digest = sha256_of(source / "id5.elf")
            if digest not in known_id5_hashes(self.cfg):
                ui(self._build_unknown, digest)
                return

            ui(self._build_phase_ui, "COPYING FILES", "Copying your dump to the port folder...", 0.04)
            files, total = scan_tree(source)
            port.mkdir(parents=True, exist_ok=True)
            copied = 0
            last_update = 0.0
            for src_path in files:
                if self._build_cancel:
                    raise BuildCancelled()
                rel = src_path.relative_to(source)
                dst_path = port / rel
                # Save and card files from the dump are never copied: the port
                # starts fresh, and existing progress is never overwritten.
                if (rel.name.lower().endswith(".crd")
                        or rel.name in ("sram.bin", "eeprom.bin")):
                    copied += src_path.stat().st_size
                    continue
                size = src_path.stat().st_size
                if dst_path.is_file() and dst_path.stat().st_size == size:
                    copied += size
                else:
                    dst_path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_path, dst_path)
                    copied += size
                now = time.monotonic()
                if now - last_update > 0.12:
                    last_update = now
                    ui(self._build_progress, copied, total, src_path.name)

            ui(self._build_phase_ui, "PATCHING CONFIG",
               "Applying the stable offline settings...", 0.96)
            self._ensure_standalone_seat(port)
            sram = port / "sram.bin"
            if not sram.exists():
                try:
                    sram.write_bytes(b"\x00" * SRAM_SIZE)
                except OSError:
                    pass

            ui(self._build_phase_ui, "VERIFYING COPY",
               "Checking the copied id5.elf...", 0.96)
            copy_state, _ = classify_id5_elf(port / "id5.elf", {digest})
            if copy_state is None:
                ui(self._build_failed,
                   "The copied id5.elf does not match the source.\n"
                   "Try building again on a local disk.")
                return

            ui(self._build_phase_ui, "PATCHING ENGINE",
               "Applying timer + mode-select patches...", 0.97)
            try:
                patched_digest = self._ensure_timer_patch(port)
            except (OSError, ValueError) as exc:
                ui(self._build_failed,
                   "The display patch failed:\n%s\n\n"
                   "The source id5.elf must be the supported, unmodified dump." % exc)
                return

            ui(self._build_phase_ui, "VERIFYING COPY",
               "Hashing the patched id5.elf...", 0.98)
            built_digest = sha256_of(port / "id5.elf")
            if built_digest != patched_digest:
                ui(self._build_failed,
                   "The patched id5.elf could not be verified.\n"
                   "Try building again on a local disk.")
                return

            try:
                marker_path = port / BUILD_MARKER
                marker_path.write_text(json.dumps({
                    "format": 1,
                    "app_version": APP_VERSION,
                    "state": "ready",
                    "id5_sha256": patched_digest,
                    "built_at": datetime.now(timezone.utc).isoformat(),
                    "source": str(source),
                }, indent=2), encoding="utf-8")
            except OSError:
                pass

            ui(self._build_done, patched_digest, total)
        except BuildCancelled:
            ui(self._build_cancelled)
        except (OSError, ValueError) as exc:
            ui(self._build_failed, str(exc) or exc.__class__.__name__)

    def _build_unknown(self, digest):
        self._building = False
        self.hash_display.set_hash(digest)
        self.status.set_error("UNKNOWN HASH · " + digest)
        self._set_chip("UNKNOWN", GOLD)
        self._set_headline("Unknown version",
                           "This id5.elf signature is not in the supported list.")
        if messagebox.askyesno(
                "UNKNOWN HASH",
                "id5.elf does not match any supported version.\n\n"
                "SHA-256: %s\n\nRegister this hash?\n"
                "Only do this if you trust that the file is yours." % digest):
            self.cfg["extra_hashes"].setdefault("id5.elf", []).append(digest)
            save_config(self.cfg)
            source, port = self._build_source, self._build_target
            if source is not None and port is not None:
                self.after(60, lambda: self._start_build(source, port))
            return
        self._refresh_state()

    def _build_done(self, digest, total):
        self._building = False
        if self._build_target:
            self.game_var.set(str(self._build_target))
            self.cfg["game_dir"] = str(self._build_target)
        # After game_var.set(): its trace invalidates verification state.
        self.verified = True
        self.cfg["source_dir"] = self.source_var.get().strip()
        save_config(self.cfg)
        self.hash_display.set_hash(digest)
        self.tacho.set_value(1.0)
        self.status.set_ok("PORT BUILT / VERIFIED",
                           "Copied %s. Hit START ENGINE to race." % human_size(total))
        self._set_chip("PORT READY", GREEN)
        self._set_headline("Port built",
                           "The playable port is ready. Hit START ENGINE.")
        self._refresh_state()

    def _build_cancelled(self):
        self._building = False
        self.tacho.set_value(0.0, animate=False)
        self.status.set_error("BUILD CANCELLED")
        self._set_chip("CANCELLED", GOLD)
        self._set_headline(
            "Build cancelled",
            "The partial copy was kept. Run BUILD PORT again to finish it.")
        self._refresh_state()

    def _build_failed(self, msg):
        self._building = False
        self.tacho.set_value(0.0, animate=False)
        self.status.set_error(msg.split("\n")[0][:90])
        self._set_chip("ERROR", RED)
        self._set_headline("Build failed", msg.split("\n")[0])
        self._refresh_state()
        messagebox.showerror("BUILD FAILED", msg)

    def _start_verify(self, pending=None):
        if (self._verifying or self._building or self._running or
                self._checking_update or self._downloading_update or
                self._installing_update):
            return
        game = Path(self.game_var.get().strip())
        if not game or not (game / "id5.elf").exists():
            messagebox.showinfo("GAME FOLDER", "The game folder does not contain id5.elf.")
            return
        self._pending_action = pending
        self.verified = False
        self._verifying = True
        self._verify_target = game
        self._refresh_state()
        threading.Thread(target=self._verify_worker, daemon=True).start()

    def _verify_worker(self):
        game = self._verify_target
        ui = lambda fn, *a: self.after(0, fn, *a)

        ui(self.tacho.set_value, 0.08)
        missing = [name for name in REQUIRED if not (game / name).exists()]
        if missing:
            ui(self._fail, "MISSING: " + ", ".join(missing))
            return

        ui(self.tacho.set_value, 0.3)
        ui(self.status.set_verifying)
        try:
            digest = sha256_of(game / "id5.elf")
        except OSError as exc:
            ui(self._fail, "HASH ERROR: %s" % exc)
            return
        ui(self.hash_display.set_hash, digest)
        known = known_id5_hashes(self.cfg)
        state, digest = classify_id5_elf(game / "id5.elf", known)
        ui(self.tacho.set_value, 0.68)
        if state is None:
            ui(self._unknown_hash, digest)
            return
        if state in ("source", "partial"):
            try:
                digest = self._ensure_timer_patch(game)
            except (OSError, ValueError) as exc:
                ui(self._fail, "DISPLAY PATCH: %s" % exc)
                return
            ui(self.hash_display.set_hash, digest)

        ui(self.tacho.set_value, 0.85)
        try:
            sram = game / "sram.bin"
            if not sram.exists():
                sram.write_bytes(b"\x00" * SRAM_SIZE)
        except OSError as exc:
            ui(self._fail, "SRAM ERROR: %s" % exc)
            return
        App._ensure_standalone_seat(game)
        self.cfg["game_dir"] = str(game)
        save_config(self.cfg)
        ui(self.tacho.set_value, 1.0)
        ui(self._ok)

    def _ok(self):
        if self._verify_target:
            self.game_var.set(str(self._verify_target))
        self._verifying = False
        self.verified = True
        self.tacho.set_value(1.0)
        self.status.set_ok("VERIFIED")
        self._refresh_state()
        pending, self._pending_action = self._pending_action, None
        if pending:
            self.after(80, pending)

    def _fail(self, msg):
        self._verifying = False
        self._pending_action = None
        self.tacho.set_value(0, animate=False)
        self.status.set_error(msg)
        self._refresh_state()
        self._set_chip("ERROR", RED)
        self._set_headline("Check failed", msg)

    def _unknown_hash(self, digest):
        self._verifying = False
        self._pending_action = None
        self.tacho.set_value(0, animate=False)
        self.status.set_error("UNKNOWN HASH · " + digest)
        self._set_chip("UNKNOWN", GOLD)
        self._set_headline("Unknown version",
                           "This id5.elf signature is not in the supported list.")
        if messagebox.askyesno(
                "UNKNOWN HASH",
                "id5.elf does not match any supported version.\n\n"
                "SHA-256: %s\n\nRegister this hash?\n"
                "Only do this if you trust that the file is yours." % digest):
            self.cfg["extra_hashes"].setdefault("id5.elf", []).append(digest)
            save_config(self.cfg)
            self.after(60, self._on_main)
            return
        self._refresh_state()

    def _apply_default_controls(self, game_dir=None):
        """Migrate controls.ini to the friendly keyboard defaults once."""
        return apply_default_controls(self.controls_ini_path)

    def play(self, test_mode=False):
        if (self._running or self._building or self._verifying or
                self._checking_update or self._downloading_update or
                self._installing_update):
            return
        game_dir = Path(self.cfg.get("game_dir") or self.game_var.get().strip())
        if not game_dir or not (game_dir / "id5.elf").exists():
            messagebox.showinfo("GAME FOLDER", "The game folder does not contain id5.elf.")
            return

        # A half-written card makes the Linux Loader crash at boot. Move it
        # aside first so the game can start and offer a fresh card.
        quarantine_invalid_cards(game_dir)
        try:
            sram = game_dir / "sram.bin"
            if not sram.exists():
                sram.write_bytes(b"\x00" * SRAM_SIZE)
        except OSError:
            pass

        try:
            self.hash_display.set_hash(self._ensure_timer_patch(game_dir))
        except (OSError, ValueError) as exc:
            self.status.set_error("DISPLAY PATCH: %s" % exc)
            self._set_chip("ERROR", RED)
            self._set_headline(
                "Patch failed",
                "The timer / mode-select patch could not be applied to id5.elf.\n%s" % exc)
            return

        loader = LINUXLOADER_PATH if LINUXLOADER_PATH.exists() else LOADER_PATH
        if not loader.exists():
            messagebox.showinfo(
                "LOADER MISSING",
                "No linuxloader.exe or loader.exe was found.\n"
                "Reinstall the launcher package.")
            return

        self._ensure_standalone_seat(game_dir)
        self._ensure_stable_loader_config()
        cmd = [
            str(loader), str(game_dir / "id5.elf"),
            "-g", str(game_dir),
            "-c", str(LINUXLOADER_INI),
            "-o", str(self.controls_ini_path),
        ]
        if test_mode:
            cmd.append("-t")
        cwd = str(loader.parent)
        try:
            proc = subprocess.Popen(cmd, cwd=cwd)
        except OSError as exc:
            self._set_chip("ERROR", RED)
            self._set_headline("LAUNCH FAILED", str(exc))
            messagebox.showerror("LAUNCH FAILED", "Could not start the game:\n%s" % exc)
            return

        self._running = True
        self._game_proc = proc
        self.tacho.set_value(1.0)
        self.status.set_running(test_mode)
        self._set_chip("RUNNING", GREEN)
        self._set_headline(
            "TEST MODE RUNNING" if test_mode else "ENGINE RUNNING",
            "Close the game window to return to the launcher.")
        self._refresh_state()
        threading.Thread(target=self._wait_game, args=(proc,), daemon=True).start()

    def _wait_game(self, proc):
        try:
            code = proc.wait()
        except OSError:
            code = None
        try:
            self.after(0, self._game_ended, code)
        except Exception:
            pass

    def _game_ended(self, code):
        self._running = False
        self._game_proc = None
        self.tacho.set_value(0.0, animate=False)
        self.status.set_idle()
        self._refresh_save_info()
        self._refresh_state()
        game = self.game_var.get().strip()
        saves = scan_saves(game) if game else {"good": [], "bad": []}
        if code not in (0, None):
            self._set_chip("SESSION ENDED", GOLD)
            self._set_headline(
                "Session ended",
                "The game closed (exit %s). Cards only save after a full GAME OVER eject." % code)
            self.status.set_error("SESSION ENDED (exit %s)" % code)
        elif saves and saves["good"]:
            card = saves["good"][0]
            summary = "%s · %s pts" % (card["name"], format(card["points"], ","))
            self._set_chip("CARD SAVED", GREEN)
            self._set_headline("Card saved", summary + " · this card auto-loads next time.")
            self.status.set_ok("CARD SAVED", summary)
        else:
            self._set_chip("READY", GREEN)
            self._set_headline(
                "Ready to race",
                "The timer is off. Hit START ENGINE when you are ready.")

    def _ensure_timer_patch(self, game_dir):
        """Apply or complete the display patch (timer + mode select)."""
        return ensure_timer_patch(game_dir, self.cfg)

    @staticmethod
    def _ensure_standalone_seat(game_dir):
        """Apply the initialD.ini values ID5 needs for offline card saves.

        SEAT_NUMBER = STANDALONE -> no cabinet-link/AMS check.
        CARD_RW_ENABLE = 1       -> the emulated card reader handles saves.
        SERVER_PROFILE = 0       -> local profile, no ALL.Net server.
        RACE_TIME_INFINITE = 1   -> legacy key for older builds. This EXP 2.0
                                    build ignores it; the id5.elf patch applied
                                    by _ensure_timer_patch is what works.
        """
        ini = Path(game_dir) / "initialD.ini"
        try:
            raw = ini.read_bytes()
        except OSError:
            return
        wanted = {
            rb"SEAT_NUMBER": b"STANDALONE",
            rb"CARD_RW_ENABLE": b"1",
            rb"SERVER_PROFILE": b"0",
            rb"RACE_TIME_INFINITE": b"1",
        }
        changed = False
        for key, value in wanted.items():
            pattern = re.compile(rb"(?m)^(\s*" + key + rb"\s*=\s*)([^;\r\n]*)")
            match = pattern.search(raw)
            if match and match.group(2).strip().upper() != value.upper():
                raw = raw[:match.start(2)] + value + raw[match.end(2):]
                changed = True
        if changed:
            try:
                ini.write_bytes(raw)
            except OSError:
                pass

    @staticmethod
    def _ensure_stable_loader_config():
        """Keep the settings that enable card saves and prevent self-exit."""
        try:
            text = LINUXLOADER_INI.read_text(encoding="utf-8")
        except OSError:
            return
        original = text

        def set_value(src, key, value):
            pattern = re.compile(r"(?m)^(\s*" + re.escape(key) + r"\s*=\s*)([^\r\n]*)")
            if pattern.search(src):
                return pattern.sub(lambda m: m.group(1) + value, src, count=1)
            return src

        for key, value in (
                ("region", "EX"),
                ("input_mode", "1"),
                ("emulate_id_card_reader", "true"),
                ("id_cardfile_autoload", "true")):
            text = set_value(text, key, value)

        if text != original:
            try:
                LINUXLOADER_INI.write_text(text, encoding="utf-8")
            except OSError:
                pass

    # ---- Tool windows -----------------------------------------------------
    def _tool_guard(self, title):
        if self._running:
            messagebox.showinfo(title, "Close the game before opening this tool.")
            return False
        if self._building:
            messagebox.showinfo(title, "Wait for the build to finish.")
            return False
        if self._verifying:
            messagebox.showinfo(title, "Wait for verification to finish.")
            return False
        return True

    def open_controls(self):
        if not self._tool_guard("KEYBOARD CONTROLS"):
            return
        win = getattr(self, "_controls_window", None)
        if win is not None:
            try:
                if win.winfo_exists():
                    win.lift()
                    win.focus_force()
                    return
            except Exception:
                pass
        self._controls_window = ControlsWindow(self)

    def open_music(self):
        if not self._tool_guard("CUSTOM MUSIC"):
            return
        win = getattr(self, "_music_window", None)
        if win is not None:
            try:
                if win.winfo_exists():
                    win.lift()
                    win.focus_force()
                    return
            except Exception:
                pass
        self._music_window = MusicWindow(self)

    def open_garage(self):
        if not self._tool_guard("GARAGE / FULL TUNE"):
            return
        win = getattr(self, "_garage_window", None)
        if win is not None:
            try:
                if win.winfo_exists():
                    win.lift()
                    win.focus_force()
                    return
            except Exception:
                pass
        self._garage_window = GarageWindow(self)

    def _open_game_folder(self):
        game = self.game_var.get().strip()
        if not game or not (Path(game) / "id5.elf").exists():
            messagebox.showinfo("OPEN FOLDER", "Build the port first.")
            return
        try:
            os.startfile(game)
        except OSError as exc:
            messagebox.showinfo("OPEN FOLDER", "Could not open:\n%s\n\n%s" % (game, exc))

    def _reset_saves(self):
        if self._running or self._building or self._verifying:
            return
        game = self.game_var.get().strip()
        if not game or not (Path(game) / "id5.elf").exists():
            messagebox.showinfo("RESET SAVES",
                                "Build the port first, then reset its saves.")
            return
        if not messagebox.askyesno(
                "RESET SAVES",
                "Move all progress files to a backup folder?\n\n"
                "This removes sram.bin, eeprom.bin and the ID cards from the port.\n"
                "A copy is kept in save-backup inside the port folder.\n\n"
                "Use this when a card is corrupt or the game crashes at the card screen."):
            return
        try:
            moved, backup = reset_save_files(Path(game))
        except OSError as exc:
            messagebox.showerror("RESET SAVES", "Could not reset the saves:\n%s" % exc)
            return
        self._refresh_state()
        if moved:
            self.status.set_ok("SAVES RESET", "Fresh sram.bin created · create a new card")
            self._set_chip("SAVES RESET", GOLD)
            self._set_headline(
                "Saves reset",
                "Backed up to save-backup and started fresh. Create a new card in-game.")
            messagebox.showinfo(
                "SAVES RESET",
                "Backed up and removed:\n\n%s\n\nBackup folder:\n%s" % (
                    "\n".join(moved), backup))
        else:
            messagebox.showinfo("RESET SAVES", "No save files were found to reset.")

    def _max_points(self):
        """Open the garage tool where MT/AT full tune is chosen explicitly."""
        self.open_garage()


# ---------------------------------------------------------------------------
# RecompLauncher modes: --prepare (windowless build) and --play (no GUI).
# ---------------------------------------------------------------------------
def _output(text):
    """Write one line to stdout even in the windowed (no console) build."""
    data = (text + "\n").encode("utf-8", "replace")
    try:
        stream = sys.stdout
        if stream is not None:
            buffer = getattr(stream, "buffer", None)
            if buffer is not None:
                buffer.write(data)
                buffer.flush()
            else:
                stream.write(text + "\n")
                stream.flush()
            return
    except (OSError, ValueError):
        pass
    if os.name == "nt":
        try:
            import ctypes
            written = ctypes.c_uint32()
            ctypes.windll.kernel32.WriteFile(
                ctypes.windll.kernel32.GetStdHandle(-11), data, len(data),
                ctypes.byref(written), None)
        except Exception:
            pass


def _progress(value, text):
    number = ("%.3f" % value).rstrip("0").rstrip(".")
    _output("progress %s %s" % (number or "0", text))


def read_build_marker(port):
    try:
        data = json.loads(
            (Path(port) / BUILD_MARKER).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_build_marker(port, digest, source):
    marker = {
        "format": 1,
        "app_version": APP_VERSION,
        "state": "ready",
        "id5_sha256": digest,
        "built_at": datetime.now(timezone.utc).isoformat(),
        "source": str(source),
    }
    path = Path(port) / BUILD_MARKER
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(marker, indent=2), encoding="utf-8")
    os.replace(temporary, path)


def _port_is_current(port, cfg, source=""):
    """True when this version built the port from this copy and it's intact."""
    elf = Path(port) / "id5.elf"
    marker = read_build_marker(port)
    if not elf.is_file() or marker.get("app_version") != APP_VERSION:
        return False
    if marker.get("state") != "ready":
        return False
    if source:
        kept = str(marker.get("source") or "")
        if os.path.normcase(os.path.abspath(kept)) != os.path.normcase(
                os.path.abspath(source)):
            return False
    state, digest = classify_id5_elf(elf, known_id5_hashes(cfg))
    return (state == "patched" and
            digest.upper() == str(marker.get("id5_sha256") or "").upper())


def _touch_done(port):
    """Rewrite the done files' timestamps for a run that had nothing to do."""
    for path in (Path(port) / "id5.elf", Path(port) / BUILD_MARKER):
        try:
            os.utime(path, None)
        except OSError:
            pass


def prepare_port(source_text):
    """--prepare: build or refresh the port, printing progress lines.

    Returns the process exit code. Nothing is drawn: no Tk window is made.
    """
    seed_data_files()
    cfg = load_config()
    port = Path(DEFAULT_PORT_DIR)
    known = known_id5_hashes(cfg)
    source = ""
    digest = ""
    if source_text:
        root = find_dump_root(source_text)
        elf = root / "id5.elf"
        if not elf.is_file():
            _output("wrong-input game That folder has no id5.elf. Pick the dump "
                    "root, the folder that directly contains id5.elf.")
            return 1
        missing = [name for name in REQUIRED if not (root / name).exists()]
        if missing:
            _output("wrong-input game That folder is missing %s. Pick the "
                    "complete dump root." % ", ".join(missing))
            return 1
        source = str(root)
        digest = sha256_of(elf)
        if digest not in known:
            _output("wrong-input game This id5.elf is not a supported Initial D "
                    "Arcade Stage 5 EXP 2.0 dump (SHA-256 %s)." % digest)
            return 1

    if _port_is_current(port, cfg, source):
        _touch_done(port)
        _progress(1, "Already built")
        return 0

    if not source and not (port / "id5.elf").is_file():
        _output("No copy of the game was kept in %s." % port)
        _output("Pick your Initial D Arcade Stage 5 EXP 2.0 dump folder again.")
        return 1

    # A run cut short leaves an old marker behind: drop it first so it never
    # looks finished, and clear half-written files.
    try:
        (port / BUILD_MARKER).unlink()
    except OSError:
        pass
    for leftover in port.glob("*.tmp"):
        try:
            leftover.unlink()
        except OSError:
            pass

    try:
        if source:
            _progress(0.02, "Reading your dump")
            files, total = scan_tree(source)
            free = free_space(port)
            if free < total:
                _output("Not enough free space: the port needs about %s and "
                        "only %s is free." % (human_size(total), human_size(free)))
                _output("Free some space, then run Set Up again.")
                return 1
            _progress(0.05, "Copying game files")
            port.mkdir(parents=True, exist_ok=True)
            copied = 0
            last = 0.0
            for src_path in files:
                rel = src_path.relative_to(source)
                dst_path = port / rel
                # Dump saves and cards never replace the player's own.
                if (rel.name.lower().endswith(".crd")
                        or rel.name in ("sram.bin", "eeprom.bin")):
                    copied += src_path.stat().st_size
                    continue
                size = src_path.stat().st_size
                # id5.elf is always rewritten: the port's copy is patched, and
                # the patch keeps the file's size.
                if (rel.name != "id5.elf" and dst_path.is_file()
                        and dst_path.stat().st_size == size):
                    copied += size
                else:
                    dst_path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_path, dst_path)
                    copied += size
                now = time.monotonic()
                if now - last > 0.5:
                    last = now
                    _progress(0.05 + 0.65 * (copied / float(total or 1)),
                              "Copying %s" % src_path.name)
            _progress(0.72, "Applying the offline settings")
            App._ensure_standalone_seat(port)
            sram = port / "sram.bin"
            if not sram.exists():
                sram.write_bytes(b"\x00" * SRAM_SIZE)
            state, _ = classify_id5_elf(port / "id5.elf", {digest})
            if state is None:
                _output("The copied id5.elf does not match your dump. Try again "
                        "on a local disk.")
                return 1
        else:
            _progress(0.5, "Checking the kept copy")
            App._ensure_standalone_seat(port)

        _progress(0.85, "Patching id5.elf")
        patched = ensure_timer_patch(port, cfg)
        if sha256_of(port / "id5.elf") != patched:
            _output("The patched id5.elf could not be verified. Run Set Up again.")
            return 1
        write_build_marker(port, patched, source or "(kept copy)")
        _progress(0.98, "Saving the build marker")
    except (OSError, ValueError) as exc:
        _output("Set up failed: %s" % (exc or exc.__class__.__name__))
        _output("Run Set Up again; if it keeps failing, send this log to the "
                "developer.")
        return 1
    _progress(1, "Port ready")
    return 0


def play_port():
    """--play: start the game with no launcher window."""
    seed_data_files()
    cfg = load_config()
    port = Path(DEFAULT_PORT_DIR)
    if not (port / "id5.elf").is_file():
        code = prepare_port("")
        if code != 0 or not (port / "id5.elf").is_file():
            return code or 1

    # A half-written card makes the loader crash at boot.
    quarantine_invalid_cards(port)
    try:
        sram = port / "sram.bin"
        if not sram.exists():
            sram.write_bytes(b"\x00" * SRAM_SIZE)
    except OSError:
        pass
    try:
        ensure_timer_patch(port, cfg)
    except (OSError, ValueError) as exc:
        _output("The display patch failed: %s" % exc)
        return 1

    App._ensure_standalone_seat(port)
    App._ensure_stable_loader_config()
    loader = LINUXLOADER_PATH if LINUXLOADER_PATH.exists() else LOADER_PATH
    if not loader.exists():
        _output("Linux Loader is missing from this install. Reinstall the game "
                "from RecompLauncher.")
        return 1
    cmd = [
        str(loader), str(port / "id5.elf"),
        "-g", str(port),
        "-c", str(LINUXLOADER_INI),
        "-o", str(CONTROLS_INI),
    ]
    try:
        return subprocess.call(cmd, cwd=str(loader.parent))
    except OSError as exc:
        _output("Could not start the game: %s" % exc)
        return 1


if __name__ == "__main__":
    if PREPARE_MODE:
        sys.exit(prepare_port(GAME_ARG))
    if PLAY_MODE:
        sys.exit(play_port())
    enable_dpi_awareness()
    App().mainloop()
