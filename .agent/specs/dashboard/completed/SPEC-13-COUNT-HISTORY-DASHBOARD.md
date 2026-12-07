# Dashboard 13 — Evolução por ciclo: `GET /dashboard/count-history`

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Dashboard 01 (`load_cycles`, `pick_cycle`, `CycleRef`) e 02 (`Variation`, `RevisionNote`, `make_variation`, `revision_note`); Stock-Count 33 (`get_recent_cycles`) |
| Bloqueia     | Dashboard 14 |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 35, 37, 81, 83, 84, 87, 94, 113 e 114; frames D1 (`1913:1251`), D2 (`1935:1326`) e S1 a S3 do Figma `uQ1EIUdvEy6pG1Uu570cXb` |

> **Revisão 2 (2026-12-07) — reescrita pelo ciclo fechado (acordo, decisões 79 a 124; situação de 07/12, S12 e S13):** era a "Evolução por contagem" por intervalo entre contagens completas, com o Real, o Teórico, a diferença e o trecho depois do último corte como "Real estimado". Isso não existe mais: o CMV é por **ciclo fechado**, sem estimativa e sem Teórico (decisões 81, 82 e 114). A rota **fica** (decisão desta rodada, P1 da Dashboard 13: o veredito da situação aceitava reescrever ou fundir na 14; a rota própria mantém "cada seção falha sozinha", decisão 37, e a Dashboard 14 continua sendo a tela) e passa a devolver os **últimos 8 ciclos fechados**, só com o CMV Real de cada um, a variação sobre o ciclo anterior e o selo "revisado em" (decisões 83, 84 e 94). O texto anterior está no git: `git show 2f074a4:.agent/specs/dashboard/SPEC-13-COUNT-HISTORY-DASHBOARD.md`.

> **Revisão 3 (2026-12-07) — implementação (B6 do roteiro):** (1) a rota usa só `load_cycles`, `pick_cycle` (o vizinho de cada barra, sem consulta), `compare` e `revision_note` da Dashboard 02 (`compare` é o par `make_variation` + motivo de `services/variation.py`). (2) **Caso 13:** o teto é de 40 consultas e a conferência é que nenhuma escreve; o `stock_count` faz consultas por ciclo ao marcar as revisões, e isso não é do painel. (3) P1 confirmada: a rota fica (a 14 é a tela).

---

## 1. Objetivo

Entregar a seção "Evolução por contagem" (frame D1): uma barra por ciclo fechado, do mais antigo ao mais novo, com a **altura do CMV Real do ciclo**, o intervalo "05–11/10", a variação sobre o ciclo anterior ("+3,3%"), os selos "revisado em" e "último ciclo" e o clique que abre o relatório do ciclo. A seção **não tem filtro** (decisão 121) e falha sozinha (decisão 37).

## 2. Escopo

**Dentro do escopo**
- A rota, os schemas e o cálculo da §6.

**Fora do escopo**
- Qualquer conta do CMV, da revisão ou da janela do ciclo (Stock-Count 33 e CAL).
- Teórico, diferença, "Real estimado" e o alternador "%" e "R$" (decisões 83 e 114).
- Navegar para ciclos mais antigos ou escolher quantos mostrar.
- O número de contagens parciais do ciclo (P1 da Dashboard 02).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/schemas/history.py` | criar | Os schemas da §5 |
| `backend/src/modules/dashboard/services/history.py` | criar | `get_count_history` (§6) |
| `backend/src/modules/dashboard/routers/history.py` | criar | `GET /dashboard/count-history` |
| `backend/src/modules/dashboard/router.py` | alterar | Incluir o roteador novo |
| `backend/src/modules/dashboard/README.md` | alterar | Linhas dos arquivos novos |
| `backend/tests/modules/dashboard/test_dashboard_history.py` | criar | §10 |

Conferido (2026-12-07): `get_recent_cycles(limit=9)` devolve até 9 `CycleSummary`, do mais novo ao mais antigo, só ciclos fechados e completos; `CycleOut.total` é o CMV fechado (pode ser negativo, uma sobra) e `CycleOut.revisions` vem da mais antiga para a mais nova. A `Variation`, a `RevisionNote` e as funções `make_variation` e `revision_note` são da Dashboard 02; `pick_cycle` (Dashboard 01) dá o vizinho anterior sem consulta.

## 4. Contrato da API

| Rota | Papéis | Resposta |
|------|--------|----------|
| `GET /dashboard/count-history` | `admin` | `200` com `SuccessResponse[CountHistoryOut]` |

Sem parâmetro. Erro: `403 FORBIDDEN_ROLE`. Sem ciclo fechado responde `200` com `cycles` vazio (decisão 49; frame S2). `Cache-Control: no-store`.

## 5. Schemas

```python
class HistoryCycle(BaseModel):
    cycle: CycleRef                  # execution_id opens the cycle report; from_at/to_at for the shortcuts; revised_at
    value: Decimal                   # CycleOut.total, R$ 2 places; may be negative
    is_last_cycle: bool              # the "último ciclo" badge
    variation: Variation | None      # over the adjacent previous cycle (decision 87)
    no_comparison: NoComparison | None
    revision: RevisionNote | None    # the "revisado em {data}" badge, with the reason (decision 84)

class CountHistoryOut(BaseModel):
    generated_at: datetime
    cycles: list[HistoryCycle]       # oldest first, at most SELECTOR_CYCLES (8)
```

## 6. Especificação técnica

`get_count_history(session, ctx)` usa `load_cycles` (Dashboard 01 §6.1); sem consulta própria além das duas dele. Não commita; tudo isola por `ctx.company_id`.

1. `summaries = loaded.summaries` (até 9, o mais novo primeiro). Os 8 primeiros são os mostrados; o nono só serve de anterior do oitavo.
2. Para cada um dos 8, `pick = pick_cycle(summaries, summary.cycle.end.execution.id)` dá o `previous` e o `no_previous` (função pura, sem consulta).
3. `value = cycle.total`; `variation = make_variation(value, previous.cycle.total)` quando há anterior (Dashboard 02 §6.2); sem anterior, `variation = None` e `no_comparison` é `first_cycle` ou `not_adjacent`.
4. `revision = revision_note(cycle)`: a última revisão (`at`, `reason`, `count`) ou `None`. O selo some quando o ciclo sai dos últimos 8, porque a rota só devolve esses (decisão 94).
5. `is_last_cycle` é verdadeiro só para o primeiro da lista original.
6. A lista sai **do mais antigo para o mais novo** (a ordem do gráfico), invertendo a de `load_cycles`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A rota é própria, e não parte do contexto nem da Dashboard 14 | O contexto não carrega o CMV, e cada seção falha sozinha (decisão 37). O custo é nenhuma consulta nova: reusa `load_cycles` |
| D2 | O ciclo anterior ao oitavo vem do nono da lista | O frame mostra a variação também na barra mais antiga ("+3,3%" em 05–11/10) |
| D3 | O Real pode ser negativo e vai como está | Sobra maior que o consumo no ciclo (T8 da contagem); a tela trata o desenho, a rota não esconde o número |
| D4 | Sem tom (cor) na variação | Como na Dashboard 02 D2: sem faturamento o CMV maior não é bom nem ruim por si |
| D5 | Ciclo com fechamento incompleto no meio não vira barra | `get_recent_cycles` só devolve ciclos completos (decisão 79); o buraco no gráfico aparece como `not_adjacent` na barra seguinte |

## 8. Ajustes em outras specs

- **Dashboard 14:** a tela lê `cycles` (sem `kind`, sem Teórico, sem "Real estimado"); notas de revisão lá.
- **Dashboard 07:** a seção entra na grade com consulta própria, sem ciclo.

## 9. Critérios de aceite

- [x] O Real de cada barra é igual ao `total` do mesmo ciclo em `GET /stock-count/cmv/cycles/{id}`.
- [x] Há no máximo 8 ciclos, do mais antigo ao mais novo, e só o mais novo tem `is_last_cycle`.
- [x] A variação de cada barra é sobre o ciclo vizinho anterior, inclusive a mais antiga (pelo nono ciclo); sem vizinho vem o motivo.
- [x] Ciclo revisado traz `revision` com data e motivo; ciclo fora dos últimos 8 não aparece.
- [x] Nada de outra empresa entra; estoquista e cozinheiro recebem `403 FORBIDDEN_ROLE`.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/dashboard/test_dashboard_history.py`**

1. Admin: `200` com `Cache-Control: no-store`; estoquista e cozinheiro `403 FORBIDDEN_ROLE`; sem token `401`.
2. Sem fechamento e com um só: `cycles == []`.
3. Três fechamentos completos: dois ciclos, do mais antigo ao mais novo; o mais novo tem `is_last_cycle`.
4. Dez ciclos fechados: só os 8 mais novos, e a barra mais antiga tem a variação sobre o nono.
5. `value` é igual ao `total` de `GET /stock-count/cmv/cycles/{id}` de cada ciclo.
6. Variação: `120` sobre `100` dá `+20.0` e `up`; base zero dá `difference` em R$ e `change_percent` nulo.
7. Fechamento incompleto no meio: os dois ciclos que o tocam não aparecem; a barra seguinte a ele vem com `variation` nula e `not_adjacent`; o ciclo mais antigo da empresa vem com `first_cycle`.
8. Ciclo com uma revisão: `revision.at`, `reason` e `count == 1`, e `cycle.revised_at` igual; sem revisão, `None`.
9. Estorno datado depois do fechamento: o ciclo original não muda de valor e ganha o selo.
10. Ciclo com Real negativo: vem com o valor negativo e `variation` coerente (base com sinal, `abs(previous)`).
11. `cycle.from_at` e `to_at` são o corte mais 1 µs; `cycle.execution_id` é o do fechamento final.
12. Empresa B com fechamentos não aparece.
13. O número de consultas não cresce com o número de ciclos (as duas de `load_cycles`), e a rota não escreve.

## 11. Perguntas

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | A situação deixava a Dashboard 13 em aberto: reescrever ou substituir pela 14 | **Reescrever** (decidido aqui, D1): a 13 fica como a rota da seção e a 14 como a tela. Confirmar |

> **Perguntas decididas em 2026-12-07:** o usuário aceitou as recomendações da tabela acima; elas valem como decisões 125 a 136 do acordo (§O).
