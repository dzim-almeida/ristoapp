# Roteiro de implementação — Painel inicial do administrador (`dashboard`)

_Criado em 2026-12-05; **reescrito em 2026-12-07** pelo ciclo fechado (ADR-003), pelas 15 specs reescritas e pelos frames finais (D1, D2, S1 a S7, R1 e R2). Implementação com a skill `series`: uma sessão de backend e uma de frontend, em paralelo, com gate (opção A, escolhida pelo usuário em 2026-12-05)._

Este roteiro diz **em que ordem** implementar a série, **qual módulo** cada passo ativa na skill `doc`, **o que o frontend espera do backend** e **o que conferir** antes do próximo passo. O que fazer está nas specs; aqui estão a ordem, as dependências e os pontos de atenção.

> Caminhos com `@/` são relativos a `.agent/`, como no `AGENT.md`.

> **Atalhos adiados (decisão 137, 2026-12-07):** a primeira entrega **não leva links** para outras telas (nem "Ver … ›", nem células e barras clicáveis, nem os avisos da faixa como link). As telas de destino e o passo dos atalhos ficam por último (§3.3). Por isso Inventory 46, Transactions 22, Production 25 e Stock-Count 34 **saem do caminho** dos passos B e F abaixo.

---

## 1. Como usar

1. Siga o `AGENT.md` §3.1 e a skill `doc` para **cada** spec. Uma spec ativa por vez, **por branch**.
2. A série cruza **sete módulos** (`dashboard`, `inventory`, `stock-count`, `sales`, `production`, `tech-spec` e `nav`). A coluna "Módulo" da §3 é o que a skill `doc` usa no passo 1.
3. Ao retomar numa sessão nova, abra este arquivo, veja o primeiro passo da sua tabela que ainda não está em `completed/` e siga dali.
4. **Branches** (opção A da skill `series`): o backend trabalha na `feat/dashboard`; o frontend na `feat/dashboard-front` (já existe na origin; confirme a ponta e refaça o merge da `feat/dashboard` antes do primeiro passo). O frontend faz merge da `origin/feat/dashboard` antes de cada passo dependente (gate da §4). No fim, a coordenadora integra a `feat/dashboard-front` na `feat/dashboard`.
5. **O código de 05/12 não é referência.** A implementação anterior (período por dias, dia declarado, posição por instante) foi escrita sobre o contrato antigo; cada passo **reescreve** o que a spec manda e remove o que ela diz que sai (decisão 100). Confira `git log` antes de assumir que um arquivo está "pronto".

### 1.1. Leitura obrigatória antes do primeiro passo

| Arquivo | Por quê |
|---------|---------|
| [`@/docs/dashboard/ACORDO.md`](../../docs/dashboard/ACORDO.md) | Decisões 79 a 137 (§M, §N e §O) valem sobre as anteriores; fatos, mapa dos campos, rotas e erros |
| [`@/docs/dashboard/SITUACAO-2026-12-07.md`](../../docs/dashboard/SITUACAO-2026-12-07.md) | O estado depois da ADR-003: o que mudou, os frames e as pendências |
| `@/docs/stock-count/adr/ADR-003-*` (na CAL) | O ciclo fechado: CMV = saldo inicial + entradas − saldo final; sem selo, estimativa nem teórico |
| [`@/docs/dashboard/figma/LINKS.md`](../../docs/dashboard/figma/LINKS.md) | Links dos frames; os finais estão na página "Painel • Versão final (07-12-2026)" do arquivo `uQ1EIUdvEy6pG1Uu570cXb` (ler pelo Figma MCP) |
| `SUMMARY.md` e `CHANGELOG.md` recentes de `inventory`, `stock-count`, `sales`, `tech-spec` e `production` | O que cada contrato novo estende |
| [`@/docs/_shared/learn/README.md`](../../docs/_shared/learn/README.md) | Ambiente (Docker e Postgres local, painel do navegador, Vite no contêiner) |

### 1.2. Conflitos e bloqueios conhecidos

- **Nenhuma ADR nova e nenhuma dependência nova.** Gráficos em SVG próprio, sem biblioteca (decisão 51). Pacote novo: pare e pergunte (`AGENT.md` §6.2).
- **Merge da `feat/count-and-label` de 06/12 (decisões 76 e 101).** A renumeração dos outros módulos (mapa da decisão 91) já está nos arquivos das specs; confira, no merge, os números nos comentários do código antes de implementar.
- **Alembic com duas pontas** (`7ae5f156f43e`, de 05/12, e `92cabb983d32`, da CAL). A Inventory 45 P1 decide o que fazer com a coluna `unit_cost`; confirme a cabeça com `uv run alembic heads` antes de qualquer migração. Nenhuma migração aplicada é editada (`AGENT.md` §6.3), e o `downgrade` só com a confirmação do usuário (§6.2).
- **"Zerados" só com mínimo** (decisão 77): `below_minimum_out_of_stock`, em Dashboard 03, 06, 09, 12 e 15.
- **Sem faturamento e sem teórico** (decisões 81, 82 e 114): `SALES_COMPARISON_ENABLED = False`; nenhuma tela, rota ou teste compara o CMV com vendas.
- **Sem filtro de período** (decisões 120 e 121): o painel não escreve na URL; o filtro de ciclo é local de cada card.
- **Telas sem frame** (P24 do acordo): "Saldos iniciais" na conta do CMV, CMV negativo, selo "revisado em" dentro do card do CMV e o texto "ciclo anterior incompleto" seguem os `Base*` e a spec, conferidos em 768 e 390 px; ajuste visual é divergência intencional registrada, nunca "melhoria".
- **Tokens:** valem os da UI-01 (`primary` `#DC2626`), não os do preview; o vermelho `#B91C1C` só nos gráficos e no valor do CMV (decisão 62; Dashboard 08 §7.7).
- **Figma MCP:** pode pedir autorização (`/mcp`). Sem ele, implemente pela spec, marque a verificação visual como "não verificada: sem acesso ao Figma" e avise a coordenadora.
- **Fronteiras:** o `dashboard` lê os outros módulos só pelo `public.py` (o `tests/test_architecture.py` falha na violação). `backend/src/main.py` (router e `NO_STORE_PREFIXES`) está nos "Arquivos afetados" da Dashboard 01. Fora dessas listas, código de produção de outro módulo, de `core` ou de `shared` é divergência: pare e pergunte.
- **Entrega:** o PR da `feat/dashboard` para a `develop` leva também a contagem e a etiqueta, se a `feat/count-and-label` não entrar antes (decisão 76). Só quando o usuário pedir.

---

## 2. Visão geral

```mermaid
flowchart LR
  subgraph Backend [feat/dashboard]
    SC33[B1 Stock-Count 33] --> D01[B4 Dashboard 01]
    SC33 --> S22[B3 Sales 22]
    I45[B2 Inventory 45]
    D01 & I45 --> D02[B5 Dashboard 02] --> D13[B6 Dashboard 13]
    D01 --> D03[B7 Dashboard 03]
    D01 & S22 --> D04[B8 Dashboard 04]
    D01 --> D05[B9 Dashboard 05]
    D01 --> D06[B10 Dashboard 06]
  end
  subgraph Frontend [feat/dashboard-front]
    N03[F1 NAV 03] --> D07[F2 Dashboard 07] --> D08[F3 Dashboard 08] --> D14[F4 Dashboard 14]
    D07 --> D09[F5 Dashboard 09]
    D07 --> D10[F6 Dashboard 10]
    D07 --> D11[F7 Dashboard 11]
    D07 --> D12[F8 Dashboard 12]
    D09 & D12 --> D15[F9 Dashboard 15]
    D15 --> AT[F10 Atalhos]
  end
  D01 -.-> D07
  D02 -.-> D08
  D13 -.-> D14
  D03 -.-> D09
  D04 -.-> D10
  D05 -.-> D11
  D06 -.-> D12
```

Seta pontilhada: o gate (§4). Já concluídas e sem passo aqui: Inventory 43 (leituras de hoje), Production 24 (rendimento), Tech-spec 20 (CMV unitário) e Inventory 47 (filtros do Estoque); as três primeiras são só consumidas pelas rotas.

---

## 3. Passos

### 3.1. Backend (`feat/dashboard`)

| # | Spec | Módulo (skill `doc`) | Depende de | Destrava no frontend | Skills |
|---|------|----------------------|------------|----------------------|--------|
| B1 | [Stock-Count 33](../stock-count/completed/SPEC-33-DASHBOARD-CYCLES-CONTRACT-STOCK-COUNT.md) — contrato público da contagem por ciclo fechado | `stock-count` | merge da CAL de 06/12 | — | `tdd` |
| B2 | [Inventory 45](../inventory/completed/SPEC-45-LOSSES-BY-CAUSE-INVENTORY.md) — perdas por causa de um ciclo | `inventory` | merge da CAL | — | `tdd`, `migration` (só se a P1 pedir) |
| B3 | [Sales 22](../sales/completed/SPEC-22-DASHBOARD-CONTRACT-SALES.md) — contrato de vendas (ranking pela janela do ciclo) | `sales` | B1 | — | `tdd` |
| B4 | [Dashboard 01](./completed/SPEC-01-MODULE-CYCLE-CONTEXT-DASHBOARD.md) — módulo, ciclos e `GET /dashboard/context` | `dashboard` | B1 | F2 | `tdd` |
| B5 | [Dashboard 02](./completed/SPEC-02-FINANCIAL-DASHBOARD.md) — `GET /dashboard/financial` | `dashboard` | B1, B2, B4 | F3 | `tdd` |
| B6 | [Dashboard 13](./completed/SPEC-13-COUNT-HISTORY-DASHBOARD.md) — `GET /dashboard/count-history` | `dashboard` | B4, B5 | F4 | `tdd` |
| B7 | [Dashboard 03](./completed/SPEC-03-STOCK-DASHBOARD.md) — `GET /dashboard/stock` | `dashboard` | B1, B4 | F5 | `tdd` |
| B8 | [Dashboard 04](./completed/SPEC-04-SALES-MENU-DASHBOARD.md) — `GET /dashboard/sales-menu` | `dashboard` | B1, B3, B4 | F6 | `tdd` |
| B9 | [Dashboard 05](./completed/SPEC-05-PRODUCTION-COUNT-DASHBOARD.md) — `GET /dashboard/production-count` | `dashboard` | B1, B4 | F7 | `tdd` |
| B10 | [Dashboard 06](./completed/SPEC-06-PURCHASES-PENDING-DASHBOARD.md) — `GET /dashboard/purchases-pending` | `dashboard` | B1, B4 | F8 | `tdd` |

**Pontos de atenção do backend**

- **B1:** `stock_count/public.py` está vazio na CAL: a spec o preenche (`get_recent_cycles`, `get_closings`, `CycleSummary`, `sales_window_of`, `get_count_pendings`). Remova o contrato de 05/12 (`recent_validated_executions`, `RECENT_COUNTS_MAX`, `closing_day.py` se nada mais o usar). **Pronto quando:** os 16 casos da spec passam e o `tests/test_architecture.py` aceita o novo `STOCK_COUNT_PUBLIC_API`.
- **B2:** as perdas antigas (sem linha no livro) ficam "sem valor" e fora do total (decisão 104); o total é igual a `CyclePartsOut.losses` da mesma janela. Resolva a P1 (a coluna `unit_cost` e a migração `7ae5f156f43e`) com o usuário antes de qualquer `alembic`.
- **B4:** primeiro arquivo do módulo novo: README da pasta `backend/src/modules/dashboard` (`AGENT.md` §5), linha no `CODEMAP.md`, `NO_STORE_PREFIXES` e o `tests/test_architecture.py` passando sem edição. Sai tudo do período por dias (`period.py`, `instants.py`).
- **B5 a B10:** cada rota falha sozinha e responde `200` com o estado vazio e o motivo (decisão 37); `403 FORBIDDEN_ROLE` para estoquista e cozinheiro; `404 DASHBOARD_CYCLE_NOT_FOUND` (decisão 124) onde há `cycle`. O `from_at` e o `to_at` do ciclo têm +1 µs calculado no backend.
- **B8:** o ranking segue o dia (corte no meio do dia, P1 da Dashboard 04); `uses_sales` falso não gera `performance`.

### 3.2. Frontend (`feat/dashboard-front`)

| # | Spec | Módulo (skill `doc`) | Espera do backend (gate) | Depende no frontend | Skills |
|---|------|----------------------|--------------------------|---------------------|--------|
| F1 | [NAV 03](../nav/completed/SPEC-03-ADMIN-HOME-NAV.md) — Painel só do admin, página inicial por papel | `nav` | nada | — | `tdd` |
| F2 | [Dashboard 07](./completed/SPEC-07-FRONT-FOUNDATION-DASHBOARD.md) — base, cabeçalho, invólucro e estados | `dashboard` | B4 | F1 | `tdd`, `design` |
| F3 | [Dashboard 08](./completed/SPEC-08-FRONT-FINANCIAL-DASHBOARD.md) — visão financeira | `dashboard` | B5 | F2 | `tdd`, `design` |
| F4 | [Dashboard 14](./completed/SPEC-14-FRONT-COUNT-HISTORY-DASHBOARD.md) — evolução por contagem | `dashboard` | B6 | F3 | `tdd`, `design` |
| F5 | [Dashboard 09](./completed/SPEC-09-FRONT-STOCK-DASHBOARD.md) — valor e saúde do estoque | `dashboard` | B7 | F2 | `tdd`, `design` |
| F6 | [Dashboard 10](./completed/SPEC-10-FRONT-SALES-MENU-DASHBOARD.md) — vendas e cardápio | `dashboard` | B8 | F2, F3 (cores dos gráficos) | `tdd`, `design` |
| F7 | [Dashboard 11](./completed/SPEC-11-FRONT-PRODUCTION-COUNT-DASHBOARD.md) — produção e contagens | `dashboard` | B9 | F2 | `tdd`, `design` |
| F8 | [Dashboard 12](./completed/SPEC-12-FRONT-PURCHASES-PENDING-DASHBOARD.md) — compras e pendências | `dashboard` | B10 | F2, F3 (`CycleSelect`) | `tdd`, `design` |
| F9 | [Dashboard 15](./completed/SPEC-15-FRONT-ALERT-STRIP-DASHBOARD.md) — faixa "Pede ação hoje" | `dashboard` | — (dados de B7 e B10, já mergeados) | F5, F8 | `tdd`, `design` |

Se o gate do próximo passo não estiver liberado, o frontend pode pular para outro passo liberado da tabela (respeitando "Depende no frontend") em vez de terminar o turno.

**Pontos de atenção do frontend**

- **F1:** o estoquista abre no Estoque e o cozinheiro em Produções; a rota do painel ganha `roles: ['admin']` (já existe a guarda; confirme os testes de navegação das outras features).
- **F2:** troca o placeholder `features/dashboard`; atualize o README da feature (`AGENT.md` §5) e a nota de feature provisória no `CODEMAP.md`. Defina o `useDashboardSection` com `keepPrevious` e a regra de esqueleto por card **uma vez**: as Dashboard 08, 10 e 12 dependem dela.
- **F3:** cria o `CycleSelect` e os tokens de cor; o `CycleSelect` e a regra de esqueleto por card são reaproveitados pela F8.
- **F2 a F9, sem link (decisão 137):** nenhuma tela cria `DESTINATIONS`, `<a>` ou `router-link` para outra feature; os cards mostram os mesmos números e textos, e os casos de teste de atalho ficam para a F10. O botão "Ir para {Estoque|Produções}" do acesso negado (Dashboard 07 §7.6) **fica**, porque é navegação do próprio painel.
- **F2 a F9:** a cada tela, verificação visual pela skill `design` §3 com o relatório "Fidelidade — Tela", contra o frame final do Figma (D1 e os estados S1 a S7, R1 e R2).

### 3.3. Passo final: atalhos (adiados, decisão 137)

Só depois da F9 e da verificação da §5, e **só quando o usuário pedir**. Vem em duas partes:

| # | O quê | Spec | Observação |
|---|-------|------|------------|
| A1 | As telas de destino: Movimentações pela data do fato e o chip "Período do painel" (Inventory 46 e [Transactions 22](../transactions/SPEC-22-FRONT-DASHBOARD-PERIOD-TRANSACTIONS.md)); Produções por conclusão e rendimento e Lotes "2 a 3 dias" ([Production 25](../production/SPEC-25-FRONT-DASHBOARD-FILTERS-PRODUCTION.md)); o ajuste do relatório da contagem (Stock-Count 34, a escrever); a situação `vencidos-e-a-vencer` de Lotes (spec curta de backend no `inventory`, P25 do acordo) | já escritas, menos as duas últimas | Inventory 47 (filtros do Estoque) já está concluída |
| A2 | A passada dos atalhos nas telas: `DESTINATIONS` e os links das Dashboard 08 a 12, o clique das barras da 14 e os avisos da 15 | uma spec nova ("Dashboard 16 — Atalhos"), a escrever quando for a hora | Os contratos dos destinos já estão nas §6 e §7.6 das specs, na seção marcada "Atalhos adiados" |

---

## 4. Gate do frontend

Antes de cada passo com "Espera do backend":

1. `git fetch origin feat/dashboard`;
2. confirme que o arquivo da spec de backend está em `completed/` no `origin` (`git ls-tree -r --name-only origin/feat/dashboard -- .agent/specs/dashboard/completed/`);
3. só então `git merge --no-edit origin/feat/dashboard`, resolvendo conflitos de docs **preservando as duas partes**;
4. leia o contrato real no código mergeado; se divergir da spec de frontend, **pare e pergunte**.

O backend avisa por mensagem a cada spec da coluna "Destrava no frontend", **depois do push**: `<Spec NN> concluída; commit <hash> em origin/feat/dashboard`. A mensagem só acorda a sessão; a fonte da verdade é o gate.

---

## 5. Verificação final ponta a ponta

Depois da integração das duas branches, com a skill `verify` (de preferência numa sessão dedicada) e as suítes completas dos dois lados uma vez. Base: uma empresa com pelo menos 9 fechamentos completos, em semanas, para ter 8 ciclos.

| # | Fluxo | Resultado esperado |
|---|-------|--------------------|
| V1 | Admin abre o painel com 9 fechamentos completos | Frame D1: cabeçalho "Últimos 8 ciclos", quatro cards no último ciclo com variação "vs. ciclo anterior", CMV com a conta que fecha, perdas por causa, evolução com 8 barras |
| V2 | Trocar o ciclo do card "CMV do período" e o de "Perdas por causa" | Só o card trocado vai a esqueleto e mostra o ciclo novo; os outros cards ficam no último ciclo; a nota "Escolher outro ciclo muda só este card…" aparece |
| V3 | Ciclo revisado (estorno datado depois do fechamento) | "revisado em {dd/mm}" no menu, no card do CMV e na barra da evolução; o ciclo original não muda de valor |
| V4 | Três ciclos (S1) | Pílula "Últimos 3 ciclos"; 5 slots vazios tracejados na evolução, primeira barra "sem comparação" |
| V5 | Nenhum ciclo (S2) | Cartão "Ainda não há ciclo fechado" no lugar dos cards e da financeira; evolução vazia; estoque de hoje presente |
| V6 | Fechamento incompleto mais novo (S3) | CMV do topo com "Faltam 12 insumos no fechamento"; faixa com "Fechamento incompleto"; pendências com o aviso; compras e perdas continuam no último ciclo completo |
| V7 | Uma seção falha (S5) | Só ela mostra "Tentar novamente"; a financeira com erro esconde os quatro cards; a faixa avisa "Não foi possível ver todos os avisos." |
| V8 | Empresa que nunca lançou venda | Seção "CARDÁPIO" em linha inteira, sem "Desempenho de vendas" e **sem convite** |
| V9 | Vendas parciais, sem vendas e ciclo sem janela | Cobertura parcial com o aviso; "Nenhuma venda lançada neste ciclo"; "Sem dia de venda neste ciclo" |
| V10 | Estoquista e cozinheiro (S6) | Não veem o Painel; abrem no Estoque e em Produções; com a página aberta e o papel trocado, a tela "Você não tem acesso ao painel" com o botão certo; a API responde `403 FORBIDDEN_ROLE` |
| V11 | Tablet (768 px, R1) e celular (390 px, R2) | Cards 2 × 2; seções em coluna única; conta do CMV em lista no celular; evolução com 4 barras e detalhe ao tocar; faixa em lista |
| V12 | Conferência de números | O CMV de cada barra é o `total` de `GET /stock-count/cmv/cycles/{id}`; "Compras recebidas" é igual ao total das maiores compras do mesmo ciclo; perdas por causa somam o total; nenhuma tela escreve na URL |

Os atalhos (cada link abrindo a mesma população do contador) são verificados **no passo A2**, não aqui.

---

## 6. Branches e entrega

- Backend: `feat/dashboard` (um commit por spec, push autorizado pelo usuário). Frontend: `feat/dashboard-front` (idem). Nunca `main`, `develop`, force push, `--no-verify` nem PR.
- Fechamento pela skill `series` (`sessoes-paralelas.md` §9): integrar, suítes completas, revisão do diff da série, verificação da §5, docs (SUMMARY, CHANGELOG, `AGENT.md` §1, `CODEMAP.md`, `check_harness.py`) e **um único PR** para a `develop`, quando o usuário pedir. Os atalhos (§3.3) podem entrar no mesmo PR ou num seguinte, como o usuário decidir.
