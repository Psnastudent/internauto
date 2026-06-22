"""
Persistence for the Internshala bot.

- applied.json: URLs we've already submitted (or attempted)
- failed.json:  URLs that errored, with reason
- skipped.json: URLs intentionally skipped (mismatch, untrustworthy, etc.)
- session.json: Playwright storage_state (cookies + localStorage) so we
                don't have to re-login + solve captcha every run.

All files live next to bot.py. They are plain JSON — safe to inspect / wipe.
"""

from __future__ import annotations
import json
import os
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APPLIED_PATH = ROOT / "applied.json"
FAILED_PATH  = ROOT / "failed.json"
SKIPPED_PATH = ROOT / "skipped.json"
SESSION_PATH = ROOT / "session.json"


# ───────────── applied / failed / skipped ─────────────

def _load(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        # corrupted — start fresh, but back up the broken file
        backup = path.with_suffix(path.suffix + ".bak")
        try:
            path.replace(backup)
        except OSError:
            pass
        return {}


def _save(path: Path, data: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    tmp.replace(path)


def load_applied() -> dict:
    return _load(APPLIED_PATH)


def load_failed() -> dict:
    return _load(FAILED_PATH)


def load_skipped() -> dict:
    return _load(SKIPPED_PATH)


def mark_applied(url: str, *, title: str = "", company: str = "", dry_run: bool = False) -> None:
    data = load_applied()
    data[url] = {
        "title":     title,
        "company":   company,
        "dry_run":   dry_run,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }
    _save(APPLIED_PATH, data)


def mark_failed(url: str, reason: str) -> None:
    data = load_failed()
    data[url] = {
        "reason":    reason[:300],
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }
    _save(FAILED_PATH, data)


def mark_skipped(url: str, reason: str) -> None:
    data = load_skipped()
    data[url] = {
        "reason":    reason[:200],
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }
    _save(SKIPPED_PATH, data)


def already_handled(url: str) -> bool:
    """True if URL is in applied OR (recent) failed OR skipped."""
    return url in load_applied() or url in load_failed() or url in load_skipped()


def reset_all() -> None:
    for p in (APPLIED_PATH, FAILED_PATH, SKIPPED_PATH):
        if p.exists():
            p.unlink()


# ───────────── browser session (storage_state) ─────────────

def session_path() -> str | None:
    """Return path string for Playwright storage_state, or None if no session yet."""
    return str(SESSION_PATH) if SESSION_PATH.exists() else None


def save_session(context) -> None:
    """Persist cookies + localStorage so next run skips login."""
    try:
        context.storage_state(path=str(SESSION_PATH))
    except Exception as e:
        print(f"  [warn] could not save session: {e}")


def clear_session() -> None:
    if SESSION_PATH.exists():
        SESSION_PATH.unlink()


# ───────────── summary ─────────────

def summary() -> str:
    a, f, s = load_applied(), load_failed(), load_skipped()
    return (
        f"applied={len(a)}  failed={len(f)}  skipped={len(s)}  "
        f"session={'yes' if SESSION_PATH.exists() else 'no'}"
    )


if __name__ == "__main__":
    print(summary())
