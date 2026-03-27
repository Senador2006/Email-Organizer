from datetime import datetime

from pydantic import BaseModel, Field

from app.domain.email_types import EmailCategory


class EmailItem(BaseModel):
    id: int
    message_id: str
    sender: str
    recipient: str
    subject: str
    body_preview: str
    category: EmailCategory
    score: int
    reason: str
    is_whitelisted: bool
    moved_to_trash: bool
    duplicate_of_id: int | None
    received_at: datetime | None
    is_seen: bool
    age_days: float | None
    is_stale_ignored: bool
    created_at: datetime
    updated_at: datetime


class SyncEmailsRequest(BaseModel):
    mailbox: str = Field(default="INBOX", description="Mailbox to fetch from IMAP.")
    limit: int = Field(default=50, ge=1, le=500)


class SyncEmailsResponse(BaseModel):
    fetched: int
    processed: int
    deleted_or_trashed: int
    fetched_emails: list[EmailItem]
