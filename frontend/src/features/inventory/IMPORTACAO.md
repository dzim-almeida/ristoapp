# Importação de insumos

Na tela **Estoque → Importar insumos**, baixe o modelo CSV ou escolha um arquivo `.csv` ou `.xlsx` (até 5 MB e 5.000 linhas). A primeira linha contém os cabeçalhos; no Excel a primeira aba é utilizada. Associe as colunas quando os nomes forem diferentes do modelo e atualize a prévia. Só usuários **Admin** e **Estoquista** podem acessar.

| Coluna do modelo | Regra |
| --- | --- |
| Nome | Obrigatório; único por restaurante, mesmo entre inativos. |
| SKU | Opcional; único por restaurante. Preserve zeros à esquerda formatando a coluna como texto. |
| Categoria | Obrigatória; nome de categoria ativa já cadastrada. |
| Unidade | `kg`, `g`, `l`, `ml` ou `un`. |
| Estoque mínimo / máximo | Obrigatórios; máximo maior que mínimo. |
| Saldo inicial | Obrigatório; pode ser zero. |
| Custo inicial total | Obrigatório quando saldo inicial é maior que zero; vazio quando saldo é zero. |

A prévia mostra **válida**, **repetida** (nome ou SKU já existente ou repetido no arquivo) e **corrigir** (erro de cadastro). Selecione somente as válidas que deseja cadastrar. Nessa primeira versão, registros repetidos nunca atualizam insumos existentes, nem reativam insumos inativos. Embalagens de compra não fazem parte da planilha.

O frontend em `views/ImportItemsView.vue` pede a prévia e confirma a seleção via `import-service.ts`. A API lê o multipart com limite, usa `core/tabular.py` para CSV/XLSX e valida as linhas em `inventory/services/imports.py` usando `CreateItemRequest`. Na confirmação, o arquivo é enviado novamente: a API verifica conteúdo, associação de colunas, duplicatas e seleção. `items.stage_item` aplica as regras do cadastro manual, gera auditoria e lançamento inicial de estoque; o lote inteiro é confirmado em uma única transação. Se qualquer linha falhar, a transação é revertida. O arquivo não é armazenado.

As rotas são `GET /api/v1/inventory/items/import/template`, `POST /preview` e `POST /confirm`, todas sob `/items/import`. As duas rotas POST recebem `file` e `mapping` (JSON); a confirmação também recebe `file_hash` e `lines` (JSON com os números da prévia). Não há tabela nova: a auditoria existente registra cada criação e saldo inicial.
