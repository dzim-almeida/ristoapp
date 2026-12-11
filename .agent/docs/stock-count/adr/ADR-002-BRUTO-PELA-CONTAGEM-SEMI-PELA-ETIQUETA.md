# ADR-002 — Bruto baixado só pela contagem, semi-preparado pela etiqueta

| Campo | Valor |
|-------|-------|
| Status | **Aceita** (2026-11-30, pelo usuário), com as Revisões 1 a 5 do acordo. Parcialmente revista pela [ADR-003](./ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) (2026-12-06): corte e CMV por ciclo, perda e leitura. Não implementada |
| Módulos | `inventory`, `production`, `stock_count`, `sales`, `recipes` (leitura), `operational` |
| Decisores | Usuário, na conversa de 2026-11-30 |
| Substitui | [ADR-001](../archive/adr/ADR-001-CONTAGEM-COMO-DONA-DA-BAIXA.md) da Contagem, inteira; em parte a [ADR-001 de `sales`](../../sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md), como a anterior já fazia |
| Reverte | Reserva, bloqueio e baixa da OP ([acordo da produção](../../production/ACORDO.md), decisões 4, 5 e 14; a 16 e a 21 mudam) e a separação ([acordo dos lotes](../../production/ACORDO-LOTES.md), decisões 59 a 64, 70 e 73; a 80 muda). Revê as decisões 1, 3, 4, 6, 7, 14, 21, 29 e 34 do [acordo da Contagem](../ACORDO.md) e as 28, 35, 42, 43 e 46 do [acordo do `operational`](../../operational/ACORDO.md) |
| Decisões detalhadas | [Acordo da contagem e da etiqueta](../ACORDO-CONTAGEM-E-ETIQUETA.md), decisões 81 a 141 (86, 98 e 103 removidas) |

---

## 1. Contexto

O cliente não quer que as vendas baixem o estoque. A ADR-001 deu a baixa do bruto à contagem, mas deixou a OP baixando o bruto e criou uma saída de serviço para o semi-preparado. O usuário apontou que o ciclo não fechava e propôs imitar a rotina atual da cozinha, que usa o Suflex:

- o bruto é baixado **só pela contagem**, semanal;
- o semi-preparado é baixado **na hora, pela leitura da etiqueta**, inteira, com a pessoa identificada e sem separar uso de perda;
- a OP só registra a produção, e o relatório compara o que ela **estimava** com o que **saiu**;
- as vendas ajudam a achar perda e furto não declarados.

A rotina do Suflex foi descrita pelo usuário. Não se achou documentação pública dele.

O código mostrou que a OP baixa a quantidade **da ficha** (`required_base`, via reserva), não a usada. O "custo real" já é quantidade teórica × custo médio. O livro grava uma estimativa como se fosse fato.

## 2. Decisão

1. **O bruto tem uma baixa só:** a validação da contagem.
2. **O semi-preparado sai na leitura da etiqueta:** a porção inteira, ou a quantidade digitada no lote inteiro. A contagem confere as etiquetas, pesa os potes de lote inteiro e baixa o que sumiu sem leitura.
3. **A OP não reserva, não bloqueia e não baixa o bruto.** Conclui, cria o lote com o custo da ficha e guarda a estimativa de consumo.
4. **Estimativa, perda declarada e vendas só explicam.** Nenhuma grava no livro.
5. **O semi-preparado guarda valor.** CMV = tudo o que o livro registra, menos compra e saldo inicial, até o **corte**: o primeiro envio da contagem.
6. **A contagem validada pode ser estornada inteira** (mantida da ADR-001), com as etiquetas voltando à situação anterior.
7. **O saldo só se corrige pela contagem ou devolvendo a etiqueta.** Não há Saída, Perda nem Ajuste manual de bruto ou de semi.
8. **Devolver é ler a própria etiqueta.** No aparelho, qualquer cozinheiro devolve com o próprio PIN, inclusive leitura de OP concluída.
9. **O cozinheiro não vê quantidade em estoque,** só as porções dos semi-preparados, e consulta as movimentações dos cozinheiros.
10. **Toda linha do livro guarda a data do fato,** e o CMV de qualquer período sai dela, com o selo Exato, Rateado ou Estimado.

## 3. Por que o ciclo fecha

> estoque inicial + compras − estoque final = CMV

A igualdade vale por construção, porque toda linha que não é compra nem saldo inicial entra no CMV. O que pode falhar é o estoque final diferir do físico. Por isso o modelo pede três condições: contar **todo** o bruto, conferir as **etiquetas** e **lançar as compras**.

Para cada insumo:

> não explicado = consumo real − estimado das OPs − esperado das vendas − perdas declaradas

## 4. As quatro falhas da análise

| Falha | Aqui |
|-------|------|
| Baixa em dobro | A OP deixa de baixar o bruto. Restam duas contagens do mesmo insumo (a segunda exige recontagem) e a compra em volta da medição (data de recebimento) |
| Custo da OP | O lote nasce com o custo da ficha, e a diferença aparece na contagem. O total do CMV não cria nem some com valor |
| Contagem sem estorno | Estorno da contagem inteira |
| Livro sem data do fato | Toda linha ganha a data do fato: corte, recebimento ou momento da ação. A ordem do livro, o saldo e o custo médio não mudam |

## 5. Alternativas consideradas

| Alternativa | Por que não |
|-------------|-------------|
| ADR-001 (OP baixa o bruto, saída de serviço com pendência) | Depende de o admin lembrar quanto já tinha saído para a OP, bloqueia a produção por saldo e não cobre a etiqueta esquecida |
| Plano da análise (OP baixa até o saldo e guarda a falta) | Mantém a OP como segunda dona do bruto e cria a pendência "falta de OP" |
| Semi-preparado só em quantidade, sem valor | Mais simples e resistente à contagem parcial, mas o CMV inclui o semi ainda na geladeira (R$ 172,00 contra R$ 140,00 na semana simulada). É o plano B se a conferência de etiquetas for inviável |
| Perda do bruto baixando na hora | Mesmo saldo final, mas uma segunda dona da baixa e a pergunta "antes ou depois da medição?" |
| Lote inteiro sempre em porções | Etiqueta e quantidade sempre iguais, mas obriga a porcionar tudo, com limite de 50 etiquetas por OP |
| Fechar o CMV na validação | Uma OP concluída entre o envio e a validação muda a semana (de R$ 140,00 para R$ 76,00 no exemplo) |
| Ajuste manual do semi | Muda o saldo do lote sem tocar nas etiquetas |
| Manter as vendas como baixa | É o que o cliente rejeitou |

## 6. Consequências

**Positivas**
- Cada insumo tem uma regra de baixa, e erro de ficha ou de venda não corrompe o saldo do bruto.
- Saem reserva, saldo livre, bloqueio da OP, separação, devolução e saída de serviço.
- Retirar antes de abrir a OP deixa de causar baixa em dobro.

**Negativas e limites**
- **Saldo do bruto só vale logo após contar.** Alerta de mínimo e valor do estoque ficam altos no meio da semana, mais do que na ADR-001, porque a OP também não baixa.
- **A gerência descobre na contagem.** O bruto é rastreado por período, sem dia nem pessoa.
- **Contagem parcial distorce o CMV** (a produção é creditada e o bruto não contado não é debitado). A tela marca "parcial" e não mostra o CMV fechado.
- **OP aberta na contagem** joga valor para a semana: +R$ 40,00 numa, −R$ 40,00 na outra, no exemplo. Corrige-se sozinho.
- **Custo médio periódico.** A compra feita depois da OP faz média com insumo já usado. A diferença de preço cai no CMV.
- **Compra nunca lançada** reduz consumo e CMV. O sistema alerta quando o real fica abaixo do estimado; fora disso, resta o atestado. A lançada depois da validação se corrige na semana seguinte.
- **Sem vendas**, o insumo de uso direto aparece inteiro como não explicado.
- **Uso e perda do semi ficam juntos.**
- **Uma foto do QR também devolve.** A contagem aponta a etiqueta devolvida que não está na geladeira.
- **O dia exato só existe com contagem completa diária.** Sem ela, o CMV diário é rateado ou estimado e serve para tendência.
- **Contar menos pode mudar o valor do CMV**, não a quantidade, quando o preço muda entre as contagens (acordo, C28).
- **Volume:** 29 specs propostas, contra 17 da ADR-001, porque a OP, a cozinha e as leituras do cozinheiro também mudam.
- Desfaz partes implementadas e verificadas de `production`, `inventory` e `operational`. Não há dados reais.

## 7. Dependências novas

`stock_count` → `production` (estimativa das OPs), `stock_count` → `sales` (esperado) e `stock_count` → `recipes` (uso direto ou só em sub-receita), só por `public.py`. Nenhum desses módulos importa o `stock_count`: não há ciclo.

## 8. Como reverter

Antes de dados reais: não aplicar a migração que remove reservas e separações (última spec da série) e voltar a OP ao contrato anterior. Depois dela, só com migração nova.

## 9. Atualizações aplicadas na aceitação (2026-11-30)

- `AGENT.md` §1, `rules/backend-architecture.md` §4 e `docs/stock-count/README.md`.
- Status da [ADR-001](../archive/adr/ADR-001-CONTAGEM-COMO-DONA-DA-BAIXA.md), do [acordo da baixa](../archive/ACORDO-BAIXA.md) e do [planejamento anterior](../archive/PLANEJAMENTO-BAIXA.md): substituídos.
- Notas de revisão nos acordos de `production` (os dois), `operational`, `sales` e Contagem, e na ADR-001 de `sales`.
- Índices das specs de `stock-count` e `inventory`.

**Pendente:** reescrever a Inventory 28, que segue suspensa. O contrato do `inventory` na regra e o `CODEMAP.md` mudam com cada spec.
