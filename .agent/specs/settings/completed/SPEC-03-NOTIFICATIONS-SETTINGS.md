# Settings 03 — Notificações: Central, preferências e varredura (admin e estoquista)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Settings 01 (módulo `settings`), Auth 13 (contrato de membros) |
| Bloqueia     | Inventory 28 (eventos de estoque e varredura de validade), Settings 06 (telas) |
| Referência   | [acordo](../../../docs/settings/ACORDO.md) decisões 5, 11, 23, 24, 38 e 39; documento de origem RN-CFG-21–28 e UC-CFG-06/07; Figma "06 · Notificações" (`1433:3443`) e "11 · Central de Notificações" (`1434:6977`) |

> **Aprovação (2026-12-01):** escrita e aprovada na série com as recomendações do agente (instrução do usuário: parar só em decisão importante). Varredura de validade por interface no `core`, registrada no `main.py` (recomendação aceita).

> **Revisão 1 (2026-12-02) — implementação:** (1) O controle da varredura usa o relógio da aplicação como parâmetro (`swept_at = :now ... WHERE swept_at < :now - 15 min`), não o `now()` do Postgres, que fica fixo na transação (mesmo motivo da Settings 01). (2) Cada fonte roda dentro de um `begin_nested`: uma fonte com erro é desfeita sozinha e só registra `notification_sweep_failed` (com o nome da classe da fonte). (3) O `INSERT` das notificações conta as linhas pelo `RETURNING`, porque o `rowcount` de um `INSERT` de várias linhas volta `-1` com o psycopg. (4) O `PATCH` das preferências aceita as chaves dos tipos obrigatórios no schema só para recusá-las com `NOTIFICATION_MANDATORY` (com `extra="forbid"`, viriam como `VALIDATION_ERROR` genérico); qualquer outra chave continua `422`. (5) Fora da lista: a fixture `clean_notification_sources` em `tests/conftest.py`, que esvazia e restaura o registro; `tests/test_architecture.py` ganhou `AUTH_NOTIFICATIONS_API`. (6) **Não verificado — bloqueado pelo classificador:** o `alembic downgrade -1` da migração `84d15badc2ab`; `upgrade head` e `alembic check` conferidos no banco local.

> **Revisão 2 (2026-12-02) — migração validada:** sobe-e-desce da `84d15badc2ab` validado pela coordenadora no banco local (`ristoapp_dev`, nunca o Neon), com a permissão do usuário: as três tabelas `settings_notification*` são criadas no `upgrade` e removidas no `downgrade -1`; `upgrade head` de novo e `alembic check` sem diferenças. Substitui o "não verificado" da Revisão 1 (6).

---

## 1. Objetivo

Guardar e entregar as notificações in-app do admin e do estoquista. O cozinheiro fica fora no MVP (decisão 38). O `settings` cuida de três coisas:
- **destinatários e entrega:** recebe os eventos, distribui para quem deve receber, respeitando as preferências, e guarda por 90 dias (decisões 23 e 24);
- **leitura:** expõe a Central (lista, contagens, marcar como lida e marcar todas) e as preferências individuais;
- **varredura de validade:** quando alguém abre a Central ou o sino, dispara a varredura dos lotes, no máximo uma vez por empresa a cada 15 minutos.

O `settings` não importa o `inventory`, porque a dependência entre módulos é de mão única. Quem sabe dos lotes se registra numa **interface do `core`** ("fonte de notificações"), e o `main.py` faz o registro.

## 2. Escopo

**Dentro do escopo**
- `core/notifications.py`: `NotificationKind`, `NotificationEvent`, o protocolo `NotificationSource` e o registro das fontes.
- Tabelas `settings_notifications`, `settings_notification_preferences` e `settings_notification_sweeps`.
- `settings.public.notify(session, company_id, events)`: entrega os eventos, sem `commit`.
- Rotas da Central e das preferências.
- `auth.public.list_active_user_ids(session, company_id, roles)`: quem recebe.

**Fora do escopo**
- Os eventos de estoque e a varredura dos lotes, que são do `inventory` (Inventory 28).
- Telas: sino, Central e preferências (Settings 06).
- Push, e-mail e WhatsApp (decisão 11); notificações para o cozinheiro (decisão 38).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/core/notifications.py` | criar | §6.1 |
| `backend/src/core/README.md` | alterar | Linha de `notifications.py` |
| `backend/src/modules/auth/members.py` | alterar | `list_active_user_ids(session, *, company_id, roles)` |
| `backend/src/modules/auth/database/repository.py` | alterar | Consulta da função acima (usuário, vínculo e empresa ativos) |
| `backend/src/modules/auth/public.py` | alterar | Exporta `list_active_user_ids` |
| `backend/src/modules/settings/database/model.py` | alterar | `Notification`, `NotificationPreference`, `NotificationSweep` |
| `backend/alembic/versions/<rev>_settings_create_notifications.py` | criar | Tabelas do §6.2 |
| `backend/src/modules/settings/notifications.py` | criar | Entrega, varredura, leitura e preferências |
| `backend/src/modules/settings/database/repository.py` | alterar | Consultas do §6 |
| `backend/src/modules/settings/schema.py` | alterar | §5 |
| `backend/src/modules/settings/errors.py` | alterar | `notification_not_found` |
| `backend/src/modules/settings/dependencies.py` | criar | `NotifiedContext` = `require_roles(ADMIN, STOCKIST)` |
| `backend/src/modules/settings/router.py` | alterar | Rotas do §4 (fixas antes de `/{notification_id}`) |
| `backend/src/modules/settings/public.py` | alterar | Exporta `notify` |
| `backend/src/modules/settings/README.md` | alterar | Linhas novas |
| `backend/tests/core/test_notifications_registry.py` | criar | Casos 1–2 |
| `backend/tests/modules/settings/test_notifications.py` | criar | Casos 3–24 |
| `backend/tests/modules/auth/test_members_contract.py` | alterar | Caso 25 |

## 4. Contrato da API

Todas com `NotifiedContext` (admin e estoquista). O cozinheiro recebe `403 FORBIDDEN_ROLE` (decisão 38).

### 4.1. `GET /api/v1/settings/notifications?status=all|unread|read&page=1&page_size=20`

Roda a varredura, se for a hora (§6.4), e lista as notificações **do usuário**, das mais recentes para as mais antigas:

```json
{
  "id": "…",
  "kind": "lot_expiring",
  "title": "Lote de molho de tomate vence em breve",
  "detail": "Lote OP-2026-084 · 2,000 kg",
  "due_at": "2026-12-02T11:40:00Z",
  "entity": { "type": "lot", "id": "…" },
  "created_at": "2026-12-01T11:40:00Z",
  "read_at": null
}
```

- `status` padrão: `all`.
- `title` e `detail` são texto de tela (PT-BR), montados por quem gerou o evento, e **nunca trazem valor em R$** (RN-CFG-21–28: notificação não dá acesso a dado financeiro).
- `entity` permite que a tela leve ao lote ou ao insumo.
- `due_at`: data e hora da validade nos alertas de lote (`null` nos de estoque). A tela monta "Vence amanhã às 08:40" no fuso do navegador, porque o servidor não conhece o fuso do restaurante (decisão 36) e o texto gravado não envelhece bem.

### 4.2. `GET /api/v1/settings/notifications/summary`

Roda a varredura, se for a hora, e devolve `{ "total": 3, "unread": 2, "read": 1 }`. A tela usa no sino e nos filtros da Central ("Todas · 3").

### 4.3. `POST /api/v1/settings/notifications/{notification_id}/read`

`200` com a notificação marcada como lida. Se já estava lida, não muda o `read_at`. De outro usuário ou inexistente: `404 NOTIFICATION_NOT_FOUND`.

### 4.4. `POST /api/v1/settings/notifications/read-all`

`200` com `{ "updated": 2 }`: marca como lidas todas as não lidas do usuário.

### 4.5. Preferências

`GET /api/v1/settings/notification-preferences`:

```json
[
  { "kind": "lot_expiring", "enabled": true, "mandatory": false },
  { "kind": "stock_low", "enabled": true, "mandatory": false },
  { "kind": "lot_expired", "enabled": true, "mandatory": true },
  { "kind": "stock_critical", "enabled": true, "mandatory": true }
]
```

`PATCH /api/v1/settings/notification-preferences` com `{ "lot_expiring": false, "stock_low": true }`:
- só os tipos opcionais são aceitos;
- tipo obrigatório no corpo → `422 NOTIFICATION_MANDATORY` no campo do tipo, com "Este alerta é obrigatório e não pode ser desligado.";
- resposta `200` com a lista do `GET`.

## 5. Schemas

```python
# core/notifications.py
class NotificationKind(StrEnum):
    STOCK_LOW = "stock_low"            # below the minimum (optional)
    STOCK_CRITICAL = "stock_critical"  # critical or out of stock (mandatory)
    LOT_EXPIRING = "lot_expiring"      # within "vence em breve" (optional, decision 39)
    LOT_EXPIRED = "lot_expired"        # expired with balance (mandatory)


MANDATORY_KINDS = frozenset({NotificationKind.STOCK_CRITICAL, NotificationKind.LOT_EXPIRED})


@dataclass(frozen=True)
class NotificationEvent:
    kind: NotificationKind
    entity_type: Literal["item", "lot"]
    entity_id: uuid.UUID
    title: str   # end-user text (PT-BR), no money values
    detail: str  # end-user text (PT-BR), no money values
    due_at: datetime | None = None  # lot expiry, formatted by the screen in the browser's timezone
```

Schemas da API: `NotificationOut`, `NotificationEntityOut`, `NotificationSummaryOut`, `ReadAllOut`, `NotificationPreferenceOut`, `UpdateNotificationPreferencesRequest` (`lot_expiring: bool | None`, `stock_low: bool | None`, `extra="forbid"`; recusa as chaves obrigatórias com o erro do §4.5).

## 6. Especificação técnica

### 6.1. `core/notifications.py`

```python
class NotificationSource(Protocol):
    async def sweep(self, session: AsyncSession, company_id: uuid.UUID, now: datetime) -> list[NotificationEvent]:
        """Time-driven events of the company (e.g. lots expiring). Read only, no commit."""


_sources: list[NotificationSource] = []


def register_notification_source(source: NotificationSource) -> None: ...
def notification_sources() -> tuple[NotificationSource, ...]: ...
```

- O `core` não importa nenhum módulo. O `main.py` registra as fontes na composição (Inventory 28), no mesmo estilo do `TenantContext` (CORE-02).
- Nos testes, uma fixture limpa e restaura o registro.

### 6.2. Tabelas

```python
class Notification(UUIDPrimaryKeyMixin, TenantMixin, Base):
    __tablename__ = "settings_notifications"
    __table_args__ = (
        CheckConstraint(f"kind IN ({KIND_VALUES})", name="kind_valid"),
        CheckConstraint("entity_type IN ('item', 'lot')", name="entity_type_valid"),
        # A lot expires once: one notice per user, kind and lot (decision 23)
        Index("uq_settings_notifications_lot_once", "user_id", "kind", "entity_id", unique=True,
              postgresql_where=text("entity_type = 'lot'")),
        Index("ix_settings_notifications_user_created", "user_id", "created_at"),
        Index("ix_settings_notifications_company_created", "company_id", "created_at"),
    )

    user_id: Mapped[uuid.UUID]  # FK users, ondelete CASCADE
    kind: Mapped[str]           # String(20)
    entity_type: Mapped[str]    # String(10)
    entity_id: Mapped[uuid.UUID]
    title: Mapped[str]          # String(200)
    detail: Mapped[str]         # String(300)
    due_at: Mapped[datetime | None]  # DateTime(timezone=True)
    created_at: Mapped[datetime]  # server_default now()
    read_at: Mapped[datetime | None]


class NotificationPreference(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "settings_notification_preferences"
    __table_args__ = (UniqueConstraint("user_id", "kind"), CheckConstraint(...optional kinds only...))
    user_id: Mapped[uuid.UUID]
    kind: Mapped[str]
    enabled: Mapped[bool]


class NotificationSweep(Base):
    __tablename__ = "settings_notification_sweeps"
    company_id: Mapped[uuid.UUID]  # PK, FK companies
    swept_at: Mapped[datetime]
```

Sem linha de preferência, o tipo está ligado.

### 6.3. Entrega (`notify`, no `public.py`)

```python
async def notify(session: AsyncSession, company_id: uuid.UUID, events: Sequence[NotificationEvent]) -> int:
    """Delivers to the active admins and stockists of the company who did not turn the kind off.
    No commit: the caller's transaction (a stock movement) decides. Returns the rows inserted."""
```

1. Sem eventos, retorna `0` sem consultar nada.
2. Destinatários: `auth.list_active_user_ids(session, company_id=..., roles=(ADMIN, STOCKIST))`.
3. Tira quem desligou o tipo opcional (uma consulta às preferências).
4. `INSERT ... ON CONFLICT DO NOTHING` (o índice único de lote evita repetir). Uma instrução para todos os pares evento × destinatário.

### 6.4. Varredura (dentro do `GET` da lista e do resumo)

1. `INSERT INTO settings_notification_sweeps ... ON CONFLICT (company_id) DO UPDATE SET swept_at = now() WHERE swept_at < now() - interval '15 minutes' RETURNING company_id`. Uma linha devolvida significa que a varredura é deste pedido. Funciona entre processos e sem lock longo.
2. Se for a vez: para cada fonte registrada, `events = await source.sweep(session, ctx.company_id, now)` e `notify(...)`.
3. Na mesma passada, apaga as notificações da empresa com `created_at` de mais de 90 dias (decisão 24).
4. `commit` e só depois a leitura. Uma falha numa fonte é registrada no log (`notification_sweep_failed`, com o nome da fonte) e não impede a lista: a varredura nunca derruba a Central.

### 6.5. Leitura e ações

- A lista e o resumo filtram por `user_id = ctx.user_id` **e** `company_id = ctx.company_id`.
- `read`: `UPDATE ... SET read_at = now() WHERE id = :id AND user_id = :me AND read_at IS NULL`; depois relê. Ausente → `404`.
- `read-all`: um `UPDATE` com o mesmo filtro, sem o `id`.

## 7. Decisões desta spec

- **D1. Interface no `core` para a varredura** (recomendação aceita). Mantém `inventory → settings` em mão única, e o `settings` não conhece o estoque.
- **D2. Texto montado por quem gera o evento.** O `settings` não sabe formatar lote ou insumo. O texto é guardado pronto (fotografia do momento), como numa caixa de mensagens.
- **D3. Uma notificação por destinatário** (linha por usuário). O "lida" é individual, e a retenção apaga por data.
- **D4. Lote avisado uma vez por tipo e por usuário** (índice único parcial). Estoque pode avisar de novo: um novo cruzamento do mínimo é outro acontecimento (Inventory 28).
- **D5. Controle da varredura com uma linha por empresa** e `UPDATE` condicional. Dispensa agendador e lock.

## 8. Ajustes em outras specs

- **Auth 13 (concluída):** nota de revisão. Função nova `list_active_user_ids` no contrato.
- **`CODEMAP.md`:** `core/notifications.py` como ponto de extensão.

## 9. Critérios de aceite

- [ ] Rotas do §4 com `403` para o cozinheiro e isolamento por usuário e empresa.
- [ ] `notify` entrega só para admins e estoquistas ativos, respeita as preferências e não faz `commit`.
- [ ] A varredura roda no máximo uma vez a cada 15 min por empresa, mesmo com pedidos simultâneos.
- [ ] Notificações com mais de 90 dias são apagadas na varredura.
- [ ] O teste de arquitetura passa: o `core` não importa módulos, e o `settings` importa só o `core` e o `auth.public`.
- [ ] `alembic upgrade head`, `downgrade -1` (com confirmação do usuário) e `alembic check` no banco local.
- [ ] Suíte completa do backend passando (`TEST_DB=local uv run pytest`).

## 10. Casos de teste

**`tests/core/test_notifications_registry.py`**
1. Registrar duas fontes devolve as duas, na ordem do registro.
2. O registro limpo pela fixture não vaza entre testes.

**`tests/modules/settings/test_notifications.py`**
3. `notify` com um evento cria uma linha para cada admin e estoquista ativo; nenhuma para cozinheiro, inativo ou outra empresa.
4. `notify` respeita `stock_low` desligado por um estoquista; o admin continua recebendo.
5. Tipo obrigatório é entregue mesmo sem preferência gravada.
6. O mesmo lote `lot_expired` notificado duas vezes gera uma linha por usuário; `stock_low` do mesmo item notificado duas vezes gera duas.
7. `notify` sem eventos não consulta o banco.
8. `notify` não faz `commit` (o rollback do teste desfaz).
9. Lista: só as do usuário, da mais recente para a mais antiga, com os filtros `unread` e `read`.
10. Resumo: `total`, `unread` e `read` corretos.
11. `read`: marca e devolve; repetir não muda o `read_at`.
12. `read` de notificação de outro usuário: `404 NOTIFICATION_NOT_FOUND`.
13. `read-all`: marca todas as não lidas e devolve o número.
14. Cozinheiro: `403 FORBIDDEN_ROLE` em todas as rotas.
15. Varredura com uma fonte falsa registrada: o primeiro `GET` chama a fonte e entrega os eventos.
16. O segundo `GET` em menos de 15 min não chama a fonte; depois de 15 min (relógio ajustado na linha de controle), chama.
17. Dois pedidos simultâneos (duas sessões): a fonte é chamada uma vez só.
18. Fonte que levanta erro: a lista responde `200`, e o log `notification_sweep_failed` é registrado.
19. Varredura apaga as notificações da empresa com mais de 90 dias e mantém as mais novas.
20. Preferências: `GET` sem nada gravado devolve os quatro tipos ligados, com `mandatory` correto.
21. `PATCH` desliga `lot_expiring`; o `GET` seguinte mostra `enabled: false`.
22. `PATCH` com `lot_expired`: `422 NOTIFICATION_MANDATORY`.
23. `PATCH` com chave desconhecida: `422`.
24. O texto devolvido é o gravado (fotografia), mesmo que o insumo mude de nome depois.

**`tests/modules/auth/test_members_contract.py`**
25. `list_active_user_ids` com os cargos pedidos: só usuários com usuário, vínculo e empresa ativos da empresa informada.
