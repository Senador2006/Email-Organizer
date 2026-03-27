from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Tuple

from app.core.config import settings
from app.domain.email_types import EmailCategory
from app.rules.email_patterns import text_matches_security_alert
from app.schemas.email_schema import EmailItem, SyncEmailsResponse
from app.services.classifier import EmailClassifier
from app.services.gmail_trash import GmailTrashService
from app.services.imap_client import ImapClient, RawEmail


class EmailProcessorService:
    def __init__(self) -> None:
        self.imap_client = ImapClient()
        self.classifier = EmailClassifier()
        self.trash_service = GmailTrashService()
        self._emails: List[EmailItem] = []
        self._by_message_id: Dict[str, int] = {}
        self._by_sender_subject: Dict[Tuple[str, str], int] = {}
        self._id_sequence: int = 0

    def sync_and_process(self, mailbox: str = "INBOX", limit: int = 50) -> SyncEmailsResponse:
        fetched_emails = self.imap_client.fetch_recent(mailbox=mailbox, limit=limit)
        processed_count = 0
        trashed_count = 0
        fetched_items: list[EmailItem] = []

        for raw_email in fetched_emails:
            saved, moved, item = self._process_email(raw_email, mailbox)
            fetched_items.append(item)
            if saved:
                processed_count += 1
            if moved:
                trashed_count += 1

        return SyncEmailsResponse(
            fetched=len(fetched_emails),
            processed=processed_count,
            deleted_or_trashed=trashed_count,
            fetched_emails=fetched_items,
        )

    def list_emails(self) -> list[EmailItem]:
        return list(reversed(self._emails))

    def _process_email(self, raw_email: RawEmail, mailbox: str) -> tuple[bool, bool, EmailItem]:
        duplicate_of_id = self._find_duplicate_id(raw_email)
        classification = self.classifier.classify(
            sender=raw_email.sender,
            subject=raw_email.subject,
            body_preview=raw_email.body_preview,
        )

        received_at = None
        if raw_email.received_at_iso:
            try:
                received_at = datetime.fromisoformat(raw_email.received_at_iso)
            except ValueError:
                received_at = None

        now = datetime.utcnow()
        age_days: float | None = None
        if received_at is not None:
            age_days = round((now - received_at).total_seconds() / 86400.0, 2)

        preview_text = f"{raw_email.subject} {raw_email.body_preview}"
        stale_threshold = settings.stale_unread_days
        stale_unread_base = (
            not raw_email.is_seen
            and age_days is not None
            and age_days >= stale_threshold
        )
        allow_stale_important = (
            classification.category != EmailCategory.IMPORTANT
            or text_matches_security_alert(preview_text)
        )
        is_stale_ignored = stale_unread_base and allow_stale_important

        reason = classification.reason if duplicate_of_id is None else "duplicate_detected"
        if duplicate_of_id is None and is_stale_ignored:
            reason = f"{reason};stale_unread_ignored({stale_threshold}d)"

        self._id_sequence += 1
        email_obj = EmailItem(
            id=self._id_sequence,
            message_id=raw_email.message_id,
            sender=raw_email.sender,
            recipient=raw_email.recipient,
            subject=raw_email.subject,
            body_preview=raw_email.body_preview,
            received_at=received_at,
            category=classification.category,
            score=classification.score,
            reason=reason,
            duplicate_of_id=duplicate_of_id,
            is_whitelisted=classification.is_whitelisted,
            moved_to_trash=False,
            is_seen=raw_email.is_seen,
            age_days=age_days,
            is_stale_ignored=is_stale_ignored,
            created_at=now,
            updated_at=now,
        )

        if raw_email.message_id in self._by_message_id:
            return False, False, email_obj

        moved = False
        should_trash = (
            email_obj.category == EmailCategory.USELESS
            or duplicate_of_id is not None
            or email_obj.is_stale_ignored
        ) and not email_obj.is_whitelisted

        if should_trash:
            moved = self.trash_service.move_to_trash_by_rfc822_message_id(mailbox, email_obj.message_id)
            if moved:
                email_obj.moved_to_trash = True
                email_obj.updated_at = datetime.utcnow()

        self._emails.append(email_obj)
        self._by_message_id[email_obj.message_id] = email_obj.id
        sender_subject_key = (email_obj.sender.lower().strip(), email_obj.subject.lower().strip())
        if sender_subject_key not in self._by_sender_subject:
            self._by_sender_subject[sender_subject_key] = email_obj.id

        return True, moved, email_obj

    def _find_duplicate_id(self, raw_email: RawEmail) -> int | None:
        sender_subject_key = (raw_email.sender.lower().strip(), raw_email.subject.lower().strip())
        return self._by_sender_subject.get(sender_subject_key)
