from fastapi import APIRouter, HTTPException

from app.schemas.email_schema import EmailItem, SyncEmailsRequest, SyncEmailsResponse
from app.services.email_processor import EmailProcessorService
from app.services.imap_client import ImapConnectionError

router = APIRouter()
processor = EmailProcessorService()


@router.post("/sync", response_model=SyncEmailsResponse)
def sync_emails(payload: SyncEmailsRequest) -> SyncEmailsResponse:
    try:
        return processor.sync_and_process(mailbox=payload.mailbox, limit=payload.limit)
    except ImapConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("", response_model=list[EmailItem])
def list_emails() -> list[EmailItem]:
    return processor.list_emails()
