from __future__ import annotations

import email
import imaplib
import socket
from dataclasses import dataclass
from email.message import Message
from email.utils import parsedate_to_datetime

from app.core.config import settings


@dataclass
class RawEmail:
    message_id: str
    sender: str
    recipient: str
    subject: str
    body_preview: str
    received_at_iso: str | None
    is_seen: bool = False


class ImapConnectionError(Exception):
    """Raised when IMAP server connection or login fails."""


class ImapClient:
    def __init__(self) -> None:
        self.host = settings.imap_host
        self.port = settings.imap_port
        self.username = settings.imap_username
        self.password = settings.imap_password

    def fetch_recent(self, mailbox: str = "INBOX", limit: int = 50) -> list[RawEmail]:
        if not self.username or not self.password:
            return []

        conn: imaplib.IMAP4_SSL | None = None
        try:
            conn = imaplib.IMAP4_SSL(self.host, self.port)
        except (TimeoutError, socket.timeout, OSError) as exc:
            raise ImapConnectionError("IMAP connection timeout/unreachable.") from exc

        try:
            try:
                conn.login(self.username, self.password)
            except imaplib.IMAP4.error as exc:
                raise ImapConnectionError("IMAP authentication failed.") from exc

            conn.select(mailbox)
            typ, data = conn.search(None, "ALL")
            if typ != "OK":
                return []

            ids = data[0].split()[-limit:]
            emails: list[RawEmail] = []
            for email_id in ids:
                typ, msg_data = conn.fetch(email_id, "(RFC822 FLAGS)")
                if typ != "OK" or not msg_data:
                    continue

                raw, is_seen = self._parse_rfc822_and_flags(msg_data)
                if raw is None:
                    continue
                msg = email.message_from_bytes(raw)
                emails.append(self._to_raw_email(msg, is_seen=is_seen))
            return emails
        except (TimeoutError, socket.timeout, OSError) as exc:
            raise ImapConnectionError("IMAP request timed out.") from exc
        finally:
            if conn is not None:
                try:
                    conn.logout()
                except (imaplib.IMAP4.error, OSError):
                    pass

    @staticmethod
    def _parse_rfc822_and_flags(msg_data: list) -> tuple[bytes | None, bool]:
        """Extrai o corpo RFC822 e se a flag \\Seen está presente na resposta FETCH."""
        is_seen = False
        body: bytes | None = None
        for item in msg_data:
            if not isinstance(item, tuple) or len(item) < 2:
                continue
            meta, payload = item[0], item[1]
            if isinstance(meta, bytes) and b"\\Seen" in meta:
                is_seen = True
            if (
                isinstance(meta, bytes)
                and b"RFC822" in meta
                and isinstance(payload, bytes)
            ):
                body = payload
        return body, is_seen

    @staticmethod
    def _to_raw_email(msg: Message, is_seen: bool = False) -> RawEmail:
        subject = msg.get("Subject", "")
        sender = msg.get("From", "")
        recipient = msg.get("To", "")
        message_id = msg.get("Message-ID", subject + sender)

        date_header = msg.get("Date")
        received_at_iso = None
        if date_header:
            try:
                received_at_iso = parsedate_to_datetime(date_header).replace(tzinfo=None).isoformat()
            except (TypeError, ValueError):
                received_at_iso = None

        body_preview = ""
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                if content_type == "text/plain":
                    payload = part.get_payload(decode=True) or b""
                    body_preview = payload.decode(errors="ignore")[:1000]
                    break
        else:
            payload = msg.get_payload(decode=True) or b""
            body_preview = payload.decode(errors="ignore")[:1000]

        return RawEmail(
            message_id=message_id.strip(),
            sender=sender.strip(),
            recipient=recipient.strip(),
            subject=subject.strip(),
            body_preview=body_preview.strip(),
            received_at_iso=received_at_iso,
            is_seen=is_seen,
        )
