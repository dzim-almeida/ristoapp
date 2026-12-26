# Dashboard — Visão de negócio

_2026-12-26 · Status: proposta para validação. Não é acordo nem spec: as recomendações abaixo ainda dependem do usuário._

Wireframe da tela, com dados fictícios: [`previews/painel.html`](./previews/painel.html).

## 1. Em resumo

O Dashboard ocupa o **Painel** (`/painel`), hoje provisório, e responde a três perguntas, nesta ordem:

1. **O que precisa da minha atenção agora?** Avisos e valor em estoque.
2. **Como fui no período?** CMV, faturamento, compras e perdas, contra o período anterior.
3. **Onde está o problema?** Pratos, fornecedores, perdas e preços que explicam o resultado.

Quase todos os dados pedidos já existem no sistema. Quatro pontos mudam o que a tela pode prometer:

| Fato do sistema hoje | Efeito no Dashboard |
|----------------------|---------------------|
| O CMV fecha **de uma contagem completa à outra**, não por mês | O filtro de período precisa de uma regra para os ciclos (§5.2) |
| O insumo comprado só sai do estoque **na contagem** (ou por perda e saída manual) | Entre contagens, o valor em estoque e o "estoque baixo" ficam otimistas (§5.3) |
| O **CMV % sobre o faturamento está desligado** (decisão 147 da Contagem) | Sem ele, o CMV em R$ não diz se o resultado foi bom ou ruim (§5.4) |
| **Só o que a cozinha produz tem validade**; insumo comprado não tem | "Lotes próximos do vencimento" não cobre, por exemplo, o leite comprado (§5.5) |

## 2. Requisitos analisados

### Pedidos do restaurante piloto

| # | Pedido | Situação | Observação |
|---|--------|----------|------------|
| 1 | Valor em estoque por grupo | Dado existe | Falta uma leitura que traga todos os grupos de uma vez |
| 2 | CMV total do período | Dado existe | Depende da regra de ciclos (§5.2) |
| 3 | Navegar por períodos | Novo | Presets, setas e datas livres (§6.2) |
| 4 | Itens do cardápio com maior CMV | Dado existe | É CMV **teórico**: custo da ficha × quantidade vendida (§5.6) |
| 5 | Fornecedores com mais compras | Dado existe | Entrada manual pode não ter fornecedor: aparece como "Sem fornecedor" |
| 6 | Avisos atuais | Quase pronto | Os módulos já calculam os avisos; falta reuni-los |
| 7 | Separar filtro de período e estado atual | Novo | Resolvido pelo layout em duas zonas (§5.1) |

### Propostas do módulo

| Proposta | Como é atendida | Onda |
|----------|-----------------|------|
| 1. Situação atual | Zona "Agora" | 1 |
| 2. Evolução nos últimos meses | Gráfico de evolução, por ciclo ou por mês | 1 |
| 3. Pontos de dor | Avisos, variação contra o período anterior e rankings | 1 |
| 4. Relatórios por período | Botão "Gerar relatório" com o filtro da tela | 2 |
| 5. Análise entre períodos | Período anterior na onda 1; período livre na onda 2 | 1 e 2 |
| 6. Análise completa em poucos cliques | Todo número abre o detalhe já filtrado; análises prontas | 1 e 2 |

## 3. Dados essenciais que o piloto não pediu

| Dado | Por que importa | Onda |
|------|-----------------|------|
| **CMV %** (CMV ÷ faturamento) | R$ 52 mil de CMV é bom ou ruim? Só o percentual responde | 1 |
| **Faturamento do período** | É a base do CMV % e dá escala a compras e perdas | 1 |
| **Perdas em R$ por causa** | É o custo mais direto de cortar | 1 |
| **Confiança do dado** (última contagem, vendas lançadas até) | Sem isso o gestor decide sobre número velho sem saber | 1 |
| **Insumos que encareceram** | Costuma explicar um CMV que subiu sem mudança no cardápio | 2 |
| **CMV real × teórico** | A diferença aponta desperdício, porção errada, ficha desatualizada ou desvio | 2 |
| **CMV por grupo de insumo** | Mostra se o aumento veio de carnes, bebidas ou laticínios | 2 |
| **Dias de estoque** (estoque ÷ CMV por dia) | Revela dinheiro parado | 2 |

O relatório da Contagem já calcula um valor "não explicado". Ele **não deve aparecer como desvio** no Dashboard: com as vendas desligadas, inclui o que foi usado normalmente nos pratos.

## 4. Escopo proposto

Natureza do dado: **Agora** ignora o filtro. **Período** segue as datas escolhidas. **Ciclo** segue as datas, ajustadas às contagens.

Situação: **Pronto** (a API já entrega) · **Leitura nova** (o dado existe, falta somar) · **Decisão** (depende do §5).

### Onda 1 — Painel

| Bloco | Dados | Natureza | Situação | Clique leva a |
|-------|-------|----------|----------|---------------|
| Valor em estoque | Total e por grupo, com a data da última contagem completa | Agora | Total pronto; grupos, leitura nova | Estoque, no grupo |
| Avisos | Lista do §4.1 | Agora | Pronto, espalhado nos módulos | Tela que resolve |
| CMV | % e R$, variação, ciclos incluídos | Ciclo | R$ existe, mas a regra de ciclos muda (§5.2); %, decisão (§5.4) | CMV por período |
| Faturamento | Total e variação | Período | Leitura nova | Vendas |
| Compras | Total e variação | Período | Leitura nova | Compras |
| Perdas | Total, variação e causas | Período | Total pronto; causas, leitura nova | Movimentações |
| Evolução | Uma medida por vez: CMV %, CMV R$, faturamento, compras ou perdas | Ciclo/Período | Leitura nova | Ciclo ou mês |
| Cardápio | 5 itens com maior CMV teórico: vendidos, R$ e % | Período | Leitura nova | Ficha técnica |
| Fornecedores | 5 maiores, "Outros" e "Sem fornecedor" | Período | Leitura nova | Compras do fornecedor |

**Limite das causas de perda:** a perda lançada em Movimentações tem motivo em texto livre, então entra como "Sem causa". As registradas no aparelho, nos lotes e nas ordens de produção têm causa padronizada.

### 4.1. Avisos

| Prioridade | Aviso |
|------------|-------|
| **Crítico** | Lotes vencidos com saldo · contagem atrasada · ciclo de CMV incompleto (insumo sem medição) |
| **Atenção** | Insumos que vão faltar · lotes que vencem em 24 h · vendas atrasadas · contagem aguardando validação · compras aguardando recebimento |
| **Cadastro** | Insumos sem mínimo ou máximo · fichas com insumo sem custo · produções sem validade |

Aviso zerado não aparece. "Cadastro" fica recolhido, porque não é urgente, mas distorce os outros números. As compras não guardam data prevista, então não há como avisar "entrega atrasada".

### Onda 2 — Análise e relatório

- Comparar dois períodos quaisquer, lado a lado.
- Relatório do período em PDF e planilha.
- Análises prontas: "Por que meu CMV mudou?", "Onde estou perdendo dinheiro?", "O que encareceu?" e "Quais pratos rever?".
- CMV real × teórico, CMV por grupo, insumos que encareceram e dias de estoque.

### Onda 3 — Evolução

- Meta de CMV por restaurante.
- Matriz do cardápio (popularidade × margem).
- Validade do insumo comprado.

### Fora do alcance

- **Lucro do restaurante:** o sistema não tem aluguel, folha nem impostos. A tela não deve usar a palavra "lucro" para o resultado do negócio.
- **Ticket médio, horário de pico e vendas por mesa:** o relatório do caixa traz só o total por produto.
- **Resultado diário do CMV:** exigiria estimativa, já descartada (ADR-003 da Contagem).

## 5. Problemas, alternativas e recomendações

### 5.1. Como separar "agora" de "período"

| Alternativa | A favor | Contra |
|-------------|---------|--------|
| **A. Duas zonas empilhadas; o filtro fica entre elas** | O que está abaixo do filtro obedece a ele, o que está acima não. Funciona igual no celular | Página mais longa |
| B. Coluna lateral "Agora" | Tudo visível de uma vez | Com o menu aberto, os gráficos ficam apertados em telas de 1280 px |
| C. Abas "Agora" e "Período" | Tela curta | Esconde metade da situação e pede um clique a mais |

**Recomendação: A.** A posição do filtro explica o alcance dele, sem texto de ajuda.

### 5.2. O período escolhido não coincide com os ciclos do CMV

A API atual só devolve ciclos **inteiros dentro** do período. Com contagem às segundas, o ciclo de 26/10 a 02/11 não entra em outubro nem em novembro: some das duas consultas mensais.

| Alternativa | A favor | Contra |
|-------------|---------|--------|
| **A. O ciclo pertence ao período em que termina** | Cada ciclo conta uma vez, sem estimativa | As datas do CMV diferem um pouco das do filtro |
| B. Só ciclos inteiros dentro (como hoje) | Sem trabalho novo | Perde o ciclo que cruza cada virada de mês |
| C. Dividir o ciclo por dias | Bate com o calendário | É estimativa, já descartada (decisão 146) |
| D. Navegar só por ciclos | Exato | O gestor pensa em meses, e compras e vendas ficariam presas às contagens |

**Recomendação: A**, com a cobertura sempre escrita no cartão: "5 ciclos · 26/10 a 30/11". Na comparação, usar o CMV % ou o CMV por dia, porque um mês pode ter 4 ciclos e o outro 5. A mesma regra vale para um lançamento de vendas que cruza a virada do período.

### 5.3. O estoque baixo e o valor em estoque ficam otimistas entre contagens

| Alternativa | A favor | Contra |
|-------------|---------|--------|
| A. Comparar o saldo do sistema com o mínimo | Pronto e simples | Seis dias após a contagem, o insumo que acabou ainda aparece em dia |
| **B. Usar a previsão de falta que a Sugestão de Compras já calcula** | Desconta o consumo médio desde a contagem. Mesmo número em Compras e no Painel | Precisa de duas contagens do insumo |

**Recomendação: B**, com A para os insumos sem histórico. O **valor em estoque não deve ser projetado**: mostra o valor do sistema com a legenda "contado há N dias", para não virar estimativa.

### 5.4. Ligar ou não o CMV %

| Alternativa | A favor | Contra |
|-------------|---------|--------|
| A. Manter só R$ | Nada muda | Não responde se o resultado foi bom |
| **B. Mostrar o % quando as vendas cobrem o ciclo inteiro** | Só aparece número confiável | Exige lançar vendas sem deixar dias de fora |
| C. Mostrar sempre, com o que houver | Nunca fica vazio | Venda faltando infla o CMV % e cria alarme falso |

**Recomendação: B.** Sem cobertura, o cartão mostra o R$ e o motivo: "CMV % indisponível: faltam vendas de 10 a 16/11". O cálculo existe no código, desligado. Religar **revisa a decisão 147**, então precisa do seu aval.

Conferir ao religar: o cálculo soma as vendas do dia seguinte à contagem inicial até o dia da contagem final. Isso serve para contagem feita após o expediente. Se o piloto conta de manhã, as vendas ficam um dia deslocadas.

Como referência de cor, usar as faixas que as fichas técnicas já adotam: **abaixo de 28% bom, de 28% a 35% normal, acima de 35% alerta**. Elas foram criadas por prato, e aplicá-las ao restaurante inteiro é uma aproximação até existir a meta própria (onda 3).

### 5.5. Lotes próximos do vencimento

| Alternativa | A favor | Contra |
|-------------|---------|--------|
| **A. Avisar só o que a cozinha produz, dizendo isso no texto** | Pronto | Não cobre o insumo comprado |
| B. Registrar a validade no recebimento | Cobre tudo | Muda Compras, Estoque e Contagem, e pede mais digitação a cada entrega |

**Recomendação: A agora e B como projeto próprio**, se o piloto confirmar que perde insumo comprado por validade. O aviso atual é de 24 h. Vale perguntar se 3 dias ajudaria mais, porque 24 h quase não dá tempo de usar o produto.

### 5.6. O que é "item com maior CMV"

| Alternativa | Responde a | Limite |
|-------------|------------|--------|
| **A. Maior CMV em R$** (custo × vendidos) | Onde está a maior parte do custo | Prato campeão de vendas sempre aparece |
| B. Maior CMV % | Quais pratos têm preço ou custo ruim | Destaca prato que quase não vende |

**Recomendação: A como ordem padrão, com o % na mesma tabela** e a opção de ordenar por ele. O R$ mostra impacto; o % mostra o que corrigir. Itens sem preço próprio, como pratos de rodízio, aparecem com o % vazio.

**Agir cedo:** a venda guarda quantidade e valor, mas **não o custo do prato naquele dia**. Hoje só dá para usar o custo atual da ficha, inclusive em meses passados. A recomendação é passar a gravar o custo por produto em cada lançamento de vendas o quanto antes, mesmo antes do Dashboard. O que não for gravado não se recupera.

### 5.7. Relatório

| Alternativa | A favor | Contra |
|-------------|---------|--------|
| **A. Página de relatório pronta para imprimir ou salvar em PDF** | Reusa os gráficos da tela, sem dependência nova | A aparência final depende do navegador |
| **B. Planilha `.xlsx`** | Boa para o contador e para contas próprias. O backend já tem a biblioteca | Sem gráficos |
| C. PDF gerado no servidor | Pode ser enviado por e-mail | Dependência nova e layout refeito |

**Recomendação: A e B.** Uma serve para apresentar, a outra para trabalhar os números. A C só se justifica com envio automático.

### 5.8. Análise em poucos cliques

| Alternativa | A favor | Contra |
|-------------|---------|--------|
| A. Painel montado pelo usuário | Flexível | O gestor precisa saber o que procurar; muito trabalho de tela |
| **B. Painel fixo com análises prontas por pergunta** | Um clique da dúvida à resposta | Só cobre as perguntas previstas |

**Recomendação: B.** O pedido é chegar rápido à resposta, não configurar tela. Critério: **até 2 cliques** do Painel à causa.

### 5.9. Quem vê o quê

O Painel é a primeira tela de **todos** os papéis após o login. CMV e Vendas são só do admin.

| Papel | Recomendação | Motivo |
|-------|--------------|--------|
| Admin | Painel completo | É quem decide |
| Estoquista | Só a zona "Agora", com os avisos de estoque, contagem e compras | É quem resolve esses avisos, e já vê o valor do estoque |
| Cozinheiro | Vai direto para Produções | Não vê valores em R$ em nenhuma tela |

A alternativa é um Painel só do admin. É mais simples, mas deixa o estoquista sem página inicial.

## 6. Organização da tela

### 6.1. Ordem e motivo

```
Painel                                              Atualizado às 09:12
┌─ AGORA ─────────────────────── não muda com o período ──────────────┐
│ Precisa de atenção             │ Valor em estoque                   │
│ avisos por prioridade          │ total + barras por grupo           │
└────────────────────────────────┴────────────────────────────────────┘
══ ‹ Últimos 30 dias › │ comparar com: período anterior │ Gerar relatório ══
┌─ NO PERÍODO ────────────────────────────────────────────────────────┐
│ CMV %  (destaque)   │ Faturamento   │ Compras       │ Perdas        │
│ Evolução: [CMV %] CMV R$ · Faturamento · Compras · Perdas           │
│ Cardápio: maior CMV            │ Fornecedores: mais compras         │
│ Perdas por causa               │ (onda 2) Insumos que encareceram   │
└─────────────────────────────────────────────────────────────────────┘
```

- **Avisos primeiro:** são a única parte que pede ação hoje. A zona é baixa para o CMV aparecer sem rolar em um notebook comum.
- **CMV é o maior número da tela:** resume compra, porção, perda e preço.
- **Indicadores, evolução e rankings, nessa ordem:** quanto foi, desde quando e por quê.
- **No celular**, tudo em uma coluna, na mesma ordem. Os avisos mostram os 3 primeiros e "Ver todos".

### 6.2. Filtro de período

- Presets: Último ciclo · **Últimos 30 dias (padrão)** · Este mês · Mês passado · Últimos 3 meses · Personalizado, até 366 dias (limite atual do CMV).
- **Por que 30 dias e não "Este mês":** no começo do mês, "Este mês" abriria sem nenhum ciclo fechado.
- Setas para o período anterior e o seguinte. A barra fica fixa no topo ao rolar.
- O período fica no endereço da página, para recarregar e compartilhar sem perder o filtro.
- "Este mês" compara com os mesmos dias do mês anterior, não com o mês cheio.

### 6.3. Regras de leitura

- Todo bloco do período mostra as datas que realmente cobre quando diferem do filtro.
- **Uma só definição de período para a tela:** a data em que o fato ocorreu, com o dia virando às 4 h, como no CMV. Hoje os módulos diferem: o cartão de Movimentações usa a data do lançamento, e o de Compras soma só recebimentos de pedidos. **Os totais podem não bater com essas telas**, e a diferença deve ser explicada na própria tela.
- O CMV soma só os grupos marcados como "conta no CMV"; o valor em estoque soma todos. O cartão do CMV informa isso quando houver grupo de fora.
- Sem dado, dizer o que falta e levar à ação: "Nenhum ciclo fechado. Faça duas contagens completas para ver o CMV."
- Cada bloco carrega sozinho: a falha de um não derruba os outros.

## 7. Elementos gráficos

| Dado | Elemento recomendado | Por que este, e não outro |
|------|----------------------|---------------------------|
| Avisos | Lista com ícone, quantidade e seta | Pede ação, não comparação |
| Valor em estoque por grupo | Número total e barras horizontais ordenadas | Pizza dificulta comparar grupos parecidos, e o restaurante pode ter muitos |
| CMV % | Número grande, variação em pontos e faixa de referência | É um número contra um limite |
| Faturamento, compras e perdas | Cartões com valor e variação | Leitura imediata |
| Evolução | Uma linha para CMV %; colunas para valores em R$ | Uma medida por vez evita dois eixos no mesmo gráfico, que levam a leitura errada |
| Comparação de períodos | Atual em cor, anterior em cinza | O olho vai ao período analisado |
| Cardápio | Tabela com barra na coluna de R$ | São três medidas por prato; só barras perderiam o % |
| Fornecedores | Barras horizontais, com "Outros" e "Sem fornecedor" no fim | Nomes longos e comparação de tamanho |
| Perdas por causa | Barras horizontais ordenadas, com "Sem causa" no fim | Mostra qual causa atacar primeiro |
| CMV real × teórico (onda 2) | Duas barras por grupo e a diferença em R$ | A diferença é a informação |
| "Por que meu CMV mudou?" (onda 2) | Cascata do período anterior ao atual | Mostra quanto cada grupo somou ou tirou |

**Cores:** azul para o dado, cinza para o anterior, vermelho só para alerta. A cor da marca também é vermelha e, num gráfico, parece problema. Alta de CMV ou de perda é ruim, e alta de faturamento é boa: a cor segue o sentido, sempre com seta e texto. Alta de compras fica neutra, porque sozinha não é boa nem ruim.

O sistema não usa biblioteca de gráficos. Os da Contagem são desenhados no próprio código, e os da onda 1 cabem no mesmo padrão.

## 8. Decisões que preciso de você

| # | Pergunta | Recomendação |
|---|----------|--------------|
| 1 | O ciclo conta no período em que termina? (§5.2) | Sim |
| 2 | Religar o CMV %, só com vendas completas? (§5.4) | Sim |
| 3 | Gravar já o custo do prato em cada lançamento de vendas? (§5.6) | Sim, antes do Dashboard |
| 4 | Estoquista vê a zona "Agora" e cozinheiro vai para Produções? (§5.9) | Sim |

**A confirmar com o piloto:**

1. Com que frequência faz contagem completa, e em que horário? Sem ela não há CMV.
2. Lança vendas sem deixar dias de fora?
3. "Maior CMV" quer dizer maior custo total ou maior percentual?
4. Perde insumo comprado por validade? Um aviso 3 dias antes ajudaria?
5. Trabalha com uma meta de CMV? Qual?

## 9. Como saber que deu certo

- O gestor diz o CMV do período e o principal problema em até 1 minuto.
- Até 2 cliques do Painel à causa de um número.
- Os avisos críticos diminuem de uma semana para a outra.
- As contagens completas e os lançamentos de vendas ficam em dia, porque o Painel mostra o que falta.

## 10. Fontes no código

Conferido em 2026-12-26, só por leitura do código.

| Fato | Onde |
|------|------|
| CMV por ciclo, só ciclos inteiros no período | `backend/src/modules/stock_count/services/cmv.py` (`get_cmv`) |
| CMV % desligado e janela de vendas do ciclo | `stock_count/constants.py` (`SALES_COMPARISON_ENABLED`) e `cmv.py` (`_revenue`) |
| Previsão de falta | `backend/src/modules/purchasing/services/recommendations.py` |
| Valor em estoque e abaixo do mínimo | `backend/src/modules/inventory/services/items.py` (`get_summary`) |
| Lote só de ordem de produção; causas de perda | `backend/src/modules/inventory/database/model.py` (`StockLot`, `LossCause`) |
| Venda sem custo por produto | `backend/src/modules/sales/database/model.py` (`SalePostingProduct`) |
| Faixas de 28% e 35% | `backend/src/modules/recipes/constants.py` |
| Decisões 146 e 147 | [ADR-003 da Contagem](../stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) |
