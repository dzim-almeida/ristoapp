# Revisões pendentes nas specs — `stock-count`

Registro das mudanças que a sessão de Figma da rodada 1 (2026-11-24 e 2026-11-25) pede nas specs e no acordo. **Nada aqui foi executado nas specs**: elas serão revisadas em outra sessão. As telas estão em [`LINKS.md`](./LINKS.md); as decisões numeradas, no [acordo](../ACORDO.md).

Ao executar, siga a regra do Harness: spec com divergência recebe uma nota de revisão (`> **Revisão N (YYYY-MM-DD):** ...`), nunca uma correção silenciosa; a revisão de cada spec segue a skill `code-review` (§3) antes do commit.

## 1. Decidido pelo usuário (executar)

### 1.1. Tirar os códigos de rotina e de grupo (decisão 18)

O acordo já foi atualizado (commit `ccd440a`): só a execução tem código (`CT-NNNN`). Rotina e grupo são identificados pelo nome, único por empresa. Falta alinhar as specs. Linhas conferidas em 2026-11-25; confirme antes de editar.

| Spec | Onde | O que fazer |
|------|------|-------------|
| Stock-Count 01 | Linha 18 (lista de entregas), 76-77 (tabela de grupos congelados na execução: `group_code_number`), 83 (`stock_count_counters`, tipos de contador), 102 (`CHECK routine_consistent` com `routine_code_number`), 136-137 (`CODE_PREFIXES` e `CODE_MIN_DIGITS`), 155 (docstring), 197 (D1) e 228 (caso de teste 01 de `format_code`) | Remover os tipos `routine` e `group` do contador e das constantes, as colunas `routine_code_number` (execução) e `group_code_number` (grupos congelados) e o `routine_code_number` do `CHECK`. Ajustar a migração e o caso de teste (`CT-0001`, `CT-0042`, `CT-12345`). A tabela de contadores continua, só com `execution`. |
| Stock-Count 02 | Linha 74 (`search` por nome ou código), 95 (`code` em `GroupListOut`), 147 (critério de aceite do `GR-NNN`), 159-160 e 178 (casos de teste) | Remover o `code` da resposta e do critério; a busca passa a ser só por nome (sem acento) e, se mantida, pelo nome de insumo. Refazer os casos 01, 02 e 20. |
| Stock-Count 03 | Linha 107 (`RoutineListOut`: `code` da rotina e `code` dentro de `groups`), 152 (`create_routine` gera `RT-NNN`), 220 e 237 (casos 15 e 32) | Remover `code` da rotina e dos grupos listados; `create_routine` não pede mais `next_code_number(kind="routine")`; a busca deixa de aceitar `RT-001`. |
| Stock-Count 04, 05 e 06 | 4, 1 e 1 ocorrências de "code" (não conferidas uma a uma) | Conferir se alguma citação é de `RT-` ou `GR-` (por exemplo, o snapshot da execução com `routine_code`). O `CT-NNNN` fica. |

## 2. Provável, depende da aprovação da rodada 1 (não executar antes)

| # | Mudança | Origem na tela |
|---|---------|----------------|
| 2.1 | **Filtro de categoria na lista de grupos.** O `GroupListQuery` da Stock-Count 02 só tem `search` e `status` (linhas 74-75). O acordo §3.1 pede "busca e categoria", e a tela 3 tem o filtro "Todas as categorias". Definir como o filtro age (grupos que contêm ao menos um insumo da categoria) e acrescentar o parâmetro e o caso de teste. | Tela 3 |
| 2.2 | **Coluna "Rotinas vinculadas" na lista de grupos.** A tela 3 mostra o nome da rotina de cada grupo, mas o `GroupListOut` não tem isso, e a Stock-Count 02 vem antes da 03 (rotinas). Decidir: o grupo devolve a contagem ou os nomes das rotinas ativas (a Stock-Count 03 estende a lista), ou a coluna sai da tela. | Tela 3 |
| 2.3 | **Lista de execuções.** A tela 2 mostra: origem (rotina, avulsa ou corretiva "corrige CT-NNNN"), modalidade, "N de M itens", "N itens movimentados" e "corrigida por CT-NNNN". Conferir se o `ExecutionListOut` da Stock-Count 04 e 06 devolve cada um desses campos. A `RoutineListOut` (Stock-Count 03, linha 107) já traz `next_date`, `overdue_date`, `not_performed_count` e `open_execution`. | Telas 1 e 2 |
| 2.4 | **Histórico da rotina com acurácia e "N excluídos".** A tela 8 mostra, por execução, a acurácia (só admin) e "14 de 15 · 1 excluído". Conferir o resumo de resultado (Stock-Count 06, decisões 24 e 29) e o filtro por rotina na lista de execuções. | Tela 8 |
| 2.5 | **Menu de ações da rotina.** "Pausar" e "Retomar" já existem (`PATCH /routines/{id}/status`). "Cancelar o dia" (`POST /routines/{id}/occurrences/cancel`) deve ficar indisponível quando já há execução aberta daquela ocorrência (`OCCURRENCE_BLOCKED_BY_OPEN`). Conferir a Stock-Count 03. | Tela 8 e menu 7-1 |
| 2.6 | **Seletor de grupos da rotina.** Lista só grupos ativos (os já na rotina aparecem desabilitados). Conferir se `GET /groups/options` (Stock-Count 02) serve a esse seletor e a mensagem de `ROUTINE_NO_ACTIVE_GROUPS`. | Diálogo 6-1 |
| 2.7 | **Mensagens de erro de campo** da folha 11: `GROUP_NAME_TAKEN`, `ROUTINE_NAME_TAKEN`, `SELECTION_EMPTY`, `ROUTINE_NO_ACTIVE_GROUPS`, `GROUP_ITEM_INACTIVE`. Conferir se os textos de tela devem vir da API ou da tela. | Folha 11 |

## 3. Decisões da rodada 1

**Resolvidas em 2026-11-25:**
1. **Grupos:** a lista única com diálogo de seleção em lote é a oficial. As telas de duas colunas foram apagadas do Figma.
2. **Detalhes da rotina:** vale a versão com a faixa da ocorrência e o cartão em 4 colunas. A de quatro cartões foi apagada.

3. **"Atrasada" é condição, não estado (decisão 32).** A rotina atrasada mantém o selo "Programada"; a coluna Ocorrência mostra a data em vermelho e "Atrasada · +N não realizadas". No acordo §3.1, o texto "Atrasada com +N não realizadas" vale como rótulo de exibição, não como estado. Nenhuma spec de backend muda por isso: `RoutineListOut` já devolve `overdue_date` e `not_performed_count`.
4. **Coluna "Modalidade" sai da aba Execuções.** A linha de origem indica "Contagem aberta" só nas execuções abertas (a cega é o padrão e não aparece). A modalidade completa fica no detalhe da execução (rodada 2). O `ExecutionListOut` ainda precisa devolver a modalidade para essa indicação (ver 2.3).

Todas as decisões da rodada 1 estão resolvidas e as telas foram aprovadas pelo usuário em 2026-11-25.

## 4. Para as specs de frontend (Stock-Count 07 a 12 e Transactions 19), depois da aprovação

- **Componentes base que o desenho pede e que talvez não existam em `frontend/src/shared/components/`** (não verificado): menu de três pontos (dropdown de ações), controle segmentado (abas e modalidade), diálogo com lista selecionável em lote e botão tracejado de "adicionar". Se faltarem, viram specs da série UI (`specs/components/`), não parte das telas.
- **Fonte e padrão:** Inter, no padrão da Visão Geral do Estoque.
- **Papéis (frame 13):** estoquista não acessa as rotas de escrita (grupo e rotina) e vê as listas em leitura; cozinheiro não acessa o módulo.
- **Responsivo:** tablet e celular só estão descritos no frame 13, não desenhados.
- **Rodadas 2 e 3** ainda não existem: Contagem avulsa, Progresso, Medição, Conferência, Resultado e diálogos.

## 5. Achados da rodada 2 (Contagem avulsa, Progresso e Medição)

Conferidos nas specs 04 e 05 em 2026-11-25. Dependem da aprovação da rodada 2.

| # | Achado | Spec |
|---|--------|------|
| 5.1 | **Códigos de grupo e de rotina também aparecem nas respostas da execução:** `routine {id, code, name}` e `groups [{id, code, name, ...}]` em `ExecutionListOut`, `ExecutionOut` e `PreviewOut` (Stock-Count 04, linhas 127-129) e `groups [{id, code, name}]` em `ItemOut` (Stock-Count 05, linha 104). Entram na revisão do item 1.1. | 04 e 05 |
| 5.2 | **A tela de medição precisa das opções de unidade e das embalagens ativas de cada insumo.** O `ItemOut` não traz isso e a Stock-Count 05 não expõe uma rota para elas (as embalagens vêm de `get_item_packages` só no servidor, linha 42). Decidir: acrescentar `packages` (e as unidades compatíveis) ao `ItemOut`, ou o frontend consulta o Inventory. | 05 |
| 5.3 | **Aviso "N insumos desta contagem também estão em CT-XXXX".** O `ItemOut` tem `other_executions` por item, mas a `ExecutionOut` não tem o total agregado, e a lista de itens é paginada. Decidir: campo agregado na `ExecutionOut` (por exemplo, contagem de insumos em outras execuções abertas) ou o aviso só por item. | 04 e 05 |
| 5.4 | **Resumo deduplicado da avulsa:** o `PreviewOut` já traz `item_count` (únicos), `skipped_inactive`, `groups[].item_count` e `too_large`. O "N insumos em mais de um grupo" é a soma dos grupos menos `item_count`, calculada na tela. | 04 |
| 5.5 | **"Assumir contagem"** (admin que não é o responsável) usa `POST /executions/{id}/assign` com o próprio id; o diálogo de atribuir é da rodada 3. | 04 |
| 5.6 | **Menu do item (Excluir item, admin)** não está nas telas de Medição; entra na rodada 3 com o diálogo. | 05 |
