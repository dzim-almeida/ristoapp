# ADR-003 — O dia de vendas do fechamento é confirmado, e o CMV % só aparece com vendas confiáveis

| Campo | Valor |
|-------|-------|
| Status | **Aceita** (2026-12-30, pelo usuário). Implementada e religada em 2026-12-31 (Stock-Count 62) |
| Módulos | `stock_count`, `sales` |
| Decisores | Usuário, na conversa de 2026-12-28 a 2026-12-30 |
| Revisa | Decisões da contagem **61** (dia sem lançamento é falta), **62** e **131** (janela pelo dia operacional do corte), **135** (CMV %) e **147** (vendas escondidas, ao concluir a série); decisão **24** do [acordo de vendas](../ACORDO.md) (sobreposição só avisa) |
| Decisões detalhadas | [Acordo — vendas de volta à contagem e ao CMV](../ACORDO-VENDAS-E-CMV.md) (205 a 228) |

---

## 1. Contexto

O CMV % divide o CMV fechado entre duas contagens pelo faturamento dos mesmos dias. Hoje o sistema deduz esses dias da hora em que o admin finaliza a contagem. Desde a remodelagem, a finalização pode acontecer horas ou um dia depois da medição, e quem conta antes de abrir tem um dia de venda a menos do que quem conta depois de fechar. O relatório da contagem usa outra regra, pela data da medição.

O resultado, medido com a leitura ligada: o CMV % some nas rotinas mais comuns ou aparece errado sem aviso (8,57% no lugar de 10,71%). Um período lançado duas vezes também dobra o faturamento sem aviso.

## 2. Decisão

1. O fechamento guarda o **último dia de vendas incluído**, sugerido pela hora da medição e **confirmado pelo admin**. CMV % e relatório usam a mesma data.
2. O dia sugerido não entra na conta sem confirmação.
3. O admin pode declarar um **dia sem vendas**, que passa a contar como coberto.
4. Lançamentos com dias em comum **bloqueiam o CMV %** até o admin confirmar que são vendas diferentes ou estornar um.
5. Sem dado confiável, a tela mostra o motivo, nunca um número aproximado.
6. Vendas continuam sem baixar estoque e sem mudar o CMV em R$.

## 3. Alternativas descartadas

| Alternativa | Por que não |
|-------------|-------------|
| Manter o dia pela hora da finalização | É a origem do erro medido |
| Deduzir pela hora da medição, sem confirmar | Acerta a maioria, mas erra calado em quem conta no meio do dia ou abre cedo |
| Horário de abertura cadastrado por empresa | Novo cadastro a manter, e ainda erra em feriado e horário especial |
| Ratear o relatório que atravessa o fechamento | Inventa a venda de cada dia; o número pareceria exato |
| Tratar dia sem lançamento como fechado | Esconde o esquecimento, que é o caso mais comum |
| Somar períodos repetidos com aviso | O usuário escolheu bloquear: o aviso não impede decisão com faturamento dobrado |

## 4. Consequências

- **Positivas:** o CMV % vale para quem conta antes de abrir e depois de fechar; CMV e relatório concordam; todo CMV % ausente tem motivo e caminho para resolver.
- **Negativas:** um passo a mais ao finalizar, e fechamentos antigos sem CMV % até o admin confirmar o dia.
- **Dados:** uma coluna anulável em `stock_count_executions` e duas tabelas novas em `sales`. Nenhuma linha existente muda.

## 5. Como reverter

Desligar `SALES_COMPARISON_ENABLED` volta ao comportamento atual sem migração: baixa, validação e CMV em R$ não dependem das vendas. A coluna e as tabelas podem ficar sem uso.
