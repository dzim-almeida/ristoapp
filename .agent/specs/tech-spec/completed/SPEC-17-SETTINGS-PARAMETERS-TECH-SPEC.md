# Tech-spec 17 — Fichas técnicas com os parâmetros do restaurante

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Settings 01 (`settings.public.get_parameters`) |
| Bloqueia     | Tech-spec 18 (markup padrão no formulário da ficha) |
| Referência   | [acordo do `settings`](../../../docs/settings/ACORDO.md) decisões 26 a 28; Tech-spec 04 (saúde do CMV e faixa de margem) |

> **Aprovação (2026-12-01):** escrita e aprovada na série de Configurações com as recomendações do agente (instrução do usuário: parar só em decisão importante).

> **Revisão 1 (2026-12-02) — implementação:** (1) A prévia lia os parâmetros duas vezes (no `cost_lines` e para as faixas); achado da revisão, corrigido: `load_bands` lê uma vez, e o `cost_lines` e o `_load_graph` aceitam as faixas já lidas. Teste a mais no `test_recipe_parameters.py`. (2) O caso 3 usa o Carpaccio do cenário da Tech-spec 04 (CMV 35,6%, alerta com os padrões, equilibrado com 30/40) no lugar de uma ficha de 33%. (3) Fora da lista: o espião do caso 20 da Tech-spec 02 (`test_recipe_costing.py`) passou a receber as faixas, pela assinatura nova do `financials_of`. (4) Os testes foram escritos antes do código, mas o red da integração não foi rodado; uma mutação (faixas de outra empresa) derruba os casos 3 a 5.

> **Revisão 2 (2026-12-02):** [Inventory 27](../../inventory/completed/SPEC-27-SETTINGS-THRESHOLDS-INVENTORY.md): o `get_stock_items` do `inventory` passou a ler os limites da empresa, então um custeio faz duas leituras de parâmetros (uma do `recipes`, para as faixas, e uma do `inventory`) e a prévia até três (uma por lote de insumos). O caso 7 passou a conferir que o número é fixo e não cresce com fichas ou linhas, a intenção da D2 das duas specs.

---

## 1. Objetivo

Trocar as constantes globais de saúde do CMV e de faixa de margem (`recipes/constants.py`, linhas 37 a 40) pelos parâmetros **vigentes** da empresa (decisões 26 e 27). Também expor o markup padrão do restaurante para quem cria fichas (decisão 28), porque a rota de parâmetros da Settings 01 é só do admin.

Fato que molda esta spec: o `DEFAULT_MARKUP` do backend **não é usado** em lugar nenhum. O 2,80 de uma ficha nova vem do formulário do frontend (`features/recipes/schemas/recipe-form.schema.ts`, `DEFAULT_MARKUP = '2.80'`). Por isso o markup padrão vira uma leitura nova, e a troca na tela fica na Tech-spec 18.

## 2. Escopo

**Dentro do escopo**
- `health_of` e `margin_band_of` recebem as faixas como parâmetro.
- O custeio carrega os parâmetros vigentes **uma vez** por chamada e os usa em todas as fichas calculadas.
- A prévia do custeio (`POST /recipes/costing`) usa as mesmas faixas.
- Rota `GET /api/v1/recipes/recipes/defaults` → `{ "default_markup": "2.80" }`.
- Remover `DEFAULT_MARKUP`, `HEALTH_*` e `MARGIN_*` do `recipes/constants.py`.

**Fora do escopo**
- Formulário da ficha (Tech-spec 18).
- Recalcular ou sugerir mudança nas fichas existentes quando o markup padrão muda (decisão 28).
- Meta da época nas fichas: a ficha é calculada com o custo de hoje, então usa os parâmetros de hoje (decisão 27, esclarecimento de 2026-12-01).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/recipes/costing.py` | alterar | `HealthBands` (dataclass); `health_of(cmv, bands)`, `margin_band_of(margin, bands)`, `final_dish_financials(..., bands)` |
| `backend/src/modules/recipes/services/costing.py` | alterar | `_Graph` guarda as `HealthBands`; `_load_graph` as lê do `settings.public` |
| `backend/src/modules/recipes/services/recipes.py` | alterar | `_preview_final_dish` e `costing_preview` recebem as faixas |
| `backend/src/modules/recipes/services/defaults.py` | criar | `get_recipe_defaults` |
| `backend/src/modules/recipes/schemas/recipes.py` | alterar | `RecipeDefaultsOut` |
| `backend/src/modules/recipes/routers/recipes.py` | alterar | `GET /recipes/defaults` (caminho completo `/api/v1/recipes/recipes/defaults`, como as demais rotas do arquivo), declarada antes de `/recipes/{recipe_id}` |
| `backend/src/modules/recipes/constants.py` | alterar | Remove `DEFAULT_MARKUP`, `HEALTH_PROFITABLE_BELOW`, `HEALTH_ALERT_ABOVE`, `MARGIN_CRITICAL_BELOW`, `MARGIN_TARGET_ABOVE` |
| `backend/src/modules/recipes/README.md` | alterar | Linha de `services/defaults.py` e a dependência do `settings` |
| `backend/tests/modules/recipes/test_recipe_costing_math.py` | alterar | Passam as faixas padrão (`DEFAULT_PARAMETERS` da Settings 01) |
| `backend/tests/modules/settings/test_parameters_public.py` | alterar | Caso 27 da Settings 01 passa a comparar só com os valores fixos, já que as constantes saem |
| `backend/tests/modules/recipes/test_recipe_parameters.py` | criar | Casos 1–9 |
| `.agent/CODEMAP.md` | alterar | `recipes → settings` na tabela de dependências |

## 4. Contrato da API

### 4.1. `GET /api/v1/recipes/recipes/defaults`

`RecipeWriterContext` (admin e estoquista: quem cria fichas, Tech-spec 01).

```json
{ "success": true, "data": { "default_markup": "2.80" } }
```

O valor é o vigente (`get_parameters`), ou o padrão antes da confirmação.

### 4.2. Rotas existentes

Mesmo contrato. Muda só o resultado de `health` e `margin_band` quando a empresa tiver outras faixas: na listagem, no filtro de saúde, no resumo, no detalhe, nos usos e na prévia do custeio.

## 5. Schemas

```python
@dataclass(frozen=True)
class HealthBands:
    cmv_profitable_below: Decimal
    cmv_alert_above: Decimal
    margin_critical_below: Decimal
    margin_target_above: Decimal

    @classmethod
    def from_parameters(cls, params: OperationalParameters) -> "HealthBands": ...


class RecipeDefaultsOut(BaseModel):
    default_markup: Decimal  # fixed-point text, 2 places
```

## 6. Especificação técnica

### 6.1. Funções puras (`costing.py`)

```python
def health_of(cmv_percent: Decimal, bands: HealthBands) -> Health:
    if cmv_percent < bands.cmv_profitable_below:
        return Health.PROFITABLE
    if cmv_percent > bands.cmv_alert_above:
        return Health.ALERT
    return Health.BALANCED


def margin_band_of(margin_percent: Decimal, bands: HealthBands) -> MarginBand:
    if margin_percent < bands.margin_critical_below:
        return MarginBand.CRITICAL
    if margin_percent > bands.margin_target_above:
        return MarginBand.TARGET
    return MarginBand.REGULAR
```

Os limites continuam exclusivos, como hoje (Tech-spec 04).

### 6.2. Custeio (`services/costing.py`)

`_load_graph` chama `settings_public.get_parameters(session, ctx.company_id)` **uma vez** e guarda `HealthBands.from_parameters(...)` no `_Graph`. O `financials_of` repassa as faixas ao `final_dish_financials`. Isso acrescenta uma consulta por chamada, e o número de consultas continua fixo (Tech-spec 04).

O `ctx` do custeio é um `TenantContext` (CORE-02). O aparelho operacional (Tech-spec 15) também calcula pelo mesmo caminho, e o `company_id` vem do contexto, nunca do cliente.

### 6.3. Prévia (`services/recipes.py`)

`costing_preview` carrega as faixas da mesma forma e as passa ao `_preview_final_dish`.

## 7. Decisões desta spec

- **D1. Faixas passadas como parâmetro, sem leitura global.** As funções puras continuam testáveis sem banco.
- **D2. Uma leitura de parâmetros por chamada de custeio**, e não por ficha.
- **D3. Rota `/recipes/defaults` no `recipes`.** Quem cria a ficha (estoquista) não pode ler `/settings/parameters`, que é só do admin. A rota devolve só o necessário.
- **D4. Constantes removidas.** O valor padrão passa a existir só no `settings` (`DEFAULT_PARAMETERS`), sem duas fontes da mesma verdade.

## 8. Ajustes em outras specs

- **Tech-spec 04 (concluída):** nota de revisão. As faixas vêm do `settings`.
- **Settings 01:** o caso 27 deixa de comparar com as constantes removidas.
- **Tech-spec 18 (nova, frontend):** o formulário da ficha usa `GET /recipes/defaults` no lugar do `'2.80'` fixo.

## 9. Critérios de aceite

- [ ] Sem `HEALTH_*`, `MARGIN_*` e `DEFAULT_MARKUP` no `recipes/constants.py`; `grep` não acha mais usos.
- [ ] Empresa sem parâmetros confirmados: resultados iguais aos de hoje (suíte do `recipes` passando sem mudar as expectativas).
- [ ] Empresa com faixas próprias: saúde e margem calculadas com elas na listagem, no filtro, no detalhe e na prévia.
- [ ] `GET /recipes/defaults` conforme o §4.1, com `403` para o cozinheiro.
- [ ] Suíte completa do backend passando (`TEST_DB=local uv run pytest`).

## 10. Casos de teste

**`test_recipe_costing_math.py`** (alterado)
1. Os casos atuais de `health_of` e `margin_band_of` passam com as faixas padrão.
2. Com faixas próprias (rentável < 30 e alerta > 40), CMV 35 é "equilibrado" e 41 é "alerta".

**`test_recipe_parameters.py`**
3. Empresa com versão de parâmetros (CMV 30/40): o detalhe de uma ficha com CMV 33% mostra `balanced`; sem a versão, mostraria `alert`.
4. O filtro `health=alert` da listagem usa as faixas da empresa.
5. A prévia `POST /recipes/costing` usa as faixas da empresa.
6. Empresa A com faixas próprias e empresa B sem: a ficha de B segue os padrões.
7. Uma listagem com várias fichas lê os parâmetros uma vez só (contagem de consultas, no padrão dos testes da Tech-spec 04).
8. `GET /recipes/defaults` como admin e como estoquista: o markup vigente; sem versão, `"2.80"`.
9. `GET /recipes/defaults` como cozinheiro: `403 FORBIDDEN_ROLE`.
