from fastapi import APIRouter

from app.rules import whitelist as whitelist_rules
from app.schemas.whitelist_schema import (
    WhitelistAppendResponse,
    WhitelistContentDTO,
    WhitelistContentItemOut,
    WhitelistSenderDTO,
    WhitelistStateResponse,
)
from app.services.whitelist_store import get_whitelist_store

router = APIRouter()


def _static_senders() -> list[WhitelistSenderDTO]:
    return [
        WhitelistSenderDTO(pattern=r.pattern, reason=r.reason)
        for r in whitelist_rules.WHITELIST_SENDERS
    ]


def _static_content() -> list[WhitelistContentItemOut]:
    return [
        WhitelistContentItemOut(substrings=list(r.substrings), reason=r.reason)
        for r in whitelist_rules.WHITELIST_CONTENT
    ]


@router.get("", response_model=WhitelistStateResponse)
def get_whitelist() -> WhitelistStateResponse:
    store = get_whitelist_store()
    dyn_s = [
        WhitelistSenderDTO(pattern=r.pattern, reason=r.reason)
        for r in store.extra_senders()
    ]
    dyn_c = [
        WhitelistContentItemOut(substrings=list(r.substrings), reason=r.reason)
        for r in store.extra_content()
    ]
    return WhitelistStateResponse(
        static_senders=_static_senders(),
        static_content=_static_content(),
        dynamic_senders=dyn_s,
        dynamic_content=dyn_c,
    )


@router.post("/terms", response_model=WhitelistAppendResponse)
def add_whitelist_terms(payload: WhitelistContentDTO) -> WhitelistAppendResponse:
    terms = tuple(payload.substrings)
    store = get_whitelist_store()
    store.add_content(terms, payload.reason.strip() or "trusted_content")
    return WhitelistAppendResponse(
        dynamic_senders=_dyn_senders_dto(),
        dynamic_content=_dyn_content_dto(),
    )


@router.post("/senders", response_model=WhitelistAppendResponse)
def add_whitelist_sender(payload: WhitelistSenderDTO) -> WhitelistAppendResponse:
    store = get_whitelist_store()
    store.add_sender(payload.pattern, payload.reason)
    return WhitelistAppendResponse(
        dynamic_senders=_dyn_senders_dto(),
        dynamic_content=_dyn_content_dto(),
    )


def _dyn_senders_dto() -> list[WhitelistSenderDTO]:
    return [
        WhitelistSenderDTO(pattern=r.pattern, reason=r.reason)
        for r in get_whitelist_store().extra_senders()
    ]


def _dyn_content_dto() -> list[WhitelistContentItemOut]:
    return [
        WhitelistContentItemOut(substrings=list(r.substrings), reason=r.reason)
        for r in get_whitelist_store().extra_content()
    ]
