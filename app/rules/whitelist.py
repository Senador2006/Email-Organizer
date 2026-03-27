from __future__ import annotations

import re
from dataclasses import dataclass
from fnmatch import fnmatch


@dataclass(frozen=True)
class WhitelistSenderRule:
    """fnmatch no endereço do remetente (ex.: *@empresa.com, usuario@dominio.org)."""

    pattern: str
    reason: str = "trusted_sender"


@dataclass(frozen=True)
class WhitelistContentRule:
    """Se qualquer substring aparecer em assunto + corpo (preview), o email fica protegido."""

    substrings: tuple[str, ...]
    reason: str = "trusted_content"


# Remetentes que nunca devem ser tratados como lixo (padrão estilo glob no email).
WHITELIST_SENDERS: list[WhitelistSenderRule] = [
    WhitelistSenderRule("*@foursys.com.br", "foursys_domain"),
    WhitelistSenderRule("*@fiap.com.br", "fiap_domain"),
]

# Cada regra: tupla de termos; basta um termo no texto para aplicar a whitelist.
WHITELIST_CONTENT: list[WhitelistContentRule] = [
    WhitelistContentRule(("foursys", "noreply", "fiap"), reason="trusted_keywords"),
]


def _sender_email_for_match(sender_header: str) -> str:
    raw = (sender_header or "").strip().lower()
    match = re.search(r"<([^>]+)>", raw)
    if match:
        return match.group(1).strip().lower()
    return raw


def _iter_sender_rules():
    yield from WHITELIST_SENDERS
    # Import tardio evita ciclo store -> whitelist -> store
    from app.services.whitelist_store import get_whitelist_store

    yield from get_whitelist_store().extra_senders()


def _iter_content_rules():
    yield from WHITELIST_CONTENT
    from app.services.whitelist_store import get_whitelist_store

    yield from get_whitelist_store().extra_content()


def is_whitelisted(sender: str, subject: str, body_preview: str) -> tuple[bool, str]:
    email = _sender_email_for_match(sender)
    for rule in _iter_sender_rules():
        pat = rule.pattern.strip().lower()
        if fnmatch(email, pat) or fnmatch(sender.strip().lower(), pat):
            return True, rule.reason

    haystack = f"{subject} {body_preview}".lower()
    for rule in _iter_content_rules():
        for needle in rule.substrings:
            n = needle.lower().strip()
            if n and n in haystack:
                return True, rule.reason

    return False, ""
