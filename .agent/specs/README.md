# `specs/` — O que implementar

Especificações técnicas numeradas, agrupadas por módulo. Cada spec é autocontida no seu tema e traz objetivo, escopo, arquivos afetados, especificação técnica, **critérios de aceite** e **casos de teste**.

## Estrutura e ciclo de vida

```
specs/
├── active/                    # Spec EM ANDAMENTO (no máximo uma por vez)
└── {module}/                  # auth, components, inventory...
    ├── README.md              # Índice: mapa, dependências, roteamento por tarefa e por arquivo
    ├── SPEC-NN-....md         # Backlog: specs ainda não iniciadas
    └── completed/             # Specs concluídas
```

```
specs/{module}/SPEC-NN.md  ──ativar──►  specs/active/SPEC-NN.md  ──concluir──►  specs/{module}/completed/SPEC-NN.md
       (backlog)                           Status: Em andamento                     Status: Concluída (data)
```

A movimentação é feita pela skill `doc`, que também:
- atualiza o campo `Status` no cabeçalho da spec;
- **corrige os links** no `README.md` do módulo (e em outras specs) para o novo caminho;
- só conclui a spec com todos os critérios de aceite verificados e os testes passando.

## Módulos

| Módulo | Índice | Observação |
|--------|--------|------------|
| `core` | [`core/README.md`](./core/README.md) | Infraestrutura transversal do backend (CORE-01: padrão de respostas da API) |
| `auth` | [`auth/README.md`](./auth/README.md) | Specs 01–15 (backend 01–08, 13 e 14; frontend 09–12 e 15) |
| `components` | [`components/README.md`](./components/README.md) | Série **UI**: componentes base (`shared/components/`) e layouts (`shared/layout/`) usados por todas as telas |
| `nav` | [`nav/README.md`](./nav/README.md) | Série **NAV**: rotas da área autenticada e navegação entre os módulos |
| `team` | [`team/README.md`](./team/README.md) | Gestão de equipe: cadastro e ciclo de vida dos funcionários (Team 01–05); ordem da série no [roteiro](./team/ROTEIRO-IMPLEMENTACAO.md) |
| `inventory` | [`inventory/README.md`](./inventory/README.md) | Estoque, fase 1: categorias, insumos, fardos e livro-razão (Inventory 01–08 e UI-05, aprovadas e em backlog); ordem no [roteiro](./inventory/ROTEIRO-IMPLEMENTACAO.md) |
| `transactions` | [`transactions/README.md`](./transactions/README.md) | Motor de movimentações: entradas, saídas, perdas, ajustes e estornos (Transactions 01–07, com Auth 16, Inventory 09–10 e UI-06 na mesma série; 11 specs concluídas e verificação final feita em 2026-10-13); ordem no [roteiro](./transactions/ROTEIRO-IMPLEMENTACAO.md) |
| `tech-spec` | [`tech-spec/README.md`](./tech-spec/README.md) | Fichas técnicas (Fase 2; código no módulo `recipes`): categorias de ficha, ficha e composição, sub-receita como insumo, custeio e painel. Série com Inventory 11–13; 14 specs em três lotes (backend: Inventory 11–12, Tech-spec 01–04, concluídas; telas: Inventory 13, Tech-spec 05–08, em backlog); ordem no [roteiro](./tech-spec/ROTEIRO-IMPLEMENTACAO.md) |
| `production` | [`production/README.md`](./production/README.md) | Produção de cozinha: ordens de produção de sub-receitas, reserva de saldo, conclusão com custo real, cancelamento e perda. Série com Inventory 14–15, Transactions 11–12 e Tech-spec 09; 11 specs em três lotes (acordo fechado e specs aprovadas em 2026-10-29; implementação não iniciada); ordem no [roteiro](./production/ROTEIRO-IMPLEMENTACAO.md) |
| `operational` | [`operational/README.md`](./operational/README.md) | Dispositivo Operacional e Modo Operacional: aparelho compartilhado da cozinha, cozinheiro declarado e PIN nas ações irreversíveis. série de 21 specs em 8 módulos, em backlog (acordo revisado em 2026-11-13; implementação não iniciada); ordem no [roteiro](./operational/ROTEIRO-IMPLEMENTACAO.md) |
| `sales` | [`sales/README.md`](./sales/README.md) | Vendas, só para análise (comparadas com a contagem e o CMV desde 2026-12-31): lançamento por CSV/Excel do caixa ou registro manual, pareamento produto → ficha ou insumo, conferência, divergências e estorno do lançamento (só admin). Série de 23 specs em 4 módulos (`transactions`, `inventory`, `sales`, `components`), implementada e verificada (V1–V14, 2026-11-20); depois dela, Sales 16–19 e UI 16 (pareamento em lote e v2, 2026-11-22); ordem no [roteiro](./sales/ROTEIRO-IMPLEMENTACAO.md) |
| `stock-count` | [`stock-count/README.md`](./stock-count/README.md) | Contagens de estoque: grupos, rotinas com agenda calculada, execução com contagem cega, conferência de divergência e validação imutável; a Contagem observa e nunca escreve no livro-razão. Série de 15 specs em 4 módulos (`stock-count`, `inventory`, `transactions`, `components`), acordo fechado em 2026-11-24, design aprovado em 2026-11-25; implementada e verificada ponta a ponta (V1–V15) em 2026-11-26; Stock-Count 13 (responsivo, V16) e Stock-Count 14 (correções do usuário de 2026-11-26) concluídas; ordem no índice do módulo |
| `dashboard` | [`dashboard/README.md`](./dashboard/README.md) | Painel, só de leitura. Lote 2 (backend) com 14 specs em 5 módulos, concluídas em 2026-12-31; lote 3 (telas) com 11 specs em backlog, aprovadas em 2026-12-31; o índice traz a ordem, as rotas, as decisões do usuário e a tabela bloco da tela → campo → rota |
| `ci` | [`ci/README.md`](./ci/README.md) | Integração contínua e loop de PR: workflow do GitHub Actions (CI-01) e skill `pr-loop` (CI-02); ordem no índice do módulo |
| `purchasing` | [`purchasing/README.md`](./purchasing/README.md) | Compras: fornecedores, compras (`CP-NNNN`) e Pedidos por fornecedor, recorrência, recebimento e análise de preços; acordo fechado em 2026-12-18 (22 decisões); Ondas 1 (Fornecedores) e 2 (compra, Sugestão de Compras, recebimento e encerramento) implementadas; Onda 3 (recorrência, Visão Geral e Análise de preços): specs de backend Purchasing 10–13 aprovadas em 2026-12-19; design a seguir |

## Contrato

- Nome do arquivo: `SPEC-NN-TEMA-MODULO.md` (ex.: `SPEC-05-LOGIN-AUTH.md`).
- Cabeçalho com tabela `Status / Camada / Dependências / Bloqueia / Referência`.
- Mudanças em specs aprovadas entram como **nota de revisão** no topo (`> **Revisão N (data):** ...`), nunca como edição silenciosa.
- O agente **não altera o escopo** de uma spec sem aprovação do usuário.
