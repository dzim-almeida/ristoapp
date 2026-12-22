# ADR-004 — Troca de unidade em insumo já movimentado e ajuste manual do custo médio

| Campo | Valor |
|-------|-------|
| Status | Aceita na parte do ajuste de custo (2026-12-22); a troca de unidade segue proposta |
| Módulos | `inventory`, `transactions`, `stock-count`, `tech-spec` (código em `recipes`), `production`, `purchasing` |
| Substitui | Acordo do `inventory`, decisão 12 (na parte "troca só para insumo recém-criado") |
| Afeta | [ADR-001](./ADR-001-CUSTO-MEDIO-UNICO.md): o custo médio móvel continua o único critério, mas passa a poder ser corrigido à mão; plano do time ([`README.md`](../README.md)) §4, §6 e §7 |
| Acordo | [ACORDO-UNIDADE-E-CUSTO](../ACORDO-UNIDADE-E-CUSTO.md) |

## 1. Contexto

O usuário pediu duas funções: trocar a unidade de medida informando quanto o estoque tem na unidade nova, e mudar o custo médio à mão. Hoje a troca de grandeza (kg para un) só vale para insumo recém-criado, porque fichas, ordens, contagens e compras guardam quantidades na unidade-base. O custo médio só muda por entrada com custo ou estorno.

## 2. Decisão

1. **O livro-razão continua imutável.** As duas funções gravam lançamentos novos; nenhum lançamento antigo é alterado.
2. **Ajuste de custo:** tipo novo `cost_adjustment`, com quantidade zero e valor igual à diferença do estoque. Fica fora do CMV, em parcela própria.
3. **Troca de unidade:** vale para qualquer insumo comprado e ativo. A proporção sai do saldo antigo ÷ quantidade nova informada. O valor do estoque não muda.
4. **Quem guarda quantidade na unidade antiga é convertido na mesma transação:** fichas, fardos, limites, preços de fornecedor e documentos em andamento. O `inventory` não importa os outros módulos: cada um registra o seu conversor no `main.py`, como já faz `register_usage_check`.

## 3. Alternativas consideradas

| Alternativa | Por que não |
|-------------|-------------|
| Editar o custo médio sem lançamento | O valor do estoque deixa de fechar com o livro-razão, o problema que a ADR-001 eliminou |
| Reescrever os lançamentos antigos na unidade nova | Quebra a imutabilidade e muda relatórios já fechados |
| Bloquear a troca com documento em andamento | Recomendada pelo agente; o usuário preferiu converter |
| Diferença do ajuste dentro do CMV | Uma correção de digitação mudaria o CMV do período |

## 4. Consequências

- Lançamento **anterior** a uma troca de unidade não pode mais ser estornado: a correção passa a ser por ajuste. Vale também para cancelar recebimento, contagem ou leitura de etiqueta anteriores à troca.
- O histórico antigo continua na unidade da época.
- A conversão arredonda (fichas em 3 casas, base em 4). A tela mostra o antes e o depois.

## 5. Como reverter

Remover as rotas basta para parar de usar as funções. Os tipos de lançamento ficam no banco enquanto houver linhas deles.
