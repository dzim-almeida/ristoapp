# Auth 19 — Busca dos dados da empresa pelo CNPJ (BrasilAPI)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 18 (razão social, nome fantasia, endereço e os tipos `ZipCode`/`StateCode`) |
| Bloqueia     | Spec de frontend do cadastro (mesmo PR da Auth 18) |
| Referência   | [acordo do `settings`](../../../docs/settings/ACORDO.md) decisões 31, 41 e 42; Figma "Cadastro de Restaurante (Light) · v2 · CNPJ encontrado" (`1473:1190`) e "· consulta indisponível" (`1473:1409`); padrão de limite por IP da Operational 01 (decisão 4 do acordo do `operational`) |

> **Aprovação (2026-12-01):** o usuário aprovou as specs da série com as recomendações do agente: `httpx` declarado como dependência direta (§3), limite atingido responde `unavailable` (D2) e limites de 10 consultas por IP e 300 globais em 10 minutos (§6.3).

> **Revisão 1 (2026-12-02) — implementação:** (1) Além do `httpx.Timeout` do cliente, o `fetch_company_data` limita a chamada inteira com `asyncio.timeout(CNPJ_LOOKUP_TIMEOUT_SECONDS)`: o tempo do `httpx` vale por fase de rede (e o `MockTransport` não o aplica), e o prazo total é o que a decisão 31 pede. O caso 12 usa esse prazo. (2) CEP numérico na resposta da BrasilAPI (ex.: `1310100`) volta com o zero à esquerda (`01310100`); teste a mais no arquivo dos casos. (3) Os limites de tamanho da conversão repetem os das colunas da `companies` (sugestão da revisão: ler da coluna, se mudarem). (4) **Não verificado — bloqueado pelo classificador:** o `alembic downgrade -1` da migração `b6c965a18e09`, mesmo no banco local e com a autorização do usuário; `upgrade head` e `alembic check` conferidos. A coordenadora valida o sobe e desce no fechamento da série. (5) O registro no `SUMMARY` do `auth` (BrasilAPI e o cache por CNPJ como melhoria futura, §8) entra na reescrita do `SUMMARY` no fim da série.

> **Revisão 2 (2026-12-02):** Sobe-e-desce validado pela coordenadora em 2026-12-02 no banco local (`ristoapp_dev`, Postgres 16 do sistema, nunca o Neon), sobre `origin/feat/settings` em `e3d1eb5`: `upgrade` até o head, `alembic check` limpo, `downgrade -1` passo a passo pelas cinco migrações da série (com a recusa do caso 29 da Auth 18 sem alterar nada) e `upgrade head` de novo. Fecha o "não verificado" do `downgrade` registrado na implementação.

---

## 1. Objetivo

Preencher o cadastro do restaurante a partir do CNPJ. A tela envia o CNPJ, e o backend consulta a BrasilAPI e devolve a razão social, o nome fantasia e o endereço, que o usuário confere e pode editar. Falha, demora acima de 3 segundos ou limite atingido nunca bloqueiam o cadastro: o resultado diz "indisponível", e a pessoa preenche à mão (decisão 31).

## 2. Escopo

**Dentro do escopo**
- Rota pública `POST /api/v1/auth/cnpj-lookup`.
- Cliente da BrasilAPI com tempo limite de 3 segundos e conversão para os campos do RistoApp.
- Limite de consultas por IP e global, gravado no banco (tabela nova `auth_cnpj_lookups`), no padrão do pareamento do `operational`.
- Configuração: URL base e tempo limite no `Settings`.
- `httpx` declarado como dependência direta (hoje vem só pelo `fastapi[standard]`).

**Fora do escopo**
- A tela de cadastro (spec de frontend do cadastro).
- Cache de respostas por CNPJ: não é necessário no volume do cadastro (YAGNI). Fica registrado no `SUMMARY` do `auth` se a BrasilAPI começar a limitar.
- Consulta de CNPJ alfanumérico: a BrasilAPI só aceita CNPJ numérico (decisão 31).
- Dizer se o CNPJ já tem conta no RistoApp: a rota não revela isso (D4).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/pyproject.toml` / `uv.lock` | alterar | `uv add "httpx>=0.28.1"` (aprovado junto com a spec) |
| `backend/src/core/config.py` | alterar | `CNPJ_LOOKUP_URL` e `CNPJ_LOOKUP_TIMEOUT_SECONDS` |
| `backend/.env.example` | alterar | As duas variáveis, comentadas com o padrão |
| `backend/src/modules/auth/cnpj_lookup.py` | criar | Cliente da BrasilAPI, conversão da resposta e o caso de uso com o limite |
| `backend/src/modules/auth/database/model.py` | alterar | `CnpjLookup` (`auth_cnpj_lookups`) |
| `backend/src/modules/auth/database/repository.py` | alterar | `count_cnpj_lookups`, `add_cnpj_lookup`, `delete_cnpj_lookups_before` |
| `backend/alembic/versions/<rev>_auth_create_cnpj_lookups.py` | criar | Tabela e índices (§6.4) |
| `backend/src/modules/auth/constants.py` | alterar | Limites e janela (§6.3) |
| `backend/src/modules/auth/schema.py` | alterar | `CnpjLookupRequest`, `CnpjLookupOut`, `CnpjLookupStatus` |
| `backend/src/modules/auth/router.py` | alterar | A rota (§4) e a dependência `get_cnpj_http_client` |
| `backend/src/modules/auth/README.md` | alterar | Linha de `cnpj_lookup.py` |
| `backend/tests/modules/auth/test_cnpj_lookup.py` | criar | Casos 1–20 |

Não muda: `main.py`. O prefixo `/api/v1/auth` já está no `NO_STORE_PREFIXES` (Auth 04).

## 4. Contrato da API

### `POST /api/v1/auth/cnpj-lookup`

Pública: sem login e sem cookie. O CNPJ vai no corpo, não na URL (`api-contract` §1.5).

**Corpo**

```json
{ "cnpj": "12.345.678/0001-90" }
```

`cnpj` usa o tipo `CNPJ` (Auth 03): aceita com ou sem pontuação e confere os dígitos verificadores. CNPJ inválido → `422` com o campo `cnpj` e "CNPJ inválido.", como no cadastro.

**Resposta `200`** (sempre que o CNPJ é válido)

```json
{
  "success": true,
  "data": {
    "status": "found",
    "corporate_name": "LA PIAZZA RESTAURANTE LTDA",
    "trade_name": "LA PIAZZA",
    "address": {
      "zip_code": "63500000",
      "street": "RUA FLORIANO PEIXOTO",
      "number": "120",
      "complement": null,
      "district": "CENTRO",
      "city": "IGUATU",
      "state": "CE"
    }
  }
}
```

| `status` | Quando | Campos |
|----------|--------|--------|
| `found` | A BrasilAPI devolveu o CNPJ | `corporate_name` sempre; `trade_name` e `address` podem ser `null` (§6.2) |
| `not_found` | A BrasilAPI respondeu `404` ou `400` | Todos `null` |
| `not_supported` | CNPJ alfanumérico (tem letra) | Todos `null`; nenhuma consulta externa |
| `unavailable` | Tempo esgotado (3 s), erro de rede, `5xx`, `429` da BrasilAPI, resposta fora do formato ou limite do RistoApp atingido | Todos `null` |

A tela decide a mensagem pelo `status`. "Não conseguimos consultar o CNPJ agora…" aparece para `unavailable`, conforme o Figma; para `not_found` e `not_supported`, a spec de frontend define o texto. Em nenhum caso a rota devolve `4xx` ou `5xx` por causa da BrasilAPI.

## 5. Schemas

```python
class CnpjLookupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cnpj: CNPJ


class CnpjLookupStatus(StrEnum):
    FOUND = "found"
    NOT_FOUND = "not_found"
    NOT_SUPPORTED = "not_supported"
    UNAVAILABLE = "unavailable"


class CnpjLookupAddressOut(BaseModel):
    zip_code: str
    street: str
    number: str
    complement: str | None
    district: str
    city: str
    state: str


class CnpjLookupOut(BaseModel):
    status: CnpjLookupStatus
    corporate_name: str | None = None
    trade_name: str | None = None
    address: CnpjLookupAddressOut | None = None
```

`CnpjLookupAddressOut` tem os mesmos campos do `CompanyAddressIn` (Auth 18), para a tela reenviar o endereço no cadastro sem conversão.

## 6. Especificação técnica

### 6.1. Configuração (`core/config.py`)

```python
CNPJ_LOOKUP_URL: str = "https://brasilapi.com.br/api/cnpj/v1"
CNPJ_LOOKUP_TIMEOUT_SECONDS: float = Field(default=3.0, gt=0, le=10)
```

Sem segredo: a BrasilAPI é pública e não usa chave.

### 6.2. Cliente e conversão (`auth/cnpj_lookup.py`)

```python
async def fetch_company_data(client: httpx.AsyncClient, cnpj: str) -> CnpjLookupOut:
    """Calls BrasilAPI. Never raises for an external failure: the result says 'unavailable'."""
```

- `GET {CNPJ_LOOKUP_URL}/{cnpj}` com o CNPJ só em dígitos. O cliente é criado com `timeout=httpx.Timeout(CNPJ_LOOKUP_TIMEOUT_SECONDS)`, que vale para conexão e leitura.
- Status `200` → conversão abaixo. Status `404` ou `400` → `not_found`. Qualquer outro, `httpx.TimeoutException`, `httpx.HTTPError` ou JSON inválido → `unavailable`.
- **Conversão** (campos da BrasilAPI → RistoApp), com `strip()` em todos e texto vazio virando `None`:

| RistoApp | BrasilAPI |
|----------|-----------|
| `corporate_name` | `razao_social` (sem ele, o resultado é `unavailable`: resposta fora do formato) |
| `trade_name` | `nome_fantasia` |
| `address.zip_code` | `cep` (convertido para texto e normalizado pelo `normalize_zip_code`) |
| `address.street` | `descricao_tipo_de_logradouro` + " " + `logradouro` (só o `logradouro` quando o tipo vier vazio ou já estiver no início do logradouro) |
| `address.number` | `numero` (vazio vira "S/N") |
| `address.complement` | `complemento` |
| `address.district` | `bairro` |
| `address.city` | `municipio` |
| `address.state` | `uf` |

- **O endereço é tudo ou nada**, como na Auth 18 D2. Se faltar uma parte obrigatória, se o CEP ou a UF não passarem pelos validadores (`is_valid_zip_code`, `BRAZIL_STATES`) ou se um campo passar do tamanho da coluna, `address` vem `null` e o resto do resultado continua `found`.
- **Textos como vêm da Receita**, em geral em maiúsculas. Não se converte para "título", porque nomes como "LTDA", "S/A" e siglas sairiam errados. A tela mostra o texto, e o usuário edita (decisão 31).
- `razao_social` com mais de 200 caracteres ou `nome_fantasia` com mais de 150 → o campo vem `null` (a pessoa digita).

### 6.3. Limite de consultas (`constants.py` e o caso de uso)

```python
CNPJ_LOOKUP_WINDOW = timedelta(minutes=10)
CNPJ_LOOKUP_IP_MAX = 10       # per IP in the window
CNPJ_LOOKUP_GLOBAL_MAX = 300  # all IPs in the window: protects the BrasilAPI quota
CNPJ_LOOKUP_RETENTION = timedelta(days=1)
```

Caso de uso `lookup_cnpj(session, client, *, ip, cnpj)`:

1. CNPJ com letra → `not_supported`, sem contar no limite.
2. Conta as consultas do IP e as globais na janela. Se o IP chegou a 10 ou o total chegou a 300 → `unavailable`, sem consulta externa e sem gravar. Log `cnpj_lookup_limited` só com o IP e o motivo (`ip` ou `global`).
3. Grava a consulta (`ip`, `requested_at`) e apaga as linhas com mais de 1 dia (`delete_cnpj_lookups_before`, usa o índice de `requested_at`).
4. Faz o `commit` **antes** da consulta externa. A conexão com o banco não fica presa durante os até 3 segundos da BrasilAPI (mesmo cuidado do Argon2 no cadastro, Auth 04).
5. Chama `fetch_company_data` e devolve o resultado.

- O IP vem do `get_client_ip` que já existe no `router.py` (Render: primeiro valor do `X-Forwarded-For`). Sem IP → conta como `"unknown"`.
- Toda consulta conta, com qualquer resultado. Diferente do pareamento, que conta só os erros: aqui o custo é a cota externa, não a adivinhação de um código.
- **Concorrência:** duas consultas do mesmo IP no mesmo instante podem passar do limite por uma. Aceito: o limite é proteção de cota, não de segurança (D3).

### 6.4. Tabela `auth_cnpj_lookups`

```python
class CnpjLookup(UUIDPrimaryKeyMixin, Base):
    """A CNPJ lookup on the public sign-up route, by IP (Auth 19). No company: there is none yet."""

    __tablename__ = "auth_cnpj_lookups"
    __table_args__ = (
        Index("ix_auth_cnpj_lookups_ip_requested", "ip", "requested_at"),
        Index("ix_auth_cnpj_lookups_requested_at", "requested_at"),
    )

    ip: Mapped[str] = mapped_column(String(64), nullable=False)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
```

O CNPJ consultado **não é gravado** (D4). Migração gerada com `--autogenerate` (skill `migration`), e o modelo é importado no `alembic/env.py` como os demais do `auth`.

### 6.5. Rota (`router.py`)

```python
async def get_cnpj_http_client() -> AsyncIterator[httpx.AsyncClient]:
    settings = get_settings()
    async with httpx.AsyncClient(timeout=httpx.Timeout(settings.CNPJ_LOOKUP_TIMEOUT_SECONDS)) as client:
        yield client


@router.post("/cnpj-lookup", response_model=SuccessResponse[CnpjLookupOut])
async def cnpj_lookup(
    payload: CnpjLookupRequest,
    request: Request,
    session: AsyncSession = Depends(get_db),
    client: httpx.AsyncClient = Depends(get_cnpj_http_client),
) -> SuccessResponse[CnpjLookupOut]:
    result = await cnpj_lookup_service.lookup_cnpj(
        session, client, ip=get_client_ip(request) or "unknown", cnpj=payload.cnpj
    )
    return SuccessResponse(data=result)
```

Nos testes, `app.dependency_overrides[get_cnpj_http_client]` devolve um `httpx.AsyncClient(transport=httpx.MockTransport(...))`. Nenhum teste chama a BrasilAPI de verdade.

## 7. Decisões desta spec

- **D1. Sempre `200` com `status`.** A tela trata um único formato, e a BrasilAPI fora do ar não vira erro para quem está se cadastrando (decisão 31).
- **D2. Limite atingido responde `unavailable`, não `429`.** Para quem se cadastra, o efeito é o mesmo: preencher à mão. Quem abusa não descobre o limite. Fica registrado no log.
- **D3. Contador no banco, sem lock.** Segue o pareamento do `operational` (decisão 42): funciona com mais de um processo no Render e sobrevive a reinícios. Passar do limite por uma consulta em corrida é aceitável.
- **D4. Não grava o CNPJ e não informa se ele já tem conta.** Evita usar a rota para descobrir quais restaurantes usam o RistoApp. A duplicidade continua sendo avisada no envio do cadastro (`CNPJ_ALREADY_REGISTERED`, Auth 04).
- **D5. Commit antes da chamada externa** (§6.3 passo 4).
- **D6. Textos da Receita sem conversão de maiúsculas** (§6.2).

## 8. Ajustes em outras specs

- **Spec de frontend do cadastro (mesmo PR da Auth 18):** chama a rota ao completar um CNPJ numérico válido e preenche os campos com o resultado `found`. A tela mostra o aviso conforme o `status`, e o usuário edita tudo antes de concluir.
- **`SUMMARY` do `auth`:** registrar a dependência externa (BrasilAPI) e o "cache por CNPJ" como melhoria futura.

## 9. Critérios de aceite

- [ ] `httpx` aparece em `dependencies` do `pyproject.toml`, e o `uv.lock` foi atualizado.
- [ ] `POST /api/v1/auth/cnpj-lookup` responde conforme o §4 para os quatro `status`, sem chamar a BrasilAPI nos testes.
- [ ] Tempo esgotado na BrasilAPI vira `unavailable` em até cerca de 3 segundos (teste com transporte que demora mais que o limite configurado em 0,1 s).
- [ ] O limite por IP e o global devolvem `unavailable` sem chamada externa e registram `cnpj_lookup_limited`.
- [ ] A tabela `auth_cnpj_lookups` não tem coluna de CNPJ, e as linhas com mais de 1 dia são apagadas a cada consulta.
- [ ] `alembic upgrade head` e `alembic check` sem diferenças no banco local.
- [ ] Resposta com `Cache-Control: no-store`.
- [ ] Suíte completa do backend passando (`TEST_DB=local uv run pytest`).

## 10. Casos de teste

**`tests/modules/auth/test_cnpj_lookup.py`** (transporte simulado com `httpx.MockTransport`)

Conversão e resultados
1. Resposta completa da BrasilAPI → `found`, com razão social, nome fantasia e endereço convertidos (CEP em dígitos, logradouro com o tipo, UF).
2. `nome_fantasia` vazio → `trade_name` `null`.
3. `numero` vazio → `"S/N"`; `complemento` vazio → `null`.
4. Endereço sem `municipio` → `address` `null`, e o resto continua `found`.
5. CEP com 7 dígitos ou UF inexistente → `address` `null`.
6. `logradouro` que já começa com o tipo ("RUA FLORIANO PEIXOTO" com tipo "RUA") → sem repetir o tipo.
7. `razao_social` ausente → `unavailable`.
8. `razao_social` com 201 caracteres → `corporate_name` `null`, e o resultado continua `found`.
9. BrasilAPI `404` → `not_found`; `400` → `not_found`.
10. BrasilAPI `500`, `429` e JSON inválido → `unavailable`.
11. Erro de conexão (`httpx.ConnectError`) → `unavailable`.
12. Tempo esgotado: transporte que espera mais que o `CNPJ_LOOKUP_TIMEOUT_SECONDS` (configurado em 0,1 s no teste) → `unavailable`.

Rota e validação
13. CNPJ com pontuação é enviado à BrasilAPI só em dígitos (o transporte confere a URL).
14. CNPJ inválido (dígito verificador errado) → `422` no campo `cnpj`, sem consulta externa e sem gravar.
15. CNPJ alfanumérico válido → `not_supported`, sem consulta externa e sem gravar.
16. Campo desconhecido no corpo → `422`.
17. A resposta tem `Cache-Control: no-store`.

Limite
18. A 11ª consulta do mesmo IP em 10 minutos → `unavailable` sem chamada externa e log `cnpj_lookup_limited` com `ip`; outro IP continua consultando.
19. Com 300 consultas na janela (vindas de IPs diferentes) → `unavailable` para qualquer IP.
20. Linhas com mais de 1 dia são apagadas na consulta seguinte; nenhuma linha tem o CNPJ.
