# Importação de insumos

Na tela **Estoque → Importar insumos**, baixe o modelo CSV e arraste ou escolha um arquivo `.csv` ou `.xlsx` (até 5 MB e 5.000 linhas). A primeira linha contém os cabeçalhos; no Excel a primeira aba é utilizada. A leitura começa ao enviar o arquivo. Se os nomes forem diferentes do modelo, associe as colunas e atualize a prévia. Só usuários **Admin** e **Estoquista** podem acessar.

| Coluna do modelo | Regra |
| --- | --- |
| Nome | Obrigatório; único por restaurante, mesmo entre inativos. |
| SKU | Opcional; único por restaurante. Preserve zeros à esquerda formatando a coluna como texto. |
| Grupo | Obrigatório; nome de um grupo já cadastrado em **Grupos**. A prévia associa grafias equivalentes em qualquer caixa e mostra o nome cadastrado, com "Na planilha: …" quando a grafia difere. A importação não cria grupo; para o administrador, o erro traz o link **Abrir Grupos**. |
| Categoria | Opcional; nome de uma categoria já vinculada ao grupo da linha. A importação não cria, reativa nem vincula categoria: se ela não pertencer ao grupo, o texto do erro explica e o administrador resolve em **Grupos**, depois usa **Atualizar prévia**. Em branco, o insumo fica sem categoria. |
| Unidade | `kg`, `g`, `l`, `ml` ou `un`. |
| Estoque mínimo / máximo | Opcionais na importação. Quando ambos forem preenchidos, o máximo deve ser maior que o mínimo. |
| Saldo inicial | Obrigatório; pode ser zero. |
| Fator de Correção | Opcional. De 1,00 a 99,99, com até duas casas decimais. Quando ausente, usa 1,00. |
| Custo inicial total | Obrigatório quando saldo inicial é maior que zero; vazio quando saldo é zero. |

A prévia paginada mostra **válida**, **repetida** (nome ou SKU já existente ou repetido no arquivo) e **corrigir** (erro de cadastro). Selecione somente as válidas que deseja cadastrar. Nessa primeira versão, registros repetidos nunca atualizam insumos existentes, nem reativam insumos inativos. Embalagens de compra não fazem parte da planilha. Se faltar um limite, a prévia sinaliza a pendência e permite cadastrar a linha válida. Use **Editar insumos** para abrir a lista de pendências e **Definir limites** no insumo. O aviso também aparece na Visão Geral do Estoque até que os limites sejam preenchidos.

A tela `views/ImportItemsView.vue` usa `composables/useItemImport.ts` para pedir a prévia e confirmar a seleção via `import-service.ts`. A API lê o multipart com limite, usa `core/tabular.py` para CSV/XLSX e valida as linhas em `inventory/services/imports.py` usando `CreateItemRequest`. Na confirmação, o arquivo é enviado novamente: a API verifica conteúdo, associação de colunas, duplicatas e seleção. `items.stage_item` aplica as regras do cadastro manual, gera auditoria e lançamento inicial de estoque; o lote inteiro é confirmado em uma única transação. Se qualquer linha falhar, a transação é revertida. O arquivo não é armazenado.

As rotas são `GET /api/v1/inventory/items/import/template`, `POST /preview` e `POST /confirm`, todas sob `/items/import`. As duas rotas POST recebem `file` e `mapping` (JSON); a confirmação também recebe `file_hash` e `lines` (JSON com os números da prévia). Não há tabela nova: a auditoria existente registra cada criação e saldo inicial.
