# CORE-06 — URL pública do app e botão no e-mail

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2027-01-02) |
| Camada       | Backend (FastAPI) |
| Dependências | CORE-03, CORE-04 |
| Bloqueia     | Auth 32, Auth 33, Team 08 |
| Referência   | [ADR-001 do auth](../../../docs/auth/adr/ADR-001-EMAIL-LINK-ACCESS.md); [roteiro](../../auth/ROTEIRO-EMAIL-LINK-ACCESS.md) |

> **Revisão 1 (2027-01-02) — implementação:** sem desvios do contrato. Dois detalhes que o texto não fixava: a checagem de esquema do `Button` ignora maiúsculas (um `APP_BASE_URL` com `HTTPS://` é aceito, e o link montado com ele precisa passar), e o `APP_BASE_URL` recusa também `?` e `#` soltos, que o `urlsplit` lê como vazios e que engoliriam o caminho dos links. O `docker-compose.yml` lista as variáveis uma a uma, então ganhou `APP_BASE_URL` (padrão na porta do `FRONTEND_PORT`, como o `CORS_ORIGINS`). Fora da lista (apoio): `specs/auth/README.md` (link e situação da spec).
>
> **Revisão 2 (2027-01-02) — revisão da coordenação:** `APP_BASE_URL` recusa também porta inválida e espaço no meio, com o nome da variável na mensagem (antes, `https://x.com:abc` passava e quebraria todos os links). Valor de produção definido pelo dono do produto: ver "Produção" no [roteiro](../../auth/ROTEIRO-EMAIL-LINK-ACCESS.md), com a conferência do rastreamento de cliques do Resend. Os dois são pré-requisitos do deploy.

## 1. Objetivo

Dar ao backend o endereço público do app e ao layout de e-mail um botão com link, para os e-mails de acesso das specs seguintes.

## 2. Escopo

**Dentro:** `Settings.APP_BASE_URL` com validação; `app_url()`; bloco `Button`; `.env.example`, `docker-compose.yml` e testes.

**Fora:** qualquer e-mail novo (Auth 32 e 33); rastreamento de cliques do Resend (configuração do domínio, ver D3).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/core/config.py` | alterar | `APP_BASE_URL` e validação (§4.1) |
| `backend/src/core/email/layout.py` | alterar | `Button` (§4.2) e `app_url` (§4.3) |
| `backend/src/core/email/__init__.py` | alterar | Exporta `Button` e `app_url` |
| `backend/src/core/README.md` | alterar | Linha do `email/` cita o botão |
| `backend/.env.example` | alterar | Bloco "Public address of the app" |
| `docker-compose.yml` | alterar | Só se ele listar variáveis uma a uma; se usa `env_file`, não mexer |
| `backend/tests/conftest.py` | alterar | Fixa `APP_BASE_URL=http://localhost:5173` |
| `backend/tests/core/test_config.py`, `test_email_layout.py` | alterar | Casos da §7 |
| Fixtures de produção (`test_app.py`, `test_tenant_context.py`, `tests/scripts/test_seed.py`) | alterar | Ganham `APP_BASE_URL` https; conferir com `grep -rn 'RESEND_API_KEY' backend/tests` |

## 4. Especificação técnica

### 4.1. `APP_BASE_URL`

- `APP_BASE_URL: str = "http://localhost:5173"`. Linha vazia no `.env` vale como "não definida" (usa o padrão).
- Normalização: sem espaços nas pontas e sem barra no fim.
- Recusa (`ValueError`, em inglês): esquema diferente de `http`/`https`; sem host; com usuário ou senha, caminho, query ou fragmento.
- Em produção: recusa `http` e os hosts `localhost`, `127.0.0.1` e `[::1]`. Como o padrão é `localhost`, **produção sem a variável não sobe**, igual a `EMAIL_FROM`.

### 4.2. `Button`

```python
@dataclass(frozen=True, slots=True)
class Button:
    """A link shown as a button. The address also goes below it in plain text, for mail
    clients that drop the style, and alone on its own line in the text version."""

    label: str
    url: str
```

- `EmailBlock = Paragraph | Highlight | Button`. `_text` usa uma função por bloco: no botão, `"{label}:\n{url}"`.
- HTML: `<a href>` centralizado, fundo `BRAND_COLOR`, texto branco, 16 px em negrito, `padding:14px 28px`, `border-radius:8px`, `text-decoration:none`; abaixo, parágrafo apagado "Se o botão não funcionar, copie este endereço e cole no navegador:" e a URL com `word-break:break-all`.
- `label` e `url` passam por `_escape`. `__post_init__` recusa URL que não comece com `http://` ou `https://` (`ValueError` sem o valor da URL na mensagem: ela pode levar um token).

### 4.3. `app_url`

```python
def app_url(path: str, *, fragment: str | None = None) -> str:
    """Absolute address of a screen. A secret goes only in the fragment: browsers never send
    it to a server (auth ADR-001)."""
```

`path` começa com `/`. Lê `get_settings().APP_BASE_URL`.

## 5. Decisões

- **D1.** Obrigatória em produção: link para `localhost` num e-mail real é pior do que um deploy que não sobe, e o Render mantém a versão anterior no ar.
- **D2.** Não derivar de `CORS_ORIGINS`: é uma lista e serve a outro fim.
- **D3.** Rastreamento de cliques: no Resend é por domínio, e alterar o domínio de produção está fora do escopo. Fica na lista de produção do roteiro.
- **D4.** O valor de produção não entra no código: é variável do Render, registrada no roteiro como pré-requisito do deploy.

## 6. Critérios de aceite

- [x] Produção sem `APP_BASE_URL`, ou com `http`, `localhost` ou caminho, não sobe, com erro claro em inglês.
- [x] Desenvolvimento e testes sobem sem a variável.
- [x] Um e-mail com `Button` traz a URL no `href`, em texto no HTML e sozinha numa linha na versão em texto.
- [x] E-mails atuais saem byte a byte iguais (os testes existentes de `layout` e `auth_emails` passam sem edição).
- [x] Suíte completa do backend verde.

## 7. Casos de teste

`test_config.py`
1. Padrão em desenvolvimento. 2. Vazia → padrão. 3. Barra final e espaços removidos. 4. Parametrizado: `ftp://x`, `app.com`, `https://`, `https://u:p@x.com`, `https://x.com/a`, `https://x.com?a=1`, `https://x.com#a` → erro. 5. Produção com padrão, `http://` ou `https://localhost` → erro. 6. Produção com https válida → ok.

`test_email_layout.py`
7. HTML com `href`, rótulo e URL em texto. 8. Texto: URL sozinha na linha. 9. Rótulo e URL escapados (`"`, `<`, `&`). 10. `javascript:` recusado, e a mensagem não contém a URL. 11. `app_url("/definir-senha", fragment="token=abc")` → `http://localhost:5173/definir-senha#token=abc`; sem fragmento, sem `#`.
