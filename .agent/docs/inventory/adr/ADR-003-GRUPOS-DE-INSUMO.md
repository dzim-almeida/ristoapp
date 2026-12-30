# ADR-003 — Grupos de insumos acima das categorias

| Campo | Valor |
|-------|-------|
| Status | Aceita (2026-12-12), aprovada pelo usuário |
| Módulos | `inventory`, `tech-spec` (código em `recipes`) |
| Decisores | Usuário do projeto (sessão de 2026-12-12) |
| Substitui | Nada. Muda a premissa "todo insumo tem uma categoria obrigatória" (Inventory 01 e 02) |
| Afeta | Cadastro, edição, lista, resumo e importação de insumos; categorias de ficha; insumo produzido (Inventory 12); telas de estoque e de fichas |
| Acordo | [ACORDO-GRUPOS](../ACORDO-GRUPOS.md) |

---

## 1. Contexto

Hoje o insumo tem uma categoria obrigatória (`inventory_items.category_id NOT NULL`), até 200 por empresa, e a ficha tem uma categoria obrigatória em `recipe_categories`, também até 200. Não há um agrupamento maior que a categoria. O usuário quer agrupar os insumos em poucos blocos (até 10), cada um com as suas categorias (até 15), e separar as fichas em Pratos e Produção, cada grupo com até 15 categorias.

## 2. Decisão

1. Novo conceito **grupo de insumo** (`inventory_groups`), obrigatório no insumo. A categoria **permanece no insumo**, passa a ser opcional e só vale se estiver vinculada ao grupo do insumo (tabela `inventory_group_categories`, N:N).
2. Nas fichas, os dois grupos são **fixos** (`dish` e `production`, ligados a `final_dish` e `sub_recipe`) e usam a mesma ideia de vínculo (`recipe_category_groups`). A categoria da ficha continua obrigatória.
3. Limites validados no serviço: 10 grupos por empresa e 15 categorias por grupo.
4. **Migração de dados:** cada insumo recebe um grupo com o nome da sua categoria (criado ou reaproveitado pelo nome normalizado) e mantém a categoria. O insumo produzido vai para o grupo de sistema **Produção**, com a categoria da sua sub-receita.
5. O `category` do contrato público do estoque (`public.py`) continua texto e, sem categoria, devolve o nome do grupo. Vendas, contagem e operacional não mudam.
6. A contagem e a opção "Entra no CMV" do grupo ficam **fora**; entram numa série própria depois.
   > **Nota (2026-12-13):** a opção entrou como `counts_in_cmv` ("Conta no CMV") pela [Inventory 50](../../../specs/inventory/completed/SPEC-50-GROUP-CMV-FLAG-INVENTORY.md), com a contagem e o CMV na [Stock-Count 37 e 36](../../../specs/stock-count/README.md); todos os grupos começam marcados.

## 3. Consequências

### 3.1. Positivas
- O estoque e as fichas ganham um nível de organização, com filtro e cards por grupo.
- Nenhum consumidor do `public.py` muda, e a contagem não é tocada.

### 3.2. Negativas
- Dois níveis para manter (grupo e categoria), com categoria redundante nos dados migrados.
- A categoria compartilhada entre grupos (N:N) faz o renomear valer em todos eles.
- O texto "Produção" passa a nomear a aba das fichas, o grupo do estoque e o tipo da ficha.
  > **Nota (2026-12-30):** a [ADR-005](./ADR-005-NOMENCLATURA-PREPARO.md), em aprovação, troca os três por "Preparo(s)". A regra do grupo de sistema não muda.
- O grupo de sistema Produção conta nos 10, e a empresa pode chegar a 11 (a criação do sistema ignora o limite).

## 4. Alternativas descartadas

| Alternativa | Por que não |
|-------------|-------------|
| Categoria vira grupo e sai do insumo | O usuário manteve a categoria no insumo (decisão 5 do acordo) |
| Categoria pertence a um só grupo (FK) | O usuário pediu "tabela de relação" |
| Categorias novas por grupo, com cópia na migração | Mais dados copiados e duas tabelas de categoria |
| Grupo inativável como a categoria | Estados a mais sem uso claro (decisão 11) |
| Grupos de ficha como linhas da tabela | Os dois são fixos e já existem como tipo da ficha |

## 5. Como reverter

Antes de a série ir para `main`, basta descartar a branch. Depois, o `downgrade` da migração recria a categoria a partir do grupo dos insumos sem categoria e apaga as tabelas de grupo e de vínculo; o desenho dele fica na spec Inventory 46. Os dados de auditoria de grupo são perdidos nesse caminho.

> **Revisão 1 (2026-12-12):** a spec Inventory 46 (D6, aprovada pelo usuário) decidiu que o `downgrade` **recusa** quando já existe auditoria de grupo, porque o log é somente-inserção (Inventory 01, decisão 3). Não há perda silenciosa: sem auditoria de grupo a descida funciona; com ela, é preciso tratar a auditoria antes. Vale o que está na spec.

## 6. Atualizações decorrentes (aplicadas na aprovação, 2026-12-12)

- `AGENT.md` §1: linha do módulo `inventory` e do `tech-spec` com a série de grupos; `CODEMAP.md`.
- `@/rules/` não muda.
