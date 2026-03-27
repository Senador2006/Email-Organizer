from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Email Organizer API"
    app_env: str = "development"

    imap_host: str = "imap.gmail.com"
    imap_port: int = 993
    imap_username: str = ""
    imap_password: str = ""
    gmail_smart_trash_folder: str = "[Gmail]/Trash"
    # Emails não lidos (\Seen ausente) com mais dias que este limite são tratados como ignorados / pouco úteis.
    stale_unread_days: float = 2.0
    # Arquivo JSON com regras de whitelist adicionadas via API (caminho relativo à raiz do projeto).
    whitelist_extra_path: str = "data/whitelist_extra.json"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


settings = Settings()
