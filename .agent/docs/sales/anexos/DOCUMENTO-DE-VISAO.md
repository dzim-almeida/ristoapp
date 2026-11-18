# Vendas e baixa de estoque — Documento de Visão

> **Cópia** do Claude Docs de 2026-11-17 (<https://claude.ai/artifact/A1Qb5BCUC5gRSzEEqkZBVq>), feita em 2026-11-18 para o planejamento não depender de um link externo. O conteúdo é o original, sem edição. Os "Pontos técnicos para o ACORDO" no fim foram respondidos no [acordo](../ACORDO.md); o texto abaixo não é atualizado. **Divergência conhecida:** o documento diz que o estorno de vendas é "sem senha"; o usuário decidiu em 2026-11-18 que **a senha do admin é exigida** ([ADR-001](../adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md), decisão 2).

## O problema

Hoje o estoque do RistoApp só sobe: entra o que o restaurante compra, mas nada sai quando um prato é vendido. O sistema conhece a receita de cada prato (a ficha técnica), mas não sabe quantos pratos foram servidos. Os insumos ficam "para sempre" no estoque, mesmo depois de consumidos.

Isso custa dinheiro ao restaurante de quatro formas:

- **Valor do estoque inflado.** O sistema mostra mais mercadoria, e mais dinheiro parado, do que existe de verdade.
- **Alertas de reposição errados.** O insumo que acabou ainda aparece como "em dia", e a falta só é descoberta na cozinha.
- **Sem custo real das vendas (CMV).** O restaurante enxerga o custo teórico das fichas, mas não o que de fato foi consumido no período.
- **Compras no escuro.** Quem decide o que comprar não confia no saldo e acaba conferindo tudo à mão.

## A visão

**Cada prato vendido passa a dar baixa nos insumos que ele consome, com poucos cliques e sem depender de integração com o sistema de caixa.** O administrador leva o relatório de vendas do período que quiser (ou digita as quantidades), confere o resumo e confirma. O estoque se atualiza usando as receitas já cadastradas.

Três benefícios para o restaurante:

- **Estoque que reflete a realidade**, com valor, saldos e alertas de reposição confiáveis.
- **Consumo real à vista**: quanto de cada insumo as vendas do período exigiram e quanto isso custou.
- **Controle de quem decide**: o administrador escolhe quando e como lançar, no ritmo do negócio (todo dia, toda semana ou todo mês).

## Quem usa

O módulo é operado **somente pelo administrador** do restaurante. Ele já é quem cadastra a equipe e estorna lançamentos no sistema, e é quem tem o relatório de vendas em mãos.

O que o administrador precisa:

- Lançar as vendas **rápido**, sem refazer configuração a cada vez.
- **Enxergar o efeito** antes de confirmar, para não ser surpreendido.
- **Desfazer** um lançamento errado inteiro, sem apagar nada na mão.

Estoquista e cozinheiro continuam consultando o estoque, mas não lançam vendas.

## Como funciona no dia a dia

O administrador lança as vendas por um de dois caminhos. Os dois terminam na mesma conferência antes de qualquer baixa.

**Caminho 1 — Importar o relatório do caixa**

1. Envia a planilha de vendas (CSV ou Excel) gerada pelo caixa **por produto**. PDF não é aceito, e um relatório agrupado por categoria é recusado com orientação.
2. Informa o período das vendas, porque o arquivo não traz as datas. O sistema já propõe o período a partir do último lançamento (por exemplo, "de 17/11 até ontem"). Na primeira vez, confirma quais colunas são o código, o nome e a quantidade do produto. O sistema guarda essa escolha para as próximas.
3. Liga cada produto do relatório a uma ficha técnica (pratos), a um insumo do estoque (bebidas e itens de revenda, 1 vendido = 1 baixado) ou marca como "Ignorar" (combos, adicionais, embalagem, opções como "ponto da carne"). O sistema sugere "Ignorar" e a ficha pelo nome, com "aceitar todas as sugestões", e mostra os mais vendidos primeiro, enquanto a cobertura da receita vai subindo. O que já foi ligado fica salvo mesmo que o administrador saia sem confirmar, e nas vezes seguintes só aparecem os produtos novos.
4. Vê a conferência: quanto de cada insumo vai sair, o custo, as divergências previstas e o aviso se o período já tiver vendas lançadas. Em "Ver tudo", cada semi-preparado mostra de qual lote vai sair (por exemplo, "Molho da casa: 1,2 L do lote OP-2026-084, vence 20/11").
5. Confirma. O estoque é atualizado, e a tela de resultado mostra os insumos que ficaram abaixo do mínimo (com atalho para o estoque), o consumo e o custo do período.

**Caminho 2 — Registrar manualmente**

Para quem não tem relatório utilizável, o administrador abre uma lista com os pratos e os itens de revenda, informa a quantidade vendida de cada um e o período, e segue para a mesma conferência e confirmação.

Um lançamento de rotina deve levar poucos minutos. A tela mostra até quando as vendas já foram lançadas, para o administrador perceber se ficou algum período sem registro.

## Regras de negócio

A falta de saldo nunca impede o lançamento, e tudo o que muda o estoque aparece na conferência antes de confirmar. As regras abaixo valem para qualquer caminho de entrada.

| Situação | O que o sistema faz |
|----------|---------------------|
| Falta saldo de um insumo para cobrir a venda | Baixa até zerar e registra a diferença como **divergência**. A conferência já avisa antes de confirmar ("Frango: faltam 2,3 kg"). |
| Divergência registrada, e depois o saldo entra (compra esquecida) | O administrador usa "Resolver divergência" e a baixa pendente é aplicada. |
| Produto do relatório sem vínculo | Precisa ser ligado a uma ficha técnica, a um insumo (bebidas e revenda) ou marcado como "Ignorar" antes de confirmar. O produto é reconhecido pelo código do caixa, e a escolha fica lembrada. |
| Produtos marcados como "Ignorar" | A conferência mostra a **cobertura**: quanto da receita e das unidades gera baixa e quanto está em "Ignorar" (por exemplo, "92% da receita gera baixa; 8% está em Ignorados, R$ 740"). Assim o administrador vê quando o estoque vai se afastar da realidade. |
| Quantidade quebrada (por exemplo, 6,5 pizzas) | Aceita. A baixa é 6,5 vezes a ficha. |
| O mesmo arquivo é enviado duas vezes | Bloqueado: o sistema reconhece o arquivo repetido. |
| O período se sobrepõe a vendas já lançadas | Só avisa, mostrando o que já foi lançado (por exemplo, "já existem vendas de 16/11"), e o administrador decide. Não bloqueia nem substitui: lançar o dia 16 e depois o período de 15 a 17 baixaria o dia 16 duas vezes, mas dois relatórios do mesmo período (salão e delivery) também podem ser legítimos. |
| Lançamento feito por engano | O administrador estorna o lançamento inteiro, e o estoque volta ao que era. Pede só a justificativa, depois de um resumo do que será desfeito, sem senha. As linhas de baixa não podem ser estornadas uma a uma em Movimentações. |
| Quem pode lançar e estornar | Somente o administrador. |

**Semi-preparados na venda (molhos, bases)**

- A venda baixa só o semi-preparado que está na ficha, nunca os ingredientes dele, que já saíram na produção. A ordem é a da Saída manual do estoque: primeiro o saldo "Sem lote", depois o lote válido que vence antes. Vencido nunca sai, e só o guardado é tocado.
- A venda ignora as reservas de ordens de produção, porque o prato já foi servido. Se a ordem ficar sem cobertura, ela avisa na conclusão.
- Se só havia lote vencido, o sistema não baixa do vencido e registra uma divergência com o motivo "só havia lote vencido". O administrador descarta o lote e resolve.

## O que está dentro e fora

| Dentro do módulo | Fora do módulo |
|------------------|----------------|
| Importação de relatório de vendas por produto em CSV ou Excel, com o período informado na tela | Integração automática com sistemas de caixa ou aplicativos de delivery |
| Registro manual de vendas por prato e por item de revenda | Relatórios em PDF |
| Baixa dos insumos conforme a ficha técnica de cada prato, com quantidades quebradas (6,5 pizzas) | Combos (como o rodízio), que ficam como "Ignorar" por enquanto |
| Bebidas e itens de revenda ligados direto a um insumo (1 vendido = 1 baixado) | Meia porção como fração da ficha inteira: cada "1/2 ..." precisa de ficha própria ou ser ignorado |
| Conferência antes de confirmar (com a cobertura da receita), divergências e estorno do lançamento | Contagem física do estoque (fica para a segunda fase) |
| Aviso de sobreposição de período, histórico de lançamentos, lembrete de vendas atrasadas e aviso de saldo desatualizado | Custo da baixa pela data da venda (usa o custo médio do dia do lançamento) e substituição automática de um lançamento sobreposto |

## Fases de entrega

1. **Fase 1 — Vendas e baixa de estoque.** Importação por planilha, registro manual, ligação produto → ficha ou insumo, conferência com cobertura, divergências e estorno. Entrega o resultado principal: estoque que acompanha as vendas. Inclui a experiência de uso que torna o lançamento rápido:
   - parear primeiro os produtos mais vendidos, com a cobertura da receita subindo à medida que avança;
   - sugestões automáticas de "Ignorar" e de ficha, com "aceitar todas as sugestões";
   - período já preenchido a partir do último lançamento;
   - pareamento salvo na hora, mesmo sem confirmar;
   - tela de resultado com insumos abaixo do mínimo, consumo e custo do período;
   - histórico de lançamentos (período, quem lançou, cobertura e situação), com o estorno;
   - mensagens de erro que dizem o que fazer, como "gere o relatório agrupado por Produto/Serviço";
   - aviso de saldo desatualizado ao lado do saldo, nas telas do estoque e no aparelho da cozinha ("vendas lançadas até 10/11, há 7 dias"), e lembrete na tela do estoque quando as vendas estão atrasadas ("Última venda lançada há 9 dias").
2. **Fase 2 — Contagem física.** O administrador conta o estoque por categoria, e o sistema compara com o saldo esperado. A diferença mostra desperdício e variação de porção (o CMV real) e ajuda a fechar divergências antigas.

A ordem de uso recomendada para um restaurante novo: fazer uma contagem inicial para partir de um estoque correto, lançar vendas no ritmo que preferir e, na fase 2, contar periodicamente para calibrar.

## Como saberemos que deu certo

Metas propostas, a validar com os restaurantes depois das primeiras semanas de uso:

- **Rapidez:** um lançamento de rotina, com o arquivo já conhecido, leva até 5 minutos.
- **Cobertura:** depois do primeiro mês, mais de 90% da receita e das unidades vendidas geram baixa.
- **Divergências em queda:** a cada lançamento, menos insumos com divergência que no anterior, e as antigas resolvidas.
- **Uso regular:** o intervalo entre lançamentos fica dentro do ritmo que o próprio administrador escolheu, sem avisos de atraso frequentes.
- **Estoque mais confiável:** na fase 2, a diferença entre o saldo do sistema e a contagem física diminui a cada contagem.

## Premissas, riscos e limitações

- **Depende das fichas técnicas.** Só dá baixa certa para pratos que têm ficha cadastrada e fiel à realidade. Ficha desatualizada gera baixa desatualizada.
- **O estoque começa defasado.** Sem uma contagem inicial, as primeiras importações vão gerar muitas divergências. A fase 2 ajuda, e a recomendação é partir de um saldo conferido.
- **Compra lançada depois da venda gera divergência falsa.** A conferência avisa, e "Resolver divergência" corrige.
- **Duplicidade de lançamento.** O relatório traz só totais por produto, sem identificador de venda. Lançar o dia 16 e depois o período de 15 a 17 baixa o dia 16 duas vezes. O sistema só avisa da sobreposição, e o estorno desfaz o erro.
- **Meia porção exige trabalho de cadastro.** Como não há fator de pareamento, cada "1/2 ..." precisa de ficha própria ou ser ignorado. No relatório de exemplo são 17 linhas, cerca de 10% da receita do dia. A sugestão "Duplicar a metade", na ficha técnica, reduz esse trabalho.
- **Custo aproximado.** A baixa usa o custo médio do momento do lançamento, não o do dia da venda. Quanto maior o período lançado de uma vez, maior a diferença.
- **Consumo por período, não por dia.** O arquivo do caixa não traz datas, só o total de cada produto no período informado. Um lançamento semanal mostra o consumo da semana, não o de cada dia.
- **Validade avaliada na data do lançamento.** Com lançamento semanal, um lote que venceu entre a venda e o lançamento gera uma divergência que não existia no dia. Avaliar pela data da venda seria mais correto, mas mexe mais no estoque, então fica para depois.
- **O saldo reflete as vendas até o último lançamento.** Entre um lançamento e outro, quem consulta o estoque vê um saldo desatualizado. A mitigação é um aviso ao lado do saldo (por exemplo, "vendas lançadas até 10/11, há 7 dias"), sem estimativas.
- **O lote da baixa é uma convenção.** O relatório do caixa não traz lote, então o sistema baixa pela ordem automática ("Sem lote", depois o lote válido que vence antes). Se a cozinha usar outro pote primeiro, o saldo total continua certo, mas o saldo por lote se afasta da prateleira. A correção é manual (Saída e Ajuste com o lote informado) ou, na fase 2, pela contagem.

## Pontos em aberto antes do acordo

**Já resolvido**

- [x] Relatório de exemplo recebido (curva ABC do caixa, de 16/11 e de 15 a 17/11).
- [x] O caixa exporta o relatório por produto em CSV e Excel, além do PDF.
- [x] Bebidas e itens de revenda entram, ligados direto a um insumo.
- [x] Sem fator de pareamento para meia porção, e combos ficam fora por enquanto.
- [x] Linhas com valor zero: o sistema sugere "Ignorar" só para marcadores (valor R$ 0,01 e nomes entre parênteses). As linhas sem preço e sem total não recebem sugestão de "Ignorar": ficam agrupadas no topo do pareamento, com a sugestão normal de ficha pelo nome e o aviso "sem valor de venda, pode ser brinde ou item de combo". A cobertura é mostrada também por unidades, porque a receita não enxerga essas linhas.
- [x] Pizza: "Pizza grande" e "Pizza grande 2 sabores" são contadores (24 pizzas inteiras; 13 pizzas meio a meio = 26 metades) e ficam como "Ignorar", para não contar a pizza em dobro. A cobertura por receita fica um pouco abaixo do real por causa dessa linha, e a tela explica o motivo.
- [x] Rodízio: o combo fica como "Ignorar", e cada prato do rodízio listado sem preço (8 pratos de massa, 36 porções no exemplo) é ligado à sua própria ficha técnica, que o restaurante já tem.
- [x] Estorno de vendas: o administrador vê um resumo do que será desfeito (por exemplo, "lançamento de 15 a 17/11, 48 insumos") e informa só a justificativa, sem senha. O autor e o motivo ficam gravados. As linhas de baixa por venda só se desfazem pelo lançamento inteiro, nunca uma a uma em Movimentações, como já acontece com as da produção.
- [x] Conferência: o resumo aparece primeiro (período e aviso de sobreposição, cobertura da receita e das unidades, consumo e custo, quantos insumos terão divergência ou ficarão abaixo do mínimo). "Ver tudo" abre a tabela por insumo, com os problemas primeiro e um filtro "só com problema".
- [x] Duplicar ficha técnica: sugestão de spec separada, fora deste módulo, com duas ações. "Duplicar" cria a cópia com o nome já preenchido ("Pizza de Calabresa (1)", numerando se já existir). "Duplicar a metade" cria a cópia com o nome "1/2 Pizza de Calabresa" e as quantidades da composição pela metade. O nome vem editável nos dois casos.
- [x] Planilha-modelo do RistoApp: fica fora da fase 1. O caixa já exporta CSV e Excel, e quem não tem relatório usa o registro manual. Reavaliar se algum restaurante aparecer sem relatório utilizável.

**Pontos técnicos para o ACORDO (ainda em aberto)**

- [ ] Livro-razão do estoque: criar um tipo de movimento "consumo por venda" e uma origem de vendas. Hoje ele aceita só uma lista fixa de tipos e a origem "produção", então exige migração e mudança no módulo de estoque (divergência de escopo, a confirmar antes).
- [ ] As linhas de baixa por venda não podem ser estornadas uma a uma, como já ocorre com as da produção.
- [ ] A baixa reutiliza a ordem da Saída manual ("Sem lote", depois o lote válido que vence antes), ignora as reservas de ordens de produção e não toca o separado. Avaliar se a validade pode ser medida pela data da venda numa versão futura.
- [ ] Definir onde mora a divergência (a quantidade não coberta por insumo) e como "Resolver divergência" reaplica a baixa.
- [ ] Gravar uma linha de livro-razão por insumo por lançamento, com o detalhe por produto nas linhas de venda.
- [ ] Confirmar que a baixa usa a quantidade bruta da ficha, e definir o que fazer com ficha inativa. A ficha usada é sempre a atual na hora do lançamento.
- [ ] Módulo operacional: criar uma leitura nova para o aviso "vendas lançadas até X" no aparelho da cozinha, que só fala com as rotas dele.
- [ ] Dependências novas: o projeto não tem hoje biblioteca para ler Excel nem para receber upload de arquivo. Instalar exige confirmação explícita.
- [ ] Registrar a hora do envio do arquivo e a da confirmação de cada lançamento, para medir a meta de rapidez (até 5 minutos). As outras metas já saem da cobertura, das divergências e do histórico de lançamentos.
