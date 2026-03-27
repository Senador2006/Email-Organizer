from pydantic import BaseModel, Field, field_validator


class WhitelistSenderDTO(BaseModel):
    pattern: str = Field(min_length=1, description="Glob fnmatch no endereço do remetente, ex. *@empresa.com")
    reason: str = Field(default="trusted_sender", min_length=1)


class WhitelistContentDTO(BaseModel):
    substrings: list[str] = Field(
        min_length=1,
        description="Termos no assunto ou corpo; basta um coincidir.",
    )
    reason: str = Field(default="trusted_content", min_length=1)

    @field_validator("substrings")
    @classmethod
    def _non_empty_terms(cls, v: list[str]) -> list[str]:
        cleaned = [s.strip() for s in v if isinstance(s, str) and s.strip()]
        if not cleaned:
            raise ValueError("Informe pelo menos um termo não vazio.")
        return cleaned


class WhitelistContentItemOut(BaseModel):
    substrings: list[str]
    reason: str


class WhitelistStateResponse(BaseModel):
    static_senders: list[WhitelistSenderDTO]
    static_content: list[WhitelistContentItemOut]
    dynamic_senders: list[WhitelistSenderDTO]
    dynamic_content: list[WhitelistContentItemOut]


class WhitelistAppendResponse(BaseModel):
    ok: bool = True
    dynamic_senders: list[WhitelistSenderDTO]
    dynamic_content: list[WhitelistContentItemOut]
