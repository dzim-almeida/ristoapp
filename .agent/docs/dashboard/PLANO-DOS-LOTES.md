# Dashboard — Plano dos lotes

_2026-12-31 · Plano pedido pelo usuário. Tudo acontece na `feat/dashboard`._

## 1. Lotes

| Lote | Entrega | Situação |
|------|---------|----------|
| 1 | Dados que faltavam nos outros módulos: Tech-spec 24, Sales 23 e 24, Inventory 66 e 67, Production 27 | Concluído. Unido à `develop` em 2026-12-31 (migração `3bfe3babe9a6`) |
| 2 | Backend do Painel: leituras que faltam e o módulo `dashboard` ([arquitetura](./ARQUITETURA.md)) | [14 specs](../../specs/dashboard/README.md): **concluídas** em 2026-12-31, com as decisões A a D fechadas. A última, a [Stock-Count 62](../../specs/stock-count/completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md), religou as vendas. |
| 3 | Telas do Painel, conforme o [Figma](./figma/LINKS.md) | [11 specs](../../specs/dashboard/README.md): **concluídas** em 2026-12-31. O que não deu para verificar no navegador: Dashboard 15 §9.1 |
| 4 | Revisão de UX e UI do que os lotes anteriores produziram | Depois do lote 3 |
| — | Suíte completa dos dois lados e um único PR para a `develop` | No fim de tudo |

## 2. Regras de trabalho (usuário, 2026-12-31)

1. **Uma sessão por lote**, em Opus 5.6 com esforço alto. A coordenação valida o que ela entrega.
2. **Spec antes de código:** a sessão escreve as specs do lote, o usuário aprova, e só então ela implementa.
3. **Testes por spec:** só os dos arquivos alterados naquela spec. Nada de suíte por spec.
4. **Suíte por lote:** no fim do lote 2, a do backend, já com as vendas ligadas; no fim do lote 3, a do frontend; antes do PR, as duas.
5. **PR só no fim**, com tudo pronto.

As regras 3 e 4 substituem, nesta série, a suíte por spec do `AGENT.md` §7.

## 3. Lote 4: revisão de UX e UI

> **Concluído em 2026-12-31:** 22 propostas, 21 aprovadas e implementadas. Situação de cada uma: [`REVISAO-UX-LOTE-4.md`](./REVISAO-UX-LOTE-4.md) §6.

Sessão própria, que olha o Painel funcionando no navegador e **propõe** correções. O usuário escolhe o que entra.

- **Fidelidade:** cada tela comparada com o frame do Figma. O resultado pode ser melhor que o Figma, nunca pior.
- **Padronização:** mesmos componentes, espaços, cores, estados e textos do resto do sistema.
- **Nomes:** os mesmos das outras telas (Preparos, Faturamento, Dias sem vendas), na linguagem do restaurante.
- **Experiência:** leitura rápida, caminho até a causa do número, estados sem dado, celular e tablet, teclado e leitor de tela.

A revisão não substitui a conferência com o Figma do lote 3: cada tela já sai de lá fiel ao desenho.

## 4. Guardado para os próximos lotes

| Assunto | Lote |
|---------|------|
| Contagens antigas gravaram o grupo "Produção"; as novas gravam "Preparos". Agrupar pelo id e mostrar o nome atual | 2 |
| Datas das vendas do ciclo: valem os dias confirmados em cada fechamento (`cycle_window`), não o dia da contagem | 2 |
| CMV % de vários ciclos: só os ciclos com vendas confiáveis, dizendo quantos entraram (decisão 222 de vendas) | 2 |
| "Vendas" do caminho e consumo previsto vêm de `sale_posting_lines`; o custo por prato, de `sale_posting_products`. As duas somas não batem: nunca comparar | 2 |
| Leitura nova em `sales`: quanto cada prato vendeu no período, com o mesmo julgamento de `get_sales_summaries` | 2 |
| "Produção" com valor diferente na Contagem e no Painel, por causa do preparo usado em outro preparo (Production 27 §6.4) | 2: mesmo valor nas duas (decisão 23) |
| O que o gráfico de Pratos mostra quando as vendas do período têm problema | 2: só os ciclos confiáveis (decisão 24) |
| Religar a comparação com vendas ([Stock-Count 62](../../specs/stock-count/completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md)) | 2: religada em 2026-12-31, em commit próprio |
| O que o admin faz com as vendas já lançadas (Stock-Count 62 §6.4) | Fechado (D): nada a fazer por causa das porções. A conferência do faturamento já lançado continua como tarefa da publicação |
| Barra de Preparos em "Grupos e insumos": no celular e no tablet, a parte que saiu some de tão fina | 4: item 11 |
| "Preço dos insumos" com menos de 5 linhas deixa um vazio ao lado de "Fornecedores" no computador | 4: item 12 |
| Filtros das listas no celular: até quatro campos empilhados antes da primeira linha | 4: item 13 |
| Gráfico de pratos: prato de custo perto de R$ 0 encosta no eixo | 4: item 20 |
| Tablet: a área de conteúdo tem 24 px de margem no sistema e 32 px no Figma (vale para todas as telas) | 4: não mudar (padrão do sistema) |
| Campo do período: os rótulos "CICLOS" e "MESES" seguem a Dashboard 08; os frames dizem "POR CICLO" e "POR MÊS" | 4: item 17 |
