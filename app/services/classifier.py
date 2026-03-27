from __future__ import annotations

from dataclasses import dataclass

from app.domain.email_types import EmailCategory
from app.rules.email_patterns import (
    IMPORTANT_KEYWORDS,
    IMPORTANT_REGEX_RULES,
    USELESS_KEYWORDS,
    USELESS_REGEX_RULES,
)
from app.rules.whitelist import is_whitelisted


@dataclass
class ClassificationResult:
    category: EmailCategory
    score: int
    reason: str
    is_whitelisted: bool


class EmailClassifier:
    def classify(self, sender: str, subject: str, body_preview: str) -> ClassificationResult:
        whitelisted, reason = is_whitelisted(sender, subject, body_preview)
        if whitelisted:
            return ClassificationResult(
                category=EmailCategory.IMPORTANT,
                score=100,
                reason=f"whitelist:{reason}",
                is_whitelisted=True,
            )

        text = f"{subject} {body_preview}".lower()
        useless_score = self._score_keywords(text, USELESS_KEYWORDS)
        important_score = self._score_keywords(text, IMPORTANT_KEYWORDS)

        for rule in USELESS_REGEX_RULES:
            if rule.pattern.search(text):
                useless_score += rule.score

        for rule in IMPORTANT_REGEX_RULES:
            if rule.pattern.search(text):
                important_score += rule.score

        if useless_score >= important_score + 2:
            return ClassificationResult(
                category=EmailCategory.USELESS,
                score=useless_score,
                reason="regex_or_keyword_useless",
                is_whitelisted=False,
            )
        if important_score > useless_score:
            return ClassificationResult(
                category=EmailCategory.IMPORTANT,
                score=important_score,
                reason="regex_or_keyword_important",
                is_whitelisted=False,
            )

        return ClassificationResult(
            category=EmailCategory.REVIEW,
            score=max(useless_score, important_score),
            reason="needs_review",
            is_whitelisted=False,
        )

    @staticmethod
    def _score_keywords(text: str, keyword_groups: dict[str, list[str]]) -> int:
        score = 0
        for keywords in keyword_groups.values():
            for keyword in keywords:
                if keyword in text:
                    score += 1
        return score
