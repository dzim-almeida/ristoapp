# Roteiro de implementação — Vendas e baixa de estoque (`sales`)

_Criado em 2026-11-18. **Proposta, aguardando a revisão do usuário.** As 23 specs foram escritas em 2026-11-18 (backlog), a pedido do usuário e sem conferência uma a uma; numeração e nomes de arquivo definitivos, em [`README.md`](./README.md). **Revisão (2026-11-18):** a Sales 13 passou a depender também da Sales 11 (altera a `NewPostingView`); a Sales 04 ganhou `GET /periods/check`; a Sales 07, `GET /shortfalls/summary`; o item de revenda só vale em unidades (`un`); o `BaseTable` e o `BaseAlert` ganham espaços na UI-14. Detalhes nas notas de revisão de cada spec._

Este roteiro diz ao agente **em que ordem** implementar a série, **qual módulo** cada passo ativa na skill `doc` e **o que conferir** antes de passar para o próximo. Ele não substitui as specs: o que fazer estará nelas; aqui estão só a ordem, as dependências e os pontos de atenção.

> Caminhos com `@/` são relativos a `.agent/`, como no `AGENT.md`.

---

## 1. Como usar

1. Siga o fluxo normal do `AGENT.md` §3 e da skill `doc` para **cada** spec.
2. A série atravessa **quatro módulos** (`transactions`, `inventory`, `sales`, `components`). Este roteiro diz qual é o módulo de cada passo; é ele que a skill `doc` usa no passo 1.
3. **Uma spec ativa por vez.** Não comece o próximo passo antes de concluir o atual.
4. Ao retomar numa sessão nova, abra este arquivo, veja o primeiro passo da §3 que ainda não está em `completed/` e siga dali.

### 1.1. Leitura obrigatória antes do passo 1

| Arquivo | Por quê |
|---------|---------|
| [`@/docs/sales/ACORDO.md`](../../docs/sales/ACORDO.md) | Decisões numeradas (1 a 36) citadas pelas specs, fatos do sistema e pendências |
| [`@/docs/sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md`](../../docs/sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md) | Estorno do lançamento inteiro, com senha, e divergência fora do livro |
| [`@/docs/sales/adr/ADR-002-IMPORTACAO-DE-ARQUIVO-NO-SERVIDOR.md`](../../docs/sales/adr/ADR-002-IMPORTACAO-DE-ARQUIVO-NO-SERVIDOR.md) | Upload multipart, arquivo não guardado, sem estado entre os passos |
| [`@/docs/sales/anexos/DOCUMENTO-DE-VISAO.md`](../../docs/sales/anexos/DOCUMENTO-DE-VISAO.md) | A fonte das regras de negócio |
| [`@/docs/production/SUMMARY.md`](../../docs/production/SUMMARY.md) e o [acordo da parte 3](../../docs/production/ACORDO-LOTES.md) | O padrão de contrato entre `inventory` e `production`, que o `sales` repete |

### 1.2. Conflitos e bloqueios conhecidos

- **ADR-001 e ADR-002 aceitas em 2026-11-19.** Aprovadas, proponha na mesma tarefa as atualizações de `@/rules/api-contract.md`, `@/rules/backend-architecture.md` §4, `AGENT.md` e `CODEMAP.md` (acordo §6.3). Não edite as regras em silêncio.
- **Dependência do Excel (acordo §6.1):** `openpyxl`, **confirmada pelo usuário em 2026-11-18**. Instale só no passo 8, depois do teste descartável no scratchpad (`uv add openpyxl` em `backend/`).
- **Telas sem Figma:** o usuário decidiu em 2026-11-18 que o agente **desenha as telas no Figma** (não em HTML), seguindo estritamente o padrão das telas existentes. Os frames, aprovados pelo usuário, ficam em `@/docs/sales/figma/LINKS.md` (as três rodadas aprovadas em 2026-11-18, no board principal). Aprovados, o bloqueio dos passos 16 a 21 e do 23 cai (skill `design`).
- **Decisões do usuário no frontend (2026-11-19):** (1) Inventory 25 D4: implementar o campo, o selo e o filtro de revenda com os componentes da spec e aprovar pelas capturas da tela pronta no fim da série, sem frame novo; (2) os textos e estados marcados "a aprovar" nas Sales 10 a 15 são usados como escritos e revistos no resumo final; (3) Sales 15: o contador da justificativa do estorno é "/ 400" (limite do backend), não o "/ 500" do frame.
- **Fora do escopo, divergência a perguntar:** qualquer código de produção fora da lista "Arquivos afetados" de cada spec (`AGENT.md` §7).

---

## 2. Visão geral

```mermaid
flowchart LR
  T16["1. Transactions 16<br/>tipo e origem"] --> T17["2. Transactions 17<br/>front Movimentações"]
  T16 --> I23["3. Inventory 23<br/>baixa parcial"]
  I23 --> T18["4. Transactions 18<br/>estorno do conjunto"]
  I24["5. Inventory 24<br/>is_resale"] --> I25["6. Inventory 25<br/>front is_resale"]
  I23 --> S01["7. Sales 01<br/>fundação"]
  S01 --> S02["8. Sales 02<br/>importação"]
  S02 --> S03["9. Sales 03<br/>pareamento"]
  I24 --> S03
  S01 --> S04["10. Sales 04<br/>manual e período"]
  S03 & S04 --> S05["11. Sales 05<br/>conferência"]
  S05 --> S06["12. Sales 06<br/>confirmação"]
  S06 --> S07["13. Sales 07<br/>divergências"]
  T18 & S06 --> S08["14. Sales 08<br/>estorno e histórico"]
  S06 --> S09["15. Sales 09<br/>estado e ritmo"]
  S09 --> S10["16. Sales 10 front<br/>menu, histórico, ritmo"]
  S10 --> S11["17. Sales 11 front<br/>envio"]
  S11 --> S12["18. Sales 12 front<br/>pareamento"]
  S10 --> S13["19. Sales 13 front<br/>manual"]
  S12 & S13 --> S14["20. Sales 14 front<br/>conferência e resultado"]
  S07 & S08 & S14 --> S15["21. Sales 15 front<br/>divergências e estorno"]
  UI14["22. UI-14<br/>aviso de saldo"] --> I26["23. Inventory 26<br/>aviso no estoque"]
  S09 --> I26
```

A ordem numerada respeita todas as setas. **O passo 2 precede qualquer confirmação em ambiente real**: sem ele, a primeira linha de venda quebra a lista de Movimentações (acordo, F13). O aviso de saldo (passos 22 e 23) fica por último, e pode ser adiado sem travar o núcleo (decisão 4).

---

## 3. Passos

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|---|------|----------------------|--------|------------|--------|
| 1 | Transactions 16 — tipo, origem e estorno de linha recusado | `transactions` | Backend | ADRs aprovadas | `tdd`, `migration` |
| 2 | Transactions 17 — Movimentações com "Consumo por venda" | `transactions` | Frontend | 1 | `tdd`, `design` |
| 3 | Inventory 23 — prévia e baixa parcial por venda | `inventory` | Backend | 1 | `tdd` |
| 4 | Transactions 18 — estorno do lançamento inteiro | `transactions` | Backend | 3 | `tdd` |
| 5 | Inventory 24 — `is_resale` | `inventory` | Backend | — | `tdd`, `migration` |
| 6 | Inventory 25 — `is_resale` no cadastro, detalhe e filtro | `inventory` | Frontend | 5 | `tdd`, `design` |
| 7 | Sales 01 — fundação | `sales` | Backend | 3 | `tdd`, `migration` |
| 8 | Sales 02 — importação de CSV e `.xlsx` | `sales` | Backend | 7, dependência confirmada | `tdd` |
| 9 | Sales 03 — pareamento, sugestões e cobertura | `sales` | Backend | 5, 8 | `tdd` |
| 10 | Sales 04 — registro manual e período | `sales` | Backend | 5, 7 | `tdd` |
| 11 | Sales 05 — conferência | `sales` | Backend | 9, 10 | `tdd` |
| 12 | Sales 06 — confirmação | `sales` | Backend | 11 | `tdd`, `migration` |
| 13 | Sales 07 — divergências e resolução | `sales` | Backend | 12 | `tdd` |
| 14 | Sales 08 — estorno e histórico | `sales` | Backend | 4, 12 | `tdd` |
| 15 | Sales 09 — estado das vendas e ritmo | `sales` | Backend | 12 | `tdd`, `migration` |
| 16 | Sales 10 — menu, rotas, histórico e ritmo | `sales` | Frontend | 14, 15, 2 | `tdd`, `design` |
| 17 | Sales 11 — envio e período | `sales` | Frontend | 8, 16 | `tdd`, `design` |
| 18 | Sales 12 — pareamento | `sales` | Frontend | 9, 17 | `tdd`, `design` |
| 19 | Sales 13 — registro manual | `sales` | Frontend | 10, 16, 17 | `tdd`, `design` |
| 20 | Sales 14 — conferência e resultado | `sales` | Frontend | 11, 12, 18, 19 | `tdd`, `design` |
| 21 | Sales 15 — divergências e estorno | `sales` | Frontend | 13, 14, 20 | `tdd`, `design` |
| 22 | UI-14 — aviso de saldo desatualizado | `components` | Frontend | — | `tdd`, `design` |
| 23 | Inventory 26 — aviso na Visão Geral e no detalhe | `inventory` | Frontend | 15, 22 | `tdd`, `design` |

Todas terminam com a skill `code-review` e a §6 da skill `doc`. As specs de backend criam os arquivos de teste com nome único em toda a pasta `tests/` (aprendizado `_shared/learn/2026-10-07-pytest-unique-test-basenames.md`).

### 3.1. Transactions 16 — tipo, origem e estorno de linha (backend)

- **Migração primeiro** (skill `migration`). Valide `upgrade` e `downgrade -1` no banco local (aprendizados `_shared/learn/2026-10-08-host-alembic-uses-neon.md` e `2026-10-22-cloud-session-local-postgres-without-docker.md`). Os `CHECK` do livro passam a aceitar `sales`; reservas e lotes mantêm só `production`, por lista própria no model (decisão 5).
- Mensagem própria para o estorno de uma linha de venda (`SALE_MOVEMENT_NOT_REVERSIBLE`). `PRODUCTION_MOVEMENT_NOT_REVERSIBLE` continua igual.
- Atualizar o `MovementOut` e o filtro de origem. Os cards (`purchases_value`, `production_use_value`...) não mudam.
- **Pergunta antes de implementar:** confirmar as decisões 5 e 8 (lista própria nos `CHECK`; a linha de estorno do conjunto leva origem e referência).
- **Pronto quando:** os casos da spec passam, os testes existentes do livro e da produção continuam passando e `uv run alembic check` não acusa diferença.

### 3.2. Transactions 17 — Movimentações (frontend)

- O zod aceita `origin: 'production' | 'sales'`; `typeLabel` devolve "Consumo por venda"; o filtro de origem ganha a opção; o painel de detalhes explica que a linha só se desfaz pelo lançamento. Texto exato aprovado na spec.
- **Pronto quando:** os casos passam e uma fixture com linha de venda renderiza a lista inteira sem "resposta fora do contrato". Sem este passo, o 12 não pode rodar em ambiente real.

### 3.3. Inventory 23 — prévia e baixa parcial (backend)

- Cria `services/sales_ledger.py` com `preview_sale_consumption` e `post_sale_consumption`; **não altera `create_movement`**. A conta do que cabe (saldo − separado − vencido guardado) é reescrita ali, com um teste que a compara com a Saída manual nos mesmos cenários.
- Atenção: `CHECK quantity <> 0`. Insumo com cobertura zero **não gera linha**, só entra na divergência devolvida.
- Trava os insumos um por vez, em ordem de id (decisão 15); teste de concorrência real entre dois lançamentos no mesmo insumo.
- Arredondamento da decisão 16 (soma por insumo e uma só vez); `ONLY_EXPIRED` e `NO_STOCK` como motivos.
- Exporta no `public.py` só o que o `sales` usa; atualizar o `test_architecture`.
- **Pronto quando:** os casos passam, incluindo concorrência, semi-preparado com lote vencido, separado intocado e reserva ignorada.

### 3.4. Transactions 18 — estorno do conjunto (backend)

- `reverse_sale_posting`: uma linha `reversal` por linha original, mesmos lotes, `replay_average` com conjunto de ids; o índice único protege o estorno duplicado.
- **Pergunta antes de implementar:** insumo **inativado** depois da venda. `reverse_movement` recusa insumo inativo; a produção grava em inativo (decisão 20 da produção). Recomendação: o estorno do conjunto funciona com insumo inativo, porque o estoque precisa voltar.
- **Pronto quando:** os casos passam, incluindo o estorno depois de uma Entrada no meio e o custo médio refeito.

### 3.5. Inventory 24 e 25 — `is_resale`

- Coluna e `CHECK` (semi-preparado nunca é de revenda), cadastro, `PATCH`, filtro da lista e função de marcar no `public.py`, com auditoria. Texto do histórico para o campo novo (aprendizado do módulo: campo novo no `changes` aparece como "{campo} alterado" até ganhar texto).
- Frontend (passo 6): campo no cadastro e no detalhe, selo e filtro, conforme a spec.
- **Pronto quando:** os casos passam e `alembic check` não acusa diferença (passo 5).

### 3.6. Sales 01 — fundação (backend)

- **Módulo novo:** `README.md` de código com as cinco seções (`AGENT.md` §5), registro dos models no `alembic/env.py`, router no `main.py`, `/api/v1/sales` em `NO_STORE_PREFIXES`, linha no `CODEMAP`. O `test_architecture` cobre o módulo novo sozinho.
- Tabelas: lançamento, produtos do lançamento, linhas por insumo, vínculos, perfil de colunas, contador `VD`. O contador usa o mesmo padrão da OP.
- Ao concluir a série, criar `@/docs/sales/SUMMARY.md` e `CHANGELOG.md`.
- **Pronto quando:** os casos passam e `alembic check` não acusa diferença.

### 3.7. Sales 02 — importação (backend)

- **Antes de instalar qualquer coisa**, a confirmação do usuário (acordo §6.1). Depois, o teste descartável no scratchpad: leitura em modo só leitura, números como `float`, teto descompactado, arquivo salvo pelo Excel real.
- As amostras em `@/docs/sales/anexos/` viram a fixture; um teste afirma que o CSV e o `.xlsx` produzem as mesmas 169 linhas.
- Limites de 5 MB e 5.000 linhas; erros da §4.3 do acordo.
- **Pronto quando:** os casos passam, incluindo PDF, `.xls`, arquivo grande, código repetido e `.xlsx` malformado.

### 3.8. Sales 03 a 09 — backend

- **03:** a sugestão de ficha usa `recipes.public.list_recipes` paginado, sem tocar `recipes` (decisão 26). Na amostra, a sugestão de "Ignorar" deve marcar os 5 produtos a R$ 0,01 e os 3 nomes entre parênteses.
- **04:** regras do período (fim ≤ amanhã, ≤ 92 dias); busca do registro manual (`GET /options/products`: pratos ativos, insumos `is_resale` e, em grupo à parte, insumos ainda não marcados, que entram com a marcação da decisão 28).
- **05:** a prévia usa a mesma função de cálculo da confirmação; cobertura por receita e por unidades.
- **06:** tudo ou nada. O contador `VD` e a baixa ficam na mesma transação. Índice único parcial por `(company_id, file_hash)` entre os lançamentos confirmados e não estornados, para a corrida do duplo clique (decisão 23).
- **07:** resolução por insumo, do lançamento mais antigo para o mais novo; teste de resolução parcial.
- **08:** estorno encerra as divergências pendentes do lançamento; histórico paginado.
- **09:** `GET /status` recusa o cozinheiro e o `sales` não é consultado pelo `operational`.
- **Pronto quando:** os casos de cada spec passam, com isolamento de tenant (empresa B recebe `404`) e papel (estoquista e cozinheiro recebem `403` nas rotas do admin).

### 3.9. Sales 10 a 15, UI-14 e Inventory 26 — frontend

- **Todas dependem de Figma ou de previews validados** (§1.2). Ler as medidas pelo Figma MCP (skill `design`).
- **11:** conferir com teste descartável o `Content-Type` do `axios` com `FormData` (acordo §6.3). O arquivo some da memória ao recarregar a página (decisão 9): a tela avisa.
- **Pronto quando:** os casos de cada spec passam, e o axe não acusa violações nas stories.

---

## 4. Verificação final da série

Depois do passo 23, com backend e frontend locais, percorra os fluxos no navegador (skill `verify`) e relate o resultado:

| # | Fluxo | Resultado esperado |
|---|-------|--------------------|
| V1 | Admin envia `amostra-curva-abc-2026-11-17.csv` (e depois o `.xlsx`) | Colunas detectadas pelo cabeçalho; 169 linhas; o `.xlsx` dá o mesmo resultado que o CSV |
| V2 | Primeiro pareamento da amostra | Sugestão de "Ignorar" para os 5 produtos a R$ 0,01 e os 3 nomes entre parênteses; linhas sem valor agrupadas no topo, com o aviso; "aceitar todas" aplica só as sugestões de alta confiança |
| V3 | Cobertura | Mostra receita e unidades; a nota explica o contador "Pizza grande" |
| V4 | Item de revenda no pareamento | "Marcar como item de revenda e ligar" para uma bebida não marcada; depois ela aparece na lista do registro manual |
| V5 | Conferência com insumo sem saldo | Aviso "faltam X" antes de confirmar; resumo primeiro; "Ver tudo" com problemas primeiro e o lote dos semi-preparados |
| V6 | Confirmar | Linhas "Consumo por venda" em Movimentações, sem estorno linha a linha; resultado com abaixo do mínimo, consumo e custo |
| V7 | Reenviar o mesmo arquivo | Bloqueado. Depois do estorno, liberado com o aviso do estorno |
| V8 | Período sobreposto, futuro e maior que 92 dias | Aviso, recusa e recusa, com a mensagem da regra |
| V9 | Entrada do insumo faltante e "Resolver divergência" | A baixa pendente é aplicada, do lançamento mais antigo para o mais novo; resolução parcial quando o saldo não cobre |
| V10 | Estornar o lançamento (senha do admin e justificativa; senha errada responde `INVALID_PASSWORD` no campo) | O estoque volta ao que era, o custo médio é refeito, os lotes voltam; divergências pendentes encerradas |
| V11 | Semi-preparado com lote vencido | Não baixa do vencido; divergência "só havia lote vencido" |
| V12 | Estado das vendas | Admin e estoquista veem o aviso ao lado do saldo; só o admin vê o lembrete de atraso; o cozinheiro não vê nada e recebe `403` em `GET /sales/status`; o aparelho da cozinha não muda |
| V13 | Papéis e tenant | Estoquista e cozinheiro não abrem `/vendas`; empresa B recebe `404` nos lançamentos da A |
| V14 | OP sem saldo depois de uma venda | A conclusão responde `409 INSUFFICIENT_STOCK` (comportamento conhecido, decisão 13) |

---

## 5. Branches e entrega

- **Uma branch para a série inteira**, `feat/sales`, saída da `develop`, com **um commit por spec concluída** e **um único PR** para a `develop` no fim (`AGENT.md` §7). Commit, push e PR só quando o usuário pedir.
- **Não promover `develop` → `main` no meio da série.** Com o passo 1 em produção e o passo 2 ainda não, uma linha de venda quebraria a lista de Movimentações; a promoção acontece depois da verificação da §4.
- Três migrações novas (passos 1, 5 e 7) mais as do 12 e do 15 vão para o Neon junto com o resto. Nenhuma migração já aplicada é editada.
- A suíte do backend contra o Neon (sem `TEST_DB`) roda antes do PR, ou fica registrada como "não verificado".

## 6. Fora deste roteiro

- Contagem física do estoque (fase 2) e relatório de CMV.
- Aviso de saldo desatualizado no aparelho da cozinha.
- Duplicar ficha técnica, sugestão de spec separada do `tech-spec`.
- Planilha-modelo, integração com o caixa e PDF.

Se o usuário pedir algo disso durante a série, é escopo novo: pare e pergunte (`AGENT.md` §7).
