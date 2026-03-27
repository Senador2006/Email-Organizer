from __future__ import annotations

import json
import threading
from pathlib import Path

from app.core.config import settings
from app.rules.whitelist import WhitelistContentRule, WhitelistSenderRule


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _store_path() -> Path:
    p = Path(settings.whitelist_extra_path)
    if p.is_absolute():
        return p
    return _project_root() / p


class WhitelistStore:
    """Regras extras persistidas em JSON (além das listas estáticas em whitelist.py)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._extra_senders: list[WhitelistSenderRule] = []
        self._extra_content: list[WhitelistContentRule] = []
        self._load_unlocked()

    def _load_unlocked(self) -> None:
        path = _store_path()
        if not path.is_file():
            self._extra_senders = []
            self._extra_content = []
            return
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            self._extra_senders = []
            self._extra_content = []
            return
        senders_raw = raw.get("senders") or []
        content_raw = raw.get("content") or []
        self._extra_senders = [
            WhitelistSenderRule(
                pattern=str(item["pattern"]).strip(),
                reason=str(item.get("reason") or "trusted_sender").strip(),
            )
            for item in senders_raw
            if str(item.get("pattern", "")).strip()
        ]
        self._extra_content = []
        for item in content_raw:
            subs = item.get("substrings") or []
            cleaned = [str(s).strip() for s in subs if str(s).strip()]
            if not cleaned:
                continue
            reason = str(item.get("reason") or "trusted_content").strip() or "trusted_content"
            self._extra_content.append(
                WhitelistContentRule(substrings=tuple(cleaned), reason=reason)
            )

    def _persist_unlocked(self) -> None:
        path = _store_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "senders": [
                {"pattern": r.pattern, "reason": r.reason} for r in self._extra_senders
            ],
            "content": [
                {"substrings": list(r.substrings), "reason": r.reason}
                for r in self._extra_content
            ],
        }
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def reload(self) -> None:
        with self._lock:
            self._load_unlocked()

    def add_sender(self, pattern: str, reason: str) -> None:
        pattern = pattern.strip()
        if not pattern:
            return
        with self._lock:
            self._load_unlocked()
            self._extra_senders.append(
                WhitelistSenderRule(pattern=pattern, reason=reason.strip() or "trusted_sender")
            )
            self._persist_unlocked()

    def add_content(self, substrings: tuple[str, ...], reason: str) -> None:
        with self._lock:
            self._load_unlocked()
            self._extra_content.append(
                WhitelistContentRule(substrings=substrings, reason=reason)
            )
            self._persist_unlocked()

    def extra_senders(self) -> list[WhitelistSenderRule]:
        with self._lock:
            return list(self._extra_senders)

    def extra_content(self) -> list[WhitelistContentRule]:
        with self._lock:
            return list(self._extra_content)


_store: WhitelistStore | None = None


def get_whitelist_store() -> WhitelistStore:
    global _store
    if _store is None:
        _store = WhitelistStore()
    return _store
