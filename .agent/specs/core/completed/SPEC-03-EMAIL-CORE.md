# CORE-03 — Envio de e-mail (`core/email`)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-12) |
| Camada       | Backend (FastAPI) |
| Dependências | CORE-01, CORE-02 (padrão de segredo e checagem de produção no `Settings`) |
| Bloqueia     | Auth 18, Auth 19 |
| Referência   | [acordo do `auth`](../../../docs/auth/ACORDO.md) decisões 1.3 e 3.4, L11, L12, L13; pendências P1 a P3 |

> **Revisão 2 (2026-12-28) — [CORE-04](./SPEC-04-EMAIL-LAYOUT-CORE.md):** `EmailMessage` ganha `reply_to`; a Resend o envia e o motor `console` o mostra no log. Layout compartilhado em `core/email/layout.py` (`compose_email`).

> **Revisão 1 (2026-12-12) — implementação:** sem desvios do contrato. Fora da lista (arquivos de apoio): `tests/scripts/test_seed.py` (caso 45 da Spec 03 do `auth`, `test_main_refuses_to_run_in_production`) também precisou das variáveis de e-mail, como o `production_app`; a suíte completa do fim da série o achou, e ele foi corrigido ali. `tests/core/test_email.py` ganhou um caso extra (a chave da API nunca aparece no `repr` do `Settings`); `tests/conftest.py` importa `EmailMessage` só sob `TYPE_CHECKING`, para a anotação da fixture `email_outbox`. Notas de revisão registradas na [CORE-02](./SPEC-02-TENANT-CONTEXT-CORE.md) (Revisão 2) e na [Spec 01 do `auth`](../../auth/completed/SPEC-01-CONFIG-AUTH.md) (Revisão 6), como pede a §8.

---

## 1. Objetivo

Dar ao backend um jeito único de enviar e-mail, sem que nenhum módulo conheça o provedor. Em produção, o envio vai pela API HTTP do Resend; em desenvolvimento, a mensagem aparece no log; nos testes, fica numa caixa de saída em memória. É a base da recuperação de senha (Auth 19) e do aviso de senha alterada (Auth 18).

## 2. Escopo

**Dentro do escopo**
- Pacote `src/core/email/`: `EmailMessage`, a interface `EmailSender`, `EmailSendError`, os motores `console`, `memory` e `resend` e a dependência `get_email_sender`.
- `Settings`: `EMAIL_BACKEND`, `EMAIL_FROM`, `RESEND_API_KEY` e a checagem de produção (L12).
- `httpx` declarado como dependência direta (já instalado pelo `fastapi[standard]`, L13).
- Ambiente dos testes com o motor `memory` e a fixture `email_outbox`.
- `.env.example` e README do `core`.

**Fora do escopo**
- Conteúdo dos e-mails e quem os envia: Auth 18 e Auth 19.
- Fila (outbox), reenvio automático e webhooks do provedor (acordo §7).
- Conta, domínio e DNS no Resend: pendências P1 a P3 do acordo, do usuário.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/core/email/__init__.py` | criar | Reexporta `EmailMessage`, `EmailSender`, `EmailSendError`, `get_email_sender` |
| `backend/src/core/email/message.py` | criar | `EmailMessage`, `EmailSender` (Protocol), `EmailSendError` (§6.1) |
| `backend/src/core/email/backends.py` | criar | `ConsoleEmailSender`, `MemoryEmailSender`, `ResendEmailSender` (§6.2) |
| `backend/src/core/email/sender.py` | criar | `get_email_sender()` (§6.3) |
| `backend/src/core/config.py` | alterar | Três variáveis e a checagem (§6.4) |
| `backend/pyproject.toml` e `backend/uv.lock` | alterar | `uv add "httpx>=0.28.1"` (já instalado; só passa a ser direta) |
| `backend/.env.example` | alterar | Bloco de e-mail (§6.5) |
| `backend/src/core/README.md` | alterar | Linha `email/` na tabela |
| `backend/tests/conftest.py` | alterar | `EMAIL_BACKEND=memory` no ambiente dos testes e fixture `email_outbox` (§6.6) |
| `backend/tests/core/test_email.py` | criar | Casos 01 a 10 |
| `backend/tests/core/test_config.py` | alterar | Casos 11 a 15 |
| `backend/tests/core/test_app.py` | alterar | A fixture `production_app` ganha as variáveis de e-mail (senão a app não sobe em produção) |
| `backend/tests/core/test_tenant_context.py` | alterar | Caso 3 da CORE-02: o `build(ENVIRONMENT="production", ...)` que deve passar ganha as variáveis de e-mail |

Conferido no código: `core/config.py` (padrão do `OPERATIONAL_PAIRING_SECRET`), `core/logging.py` (o logger `src.core` cobre `src.core.email`: console em INFO, `main.log` só a partir de WARNING), `tests/conftest.py` (ambiente fixado antes de importar `src`), `uv.lock` (`httpx` 0.28.1). Testes de produção existentes: `test_config.py` casos da Spec 01 (`SECRET_KEY` curta, cookie sem `Secure`) continuam passando porque a checagem nova roda **depois** das atuais; `test_tenant_context.py` e `test_app.py` precisam das variáveis novas (linhas acima).

## 4. Contrato público do `core/email`

```python
@dataclass(frozen=True, slots=True)
class EmailMessage:
    to: str
    subject: str
    text: str
    html: str | None = None


class EmailSender(Protocol):
    async def send(self, message: EmailMessage) -> None: ...


class EmailSendError(Exception): ...


def get_email_sender() -> EmailSender: ...
```

- Quem envia é sempre o remetente do `EMAIL_FROM`; módulos não escolhem remetente.
- `send` levanta `EmailSendError` em qualquer falha do provedor (rede, tempo esgotado, status diferente de 2xx). A mensagem do erro traz só o tipo da falha ou o status HTTP, **nunca** o destinatário, o assunto ou o corpo.
- Quem chama decide o que fazer com a falha. Na série do `auth`, o envio roda em background e a falha vai para o log (decisão 3.4).
- Uso nas rotas: `sender: EmailSender = Depends(get_email_sender)`. Os testes trocam o motor pela variável de ambiente (`memory`), não por override.

## 5. Schemas

Nenhum.

## 6. Especificação técnica

### 6.1. `message.py`

```python
"""E-mail message, sender interface and error (CORE-03). No module knows the provider."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class EmailMessage:
    to: str
    subject: str
    text: str
    html: str | None = None


class EmailSender(Protocol):
    async def send(self, message: EmailMessage) -> None:
        """Deliver the message or raise EmailSendError. Never logs the body."""
        ...


class EmailSendError(Exception):
    """Delivery failed. The text names the failure only, never the recipient or the content."""
```

### 6.2. `backends.py`

```python
"""The three senders: console (development), memory (tests) and Resend (production)."""

import logging

import httpx

from src.core.email.message import EmailMessage, EmailSendError

logger = logging.getLogger(__name__)

RESEND_API_URL = "https://api.resend.com/emails"
RESEND_TIMEOUT_SECONDS = 10.0


class ConsoleEmailSender:
    """Development only (production refuses it, §6.4): the whole message goes to the console,
    so a developer can read a reset code. The console handler of `src.core` is INFO; main.log
    only keeps warnings, so the body never reaches a file."""

    def __init__(self, sender: str) -> None:
        self._sender = sender

    async def send(self, message: EmailMessage) -> None:
        logger.info(
            "email_console from=%s to=%s subject=%s\n%s",
            self._sender, message.to, message.subject, message.text,
        )


class MemoryEmailSender:
    """Tests only: keeps every message in `outbox`."""

    def __init__(self) -> None:
        self.outbox: list[EmailMessage] = []

    async def send(self, message: EmailMessage) -> None:
        self.outbox.append(message)


class ResendEmailSender:
    """Resend HTTP API (port 443: Render's free plan blocks SMTP, acordo F11)."""

    def __init__(self, sender: str, api_key: str, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._sender = sender
        self._api_key = api_key
        self._transport = transport  # tests inject an httpx.MockTransport

    async def send(self, message: EmailMessage) -> None:
        payload: dict[str, object] = {
            "from": self._sender,
            "to": [message.to],
            "subject": message.subject,
            "text": message.text,
        }
        if message.html is not None:
            payload["html"] = message.html
        try:
            async with httpx.AsyncClient(timeout=RESEND_TIMEOUT_SECONDS, transport=self._transport) as client:
                response = await client.post(
                    RESEND_API_URL,
                    json=payload,
                    headers={"Authorization": f"Bearer {self._api_key}"},
                )
        except httpx.HTTPError as exc:
            # The exception text may carry the URL or the request: keep only its type
            raise EmailSendError(f"Email provider unreachable: {type(exc).__name__}") from None
        if not response.is_success:
            raise EmailSendError(f"Email provider answered {response.status_code}")
```

- Um `AsyncClient` por envio: o volume é baixo (acordo P6) e não há ciclo de vida de cliente para gerenciar no `lifespan`.
- O corpo da resposta de erro do Resend **não** entra na exceção (pode repetir o destinatário).

### 6.3. `sender.py`

```python
from functools import lru_cache

from src.core.config import get_settings
from src.core.email.backends import ConsoleEmailSender, MemoryEmailSender, ResendEmailSender
from src.core.email.message import EmailSender


@lru_cache
def get_email_sender() -> EmailSender:
    """One sender per process. Cached so the memory outbox is the same across a test."""
    settings = get_settings()
    match settings.EMAIL_BACKEND:
        case "resend":
            assert settings.RESEND_API_KEY is not None  # guaranteed by Settings (§6.4)
            return ResendEmailSender(settings.EMAIL_FROM, settings.RESEND_API_KEY.get_secret_value())
        case "memory":
            return MemoryEmailSender()
        case _:
            return ConsoleEmailSender(settings.EMAIL_FROM)
```

`__init__.py` reexporta `EmailMessage`, `EmailSender`, `EmailSendError` e `get_email_sender` em `__all__`.

### 6.4. `config.py`

```python
    # E-mail (CORE-03; auth agreement 1.3 and L12). Production refuses anything but Resend.
    EMAIL_BACKEND: Literal["console", "memory", "resend"] = "console"
    EMAIL_FROM: str = "RistoApp <nao-responda@ristoapp.invalid>"
    RESEND_API_KEY: SecretStr | None = None
```

No fim do `validate_security`, depois das checagens atuais:

```python
        if self.EMAIL_BACKEND == "resend" and self.RESEND_API_KEY is None:
            raise ValueError("RESEND_API_KEY is required when EMAIL_BACKEND is resend.")
        if "@" not in parseaddr(self.EMAIL_FROM)[1]:
            raise ValueError("EMAIL_FROM must be an address, e.g. 'RistoApp <nao-responda@example.com>'.")
        if self.is_production:
            if self.EMAIL_BACKEND != "resend":
                raise ValueError("EMAIL_BACKEND must be resend in production.")
            if parseaddr(self.EMAIL_FROM)[1].endswith(".invalid"):
                raise ValueError("EMAIL_FROM must use the verified sending domain in production.")
```

- `parseaddr` vem de `email.utils` (biblioteca padrão).
- O padrão `.invalid` é um domínio reservado (RFC 2606): nada sai para um servidor alheio enquanto o domínio não existe, como o `backend.invalid` do `vercel.json`.
- Em produção sem `resend` o processo não sobe: é a L12, mantida pelo usuário.

### 6.5. `.env.example`

```dotenv
# --- E-mail (CORE-03) ---
# console: prints the message in the backend log (development). memory: tests only.
# resend: production (required there). Needs a verified sending domain in Resend.
EMAIL_BACKEND=console
# Production: an address of the domain verified in Resend, e.g. RistoApp <nao-responda@mail.seu-dominio.com.br>
EMAIL_FROM=RistoApp <nao-responda@ristoapp.invalid>
# Production only. Resend API key with sending access restricted to that domain. Never commit it.
RESEND_API_KEY=
```

### 6.6. `tests/conftest.py`

- No `os.environ.update` inicial: `"EMAIL_BACKEND": "memory"` e `"EMAIL_FROM": "RistoApp <nao-responda@ristoapp.invalid>"`. Logo depois, `os.environ.pop("RESEND_API_KEY", None)`: uma chave do `.env` do desenvolvedor nunca chega aos testes, e string vazia viraria `SecretStr("")` em vez de `None`.
- Fixture compartilhada:

```python
@pytest.fixture
def email_outbox() -> Iterator[list[EmailMessage]]:
    """Messages sent during the test (memory sender), empty at the start."""
    from src.core.email import get_email_sender
    from src.core.email.backends import MemoryEmailSender

    sender = get_email_sender()
    assert isinstance(sender, MemoryEmailSender)
    sender.outbox.clear()
    yield sender.outbox
    sender.outbox.clear()
```

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Pacote no `core`, não no `auth` | Envio de e-mail é infraestrutura transversal; o `core` não importa módulos, e outros módulos poderão usar |
| D2 | `Protocol` em vez de classe base | Mesmo padrão do `TenantContext` (CORE-02): os motores não herdam nada |
| D3 | Motor escolhido por variável e cacheado (`lru_cache`) | Uma instância por processo; nos testes, a caixa de saída é a mesma do começo ao fim do teste |
| D4 | `EMAIL_FROM` padrão num domínio `.invalid` | Nada é enviado por engano antes do domínio existir; produção recusa |
| D5 | `httpx` direto, sem SDK do Resend | Sem dependência nova (L13); a API é um `POST` |
| D6 | O erro nunca carrega destinatário nem conteúdo | Logs sem dado pessoal (L15) |

## 8. Ajustes em outras specs

- CORE-02 caso 3: o `build` de produção que passa ganha as variáveis de e-mail. Nota de revisão na CORE-02 ao concluir.
- Spec 01 (auth) caso 16 (`production_app`): a fixture ganha as variáveis de e-mail. Nota de revisão na Spec 01 ao concluir.

## 9. Critérios de aceite

- [x] `from src.core.email import EmailMessage, EmailSender, EmailSendError, get_email_sender` funciona.
- [x] Com `EMAIL_BACKEND=memory`, `get_email_sender()` devolve sempre a mesma instância de `MemoryEmailSender`.
- [x] `Settings` recusa produção sem `resend`, sem `RESEND_API_KEY` ou com `EMAIL_FROM` em `.invalid` (casos 11 a 15).
- [x] `tests/test_architecture.py` continua verde (`core` não importa `modules`).
- [x] Nenhum teste faz requisição de rede real (o `ResendEmailSender` só é testado com `httpx.MockTransport`).
- [x] `uv run pytest tests/core` e a suíte completa do backend verdes. _(Testes parciais verdes na spec: 76 passed em `test_email`, `test_config`, `test_app`, `test_tenant_context`, `test_logging` e `test_architecture`. A suíte completa roda uma vez no fim da série, a pedido do usuário.)_
- [x] `python3 .agent/tools/check_harness.py` sem achados (README do `core` atualizado).

## 10. Casos de teste

`backend/tests/core/test_email.py`:

| # | Caso | Esperado |
|---|------|----------|
| 01 | `MemoryEmailSender.send` | Mensagem em `outbox` |
| 02 | `ConsoleEmailSender.send` | `caplog` (logger `src.core.email`, INFO) contém o assunto e o texto |
| 03 | `ResendEmailSender.send` com `MockTransport` respondendo `200` | Um `POST` para `RESEND_API_URL`, header `Authorization: Bearer <chave>`, JSON com `from`, `to` (lista), `subject`, `text` e `html` |
| 04 | Mensagem sem `html` | O JSON não tem a chave `html` |
| 05 | Resposta `422` do provedor | `EmailSendError` com "422"; a mensagem não contém o destinatário nem o assunto |
| 06 | `MockTransport` levantando `httpx.ConnectTimeout` | `EmailSendError` "unreachable: ConnectTimeout"; sem o destinatário |
| 07 | `get_email_sender()` com `EMAIL_BACKEND=memory` | `MemoryEmailSender`, mesma instância em duas chamadas |
| 08 | `EMAIL_BACKEND=console` (com `get_settings.cache_clear()` e `get_email_sender.cache_clear()`) | `ConsoleEmailSender` |
| 09 | `EMAIL_BACKEND=resend` com chave | `ResendEmailSender` |
| 10 | Fixture `email_outbox` | Começa vazia mesmo depois de um teste anterior ter enviado |

`backend/tests/core/test_config.py`:

| # | Caso | Esperado |
|---|------|----------|
| 11 | `EMAIL_BACKEND=resend` sem `RESEND_API_KEY` (desenvolvimento) | `ValidationError` com "RESEND_API_KEY" |
| 12 | `EMAIL_FROM="sem-endereco"` | `ValidationError` com "EMAIL_FROM" |
| 13 | Produção com `EMAIL_BACKEND=console` (demais variáveis válidas) | `ValidationError` com "EMAIL_BACKEND" |
| 14 | Produção com `resend`, chave e `EMAIL_FROM` em `.invalid` | `ValidationError` com "EMAIL_FROM" |
| 15 | Produção com `resend`, chave e `EMAIL_FROM` num domínio comum | Aceito |
