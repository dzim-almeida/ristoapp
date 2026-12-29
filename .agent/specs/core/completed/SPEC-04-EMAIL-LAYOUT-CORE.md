# CORE-04 — Layout dos e-mails e endereço de resposta

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-28) |
| Camada       | Backend (FastAPI) · um arquivo estático no frontend (`public/email/logo.png`) |
| Dependências | CORE-03 (`core/email`), Auth 18 e Auth 19 (os dois e-mails do `auth`) |
| Bloqueia     | — |
| Referência   | Pedido do usuário em 2026-12-28 (guia da Resend, seção "HTML dos e-mails"); [acordo do `auth`](../../../docs/auth/ACORDO.md) L10, L11 e pendências P1 a P6; [CORE-03](./SPEC-03-EMAIL-CORE.md) §4 e §6 |

> **Revisão 1 (2026-12-28) — implementação:** sem desvios do contrato. Fora da lista (arquivos de apoio): `tests/conftest.py` fixa `EMAIL_REPLY_TO` e `EMAIL_LOGO_URL` vazios junto das outras variáveis, para o `.env` do desenvolvedor não mudar o caso 15. Detalhes: `_html` recebe também o assunto (para o `<title>`); o `<head>` traz, além do `color-scheme`, o `supported-color-schemes` (mesmo fim da D8, para versões antigas do Apple Mail). Testes a mais: produção com as duas variáveis válidas (complemento do caso 22), o caso 14 com e sem marca e o caso 23 também com só espaços. O caso 20 da Auth 18 falha quando `test_auth_emails.py` roda sozinho (o registro de log aparece duas vezes), antes e depois desta spec; na suíte completa ele passa. Notas de revisão registradas na [CORE-03](./SPEC-03-EMAIL-CORE.md) (Revisão 2), na [Auth 18](../../auth/completed/SPEC-18-OWN-PASSWORD-CHANGE-AUTH.md) (Revisão 4) e na [Auth 19](../../auth/completed/SPEC-19-PASSWORD-RESET-AUTH.md) (Revisão 3), como pede a §8.

---

## 1. Objetivo

Os e-mails do RistoApp saem hoje com um HTML mínimo: só parágrafos, sem a marca, e terminam em "Não responda", sem um caminho para pedir ajuda. Esta spec:

1. Cria em `core/email` um **layout único** para todo e-mail do sistema: cabeçalho com o logo, corpo, rodapé e texto de pré-visualização. Gera juntas a versão HTML e a versão em texto.
2. Cria o **endereço de resposta** opcional (`EMAIL_REPLY_TO`): com ele, quem responde ao e-mail fala com o suporte, e o rodapé diz isso.
3. Passa os dois e-mails do `auth` (código de recuperação e aviso de senha alterada) para o layout, **sem mudar o assunto, o conteúdo nem quem recebe**.

## 2. Escopo

**Dentro do escopo**
- `core/email/layout.py`: blocos de conteúdo, marca (`EmailBrand`) e `compose_email`.
- `EmailMessage.reply_to` e o envio do `reply_to` pela Resend; o motor `console` mostra o `reply_to` no log.
- Configurações `EMAIL_REPLY_TO` e `EMAIL_LOGO_URL`, com validação.
- `frontend/public/email/logo.png`, gerado a partir do `logo.svg` (§6.6).
- `auth/emails.py` usando o layout.

**Fora do escopo**
- Botões e links no corpo do e-mail: nenhum e-mail de hoje precisa. Entram quando um e-mail pedir.
- Modo escuro próprio (cores trocadas por `prefers-color-scheme`): o layout pede o esquema claro (§6.2) e fica legível nos clientes que invertem as cores sozinhos.
- Rastreamento de abertura e de cliques: fica desligado no painel da Resend (privacidade); nada no código.
- E-mails de outros módulos.
- Caixa de e-mail da empresa (`suporte@`): é do provedor de e-mail do usuário, não do sistema (guia da Resend, passo 2).

---

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/core/email/layout.py` | criar | `Paragraph`, `Highlight`, `EmailBlock`, `EmailBrand`, `get_email_brand`, `compose_email` (§6.2) |
| `backend/src/core/email/message.py` | alterar | `EmailMessage.reply_to` (§6.1) |
| `backend/src/core/email/backends.py` | alterar | `reply_to` no corpo da Resend e no log do `console` (§6.3) |
| `backend/src/core/email/__init__.py` | alterar | Exporta `Paragraph`, `Highlight`, `EmailBrand` e `compose_email` |
| `backend/src/core/README.md` | alterar | Linha do `email/`: cita o layout (`compose_email`) e o `reply_to` |
| `backend/src/core/config.py` | alterar | `EMAIL_REPLY_TO`, `EMAIL_LOGO_URL` e validação (§6.4) |
| `backend/.env.example` | alterar | Bloco do e-mail (§6.5) |
| `backend/src/modules/auth/emails.py` | alterar | Os dois e-mails passam a `compose_email` (§6.7) |
| `frontend/public/email/logo.png` | criar | Logo em PNG para o cabeçalho (§6.6) |
| `backend/tests/core/test_email_layout.py` | criar | Casos 01 a 15 |
| `backend/tests/core/test_email.py` | alterar | Casos 16 a 18 (`reply_to`) |
| `backend/tests/core/test_config.py` | alterar | Casos 19 a 23 |
| `backend/tests/modules/auth/test_auth_emails.py` | alterar | Casos 24 a 28; os casos 17 a 20 da Auth 18 continuam passando sem edição |

Testes existentes que esta spec **não** pode quebrar, e por quê:
- `test_password_reset.py` e `test_own_password_change.py` acham o código com `\b(\d{6})\b` no `text` do último e-mail. A versão em texto não pode ter outra sequência de 6 dígitos antes do código: o pré-cabeçalho fica **fora** do texto, e o rodapé não tem números.
- `test_email.py`, casos da Resend: o corpo enviado só ganha `reply_to` quando a mensagem tem um. Sem ele, o corpo é igual ao de hoje.
- `test_auth_emails.py`: assunto, horário de Brasília, primeiro nome e escape do nome continuam iguais.

---

## 4. Contrato público do `core/email` (o que muda)

```python
from src.core.email import EmailMessage, EmailBrand, Highlight, Paragraph, compose_email

message = compose_email(
    to="helena@seurestaurante.com",
    subject="Código para redefinir sua senha — RistoApp",
    preheader="Use o código para criar uma nova senha. Ele vale por 15 minutos.",
    blocks=[
        Paragraph("Olá, Helena."),
        Paragraph("Use este código para redefinir a senha da sua conta no RistoApp:"),
        Highlight("482913"),
        Paragraph("Se você não pediu a redefinição, ignore este e-mail.", muted=True),
    ],
)
# message.text, message.html e message.reply_to prontos; o módulo não escreve HTML.
```

- Todo texto dos blocos é **texto puro**: o layout escapa tudo no HTML. Nenhum módulo escreve HTML.
- `EmailMessage(...)` direto continua valendo (CORE-03), para quem não quiser o layout.

---

## 5. Schemas

Não há schema de API: nenhuma rota muda.

---

## 6. Especificação técnica

### 6.1. `message.py`

```python
@dataclass(frozen=True, slots=True)
class EmailMessage:
    to: str
    subject: str
    text: str
    html: str | None = None
    # Where replies go (the support mailbox). None: replies go to EMAIL_FROM (CORE-04)
    reply_to: str | None = None
```

### 6.2. `layout.py`

```python
"""Shared layout of every e-mail (CORE-04): header with the logo, body blocks, footer.
Builds the HTML and the plain-text version together. Blocks hold plain text only:
everything is escaped here, no module writes HTML."""

import html
from dataclasses import dataclass
from functools import lru_cache

from src.core.config import get_settings
from src.core.email.message import EmailMessage

BRAND_COLOR = "#d40505"        # logo red (frontend --rs-brand)
TEXT_COLOR = "#0f172a"         # --rs-text
MUTED_COLOR = "#64748b"        # --rs-text-muted
BORDER_COLOR = "#e2e8f0"       # --rs-border
PAGE_COLOR = "#f1f5f9"
FOOTER_COLOR = "#f8fafc"
HIGHLIGHT_BACKGROUND = "#fef2f2"
FONT_STACK = "Arial,Helvetica,sans-serif"
LOGO_WIDTH = 166               # px on screen; the PNG is 2x (§6.6)


@dataclass(frozen=True, slots=True)
class Paragraph:
    text: str
    muted: bool = False


@dataclass(frozen=True, slots=True)
class Highlight:
    """A short value shown large and centered (a code). On its own line in the text version."""

    text: str


EmailBlock = Paragraph | Highlight


@dataclass(frozen=True, slots=True)
class EmailBrand:
    reply_to: str | None
    logo_url: str | None


@lru_cache
def get_email_brand() -> EmailBrand:
    settings = get_settings()
    return EmailBrand(reply_to=settings.EMAIL_REPLY_TO, logo_url=settings.EMAIL_LOGO_URL)


def compose_email(
    *,
    to: str,
    subject: str,
    preheader: str,
    blocks: list[EmailBlock],
    brand: EmailBrand | None = None,
) -> EmailMessage:
    """`preheader`: the line inbox lists show next to the subject. Like the subject, it is
    shown on a locked phone: never put a code or a secret in it (auth agreement L11)."""
    brand = brand or get_email_brand()
    footer = _footer_lines(brand)
    return EmailMessage(
        to=to,
        subject=subject,
        text=_text(blocks, footer),
        html=_html(preheader, blocks, footer, brand),
        reply_to=brand.reply_to,
    )
```

**Rodapé** (`_footer_lines`), textos exatos:

| Marca | Linhas |
|-------|--------|
| Com `reply_to` | "Precisa de ajuda? Responda este e-mail ou escreva para {reply_to}." · "RistoApp — gestão de estoque e CMV para restaurantes." |
| Sem `reply_to` | "Este é um e-mail automático. Não responda." · "RistoApp — gestão de estoque e CMV para restaurantes." |

**Versão em texto** (`_text`): cada bloco numa linha, separados por uma linha em branco; depois `"--"` e as linhas do rodapé, uma por linha. O pré-cabeçalho **não** entra (§3).

**Versão HTML** (`_html`), em tabelas e com o CSS dentro das tags (Gmail e Outlook ignoram `<style>` externo e flexbox):

- `<!DOCTYPE html>`, `<html lang="pt-BR">`, `<meta charset="utf-8">`, `<meta name="viewport" content="width=device-width, initial-scale=1">`, `<meta name="color-scheme" content="light">`, `<title>` com o assunto escapado.
- Pré-cabeçalho escapado num `<div>` escondido (`display:none;max-height:0;overflow:hidden;`), logo no início do `<body>`.
- Fundo `PAGE_COLOR`; cartão `role="presentation"`, `max-width:600px`, fundo branco, borda `BORDER_COLOR`, cantos de 12 px.
- **Cabeçalho**, com borda inferior de 4 px em `BRAND_COLOR`:
  - com `logo_url`: `<img src="{logo_url escapado}" width="166" alt="RistoApp" style="display:block;border:0;">`;
  - sem `logo_url`: o texto "RistoApp" em negrito, 22 px, `BRAND_COLOR` (nunca uma imagem quebrada).
- **Corpo**: `FONT_STACK`, 16 px, altura de linha 24 px, `TEXT_COLOR`.
  - `Paragraph` → `<p style="margin:0 0 16px;">`; com `muted=True`, `MUTED_COLOR` e 14 px.
  - `Highlight` → parágrafo centralizado com um `<span>` em bloco: fundo `HIGHLIGHT_BACKGROUND`, 32 px, negrito, `letter-spacing:8px`, `BRAND_COLOR`, cantos de 8 px.
- **Rodapé**: fundo `FOOTER_COLOR`, borda superior `BORDER_COLOR`, 12 px, `MUTED_COLOR`, as linhas do rodapé separadas por `<br>`.
- Tudo o que vem de fora (blocos, pré-cabeçalho, assunto, `reply_to`, `logo_url`) passa por `html.escape(..., quote=True)`. Até o `Highlight`, que hoje são só dígitos (CORE-03 deixava o código sem escape).

### 6.3. `backends.py`

- `ResendEmailSender.send`: `if message.reply_to is not None: payload["reply_to"] = [message.reply_to]` (a API aceita uma lista).
- `ConsoleEmailSender.send`: o log ganha `reply_to=%s` depois do `subject`, para o desenvolvedor ver para onde vão as respostas. O corpo continua sendo o `text`.
- `MemoryEmailSender`: sem mudança (guarda a mensagem inteira).

### 6.4. `config.py`

```python
# Layout of the e-mails (CORE-04). Both optional: without them, the footer says "Não responda"
# and the header shows the name instead of the logo.
EMAIL_REPLY_TO: str | None = None   # e.g. suporte@seudominio.com.br
EMAIL_LOGO_URL: str | None = None   # https URL of the PNG served by the frontend (§6.6)
```

Validação, no mesmo `model_validator` do e-mail (CORE-03):

```python
if self.EMAIL_REPLY_TO is not None:
    reply_address = parseaddr(self.EMAIL_REPLY_TO)[1]
    if "@" not in reply_address:
        raise ValueError("EMAIL_REPLY_TO must be an address, e.g. 'suporte@example.com'.")
    if self.is_production and reply_address.endswith(".invalid"):
        raise ValueError("EMAIL_REPLY_TO must be a real mailbox in production.")
if self.EMAIL_LOGO_URL is not None and not self.EMAIL_LOGO_URL.startswith("https://"):
    # Mail clients block or warn about images over plain http
    raise ValueError("EMAIL_LOGO_URL must be an https URL.")
```

Variável vazia: o `.env.example` traz `EMAIL_REPLY_TO=` e `EMAIL_LOGO_URL=` em branco, e o `pydantic-settings` lê isso como `""`, não como `None` (conferido num teste descartável). Sem tratamento, quem copia o `.env.example` não sobe o backend. Por isso, os dois campos ganham um `field_validator(mode="before")` que converte texto vazio ou só com espaços em `None`:

```python
@field_validator("EMAIL_REPLY_TO", "EMAIL_LOGO_URL", mode="before")
@classmethod
def _empty_email_layout_as_none(cls, value: object) -> object:
    # An empty line in .env arrives as "": treat it as "not set" (CORE-04)
    return None if isinstance(value, str) and not value.strip() else value
```

### 6.5. `.env.example`

Depois do `RESEND_API_KEY`:

```
# Optional (CORE-04). Mailbox that receives replies (the support). Empty: the e-mails say "Não responda".
EMAIL_REPLY_TO=
# Optional (CORE-04). https URL of the logo PNG served by the frontend, e.g.
# https://seu-frontend.vercel.app/email/logo.png. Empty: the header shows the name "RistoApp".
EMAIL_LOGO_URL=
```

### 6.6. `frontend/public/email/logo.png`

- Gerado a partir de `frontend/src/shared/assets/brand/logo.svg` (166×40), em **332×80** (2x, nítido em telas de alta densidade), com fundo **transparente**. Nos clientes de e-mail, o cabeçalho é branco.
- Como gerar: abrir o SVG no Chromium já instalado (Playwright), com `deviceScaleFactor: 2` e o fundo transparente (`omitBackground: true`), e salvar o print da área do SVG. O script fica no scratchpad, não no repositório.
- Conferir o arquivo com a ferramenta de leitura de imagens antes do commit: proporção, cores e fundo.
- O Vite copia `public/` para a raiz do build, e a Vercel serve arquivos estáticos antes da regra que manda o resto para o `index.html` (o `privacidade.html` já funciona assim). O endereço fica `https://<domínio do frontend>/email/logo.png`.

### 6.7. `auth/emails.py`

Os dois e-mails passam a usar `compose_email`. O assunto, o horário de Brasília, o primeiro nome e o prazo do código não mudam. A frase "Este é um e-mail automático. Não responda." sai do corpo, porque o rodapé passa a cuidar disso.

**Aviso de senha alterada** (`password_changed_email`):
- `preheader`: "A senha da sua conta foi alterada em {when}." (sem dado secreto)
- `blocks`:
  1. `Paragraph("Olá, {first}.")`
  2. `Paragraph("A senha da sua conta no RistoApp foi alterada em {when} (horário de Brasília).")`
  3. `Paragraph("Se foi você, não precisa fazer nada.")`
  4. `Paragraph("Se não foi você, fale com o suporte do RistoApp o quanto antes.")`

**Código de recuperação** (`password_reset_code_email`):
- `preheader`: "Use o código para criar uma nova senha. Ele vale por {PASSWORD_RESET_CODE_TTL_MINUTES} minutos." (**sem o código**, L11)
- `blocks`:
  1. `Paragraph("Olá, {first}.")`
  2. `Paragraph("Use este código para redefinir a senha da sua conta no RistoApp:")`
  3. `Highlight(code)`
  4. `Paragraph("Ele vale por {PASSWORD_RESET_CODE_TTL_MINUTES} minutos e só pode ser usado uma vez.")`
  5. `Paragraph("Se você não pediu a redefinição, ignore este e-mail: sua senha continua a mesma.", muted=True)`

O `import html` e o HTML escrito à mão saem do arquivo. `send_auth_email` não muda.

---

## 7. Decisões desta spec

Todas aprovadas pelo usuário em 2026-12-28, com as recomendações: as duas variáveis opcionais também em produção (D4), a linha do rodapé "RistoApp — gestão de estoque e CMV para restaurantes.", o PNG gerado a partir do `logo.svg` na implementação (§6.6) e os dois pré-cabeçalhos da §6.7.

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Layout em `core/email`, não no `auth` | Todo e-mail futuro sai com a mesma marca; o módulo só escreve o conteúdo |
| D2 | Blocos de texto puro, escapados no layout | Nenhum módulo escreve HTML: um nome com `<script>` nunca vira marcação |
| D3 | Só `Paragraph` e `Highlight` | YAGNI: os e-mails de hoje não têm link nem botão |
| D4 | `EMAIL_REPLY_TO` e `EMAIL_LOGO_URL` opcionais, também em produção | O deploy já espera o domínio e a Resend (L12); a caixa do suporte e o logo não devem travar mais nada. Sem eles, o e-mail continua correto |
| D5 | Marca lida das configurações por padrão, com `brand` explícito nos testes | Quem chama não repete configuração; o teste não depende do `.env` |
| D6 | Logo em PNG 2x servido pelo frontend | O Gmail não mostra SVG; a Vercel já serve arquivos estáticos; nada de anexo nem de CDN nova |
| D7 | Pré-cabeçalho fora da versão em texto | O texto já começa pelo conteúdo, e os testes que procuram o código não acham outro número antes |
| D8 | Esquema de cores claro declarado | Reduz a inversão automática de cores no Apple Mail; o vermelho da marca continua legível |

---

## 8. Ajustes em outras specs

Notas de revisão a acrescentar quando esta spec for implementada:

- **CORE-03** — "> **Revisão (data) — CORE-04:** `EmailMessage` ganha `reply_to`; a Resend o envia e o motor `console` o mostra no log. Layout compartilhado em `core/email/layout.py` (`compose_email`)."
- **Auth 18** — "> **Revisão (data) — CORE-04:** `password_changed_email` usa `compose_email`; 'Não responda' sai do corpo e vai para o rodapé do layout."
- **Auth 19** — "> **Revisão (data) — CORE-04:** `password_reset_code_email` usa `compose_email`, com o código num `Highlight` e um pré-cabeçalho sem o código (L11)."
- **`docs/auth/ACORDO.md`** — nada a mudar: as decisões continuam valendo.

---

## 9. Critérios de aceite

- [x] Os dois e-mails do `auth` saem com cabeçalho, corpo e rodapé do layout, em HTML e em texto.
- [x] Assunto, conteúdo e destinatário iguais aos de hoje; o código nunca aparece no assunto nem no pré-cabeçalho.
- [x] Com `EMAIL_REPLY_TO`, a Resend recebe `reply_to` e o rodapé diz "Responda este e-mail ou escreva para ..."; sem ele, o rodapé diz "Não responda" e a Resend não recebe `reply_to`.
- [x] Com `EMAIL_LOGO_URL`, o cabeçalho mostra o logo; sem ele, mostra "RistoApp" em texto.
- [x] `EMAIL_LOGO_URL` com `http://` e `EMAIL_REPLY_TO` sem `@` derrubam a subida com mensagem clara.
- [x] Nenhum dado vindo de fora aparece sem escape no HTML (nome, `reply_to`, `logo_url`).
- [x] `frontend/public/email/logo.png` existe, em 332×80, conferido visualmente.
- [x] Testes existentes da CORE-03, Auth 18 e Auth 19 passando sem edição (salvo o que a §3 lista).
- [x] Prévia do HTML num navegador: um arquivo gerado no scratchpad com os dois e-mails, aberto no Chromium, com print conferido (skill `verify`, sem a stack).
- [ ] Entrega real no Gmail e no Outlook: **não verificável** antes do domínio (pendência P4 do acordo do `auth`). Fica para o teste de entrega do guia da Resend. _Não verificado em 2026-12-28: sem domínio._

## 10. Casos de teste

`pytest` com anyio. `brand` explícito nos testes do layout.

### `tests/core/test_email_layout.py`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | `compose_email` com dois `Paragraph` | `text` com os dois parágrafos separados por linha em branco, depois `--` e o rodapé |
| 02 | Pré-cabeçalho | Está no `html` (no `div` escondido); **não** está no `text` |
| 03 | `Highlight("482913")` | No `text`, numa linha só; no `html`, dentro do `span` com 32 px e `BRAND_COLOR` |
| 04 | `Paragraph(..., muted=True)` | `MUTED_COLOR` no `<p>` |
| 05 | Bloco com `<script>alert(1)</script>` | `&lt;script&gt;` no `html`, `<script>` ausente; texto puro igual no `text` |
| 06 | Pré-cabeçalho e assunto com `<b>` | Escapados no `html` (`<title>` e `div`) |
| 07 | `brand` com `reply_to` | Rodapé "Precisa de ajuda? Responda este e-mail ou escreva para suporte@exemplo.com." no `text` e no `html`; `message.reply_to` preenchido |
| 08 | `brand` sem `reply_to` | Rodapé "Este é um e-mail automático. Não responda."; `message.reply_to is None` |
| 09 | `brand` com `reply_to` contendo `"<x>"` no nome de exibição | Escapado no `html` |
| 10 | `brand` com `logo_url` | `<img` com o `src`, `width="166"` e `alt="RistoApp"` |
| 11 | `brand` sem `logo_url` | Nenhum `<img`; "RistoApp" em texto no cabeçalho |
| 12 | `logo_url` com aspas | Escapado no atributo `src` |
| 13 | `html` | Começa com `<!DOCTYPE html>`; tem `lang="pt-BR"`, `charset="utf-8"` e `color-scheme` |
| 14 | `text` com código e rodapé | A única sequência `\b\d{6}\b` é o código |
| 15 | Sem `brand` | Usa `get_email_brand()` das configurações (configurações de teste: sem `reply_to`, sem logo) |

### `tests/core/test_email.py` (complemento)

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 16 | Resend com `reply_to` na mensagem | Corpo enviado com `"reply_to": ["suporte@exemplo.com"]` |
| 17 | Resend sem `reply_to` | Corpo sem a chave `reply_to` (igual ao de hoje) |
| 18 | `console` com `reply_to` | O log mostra `reply_to=suporte@exemplo.com` |

### Configurações

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 19 | `EMAIL_REPLY_TO=suporte` (sem `@`) | `ValueError` com "EMAIL_REPLY_TO must be an address" |
| 20 | Produção com `EMAIL_REPLY_TO=suporte@x.invalid` | `ValueError` com "real mailbox" |
| 21 | `EMAIL_LOGO_URL=http://...` | `ValueError` com "https" |
| 22 | Produção válida sem as duas variáveis | Sobe (D4) |
| 23 | `EMAIL_REPLY_TO=` e `EMAIL_LOGO_URL=` vazios | Os dois viram `None` |

### `tests/modules/auth/test_auth_emails.py` (complemento)

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 24 | Código de recuperação | Assunto igual ao de hoje; o código está num `Highlight` (`html`) e no `text`; **não** está no pré-cabeçalho nem no assunto |
| 25 | Código de recuperação | Pré-cabeçalho "Use o código para criar uma nova senha. Ele vale por 15 minutos." |
| 26 | Aviso de senha alterada | Pré-cabeçalho com a data e hora de Brasília; corpo sem "Não responda" (fica no rodapé) |
| 27 | Os dois e-mails com `brand` com `reply_to` | `message.reply_to` preenchido |
| 28 | Nome com `<script>` no código de recuperação | Escapado no `html` |
