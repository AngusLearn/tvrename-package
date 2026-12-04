# tvrename/apikey.py
"""Finding, checking and storing the TMDb credential.

The key is looked up in this order:

1. the ``API_KEY`` environment variable;
2. ``DOTENV_PATH``, if set;
3. a per-user file: ``~/.config/tvrename/.env`` (XDG on Linux/macOS) or
   ``%APPDATA%\\tvrename\\.env`` on Windows;
4. the old system-wide file: ``/etc/tvrename/.env`` or ``C:\\tvrename\\.env``.

``--add-key`` writes to the per-user file, so a first-time install never needs
administrator rights.
"""
import getpass
import os
import re
import stat
from pathlib import Path

import requests
from dotenv import dotenv_values

from .utils import green_bold, red_bold, reset, yellow, yellow_bold

TMDB_BASE = "https://api.themoviedb.org/3"
ENV_VAR = "API_KEY"

# TMDb offers two credentials: a 32-character v3 key sent as ?api_key=, and a
# v4 "API Read Access Token", which is a JWT sent as an Authorization header.
_V3_KEY = re.compile(r"^[0-9a-f]{32}$", re.IGNORECASE)
_V4_TOKEN = re.compile(r"^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$")


def is_v4_token(api_key):
    """True for a v4 read access token (a JWT), False for a v3 API key."""
    return bool(_V4_TOKEN.match(api_key.strip()))


def auth_kwargs(api_key, params=None):
    """Build ``requests`` kwargs that authenticate a TMDb call."""
    params = dict(params or {})
    api_key = api_key.strip()
    if is_v4_token(api_key):
        return {"params": params, "headers": {"Authorization": f"Bearer {api_key}"}}
    params["api_key"] = api_key
    return {"params": params, "headers": {}}


def user_config_dir():
    """Per-user config directory, writable without administrator rights."""
    if os.name == "nt":
        base = os.getenv("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / "tvrename"
    xdg = os.getenv("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "tvrename"


def system_config_dir():
    """Legacy system-wide location, kept for existing installations."""
    return Path("C:\\tvrename") if os.name == "nt" else Path("/etc/tvrename")


def dotenv_candidates():
    """The ``.env`` files that are read, in order of precedence."""
    override = os.getenv("DOTENV_PATH")
    if override:
        return [Path(override)]
    return [user_config_dir() / ".env", system_config_dir() / ".env"]


def dotenv_read_path():
    """First candidate that exists as a file, or None."""
    for path in dotenv_candidates():
        if path.is_file():
            return path
    return None


def key_source():
    """Describe where the active credential comes from, or None if unset."""
    env_value = os.getenv(ENV_VAR)
    if env_value and env_value.strip():
        return "the API_KEY environment variable"
    for path in dotenv_candidates():
        if path.is_file() and _read_key(path):
            return str(path)
    return None


def _writable(path):
    """True if a key can actually be stored at ``path``."""
    if path.exists():
        return path.is_file() and os.access(path, os.W_OK)
    parent = path.parent
    return parent.is_dir() and os.access(parent, os.W_OK)


def dotenv_write_path():
    """Where ``--add-key`` stores the key.

    An existing, writable file is updated in place so a key stays where its owner
    put it; a file the current user cannot write (a root-owned
    ``/etc/tvrename/.env``, say) is skipped in favour of the per-user file.
    """
    for path in dotenv_candidates():
        if _writable(path):
            return path
    return dotenv_candidates()[0]


def _read_key(path):
    try:
        value = dotenv_values(path).get(ENV_VAR)
    except OSError:
        return None
    return value.strip() if value and value.strip() else None


def load_api_key():
    """Return the configured TMDb credential, or None if none is set."""
    env_value = os.getenv(ENV_VAR)
    if env_value and env_value.strip():
        return env_value.strip()
    for path in dotenv_candidates():
        if not path.is_file():
            continue
        value = _read_key(path)
        if value:
            return value
    return None


def mask(api_key):
    """Show enough of a credential to recognise it without disclosing it."""
    api_key = api_key.strip()
    if len(api_key) <= 12:
        return "*" * len(api_key)
    return f"{api_key[:4]}…{'*' * 6}…{api_key[-4:]}"


def validate_key(api_key):
    """Check a credential against TMDb. Returns ``(ok, detail)``."""
    api_key = api_key.strip()
    if not api_key:
        return False, "No key entered."
    if not is_v4_token(api_key) and not _V3_KEY.match(api_key):
        return False, (
            "That does not look like a TMDb credential. Use the 32-character v3 "
            "API key or the v4 API Read Access Token from "
            "https://www.themoviedb.org/settings/api"
        )
    try:
        response = requests.get(f"{TMDB_BASE}/configuration", timeout=30, **auth_kwargs(api_key))
    except requests.RequestException as exc:
        return False, f"Could not reach TMDb: {exc}"
    if response.status_code == 200:
        kind = "v4 read access token" if is_v4_token(api_key) else "v3 API key"
        return True, f"TMDb accepted the {kind}."
    if response.status_code == 401:
        return False, "TMDb rejected the credential (401 Unauthorized)."
    return False, f"Unexpected TMDb response: {response.status_code} {response.reason}"


def save_api_key(api_key, path=None):
    """Store ``API_KEY=...`` in ``path`` (or the default file) with mode 0600."""
    path = Path(path) if path else dotenv_write_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    kept, replaced = [], False
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if re.match(rf"\s*{ENV_VAR}\s*=", line):
                if not replaced:
                    kept.append(f"{ENV_VAR}={api_key.strip()}")
                    replaced = True
                continue
            kept.append(line)
    if not replaced:
        kept.append(f"{ENV_VAR}={api_key.strip()}")

    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text("\n".join(kept).rstrip("\n") + "\n", encoding="utf-8")
    try:
        os.chmod(tmp, stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass  # best effort on platforms without POSIX modes
    os.replace(tmp, path)
    return path


def _ask_for_key():
    """Ask for the credential without echoing it."""
    return getpass.getpass("Paste your TMDb API key (input is hidden): ").strip()


def run_add_key(value=""):
    """Handle ``--add-key``: ask for, validate and store the credential."""
    api_key = (value or "").strip()
    existing = load_api_key()

    if not api_key:
        try:
            if existing:
                print(f"A credential is already configured: {mask(existing)} ({key_source()})")
                if input("Replace it? [y/N] ").strip().lower() not in ("y", "yes"):
                    print("Kept the existing key.")
                    return 0
            api_key = _ask_for_key()
        except (EOFError, KeyboardInterrupt):
            print(f"\n{yellow}Cancelled.{reset}")
            return 1
        if not api_key:
            print(f"{red_bold}Error:{reset} No key entered.")
            return 1

    ok, detail = validate_key(api_key)
    if not ok:
        print(f"{red_bold}Not saved:{reset} {detail}")
        print(f"{yellow}Get a key at https://www.themoviedb.org/settings/api, then run "
              f"tvrename --add-key again.{reset}")
        return 1

    try:
        path = save_api_key(api_key)
    except OSError as exc:
        print(f"{red_bold}Not saved:{reset} Could not write the key file: {exc}")
        print(f"{yellow}Create that file yourself, or set DOTENV_PATH to a writable "
              f"location.{reset}")
        return 1
    print(f"{green_bold}Saved{reset} {mask(api_key)} {green_bold}to{reset} {path}")
    if os.getenv(ENV_VAR):
        print(f"{yellow}Note: your shell also exports {ENV_VAR}, which takes precedence over "
              f"that file.{reset}")
    print(f"{yellow_bold}You can now run:{reset} tvrename --input \"*mkv\" --q \"Series Name\"")
    return 0
