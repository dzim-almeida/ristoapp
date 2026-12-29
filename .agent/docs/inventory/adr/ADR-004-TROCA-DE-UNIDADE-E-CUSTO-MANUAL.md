# ADR-004 — Troca de unidade em insumo já movimentado e ajuste manual do custo médio

| Campo | Valor |
|-------|-------|
| Status | Aceita: ajuste de custo (2026-12-22); troca de unidade com insumo novo e estorno com compensação (2026-12-23, revisão 1) |
| Módulos | `inventory`, `transactions`, `stock-count`, `tech-spec` (código em `recipes`), `production`, `purchasing` |
| Substitui | Acordo do `inventory`, decisão 12 (na parte "troca só para insumo recém-criado") |
| Afeta | [ADR-001](./ADR-001-CUSTO-MEDIO-UNICO.md): o custo médio móvel continua o único critério, mas passa a poder ser corrigido à mão; plano do time ([`README.md`](../README.md)) §4, §6 e §7 |
| Acordo | [ACORDO-UNIDADE-E-CUSTO](../ACORDO-UNIDADE-E-CUSTO.md) |

> **Revisão 1 (2026-12-23) — insumo novo no lugar da troca no mesmo insumo (decisão do usuário):** a §2.3 e a §2.4 mudam. A troca cria um insumo novo com o nome e o SKU, trava o antigo e passa os vínculos vivos para o novo na mesma transação. Os fardos não são convertidos: são cadastrados de novo. Entra a §2.5 (estorno). As consequências estão na §4.1.

## 1. Contexto

O usuário pediu duas funções: trocar a unidade de medida informando quanto o estoque tem na unidade nova, e mudar o custo médio à mão. Hoje a troca de grandeza (kg para un) só vale para insumo recém-criado, porque fichas, ordens, contagens e compras guardam quantidades na unidade-base. O custo médio só muda por entrada com custo ou estorno.

## 2. Decisão

1. **O livro-razão continua imutável.** As duas funções gravam lançamentos novos; nenhum lançamento antigo é alterado.
2. **Ajuste de custo:** tipo novo `cost_adjustment`, com quantidade zero e valor igual à diferença do estoque. Fica fora do CMV, em parcela própria.
3. **Troca de unidade:** vale para insumo comprado e ativo. Cria um **insumo novo** ligado ao antigo, que fica travado. A proporção sai do saldo antigo ÷ quantidade nova informada. O valor do estoque passa inteiro.
4. **Quem aponta para o insumo antigo passa para o novo na mesma transação:** fichas, limites, preços de fornecedor e documentos em andamento. O `inventory` não importa os outros módulos: cada um registra o seu conversor no `main.py`, como já faz `register_usage_check`.

5. **Estorno depois de um ajuste de custo:** o custo corrigido continua valendo, e uma linha de compensação ligada ao estorno fecha o livro com o valor do estoque.

## 3. Alternativas consideradas

| Alternativa | Por que não |
|-------------|-------------|
| Editar o custo médio sem lançamento | O valor do estoque deixa de fechar com o livro-razão, o problema que a ADR-001 eliminou |
| Reescrever os lançamentos antigos na unidade nova | Quebra a imutabilidade e muda relatórios já fechados |
| Bloquear a troca com documento em andamento | Recomendada pelo agente; o usuário preferiu converter |
| Trocar a unidade no mesmo insumo (versão anterior desta ADR) | Um insumo passaria a ter lançamentos em duas unidades: histórico, última compra, OP concluída e relatório precisariam saber a unidade de cada época |
| Bloquear o estorno depois do ajuste | Deixa um lançamento errado sem correção; o usuário escolheu compensar |
| Travar só os documentos abertos durante a troca | Medido: 147 de 232 compras criadas no mesmo instante ficaram no insumo antigo |
| Diferença do ajuste dentro do CMV | Uma correção de digitação mudaria o CMV do período |

## 4. Consequências

- Lançamento **anterior** a uma troca de unidade não pode mais ser estornado: a correção passa a ser por ajuste. Vale também para cancelar recebimento, contagem ou leitura de etiqueta anteriores à troca.
- O histórico antigo continua na unidade da época.
- A conversão arredonda (fichas em 3 casas, base em 4). A tela mostra o antes e o depois.

### 4.1. Consequências da revisão 1

- O insumo antigo e o novo são dois registros. CMV, consumo e Sugestão de Compras precisam somá-los, pela ligação guardada em `inventory_item_replacements`.
- Todo caso de uso que grava um vínculo com insumo passa a pegar a trava de vínculos da empresa. Tabela nova com chave para `inventory_items` tem de declarar o que faz numa troca: um teste falha até isso acontecer.
- Não há desfazer. O nome e o SKU passam para o insumo novo.

## 5. Como reverter

Remover as rotas basta para parar de usar as funções. Os tipos de lançamento ficam no banco enquanto houver linhas deles.
