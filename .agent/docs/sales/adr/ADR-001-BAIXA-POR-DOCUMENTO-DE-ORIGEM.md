# ADR-001 — Baixa por documento de origem: estorno do lançamento inteiro, com senha, e divergência fora do livro-razão

| Campo | Valor |
|-------|-------|
| Status | **Aceita** (2026-11-19, pelo usuário; a ADR-001 com a senha do admin no estorno). **Substituída em parte** (2026-11-30) pela [ADR-002 da Contagem](../../stock-count/adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md): o lançamento de vendas deixa de gravar no livro-razão. Vale até a Sales 20 |
| Módulos | `sales`, `inventory` (livro-razão e `public.py`), `transactions` |
| Decisores | Jardel Batista |
| Substitui | Nada. Estende a decisão 25 do [acordo da produção](../../production/ACORDO.md) e a decisão 11 do acordo das Movimentações |
| Afeta | `rules/backend-architecture.md` §4 (contrato do `inventory`); `docs/transactions/SUMMARY.md` |

---

## 1. Contexto

O livro-razão do estoque (`stock_movements`) é somente-inserção, e hoje tem duas regras que o módulo de vendas pressiona:

- **Linha com origem nunca muda.** As linhas escritas por um documento de outro módulo (a OP) não podem ser estornadas, nem uma a uma (`reverse_movement` recusa `origin` preenchida; produção, decisão 25). O estorno manual é por linha, só do admin, com senha e justificativa (Transactions 04).
- **O saldo nunca fica negativo.** `CHECK balance_after >= 0`, e a recusa amigável é do caso de uso.

A venda quebra as duas premissas ao mesmo tempo:

1. O administrador lança um período inteiro de vendas de uma vez. Se o lançamento estiver errado (arquivo do período errado, vínculo trocado), o erro está em **dezenas de linhas** de uma vez, e desfazer uma a uma é inviável e perigoso: o custo médio só volta ao certo se o conjunto inteiro for desfeito.
2. A venda acontece no mundo real mesmo quando o sistema não tem saldo (compra ainda não lançada). O documento de visão manda baixar "até zerar" e registrar a diferença como **divergência**, sem impedir o lançamento.

## 2. Decisão

1. **Estorno por documento de origem.** Linhas com `origin = sales` continuam **não estornáveis uma a uma** (a regra atual se mantém, com mensagem própria `SALE_MOVEMENT_NOT_REVERSIBLE`). O módulo dono do documento (`sales`) pode desfazer o **conjunto inteiro** de linhas do seu lançamento por uma função do `inventory/public.py` (`reverse_sale_posting`). A função grava uma linha `reversal` por linha original, na mesma transação, nos mesmos lotes, com o custo médio refeito como se o conjunto nunca tivesse existido (`replay_average` passa a aceitar um conjunto de ids). O índice único `uq_stock_movements_reversal_of_id` continua garantindo um estorno por linha, inclusive sob concorrência.
2. **Com a senha do admin** (decisão do usuário em 2026-11-18, que muda o documento de visão, onde constava "sem senha"). O estorno de um lançamento de vendas pede a senha do próprio admin e a justificativa, depois de um resumo do que será desfeito. O autor e o motivo ficam gravados. É a mesma exigência do estorno de uma linha manual (Transactions 04): o `sales` confere a senha com `verify_user_password`, antes de travar os insumos, e recusa com `422 INVALID_PASSWORD`.
3. **Divergência fora do livro.** O livro nunca guarda a falta. O `inventory` baixa o que o saldo guardado e válido cobre e **devolve o resto** à função chamadora; o `sales` grava a divergência (insumo, pedido, baixado, falta, motivo) e resolve depois chamando a mesma função com a quantidade pendente.
4. **Escopo do conjunto.** O conjunto desfeito por `reverse_sale_posting` é o de um lançamento: as linhas da confirmação e as da resolução de divergências, identificadas pela referência (`origin = sales`, `reference_id` do lançamento).

## 3. Alternativas consideradas

| Alternativa | Por que não |
|-------------|-------------|
| **Gravar a venda como Saída (`production_use`) ou Perda** | Mistura o consumo de vendas com a Saída manual e a OP nos cards, nos filtros e no "Consumo em OP". Perde a referência ao lançamento e impede o estorno do conjunto |
| **Permitir saldo negativo no livro** | Quebra o `CHECK` e todo o cálculo de custo médio e de lotes (que assume saldo não negativo) |
| **Estornar linha a linha pelo `reverse_movement`** | Dezenas de passos, cada um com senha, e o custo médio fica errado se alguma linha for esquecida |
| **Estorno sem senha**, só com justificativa (o que dizia o documento de visão) | O usuário preferiu manter a senha: desfazer dezenas de linhas de uma vez é mais grave que estornar uma linha, então a exigência não pode ser menor |
| **Guardar a divergência no `inventory`** | Faz o livro conhecer um documento de vendas, e a regra de "resolver" é do `sales` |

## 4. Consequências

### 4.1. Positivas

- O administrador desfaz um lançamento errado em um passo, e o estoque volta ao que era, com o custo médio refeito.
- O livro continua somente-inserção e com `balance_after >= 0`.
- O `inventory` continua sem importar o `sales`: o contrato é uma função com tipos próprios, como o da produção.

### 4.2. Negativas e limitações

- O `inventory/public.py` ganha funções de escrita de um segundo módulo, mais um contrato para manter e testar (`test_architecture`).
- Há dois caminhos de estorno (linha manual; lançamento de vendas), os dois com senha e justificativa. A mensagem de uma linha de venda explica o caminho certo.
- A diferença aceita no estorno de uma entrada com baixas no meio (decisão 13 das Movimentações) vale também aqui: as baixas ficam com o custo de quando saíram.
- Estornar um lançamento que ainda tem divergências pendentes cancela as pendências (o `sales` as marca como encerradas).

## 5. Como reverter

Remover `reverse_sale_posting` e a origem `sales` exigiria migrar as linhas existentes. Antes de ter lançamentos reais basta apagar o tipo, a origem e a função. Depois disso, o caminho é manter as linhas e proibir estornos novos.
