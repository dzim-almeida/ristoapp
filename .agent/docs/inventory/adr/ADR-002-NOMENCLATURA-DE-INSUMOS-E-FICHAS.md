# ADR-002 — Nomenclatura de insumos e fichas técnicas: "Comprados" e "Produzidos", "Prato" e "Produção"

| Campo | Valor |
|-------|-------|
| Status | Aceita (2026-12-10) |
| Módulos | `inventory`, `tech-spec` (código em `recipes`), `production`; `sales` e `movements` só no texto; mensagens de erro do backend dos quatro módulos (Inventory 28) |
| Decisores | Usuário do projeto (sessão de 2026-12-10) |
| Substitui | Nada. Troca o vocabulário de tela de várias specs concluídas (lista em "Afeta") |
| Substituída em parte por | [ADR-005](./ADR-005-NOMENCLATURA-PREPARO.md) (2026-12-30, em aprovação): "Produção" (tipo de ficha), "Processo" e "Receita" |
| Afeta | Telas das Inventory 13, 20 e 21, Tech-spec 05 a 08 e 14, Production 04, 05, 08 e 13; o filtro de lotes (Inventory 17 e Production 14, ver §2.6) |

---

## 1. Contexto

O texto das telas misturava termos técnicos e termos de cozinha para o mesmo conceito:

- O tipo do insumo aparecia como "Insumo bruto" e "Insumo semi-preparado", e o semi-preparado ainda aparecia como "Semi-preparado" em selos e tabelas.
- A ficha técnica tinha "Prato Final" e "Sub-receita"; na lista, a coluna "Prato / Receita" e o código como "Código / ID".
- A tabela de ordens se chamava "Código / Data" e a de lotes "Lote / Fabricação", com o rótulo prometendo mais do que a coluna é (a data fica como linha secundária da célula).
- O prato mostrava "porção" (campo, cartão "Custo por porção") e o cartão "Outras taxas", conceitos que não fazem sentido para um prato vendido inteiro.

## 2. Decisão

### 2.1. Insumos

| Antes | Depois |
|-------|--------|
| Insumo bruto (seletor, filtro) | **Comprados** |
| Insumo semi-preparado (seletor, filtro) | **Produzidos** |
| "Semi-preparado" (selo, subtítulo, tabela) | **Produzido** |
| "insumo semi-preparado", "insumos semi-preparados" (texto corrido) | "insumo produzido", "insumos produzidos" |
| "Insumo" na origem do lote (tabela de entradas) | **Comprado** |

"Insumo" continua sendo o nome do conceito geral. "Comprados" e "Produzidos" são os dois tipos.

### 2.2. Fichas técnicas

| Antes | Depois |
|-------|--------|
| Prato Final / "Salvar Prato" | **Prato** |
| Sub-receita (tipo, selo, filtro, composição, avisos) | **Produção** |
| "Insumo / Sub-receita", "Insumo ou sub-receita" | "Insumo / Produção", "Insumo ou produção" |
| Coluna "Código / ID" | **Código** |
| Coluna "Prato / Receita" | **Receita** |

### 2.3. Prato é só prato

- Sai o campo "Nº de porções" do prato (a sub-receita, agora "Produção", mantém as porções ou doses).
- Saem os cartões "Custo por porção" e "Outras taxas" do prato; a grade financeira passa de 8 para 6 cartões (2 linhas de 3). O texto do custo consolidado deixa de citar "Taxas" e "/ porção vendida" vira "/ prato vendido".
- Os valores continuam existindo na API (`portions`, `other_fees`, `cost_per_portion`): o frontend só deixa de pedi-los. Um prato novo grava `portions = 1` e `other_fees` vazio.

### 2.4. Produções (ordens) e lotes

| Antes | Depois |
|-------|--------|
| Coluna "Código / Data" (ordens) | **Código** |
| Coluna "Lote / Fabricação" (Lotes e Validade e bloco de lotes do insumo) | **Lote** |
| "Sub-receita" na tela Nova Produção ("Buscar sub-receita", "2 sub-receitas selecionadas") | **Processo** ("Buscar processo", "2 processos selecionados") |

A data de abertura da ordem e a de fabricação do lote continuam na célula, como linha secundária.

### 2.5. Mensagens de erro do backend

As mensagens de erro mostradas ao usuário seguem o mesmo vocabulário (Inventory 45): "insumos brutos" vira "insumos comprados", "semi-preparados" vira "produzidos", "prato final" vira "prato", "sub-receita" vira "produção" (e "processo" na abertura de ordem, como na tela Nova Produção). Só o texto muda; códigos, rotas e contrato não.

### 2.6. Lotes esgotados fora da tabela por padrão

Em "Lotes e Validade", o lote esgotado só aparece quando há busca, situação ou categoria escolhida. Como a API só aceitava um filtro de situação, o que **tornaria impreciso o total e a paginação se feito no navegador**, o backend ganha o filtro opcional `exclude_depleted` em `GET /inventory/lots` (Inventory 44); o padrão da API não muda. A tela manda o parâmetro só sem filtro nem busca (Production 24).

Esta é a única parte que sai do "só frontend" combinado no início da tarefa; o usuário escolheu a mudança no backend (2026-12-10).

## 3. O que não muda

- **Identificadores e URLs.** `raw`, `semi_prepared`, `final_dish`, `sub_recipe`, os componentes (`SemiPreparedStockSection`...), os arquivos e os parâmetros de URL (`?tipo=bruto`, `?tipo=semi-preparado`, `?tipo=sub-receita`) ficam como estão: o código é em inglês (`AGENT.md` §7) e trocar a URL quebraria links salvos.
- **Dados gravados.** A categoria "Semi-preparados" (criada pelo backend para cada empresa) continua com esse nome: é dado do banco, não mensagem, e renomeá-la exigiria migração. Códigos de erro (`ITEM_NOT_MARKABLE`, `RECIPE_NOT_SUB_RECIPE`...) também não mudam.
- **Specs e docs concluídos.** Os textos das specs e dos docs antigos mantêm o vocabulário da época; vale o que está aqui. Esta ADR é a referência nova.
- **Movimentações.** A coluna "Código / Data" da tabela de movimentações não foi pedida e não mudou.

## 4. Alternativas consideradas

| Alternativa | Por que não |
|-------------|-------------|
| Trocar também identificadores e URLs | Fora do pedido ("só frontend"), quebra links e fere a regra de código em inglês |
| "Sub-receita" → "Produção" também em Nova Produção | Gera frases como "Limite de 20 produções por produção"; o usuário escolheu "processo" ali |
| Filtrar os esgotados no navegador | Total ("Exibindo 1 a N de N") e páginas ficam errados |
| Mudar o padrão da API para esconder esgotados | Quebraria o detalhe do insumo e o aparelho, que esperam todos os lotes |

## 5. Consequências

### 5.1. Positivas

- Um vocabulário só na cozinha: o insumo é comprado ou produzido; a ficha é prato ou produção.
- Formulário e cartões do prato mais curtos.
- A lista de lotes abre sem o ruído de lotes zerados, com página e total corretos.

### 5.2. Negativas e limitações conhecidas

- **"Produção" tem três sentidos na tela**: a ordem de produção (módulo `production`), o tipo de ficha e, em Nova Produção, o "processo" que se escolhe. Foi uma escolha consciente; se confundir, a próxima revisão de nomes deve resolvê-lo.
- **Pratos antigos com porções maiores que 1 ou com "Outras taxas"**: o campo e o cartão saem da tela, mas os valores gravados continuam entrando no custo, e quem salva um desses pratos os mantém sem poder editá-los. O usuário decidiu que isso não é problema (2026-12-10): nenhuma migração nem regra de forçar 1.
  > **Revisão (2026-12-30), decisão do usuário:** passou a ser problema. O prato importado com 4 porções mostra 1/4 do CMV quando as quantidades são de 1 prato, e "Outras taxas" entra no custo sem aparecer. A correção é ficha a ficha, escolhida pela pessoa com prévia, sem migração (Tech-spec 28 e 30, branch `feat/recipes-import-remodel`), e o valor antigo volta a aparecer ([Tech-spec 37](../../../specs/tech-spec/SPEC-37-FRONT-FORM-TECH-SPEC.md) §6.1). **Riscos:** quem responde errado muda o custo, e dividir não tem desfazer na tela; vendas já lançadas mantêm o consumo esperado da época, e uma janela pode misturar as duas contas.
- A coluna "Custo porção (CMV)" da lista de fichas continua com esse nome (vale também para o prato, onde porção = prato).

## 6. O que muda

| Onde | Mudança | Spec |
|------|---------|------|
| Frontend | Troca de textos das seções 2.1 a 2.4 (estoque, fichas, produção, vendas e movimentações) e remoção do campo e dos cartões do prato (2.3) | Revisão de nomenclatura (trilha leve, sem spec própria) |
| Backend | `exclude_depleted` em `GET /inventory/lots` | Inventory 44 |
| Backend | Textos das mensagens de erro (2.5) | Inventory 45 |
| Frontend | `exclude_depleted` na lista de Lotes e Validade | Production 24 |
| Docs | `CHANGELOG.md` de `inventory`, `tech-spec` e `production` | — |

## 7. Como reverter

Os textos (telas e mensagens) voltam por `git revert` dos commits da troca; o filtro `exclude_depleted` é opcional e pode ficar sem uso. Nada de banco nem de contrato obrigatório muda.
