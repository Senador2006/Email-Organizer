# Organizador de Email

Base em Python para organizar emails com classificação por regras, IMAP e API REST (**FastAPI**). O processamento é feito **em memória** (sem banco); regras extras de whitelist podem ser **persistidas em JSON** pela API.

## Funcionalidades

- **Sincronização IMAP**: busca mensagens (corpo + metadados), com flag **lida/não lida** (`\Seen`).
- **Classificação**: palavras-chave e regex em `app/rules/email_patterns.py` (inútil / importante / revisão).
- **Duplicatas**: mesmo remetente + mesmo assunto.
- **Whitelist**: remetentes (glob estilo `fnmatch`) e termos no **assunto + preview do corpo**; regras **estáticas** no código e **dinâmicas** via API (arquivo JSON).
- **Antigos não lidos**: mensagens sem `\Seen` há mais de **N dias** (`STALE_UNREAD_DAYS`) podem ser tratadas como ignoradas e candidatas à lixeira, com cuidado para itens classificados como importantes (exceto alertas de segurança configurados nas regras).
- **Gmail**: movimentação para pasta de lixeira configurável (`GMAIL_SMART_TRASH_FOLDER`).

## Estrutura do projeto

```text
app/
  api/
    routes/
      emails.py
      health.py
      whitelist.py
    router.py
  core/
    config.py
  domain/
    email_types.py
  rules/
    whitelist.py
    email_patterns.py
  schemas/
    email_schema.py
    whitelist_schema.py
  services/
    classifier.py
    email_processor.py
    gmail_trash.py
    imap_client.py
    whitelist_store.py
  main.py
data/
  whitelist_extra.json   # gerado pela API (ver .gitignore)
```

## Configuração

1. Criar ambiente virtual (PowerShell):

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

2. Instalar dependências:

   ```bash
   pip install -r requirements.txt
   ```

3. Copiar variáveis de ambiente:

   ```powershell
   copy .env.example .env
   ```

4. Preencher `.env` com credenciais IMAP (ex.: Gmail com [senha de app](https://support.google.com/accounts/answer/185833)).

Variáveis principais:

| Variável | Descrição |
|----------|-----------|
| `IMAP_HOST` | Servidor IMAP (ex.: `imap.gmail.com`) |
| `IMAP_PORT` | Porta TLS (ex.: `993`) |
| `IMAP_USERNAME` / `IMAP_PASSWORD` | Usuário e senha/token |
| `GMAIL_SMART_TRASH_FOLDER` | Pasta IMAP da lixeira (ex.: `[Gmail]/Trash`) |
| `STALE_UNREAD_DAYS` | Dias sem abrir (`\Seen`) para considerar ignorado |
| `WHITELIST_EXTRA_PATH` | Caminho relativo ao projeto para JSON de whitelist dinâmica |

## Executar a API

```bash
uvicorn app.main:app --reload
```

Documentação interativa: `http://127.0.0.1:8000/docs`

**Observação:** sem banco, a lista de emails processados na sessão fica só em memória e zera ao reiniciar o servidor. As regras de whitelist adicionadas pela API são salvas no arquivo configurado em `WHITELIST_EXTRA_PATH`.

## Endpoints

### Saúde

| Método | Caminho | Descrição |
|--------|---------|-----------|
| `GET` | `/api/health` | Verificação simples do serviço |

### Emails

| Método | Caminho | Descrição |
|--------|---------|-----------|
| `POST` | `/api/emails/sync` | Busca e processa emails (`mailbox`, `limit`) |
| `GET` | `/api/emails` | Lista últimos itens processados (memória) |

Corpo do sync (exemplo):

```json
{
  "mailbox": "INBOX",
  "limit": 50
}

```

Cada item retornado inclui, entre outros: `category`, `reason`, `is_whitelisted`, `moved_to_trash`, `duplicate_of_id`, `is_seen`, `age_days`, `is_stale_ignored`.

### Whitelist

| Método | Caminho | Descrição |
|--------|---------|-----------|
| `GET` | `/api/whitelist` | Lista regras estáticas (`whitelist.py`) e dinâmicas (JSON) |
| `POST` | `/api/whitelist/terms` | Adiciona termos de conteúdo (assunto + corpo) |
| `POST` | `/api/whitelist/senders` | Adiciona padrão de remetente (glob) |

Exemplo — termos:

```json
POST /api/whitelist/terms
{
  "substrings": ["empresa_x", "projeto_y"],
  "reason": "cliente"
}
```

Exemplo — remetente:

```json
POST /api/whitelist/senders
{
  "pattern": "*@parceiro.com.br",
  "reason": "parceiro"
}

```

## Regras no código

- **`app/rules/email_patterns.py`**: `USELESS_KEYWORDS`, `IMPORTANT_KEYWORDS`, regras regex e helper para alertas de segurança.
- **`app/rules/whitelist.py`**: `WHITELIST_SENDERS` e `WHITELIST_CONTENT` (regras fixas mescladas com o JSON da API).

## Escalabilidade futura

- Interface pluggável para classificadores (regras + IA) na camada `services/`.
- Fila (Celery/RQ) para processamento assíncrono.
- Persistência pluggable (arquivo, Redis ou SQL) para histórico de emails e auditoria.
