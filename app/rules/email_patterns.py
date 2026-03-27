from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class PatternRule:
    label: str
    pattern: re.Pattern[str]
    score: int


USELESS_KEYWORDS: dict[str, list[str]] = {
    "2fa_or_otp": ["codigo de verificacao", "verification code", "otp", "2-step", "2fa"],
    "promotional": ["oferta", "promocao", "sale", "discount", "cupom", "black friday"],
    "notifications_noise": ["nao responda", "do-not-reply", "digest", "newsletter"],
}

IMPORTANT_KEYWORDS: dict[str, list[str]] = {
    "finance": ["fatura", "invoice", "pagamento", "payment", "boleto"],
    "work": ["reuniao", "meeting", "projeto", "proposal", "contrato"],
    "security_alert": ["alerta de seguranca", "security alert", "login suspeito"],
}


USELESS_REGEX_RULES: list[PatternRule] = [
    PatternRule("otp_email", re.compile(r"\b(otp|one[-\s]?time password|codigo)\b", re.IGNORECASE), 5),
    PatternRule("marketing", re.compile(r"\b(promo(ção|cao)?|discount|coupon|sale)\b", re.IGNORECASE), 3),
    PatternRule("bulk_newsletter", re.compile(r"\b(newsletter|digest|unsubscribe)\b", re.IGNORECASE), 2),
]

IMPORTANT_REGEX_RULES: list[PatternRule] = [
    PatternRule("billing", re.compile(r"\b(invoice|fatura|payment|pagamento)\b", re.IGNORECASE), 4),
    PatternRule("project", re.compile(r"\b(projeto|proposal|deadline|meeting)\b", re.IGNORECASE), 3),
]


def text_matches_security_alert(text: str) -> bool:
    lowered = text.lower()
    for kw in IMPORTANT_KEYWORDS.get("security_alert", []):
        if kw in lowered:
            return True
    return False
