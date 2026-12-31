# Dashboard — Arquitetura e comunicação entre módulos

_2026-12-27 · Proposta da coordenação, base para as specs. Os nomes de funções e rotas são fechados em cada spec._

## 1. Ideia central

O `dashboard` é um módulo **só de leitura**. Ele não tem tabela, não grava nada e não repete regra de outro módulo: pergunta a cada um o que ele já sabe, junta as respostas por período e entrega pronto para a tela.

| Responsabilidade | De quem é |
|------------------|-----------|
| Calcular o ciclo e o CMV | `stock_count` |
| Saber compras, preços, perdas, grupos e cores | `inventory` |
| Saber custo, preço e CMV % do prato | `recipes` |
| Saber quais preparos foram usados em outros preparos | `production` |
| Saber o que foi vendido, os dias que faltam e os dias sem vendas | `sales` |
| **Escolher os ciclos do período, somar, ordenar, limitar e explicar a falta de dado** | **`dashboard`** |

## 2. Comunicação

```mermaid
flowchart LR
  Tela["Tela do Painel"] -->|HTTP| D["dashboard"]
  D --> SC["stock_count"]
  D --> I["inventory"]
  D --> R["recipes"]
  D --> P["production"]
  D -.->|futuro| S["sales"]
```

1. **Só pelo `public.py`** do outro módulo, com funções de leitura que devolvem DTOs (`@/rules/backend-architecture.md` §4).
2. **Direção única:** o `dashboard` lê os outros; ninguém importa o `dashboard`.
3. **Na mesma requisição e na mesma sessão do banco**, sem evento, fila nem cópia de dados. O número da tela é sempre o atual, inclusive depois de contagem tardia ou estorno.
4. **A empresa vem do `SecurityContext`**, repassado a cada função. O cliente nunca envia `company_id`.
5. **Só o admin acessa**, conferido no backend.

### 2.1. O que cada módulo entrega

| Módulo | O que o Painel lê | Situação | Bloco da tela |
|--------|-------------------|----------|---------------|
| `stock_count` | Ciclos, partes do CMV, estoque contado, grupo gravado em cada contagem completa, ciclo em aberto | Specs escritas: Stock-Count 70 e 71 | Período, números, estoque, caminho, grupos, resultado por ciclo |
| `inventory` | Compras por insumo e fornecedor, preço anterior | Pronto (Inventory 67) | Preço dos insumos, Fornecedores |
| `inventory` | Cor fixa do grupo | Pronto (Inventory 66) | Estoque contado |
| `inventory` | Perdas por causa | Spec escrita: Inventory 71 | Perdas por causa |
| `recipes` | Custo, preço e CMV % dos pratos ativos | Pronto (Tech-spec 24) | Pratos |
| `production` | Valor dos preparos usados em outros preparos | Pronto (Production 27) | Caminho do CMV |
| `sales` | Vendas do período, faturamento, dias que faltam e custo do prato gravado na venda | `get_sales_summaries` pronta (Sales 28); custo gravado (Sales 23) e uma porção por venda (Sales 24). Leitura por prato: spec escrita, Sales 44 | Pratos vendidos, Vendas, CMV %, previsto |

## 3. Backend (`backend/src/modules/dashboard/`)

`router → services → public.py dos outros módulos`. Sem `database/`, porque não há tabela.

| Parte | Papel |
|-------|-------|
| `router.py` | Rotas `GET /api/v1/dashboard/...`, só admin |
| `services/periods.py` | Transforma o filtro (ciclo, mês, em aberto) na lista de ciclos |
| `services/` por bloco | Funções puras que somam e ordenam, testadas com o exemplo do §10 da especificação |
| `schemas/` | Respostas prontas para a tela, com o motivo quando falta dado |

**Uma rota por origem do dado**, e não uma por cartão:

| Rota | Conteúdo | Por que separada |
|-----------------|----------|------------------|
| `/periods` | Opções do filtro e as datas reais | Abre o campo de período |
| `/cmv` | Números do topo, estoque, caminho, perdas, grupos e resultado por ciclo | Tudo sai de uma única leitura dos ciclos, a mais pesada |
| `/dishes/chart` | Pontos do gráfico de pratos | Vem das fichas e das vendas, não do livro |
| `/purchases` | Preço dos insumos e fornecedores | Vem das compras |
| `/items`, `/dishes`, `/prices`, `/suppliers` | As listas "Ver todos", paginadas | Só carregam quando abertas |

Fechadas nas [specs do lote 2](../../specs/dashboard/README.md), que trazem de onde vem cada dado da tela.

Se uma rota falhar, só os blocos dela mostram erro.

## 4. Frontend (`frontend/src/features/dashboard/`)

`views → components/composables → service → schemas`. A tela não calcula CMV nem soma valores: só desenha o que a API manda.

| Parte | Papel |
|-------|-------|
| Período na URL | Um filtro só, igual em todos os blocos e nas páginas "Ver todos" |
| Consultas (TanStack Query) | Uma por rota, com o período na chave |
| Gráficos | SVG próprio, sem biblioteca. A geometria é função pura, testada contra as medidas do Figma |

Não importa de outra feature: os atalhos usam a rota pelo nome.

## 5. Vendas ligadas e a forma "Sem vendas"

A comparação com vendas volta no fim do lote 2 ([Stock-Count 62](../../specs/stock-count/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md), liberada pelo usuário em 2026-12-31). A API responde sempre no mesmo formato.

A forma "Sem vendas" (tela 5 do Figma) continua existindo: "Saída sem registro" no caminho, pratos pelas fichas e CMV em R$ por ciclo. Ela aparece quando:

| Situação | O que a API diz |
|----------|-----------------|
| O restaurante nunca lançou vendas | `sales.status = "never_posted"` |
| Faltam dias, ou o dia de vendas de uma contagem não foi confirmado | `incomplete`, com os motivos. O CMV % dos outros ciclos aparece |
| A chave foi desligada de novo (`git revert` da Stock-Count 62) | `off`. O Painel segue funcionando |
