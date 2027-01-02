# Auth 31 — Dados do acesso por link (M1) e geração do token

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) |
| Dependências | Lote 1 mergeado na branch (a migração encadeia no head dele) |
| Bloqueia     | Auth 32, Auth 33 |
| Referência   | [ADR-001](../../docs/auth/adr/ADR-001-EMAIL-LINK-ACCESS.md) §2; [roteiro](./ROTEIRO-EMAIL-LINK-ACCESS.md) |

## 1. Objetivo

Criar a coluna de e-mail confirmado, a tabela de links e as funções que emitem, revogam e leem um link. Nenhum comportamento visível muda.

## 2. Escopo

**Dentro:** `users.email_verified_at`; `password_setup_tokens`; migração M1; `security/access_links.py`; `access_links.py`; consultas; `scripts/seed.py`.

**Fora:** rotas e e-mails (Auth 32); cadastro, convite e M2 (Auth 33); limpeza de linhas antigas (como em `password_reset_codes`).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/auth/database/model.py` | alterar | Coluna, enum `AccessLinkPurpose`, model `PasswordSetupToken` |
| `backend/alembic/versions/<rev>_auth_add_access_links.py` | criar | M1 (skill `migration`) |
| `backend/src/modules/auth/security/access_links.py` | criar | Gerar e calcular o hash do token |
| `backend/src/modules/auth/access_links.py` | criar | Emitir, ler e revogar (sem `commit`) |
| `backend/src/modules/auth/database/repository.py` | alterar | Consultas da §4.3 |
| `backend/src/modules/auth/constants.py` | alterar | Validades e limites |
| `backend/src/modules/auth/README.md` | alterar | Linhas dos arquivos novos |
| `backend/scripts/seed.py` | alterar | Grava `email_verified_at` |
| `backend/tests/modules/auth/test_access_links.py` | criar | §7 |
| `backend/tests/modules/auth/test_models.py`, `backend/tests/scripts/test_seed.py` | alterar | §7 |

## 4. Especificação técnica

### 4.1. Dados

`users.email_verified_at`: `timestamptz`, aceita nulo, **`server_default=now()` nesta etapa** (sai na M2). O default marca todas as linhas atuais como confirmadas, inclusive quem tem senha provisória pendente, e mantém o cadastro atual funcionando até a Auth 33.

`password_setup_tokens` (sem `company_id`: identidade global, como `refresh_tokens`):

| Coluna | Tipo | Regra |
|--------|------|-------|
| `id`, `created_at`, `updated_at` | mixins | |
| `user_id` | UUID | FK `users`, `CASCADE`, índice `(user_id, created_at)` |
| `purpose` | `VARCHAR(20)` | `signup`, `invite`, `reset` (CHECK `purpose_allowed`) |
| `token_hash` | `VARCHAR(64)` | `UNIQUE`; SHA-256 em hexadecimal |
| `expires_at` | `timestamptz` | NOT NULL |
| `used_at`, `revoked_at` | `timestamptz` | nulos; CHECK `single_end`: nunca os dois preenchidos |
| `issued_by` | UUID | FK `users`, `SET NULL`, nulo quando a própria pessoa pediu |

Migração gerada por autogenerate e revisada. O `downgrade` remove a tabela e a coluna. **Não rodar `downgrade` sem confirmação do usuário.**

### 4.2. `security/access_links.py`

```python
def generate_access_link_token() -> tuple[str, str]:
    """(raw, hash). 32 random bytes: a plain SHA-256 is enough, unlike the 6-digit code."""

def hash_access_link_token(raw: str) -> str: ...
```

`secrets.token_urlsafe(32)`. Só caracteres de URL: o token entra no fragmento sem codificação.

### 4.3. `access_links.py` e consultas

```python
@dataclass(frozen=True, slots=True)
class IssuedAccessLink:
    """A link to send by e-mail after the commit. Never logged, never returned by the API."""
    user_id: uuid.UUID
    name: str
    email: str
    purpose: AccessLinkPurpose
    expires_at: datetime
    token: str = field(repr=False)

class AccessLinkRateLimitedError(Exception):
    retry_at: datetime

async def issue_access_link(session, *, user_id, purpose, ttl, issued_by=None) -> IssuedAccessLink
async def revoke_open_access_links(session, user_id) -> None
async def has_open_access_link(session, user_id) -> bool
```

`issue_access_link`, nesta ordem: (1) trava o usuário com `get_user_for_update`; (2) conta os links da última hora, de qualquer finalidade e estado, e lê o mais recente; (3) com 3 na hora, `retry_at` = criação do mais antigo da janela + 1 h; com o mais recente há menos de 60 s, `retry_at` = ele + 60 s; valendo os dois, o maior; (4) revoga os abertos; (5) insere com **`created_at=now` explícito** (`func.now()` é fixo na transação, ver `_shared/learn/2026-11-25-same-transaction-now-ties.md`).

"Aberto" = `used_at` e `revoked_at` nulos. "Válido" = aberto e `expires_at > now`. `has_open_access_link` responde sobre **válido**.

Leitura para a Auth 32: `get_access_link(token_hash)` sem trava e `get_access_link_for_update(id)` com `populate_existing`.

### 4.4. Constantes

`ACCESS_LINK_INVITE_TTL_HOURS = 72`, `ACCESS_LINK_TTL_HOURS = 24`, `ACCESS_LINK_MAX_PER_HOUR = 3`, `ACCESS_LINK_COOLDOWN_SECONDS = 60`.

## 5. Decisões

- **D1.** Ordem de travas em todo o fluxo: **usuário, depois link**. Emitir, confirmar e apagar seguem a mesma ordem.
- **D2.** O limite conta links de todas as finalidades: o que se protege é a caixa de e-mail.
- **D3.** O hash não é comparado em Python: a busca é pelo índice único do hash de 256 bits, sem vazamento útil de tempo.
- **D4 (confirmada pelo dono do produto).** Validades de 72 h e 24 h; 3 por hora com 60 s.

## 6. Critérios de aceite

- [ ] `alembic upgrade head` num banco com usuários marca todos como confirmados; `alembic check` sem diferenças; um head só.
- [ ] O banco nunca guarda o token em claro; `repr` de `IssuedAccessLink` não o mostra.
- [ ] Emissões simultâneas para a mesma conta respeitam o limite e deixam no máximo um link aberto.
- [ ] Nenhum teste existente muda de resultado. Suíte completa verde.

## 7. Casos de teste

`test_access_links.py`
1. Token com 43 caracteres de URL; hash confere; dois tokens diferentes. 2. Emite com validade e `issued_by`; a linha guarda só o hash. 3. Link novo revoga o aberto, e não mexe no usado. 4. Segundo pedido em menos de 60 s → erro com `retry_at` certo. 5. Quarto na hora → erro; passada a janela, aceita. 6. Os dois limites juntos → o maior `retry_at`. 7. Limites não vazam entre contas. 8. `repr` sem token. 9. **Concorrência real** (sessões próprias): 5 emissões simultâneas → uma passa, quatro recusadas, um link aberto; provar que falha sem a trava (`_shared/learn/2026-12-23-concurrent-test-that-never-races.md`). 10. `has_open_access_link`: válido, vencido, usado, revogado.

`test_models.py`: 11. `purpose` fora da lista → recusado. 12. `used_at` e `revoked_at` juntos → recusado. 13. Apagar o usuário apaga os links. 14. Usuário novo nasce confirmado (**invertido na Auth 33**).

`test_seed.py`: 15. Admin do seed confirmado.
