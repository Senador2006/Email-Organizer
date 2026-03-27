from __future__ import annotations

import imaplib

from app.core.config import settings


class GmailTrashService:
    """
    Gmail trash via IMAP:
    - Copy message to trash folder
    - Flag original as Deleted
    - Expunge
    """

    def move_to_trash_by_rfc822_message_id(self, mailbox: str, message_id_value: str) -> bool:
        if not settings.imap_username or not settings.imap_password:
            return False

        conn = imaplib.IMAP4_SSL(settings.imap_host, settings.imap_port)
        try:
            conn.login(settings.imap_username, settings.imap_password)
            conn.select(mailbox)

            cleaned_message_id = message_id_value.strip("<>")
            typ, search_data = conn.search(None, "HEADER", "Message-ID", cleaned_message_id)
            if typ != "OK" or not search_data or not search_data[0]:
                return False

            email_ids = search_data[0].split()
            if not email_ids:
                return False

            first_email_id = email_ids[0]
            copy_type, _ = conn.copy(first_email_id, settings.gmail_smart_trash_folder)
            if copy_type != "OK":
                return False

            store_type, _ = conn.store(first_email_id, "+FLAGS", "\\Deleted")
            if store_type != "OK":
                return False

            conn.expunge()
            return True
        finally:
            conn.logout()
