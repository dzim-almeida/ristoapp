# Movimentações de Estoque (`transactions`) — Motor transacional

Documento do módulo: como o motor de movimentações funciona. Foi escrito a partir do [acordo](./ACORDO.md) (decisões 1 a 40, com o motivo de cada uma) e da [ADR-001 do `inventory`](../inventory/adr/ADR-001-CUSTO-MEDIO-UNICO.md). Em caso de dúvida, o acordo é a referência; as specs estão em [`@/specs/transactions/`](../../specs/transactions/README.md).

---

## 1. Objetivo e escopo

Nenhum saldo muda sem deixar rastro. Toda adição ou retirada de mercadoria vira um **lançamento** individual e imutável no livro-razão, e o saldo e o valor do estoque são sempre o resultado desses lançamentos.

**Dentro desta fase:**

- Lançar **Entrada, Saída, Perda e Ajuste** por um modal rápido, processado na hora pelo servidor.
- **Histórico** filtrável por período, tipo, categoria e busca, com cards de totais.
- **Estorno** de lançamentos errados pelo administrador, com senha e justificativa.
- **Custo médio móvel** como único critério de valoração do estoque; o preço da última compra vira informação de apoio.

**Fora desta fase** (registrado no acordo §7): lotes, validade e PVPS; transferência entre praças; embalagem comercial no lançamento; identificador do dispositivo; papel "Gerente"; limite de tentativas de senha; prazo e fechamento de período; estorno parcial; motivos em lista fixa e relatórios por motivo; comparação "vs. ontem"; cozinheiro lançando ou consultando movimentações.

## 2. Conceitos

| Conceito | Significado |
|----------|-------------|
| **Livro-razão** | A tabela `stock_movements`, criada na fase 1 do `inventory`. Cada linha é um lançamento; nenhuma linha é alterada ou apagada (gatilhos no banco barram `UPDATE`, `DELETE` e `TRUNCATE`) |
| **Saldo** | Soma das quantidades dos lançamentos do insumo, na unidade base (g, ml ou un). Cada lançamento grava o **saldo depois dele** (`balance_after`); o saldo atual é o da última linha |
| **Custo médio móvel** | A cada entrada com custo: novo custo = (saldo × custo atual + valor da entrada) ÷ (saldo + quantidade da entrada). Baixas não mudam a média, só o saldo. O valor do estoque é saldo × custo médio |
| **Última compra** | Custo por unidade do último saldo inicial ou Entrada não estornados. Só informação para a gerência (precificação, conferência de preço); não entra em nenhum valor |
| **Estorno** | Lançamento novo, com sinal contrário, que anula um lançamento errado. O original continua no histórico, marcado "Estornado" |
| **Código** | `MV-` + 8 caracteres do id do lançamento (`MV-3F2A9C1B`), sem numeração sequencial |

## 3. Tipos de lançamento

| Tipo na tela | Tipo gravado | Sinal | Custo | Motivo |
|--------------|--------------|-------|-------|--------|
| Entrada — Recebimento / Compra | `purchase` | + | Informado: preço por unidade **ou** valor total; maior que zero. Atualiza a média e vira a "última compra" | Opcional |
| Saída — Consumo / Requisição | `production_use` | − | Custo médio do momento (gravado como foto) | Obrigatório |
| Perda — Validade / Descarte | `waste` | − | Custo médio do momento | Obrigatório |
| Ajuste — Balanço de inventário | `stock_adjustment` | + ou − | Acrescentar: preço informado, já preenchido com o custo médio, atualiza a média. Retirar: custo médio do momento | Obrigatório |
| Estorno | `reversal` | Oposto ao original | Copia o custo do original | Justificativa obrigatória |
| Entrada de produção | `production_output` | + | Custo real da ordem de produção: Σ das baixas ÷ rendimento; atualiza a média do semi-preparado. Só o `inventory/public.py` grava, sempre com a origem e o código da OP; não é estornável (Transactions 11) | O da OP |

Os tipos `initial_balance` (cadastro do insumo) e `reversal` da troca de unidade base continuam como na fase 1. A Saída e a Perda de uma ordem de produção usam `production_use` e `waste`, com origem e referência da OP, e também não são estornáveis (Transactions 11).

### 3.1. Regras comuns

- **O tipo é a categoria obrigatória**: sem escolher um tipo não há lançamento.
- **Quantidade** sempre positiva no formulário, em kg/g, L/ml ou un, na grandeza do insumo: até 3 casas em kg, L e un; só inteiros em g e ml. O sinal vem do tipo (no Ajuste, de "Acrescentar" ou "Retirar"). Gravada na unidade base.
- **Saldo nunca negativo.** Saída, Perda, Ajuste para retirar e Estorno que deixariam o saldo abaixo de zero são recusados, com o saldo disponível na mensagem. O atalho "Tudo" preenche o saldo inteiro exato (como o motor só grava gramas e mililitros inteiros, o saldo sempre cabe nas 3 casas de kg e L; a exceção é um resíduo de fração de grama vindo do cadastro, acordo §6.1).
- **Insumo inativo** não recebe lançamentos.
- **Motivo** de 3 a 200 caracteres onde é obrigatório (até 200 onde é opcional); **observações** opcionais, até 1.000.
- Cada lançamento guarda data e hora, quem lançou (id e nome da época), tipo, quantidade digitada e unidade, quantidade na base, custo unitário, valor total, custo médio e saldo depois dele, motivo e observações.
- Todo lançamento **trava o insumo** no banco durante a gravação: dois lançamentos simultâneos no mesmo insumo nunca calculam saldo ou custo a partir do mesmo estado.

### 3.2. Exemplo

Filé Mignon com 45,5 kg a R$ 89,90/kg (R$ 4.090,45).

| Lançamento | Saldo depois | Custo médio depois | Valor do estoque |
|------------|--------------|--------------------|------------------|
| Entrada de 15 kg a R$ 100,00/kg (R$ 1.500,00) | 60,5 kg | R$ 92,40/kg | R$ 5.590,45 |
| Saída de 10 kg (R$ 924,04 pelo custo médio) | 50,5 kg | R$ 92,40/kg | R$ 4.666,41 |

Entrou R$ 1.500,00, saiu R$ 924,04: o valor do estoque fecha com o livro-razão. A exceção é o estorno de uma entrada depois de baixas (§4).

## 4. Estorno

Correção de erro humano sem apagar nada.

| Regra | Como funciona |
|-------|---------------|
| Quem | Só o **administrador**. O botão não aparece para os outros papéis e a API recusa |
| Reautenticação | A cada estorno, o administrador digita a **própria senha** no diálogo; senha errada não grava nada |
| Justificativa | Obrigatória, de 10 a 500 caracteres (sem contar espaços nas pontas), validada no servidor e gravada no lançamento de estorno com data, hora e nome do administrador |
| O que pode | Entrada, Saída, Perda e Ajuste, **uma única vez** e **por inteiro**. Saldo inicial e estornos não são estornáveis. Correção parcial = estornar e lançar o valor certo |
| Quando | Sem prazo. Insumo inativo precisa ser reativado antes. O estorno também não pode deixar o saldo negativo |
| Custo médio | Recalculado **como se o lançamento estornado nunca tivesse existido** |

**Exemplo do erro de digitação.** Saldo de 45,5 kg a R$ 89,90/kg. Uma Entrada de 15 kg é digitada a R$ 899,00/kg em vez de R$ 89,90, e o custo médio vai a R$ 290,50/kg. Depois saem 10 kg. Ao estornar a Entrada, o saldo vai a 35,5 kg e o custo médio volta a **R$ 89,90/kg**. A saída de 10 kg continua registrada com o custo da época (R$ 290,50/kg): o histórico mostra o que foi gravado, e o custo daqui em diante fica certo.

**Limitação aceita (acordo, decisão 13).** Como a saída intermediária não é recalculada, a soma do livro deixa de bater com o valor do estoque:

| Conta | Valor |
|-------|-------|
| Valor do estoque (35,5 kg × R$ 89,90) | R$ 3.191,45 |
| Soma dos valores do livro (4.090,45 + 13.485,00 − 2.905,03 − 13.485,00) | R$ 1.185,42 |
| Diferença: 10 kg × (R$ 290,50 − R$ 89,90) | R$ 2.006,03 |

O CMV pelo estoque (inicial + compras − final) dá o valor certo (R$ 899,00); o card de Saídas e a soma das baixas ficam com o custo da época (R$ 2.905,03). A diferença é sempre calculável pelo livro (soma dos valores − saldo × custo médio) e fica para o futuro relatório de CMV, como "ajuste de reavaliação". Sem baixas entre o erro e o estorno, as duas contas continuam batendo.

Para prevenir esse erro, o modal avisa (sem bloquear) quando o preço difere mais de 50% da última compra.

## 5. Permissões

| Ação | Admin | Estoquista | Cozinheiro |
|------|:-----:|:----------:|:----------:|
| Ver a página de Movimentações, o histórico e os cards | ✅ | ✅ | ❌ (item fora do menu; a API responde `403`) |
| Lançar Entrada, Saída, Perda e Ajuste | ✅ | ✅ | ❌ |
| Estornar | ✅ | ❌ | ❌ |

Toda consulta e escrita é filtrada pela empresa do usuário logado; nenhum dado passa entre restaurantes.

## 6. Modelo de dados

O motor vive **dentro do módulo `inventory`** (arquivos `movements` próprios; rotas em `/api/v1/inventory/movements`) e usa a tabela `stock_movements` da fase 1, com uma migração que só acrescenta:

| Coluna nova | Conteúdo |
|-------------|----------|
| `reason` | Motivo ou justificativa do estorno (até 500) |
| `notes` | Observações (texto livre) |
| `actor_name` | Nome de quem lançou, na época |
| `balance_after` | Saldo do insumo depois do lançamento, na unidade base |

| Índice novo | Para quê |
|-------------|----------|
| Único parcial em `reversal_of_id` | Impede dois estornos do mesmo lançamento, inclusive com dois cliques simultâneos |
| Empresa + data | Histórico e cards por período |

A busca do histórico não tem índice próprio: ela procura por "contém" no insumo, no SKU e no usuário e por "começa com" no código, tudo num `OU`, e nesse formato o Postgres não usaria um índice. Ela lê os lançamentos da empresa, o que é rápido no volume de um restaurante. Se ficar lenta, a melhoria prevista é um índice de trigramas (`pg_trgm`) (acordo, decisão 29).

As linhas que já existem recebem `actor_name` e `balance_after` na própria migração, que desliga **só** o gatilho de `UPDATE`, preenche, religa e confere (soma das quantidades = último `balance_after` por insumo), tudo numa transação. A aplicação nunca desliga gatilhos.

Do lado do `inventory` (ADR-001), a coluna `valuation_method` e a rota de troca de regra saem; a resposta do insumo passa a trazer `average_cost` e `last_purchase_cost`.

## 7. Desempenho do saldo

Antes, a lista de insumos e o card de valor total somavam **todo o livro-razão da empresa** a cada consulta, o que cresce sem limite com o motor ligado. Agora o saldo e o custo médio de cada insumo saem da **última linha** dele, lida pelo índice `(item_id, entry_number)`: o custo da leitura não depende do tamanho do histórico.

O saldo continua sem campo editável: o livro-razão é a única fonte, e um teste confere que a soma das quantidades é igual ao último `balance_after`.

## 8. API

| Método | Rota | Papéis | O quê |
|--------|------|--------|-------|
| `POST` | `/movements` | admin, estoquista | Lança um dos quatro tipos; o corpo muda conforme `movement_type` |
| `GET` | `/movements` | admin, estoquista | Histórico paginado, mais recente primeiro. Filtros: `search` (insumo, SKU, usuário, código a partir de 4 caracteres), `movement_type`, `category_id`, `item_id`, `created_from` e `created_to` (data e hora com fuso; o navegador calcula o dia local) |
| `GET` | `/movements/summary` | admin, estoquista | Cards do período |
| `POST` | `/movements/{movement_id}/reversal` | admin | Estorno, com `password` e `reason` |

O modal busca o insumo pela lista que já existe (`GET /items?search=`).

| Status | Códigos |
|--------|---------|
| `404` | `ITEM_NOT_FOUND`, `MOVEMENT_NOT_FOUND` |
| `409` | `ITEM_INACTIVE`, `INSUFFICIENT_STOCK`, `MOVEMENT_NOT_REVERSIBLE`, `MOVEMENT_ALREADY_REVERSED` |
| `422` | `UNIT_NOT_ALLOWED`, `INVALID_PASSWORD` (no campo da senha; nunca `401`, que a tela trata como sessão expirada), `VALIDATION_ERROR` |
| `403` | `FORBIDDEN_ROLE` |

## 9. Telas

Telas do Figma em [`figma/LINKS.md`](./figma/LINKS.md); o que o Figma mostra e foi cortado está no acordo (decisões 4, 22, 27, 33 e 34).

### 9.1. Movimentações (`/movimentacoes`)

- Cabeçalho "Movimentações", subtítulo "Acompanhe as entradas, saídas, perdas e ajustes do estoque." e botão "Nova Movimentação".
- **Cards** do período escolhido (padrão: hoje): Total de entradas, Saídas e Perdas / Desperdício em R$, líquidos de estorno, e Estornos realizados ("N estornos"). Ajustes ficam fora dos cards.
- **Filtros** visíveis: busca, Tipo, Categoria e Período ("Hoje", "Últimos 7 dias", "Este mês", "Personalizado" com calendário de início e fim), guardados na URL.
- **"Histórico de movimentações"**: Código / Data · Insumo / Categoria · Tipo (selo, e "Estornado" no original) · Quantidade (com sinal e cor) · Valor (total e custo unitário) · Usuário · Motivo · menu "Ver detalhes" e "Estornar" (admin). Paginação no rodapé.
- **Painel "Detalhes do lançamento"** com todos os campos, observações, saldo depois e o vínculo entre original e estorno.
- Card "Como realizar um estorno?".

### 9.2. Modal "Nova Movimentação"

Painel lateral, na ordem: tipo (4 cartões) → insumo (busca com sugestões; mostra saldo, custo médio e última compra) → direção (só Ajuste) → unidade → quantidade com prévia ("Entrada: +15 kg · Novo saldo: 60,5 kg") → custo (conforme o tipo, §3) → motivo → observações → responsável (usuário logado) → aviso de que o lançamento não é editável → "Confirmar". Saldo insuficiente aparece na prévia e desabilita o botão.

### 9.3. Diálogo "Estornar lançamento"

Resumo do original, efeito no saldo atual ("O saldo de Filé mignon passa de 60,5 kg para 45,5 kg."), justificativa com contador, "Sua senha", aviso de que o original não é apagado e "Confirmar estorno".

### 9.4. Componentes novos

`BaseDateRangePicker` (período) e `BaseCombobox` (busca do insumo), na spec UI-06, sobre o `reka-ui` já instalado.

## 10. Implementação

Onze specs, numa série na branch `feat/transactions` (acordo §5 e [roteiro](../../specs/transactions/ROTEIRO-IMPLEMENTACAO.md)): Auth 16 → Inventory 09 → Inventory 10 → Transactions 01 a 04 (backend) → UI-06 → Transactions 05 a 07 (frontend). A série termina com a verificação ponta a ponta do roteiro §4.
