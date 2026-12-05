# Roteiro de implementação — Painel inicial do administrador (`dashboard`)

_Criado em 2026-12-05, depois do aceite das 30 specs e do merge da `feat/count-and-label` na `feat/dashboard` (decisão 76). Implementação com a skill `series`: uma sessão de backend e uma de frontend, em paralelo, com gate (opção A, escolhida pelo usuário em 2026-12-05)._

Este roteiro diz **em que ordem** implementar a série, **qual módulo** cada passo ativa na skill `doc`, **o que o frontend espera do backend** e **o que conferir** antes do próximo passo. O que fazer está nas specs; aqui estão a ordem, as dependências e os pontos de atenção.

> Caminhos com `@/` são relativos a `.agent/`, como no `AGENT.md`.

---

## 1. Como usar

1. Siga o `AGENT.md` §3.1 e a skill `doc` para **cada** spec. Uma spec ativa por vez, **por branch**.
2. A série cruza **sete módulos** (`dashboard`, `inventory`, `stock-count`, `sales`, `tech-spec`, `production`, `transactions` e `nav`). A coluna "Módulo" da §3 é o que a skill `doc` usa no passo 1.
3. Ao retomar numa sessão nova, abra este arquivo, veja o primeiro passo da sua tabela que ainda não está em `completed/` e siga dali.
4. **Branches** (opção A da skill `series`): o backend trabalha na `feat/dashboard`; o frontend na `feat/dashboard-front`, criada a partir da `feat/dashboard`. O frontend faz merge da `origin/feat/dashboard` antes de cada passo dependente (gate da §4). No fim, a coordenadora integra a `feat/dashboard-front` na `feat/dashboard`.

### 1.1. Leitura obrigatória antes do primeiro passo

| Arquivo | Por quê |
|---------|---------|
| [`@/docs/dashboard/ACORDO.md`](../../docs/dashboard/ACORDO.md) | Decisões 1 a 78, fatos F1 a F28, mapa dos campos, rotas e erros |
| [`@/docs/dashboard/figma/LINKS.md`](../../docs/dashboard/figma/LINKS.md) | Frames aprovados (P1, P2, E1 a E4, GH1, GH2, GA, GI3), divergências de tokens e o que não tem frame |
| [`@/docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md`](../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) e [`VERIFICACAO-CONTAGEM-E-ETIQUETA.md`](../../docs/stock-count/VERIFICACAO-CONTAGEM-E-ETIQUETA.md) | A contagem e a etiqueta, que o painel lê, e as correções de 2026-12-04 (F12, F13, F18) já mergeadas |
| `SUMMARY.md` e `CHANGELOG.md` recentes de `inventory`, `stock-count`, `sales`, `tech-spec`, `production` e `transactions` | O que cada contrato novo estende |
| [`@/docs/_shared/learn/README.md`](../../docs/_shared/learn/README.md) | Ambiente (Docker e Postgres local, painel do navegador, Vite no contêiner) |

### 1.2. Conflitos e bloqueios conhecidos

- **Nenhuma ADR e nenhuma dependência nova.** Gráficos em SVG próprio, sem biblioteca (decisão 51). Se um passo achar que precisa de pacote novo, pare e pergunte (`AGENT.md` §6.2).
- **Duas migrações:** Inventory 39 (custo da perda declarada) e Stock-Count 31 (dia que a contagem fecha), as duas na sessão de backend, nessa ordem. Confirme a cabeça com `uv run alembic heads` antes da primeira; a Stock-Count 22 já trouxe uma migração na `feat/count-and-label`. Nenhuma migração aplicada é editada (`AGENT.md` §6.3).
- **"Zerados" só com mínimo** (decisão 77, F12): a Inventory 37 cria `below_minimum_out_of_stock`, e o painel e a faixa usam esse filtro (Inventory 37 Revisão 2, Dashboard 03 Revisão 1, Dashboard 09 Revisão 3, Dashboard 15 Revisão 1, Inventory 41 Revisão 1).
- **Telas sem frame** (decisão 78): carregando, erro, acesso negado, tablet, celular e o período no envio e na validação da contagem seguem os `Base*` e os estados da UI-01, conferidos em 768 e 390 px; ajuste visual é divergência intencional registrada, nunca "melhoria".
- **Tokens:** valem os da UI-01 (Plus Jakarta Sans, `primary` `#DC2626`), não os do preview; o vermelho `#B91C1C` só nos gráficos (decisão 62).
- **Figma MCP:** pode pedir autorização (`/mcp`). Sem ele, implemente pela spec, marque a verificação visual como "não verificada: sem acesso ao Figma" e avise a coordenadora.
- **Fronteiras:** o `dashboard` lê os outros módulos só pelo `public.py` (o `tests/test_architecture.py` falha na violação). `backend/src/main.py` (router e `NO_STORE_PREFIXES`) está nos "Arquivos afetados" da Dashboard 01. Fora dessas listas, código de produção de outro módulo, de `core` ou de `shared` é divergência: pare e pergunte.
- **Ordem do frontend diferente da §5 do acordo:** as specs de frontend de outros módulos (Inventory 41, Transactions 21, Stock-Count 32, Production 23) vêm antes da base do painel, porque dependem só de specs de backend que saem cedo. As colunas "Depende de" do acordo continuam valendo; a Inventory 41 vem **antes** da Dashboard 09, como diz o cabeçalho dela ("Bloqueia Dashboard 09 e 12").
- **Entrega:** o PR da `feat/dashboard` para a `develop` leva também a contagem e a etiqueta, se a `feat/count-and-label` não entrar antes (decisão 76). Só quando o usuário pedir.

---

## 2. Visão geral

```mermaid
flowchart LR
  subgraph Backend [feat/dashboard]
    I37[B1 Inventory 37] --> I38[B2 Inventory 38] --> I39[B3 Inventory 39] --> I40[B4 Inventory 40]
    SC31[B5 Stock-Count 31] --> SC29[B6 Stock-Count 29]
    S22[B7 Sales 22]
    T20[B8 Tech-spec 20]
    P22[B9 Production 22]
    SC29 & S22 --> D01[B10 Dashboard 01]
    I39 & D01 --> D02[B11 Dashboard 02] --> D13[B12 Dashboard 13]
    I37 & D01 --> D03[B13 Dashboard 03]
    T20 & D01 --> D04[B14 Dashboard 04]
    P22 & D01 --> D05[B15 Dashboard 05]
    I38 & D01 --> D06[B16 Dashboard 06]
  end
  subgraph Frontend [feat/dashboard-front]
    N03[F1 NAV 03]
    SC30[F2 Stock-Count 30]
    I41[F3 Inventory 41]
    TX21[F4 Transactions 21]
    SC32[F5 Stock-Count 32]
    P23[F6 Production 23]
    N03 --> D07[F7 Dashboard 07] --> D08[F8 Dashboard 08] --> D14[F9 Dashboard 14]
    D07 --> D09[F10 Dashboard 09]
    D07 --> D10[F11 Dashboard 10]
    D07 --> D11[F12 Dashboard 11]
    D07 --> D12[F13 Dashboard 12]
    D09 & D12 --> D15[F14 Dashboard 15]
  end
  I37 -.-> I41
  I40 -.-> TX21
  SC31 -.-> SC32
  P22 -.-> P23
  D01 -.-> D07
  D02 -.-> D08
  D13 -.-> D14
  D03 -.-> D09
  I41 --> D09
  D04 -.-> D10
  D05 -.-> D11
  D06 -.-> D12
```

Seta pontilhada: o gate (§4). A Stock-Count 31 não depende das Inventory e pode andar a qualquer momento antes da 29; fica depois da Inventory 40 só para as duas migrações saírem em ordem.

---

## 3. Passos

### 3.1. Backend (`feat/dashboard`)

| # | Spec | Módulo (skill `doc`) | Depende de | Destrava no frontend | Skills |
|---|------|----------------------|------------|----------------------|--------|
| B1 | Inventory 37 — leituras de hoje e filtros novos | `inventory` | — | F3 | `tdd` |
| B2 | Inventory 38 — posição valorizada numa data | `inventory` | B1 | — | `tdd` |
| B3 | Inventory 39 — custo gravado na perda declarada | `inventory` | B2 | — | `tdd`, `migration` |
| B4 | Inventory 40 — Movimentações pela data do fato | `inventory` | B3 | F4 | `tdd` |
| B5 | Stock-Count 31 — o dia que a contagem fecha | `stock-count` | — | F5 | `tdd`, `migration` |
| B6 | Stock-Count 29 — contrato público da contagem | `stock-count` | B5 | — | `tdd` |
| B7 | Sales 22 — contrato de vendas | `sales` | — | — | `tdd` |
| B8 | Tech-spec 20 — contrato do CMV unitário | `tech-spec` | — | — | `tdd` |
| B9 | Production 22 — rendimento por período e filtros | `production` | — | F6 | `tdd` |
| B10 | Dashboard 01 — módulo, período e `GET /dashboard/context` | `dashboard` | B6, B7 | F7 | `tdd` |
| B11 | Dashboard 02 — `GET /dashboard/financial` | `dashboard` | B3, B6, B7, B10 | F8 | `tdd` |
| B12 | Dashboard 13 — `GET /dashboard/count-history` | `dashboard` | B6, B7, B11 | F9 | `tdd` |
| B13 | Dashboard 03 — `GET /dashboard/stock` | `dashboard` | B1, B10 | F10 | `tdd` |
| B14 | Dashboard 04 — `GET /dashboard/sales-menu` | `dashboard` | B7, B8, B10 | F11 | `tdd` |
| B15 | Dashboard 05 — `GET /dashboard/production-count` | `dashboard` | B6, B9, B10 | F12 | `tdd` |
| B16 | Dashboard 06 — `GET /dashboard/purchases-pending` | `dashboard` | B1, B2, B6, B7, B10 | F13 | `tdd` |

**Pontos de atenção do backend**

- **B1:** a Revisão 2 (decisão 77) muda a invariante dos contadores; o `_severity_case` extraído de `list_items` serve aos dois. **Pronto quando:** os casos da spec e o 24b passam e `below_minimum` = `below_minimum_out_of_stock` ∪ `below_minimum_with_balance`.
- **B3:** as perdas já gravadas recebem o custo do momento da gravação, tirado do livro (decisão 36). Teste a migração em banco local (o `downgrade` só com a confirmação do usuário, `AGENT.md` §6.2). **Pronto quando:** a aba de perdas e o card leem o mesmo valor gravado.
- **B4:** a F13 (2026-12-04) já ordena a lista pela data mostrada; a Inventory 40 muda o **filtro** do período, não a ordem. Confira que a F18 (um estorno por documento no card) continua passando.
- **B5:** "sem inferência" (decisão 67): nenhum dia vem marcado no envio. Contagem enviada antes da migração vale o dia operacional do corte.
- **B10:** primeiro arquivo do módulo novo: README da pasta `backend/src/modules/dashboard` (`AGENT.md` §5), linha no `CODEMAP.md` e o `tests/test_architecture.py` passando sem edição.
- **B11 a B16:** cada rota falha sozinha e responde `200` com o estado vazio e o motivo (acordo §4); `403 FORBIDDEN_ROLE` para estoquista e cozinheiro; `DASHBOARD_PERIOD_INVALID` só nas rotas com período.

### 3.2. Frontend (`feat/dashboard-front`)

| # | Spec | Módulo (skill `doc`) | Espera do backend (gate) | Depende no frontend | Skills |
|---|------|----------------------|--------------------------|---------------------|--------|
| F1 | NAV 03 — Painel só do admin, página inicial por papel | `nav` | nada | — | `tdd` |
| F2 | Stock-Count 30 — "Não explicado" só com as faltas | `stock-count` | nada | — | `tdd`, `design` |
| F3 | Inventory 41 — filtros novos do Estoque | `inventory` | B1 | — | `tdd`, `design` |
| F4 | Transactions 21 — Movimentações pela data do fato | `transactions` | B4 | — | `tdd`, `design` |
| F5 | Stock-Count 32 — período e escolha do dia da contagem | `stock-count` | B5 | — | `tdd`, `design` |
| F6 | Production 23 — filtros de Produções e Lotes | `production` | B9 | — | `tdd`, `design` |
| F7 | Dashboard 07 — base da feature, cabeçalho e seletor | `dashboard` | B10 | F1 | `tdd`, `design` |
| F8 | Dashboard 08 — visão financeira | `dashboard` | B11 | F7 | `tdd`, `design` |
| F9 | Dashboard 14 — evolução por contagem | `dashboard` | B12 | F8 | `tdd`, `design` |
| F10 | Dashboard 09 — estoque | `dashboard` | B13 | F3, F7 | `tdd`, `design` |
| F11 | Dashboard 10 — vendas e cardápio | `dashboard` | B14 | F7 | `tdd`, `design` |
| F12 | Dashboard 11 — produção e contagem | `dashboard` | B15 | F7 | `tdd`, `design` |
| F13 | Dashboard 12 — compras e pendências | `dashboard` | B16 | F7 | `tdd`, `design` |
| F14 | Dashboard 15 — faixa "Pede ação hoje" | `dashboard` | — (dados de B13 e B16, já mergeados) | F10, F13 | `tdd`, `design` |

Se o gate do próximo passo não estiver liberado, o frontend pode pular para outro passo liberado da tabela (respeitando "Depende no frontend") em vez de terminar o turno.

**Pontos de atenção do frontend**

- **F1:** o estoquista abre no Estoque e o cozinheiro em Produções; a rota do painel ganha `roles: ['admin']`. Confira os testes de navegação das outras features.
- **F2:** só o relatório da contagem muda (decisão 54); a tela "CMV por período" não muda (decisão 56).
- **F5:** sem frame (decisão 78): os dois dias aparecem com a data, nenhum marcado; o envio só sai com um marcado (decisão 67).
- **F7:** troca o placeholder `features/dashboard`; atualize o README da feature (`AGENT.md` §5) e a nota de feature provisória no `CODEMAP.md`.
- **F8 a F14:** a cada tela, verificação visual pela skill `design` §3 com o relatório "Fidelidade — Tela"; cada atalho abre a mesma população do contador (decisão 11).

---

## 4. Gate do frontend

Antes de cada passo com "Espera do backend":

1. `git fetch origin feat/dashboard`;
2. confirme que o arquivo da spec de backend está em `completed/` no `origin` (`git ls-tree -r --name-only origin/feat/dashboard -- .agent/specs/<módulo>/completed/`);
3. só então `git merge --no-edit origin/feat/dashboard`, resolvendo conflitos de docs **preservando as duas partes**;
4. leia o contrato real no código mergeado; se divergir da spec de frontend, **pare e pergunte**.

O backend avisa por mensagem a cada spec da coluna "Destrava no frontend", **depois do push**: `<Spec NN> concluída; commit <hash> em origin/feat/dashboard`. A mensagem só acorda a sessão; a fonte da verdade é o gate.

---

## 5. Verificação final ponta a ponta

Depois da integração das duas branches, com a skill `verify` (de preferência numa sessão dedicada) e as suítes completas dos dois lados uma vez:

| # | Fluxo | Resultado esperado |
|---|-------|--------------------|
| V1 | Admin abre o painel com dois cortes completos e vendas no intervalo | Período padrão "Último intervalo entre contagens", sem selo; quatro cards com comparação; Real × Teórico com a diferença |
| V2 | Vendas parciais no intervalo | Teórico "parcial" com os dias com venda; diferença sem aparecer, com o motivo e "Consultar vendas" |
| V3 | Empresa que nunca lançou venda | Sem blocos de venda; gráfico "CMV REAL"; card informativo de vendas; "Pendências" sem vendas atrasadas |
| V4 | Só a primeira contagem completa | Tela E2: "Aguardando contagem", estoque na posição da contagem, compras e perdas "Sem intervalo" |
| V5 | Período rateado e período estimado | Selo no cabeçalho e no CMV; estimado sem variação ("Sem comparação: estimado") |
| V6 | Evolução por contagem com um intervalo sem vendas e o trecho estimado | Até 8 intervalos; só o Real no intervalo sem vendas; Real estimado depois do último corte; clique abre o relatório da contagem |
| V7 | Contagem feita antes de abrir, com vendas semanais | O dia declarado no envio decide o intervalo e as vendas dele |
| V8 | Uma conferência parcial entre duas completas | A completa compara desde a completa anterior; a Confiabilidade usa a completa |
| V9 | Cada atalho do painel (zerados, com saldo, sem custo, vencidos, 24 h, 2 a 3 dias, compras, perdas, produções, relatório, pendências, faixa) | A tela de destino mostra a mesma população e o mesmo total do contador |
| V10 | Estoquista e cozinheiro | Não veem o Painel; abrem no Estoque e em Produções; a API responde `403 FORBIDDEN_ROLE` |
| V11 | Tablet (768 px) e celular (390 px) | Painel legível, evolução com 4 intervalos e toque no celular; estados de carregamento e erro pelos padrões do sistema |

---

## 6. Branches e entrega

- Backend: `feat/dashboard` (um commit por spec, push autorizado pelo usuário em 2026-12-05). Frontend: `feat/dashboard-front` (idem). Nunca `main`, `develop`, force push, `--no-verify` nem PR.
- Fechamento pela skill `series` (`sessoes-paralelas.md` §9): integrar, suítes completas, revisão do diff da série, verificação da §5, docs (SUMMARY, CHANGELOG, `AGENT.md` §1, `CODEMAP.md`, `check_harness.py`) e **um único PR** para a `develop`, quando o usuário pedir.
