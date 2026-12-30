# Verificação da importação de pratos e produções

- **Data:** 2026-12-30
- **Branch:** `feat/recipes-import-remodel`, código do commit `4f7acc14`
- **Base:** [roteiro](../../specs/tech-spec/ROTEIRO-IMPLEMENTACAO-IMPORTACAO.md) §4, [acordo](./ACORDO-IMPORTACAO.md) e [frames](./figma/LINKS.md)
- **Como:** pilha local (Postgres, FastAPI e Vite), Chromium com Playwright, dados fictícios, como admin, estoquista e cozinheiro, em 390, 768, 1024 e 1280 px

**Resultado:** os 12 fluxos passaram. Houve 17 achados: **6 erros** e **11 sugestões**. O 18 é um pedido do usuário; o 19 e o 20 apareceram nas correções. **Os 20 estão corrigidos.** Depois disso, a importação ganhou os nomes novos (§6): os achados acima citam os textos da época. Nenhum impede o uso nem grava dado errado. As correções estão no próprio achado, na linha **Corrigido**, com o commit.

## 1. Suítes

Uma rodada, depois da última mudança de código.

| Verificação | Resultado |
|-------------|-----------|
| Backend, `TEST_DB=local pytest`, em 4 processos com um banco cada | 4.150 passaram |
| Frontend, Vitest, em 2 partes | 3.833 passaram |
| `npm run lint` | sem erros |
| `npx vue-tsc --noEmit -p tsconfig.app.json` | sem erros |
| `npm run build`, com os dois links legais de exemplo que o CI usa | passou |

**Depois das correções** (2026-12-30, código do commit `89ccc6cc`): backend 4.154 e frontend 3.857 passaram; lint, `vue-tsc` e build sem erros. axe sem violações nas 42 stories de `ImportRecipesView`, `RecipeFormView`, `BaseAlert`, `BaseActionBar` e `BaseStatCard`, em 390 e 1280 px. No navegador, V2 a V7, V10 e V12 repetidos, o V8 só com o CSV e o V11 só na ficha (sem a venda), com cada achado conferido nas 4 larguras em que se aplica.

## 2. Fluxos

| # | Resultado | O que foi visto |
|---|-----------|-----------------|
| V1 | Passou | Admin e estoquista baixam o modelo, e a lista de insumos é igual à dos ativos. O cozinheiro cai em "Acesso negado" |
| V2 | Passou | 5 fichas prontas e marcadas. A lasanha que rende 8 mostra 2 kg virando 0,250 kg e R$ 40,00 virando R$ 5,00 |
| V3 | Passou | O insumo cadastrado em outra aba deixou a ficha pronta sem reenviar o arquivo. O prato desmarcado continuou desmarcado |
| V4 | Passou | Desmarcar o molho levou 3 fichas junto, com os nomes. "Marcar de novo" devolveu as 5. Ver achado 3 |
| V5 | Passou | "Os cadastros mudaram desde a conferência", e nada foi gravado. Ver achado 1 |
| V6 | Passou | 2 produções e 3 pratos em 0,4 s. As produções entraram no Estoque com saldo 0, e a que veio sem mínimo e máximo ficou com "limites pendentes" |
| V7 | Passou | No reenvio, a que tinha entrado apareceu como já cadastrada, e a corrigida ficou pronta |
| V8 | Passou | Mensagem própria para o modelo antigo, o CSV e a planilha vazia. Um `.xlsx` corrompido também é recusado, e a tela aceita outro arquivo em seguida |
| V9 | Passou | "1 linha da planilha não entra em nenhuma ficha", na prévia e no diálogo |
| V10 | Passou | 80 produções e 120 pratos: prévia em 0,8 s e gravação em 4,4 s |
| V11 | Passou | Os valores gravados são os do diálogo. A venda de 1 unidade de cada prato consumia 1,6 kg de açúcar e passou a consumir 1,0 kg: 0,2 do dividido e 0,8 do mantido |
| V12 | Passou | V2 e V11 em 390 px: cartões completos, sem rolar para o lado |

**Console e rede:** sem erros, fora as respostas 409 e 422 provocadas pelos próprios testes (V5 e V8).

**Aparência:** em 1280 px confere com os frames. As diferenças aceitas estão na Revisão 1 das Tech-spec 29 e 30. Nenhuma página rola para o lado nas 4 larguras. O axe não acusa nada nas stories novas.

**Teclado:** a ordem do Tab segue a tela, o diálogo abre com o foco em "Voltar" e devolve o foco ao fechar. Exceção no achado 2.

## 3. Não verificado

| O quê | Motivo |
|-------|--------|
| Modelo aberto no **Excel** | Não há Excel neste ambiente. Conferido só no LibreOffice. Os arquivos foram enviados ao usuário em 2026-12-30, sem resposta até aqui |
| Tempos com o banco de produção | Medidos só com o Postgres local. Com o banco remoto, cada consulta custa mais, e a gravação de 200 fichas faz cerca de 2.300 |
| Celular e tablet reais, Safari e Firefox | Só o Chromium, com a janela no tamanho de cada aparelho |

## 4. Achados

"Muda algo aprovado" diz se a correção mexe no acordo, nas specs ou nas telas aprovadas.

### Erros

**1. O aviso de falha ao cadastrar fica escondido atrás da barra** · média
- **Onde:** `views/ImportRecipesView.vue`, avisos "Os cadastros mudaram desde a conferência" e "Não recebemos a resposta do cadastro".
- **Reproduzir:** em 1280 × 1000, enviar 2 pratos, inativar um insumo em outra aba e cadastrar.
- **Esperado:** ver o que aconteceu e o botão "Conferir de novo".
- **Observado:** o aviso fica depois da tabela, embaixo da barra fixa. Só se vê "Cadastrar" desabilitado, sem motivo. O `BaseAlert` rola a página só no tom `danger`, e estes são `warning`.
- **Correção:** levar a página até o aviso, descontando a barra, e pôr o foco nele.
- **Muda algo aprovado:** não.
- **Corrigido** (`4a14798c`): a página vai até o aviso e o foco fica nele; Tab leva a "Conferir de novo". Vale também para a falha com "nenhuma ficha entrou".

**2. O foco do teclado se perde quando o botão usado some** · baixa
- **Onde:** "Marcar de novo" e "Conferir de novo" na importação; as duas respostas do aviso na ficha de 4 porções.
- **Reproduzir:** acionar o botão pelo teclado e apertar Tab.
- **Esperado:** continuar de onde estava.
- **Observado:** o foco vai para o `body`, e o Tab recomeça do topo da página.
- **Correção:** mover o foco para a linha desmarcada, o título da conferência ou o título da ficha.
- **Muda algo aprovado:** não.
- **Corrigido** (`4a14798c`): "Marcar de novo" volta à caixa da produção, ou ao título da conferência se a linha não está à vista; "Conferir de novo", ao título da conferência; as respostas da ficha, ao título dela.

**3. "Usam Molho Base" também é dito de quem não o usa direto** · baixa
- **Onde:** aviso de fichas desmarcadas junto, em `ImportRecipesView.vue`.
- **Reproduzir:** no arquivo do V2, desmarcar "Molho Base".
- **Esperado:** uma frase verdadeira para todas as fichas citadas.
- **Observado:** "Ragu, Lasanha e Polenta com Ragu usam Molho Base", mas a lasanha e a polenta usam o ragu, que usa o molho.
- **Correção:** "… dependem de Molho Base, que ainda não existe no RistoApp."
- **Muda algo aprovado:** sim, o texto da Tech-spec 29 e do frame.
- **Corrigido** (`89ccc6cc`): "… dependem de Molho Base, que ainda não existe no RistoApp."

**4. A coluna Conferência do Excel reprova um prato que a importação aceita** · baixa
- **Onde:** aba Ingredientes do modelo (Tech-spec 25).
- **Reproduzir:** prato "Batata" com o insumo "Batata", que existe no Estoque.
- **Esperado:** a planilha e a tela dizem o mesmo.
- **Observado:** a planilha diz "A ficha não pode usar ela mesma", e a prévia dá a ficha como pronta. É comum em item vendido como vem, como água e refrigerante.
- **Correção:** a fórmula só acusa quando o nome é de uma produção.
- **Muda algo aprovado:** sim, uma fórmula do modelo de planilha.
- **Corrigido** (`168a4314`): a coluna só acusa quando o nome é de uma produção. Recalculado no LibreOffice: "Batata" com "Batata" dá "Pronto"; a produção que usa ela mesma continua acusada.

**5. Tabela de insumos da ficha não rola pelo teclado no celular** · baixa, anterior a esta série
- **Onde:** `components/RecipeCompositionSection.vue`, em 390 px, na ficha nova e na leitura do cozinheiro.
- **Reproduzir:** axe nas stories `NewFinalDish`, `Cook` e `SubRecipeCook`, em 390 px.
- **Esperado:** sem violações.
- **Observado:** `scrollable-region-focusable`.
- **Correção:** `tabindex="0"` e nome acessível na área que rola.
- **Muda algo aprovado:** não. Está fora dos arquivos da importação.
- **Corrigido** (`93fa26eb`): a área só recebe o foco quando a tabela é mais larga que ela. axe em 390 px: 3 violações antes, nenhuma depois.

**6. O aviso de sucesso cobre "Cancelar" no celular** · baixa, anterior a esta série
- **Onde:** `BaseAlert` flutuante com a `BaseActionBar`, em 390 px.
- **Reproduzir:** dividir um prato de 4 porções em 390 px.
- **Esperado:** o aviso acima da barra.
- **Observado:** por 6 segundos, ele cobre o "Cancelar", porque a barra fica mais alta com os botões empilhados.
- **Correção:** posicionar o aviso pela altura real da barra.
- **Muda algo aprovado:** não, mas mexe num componente de todas as telas.
- **Corrigido** (`58dffc42`): o aviso sobe até ficar 10 px acima da barra, também no fim da página, onde o rodapé a empurra. No computador ele fica onde estava.

### Sugestões

**7. "Situação" fora da vista entre 640 e 1279 px** · média
- **Onde:** `components/RecipeImportTable.vue`.
- **Reproduzir:** abrir a prévia em 1024 px, com o menu lateral aberto.
- **Esperado:** ver logo o que tem erro.
- **Observado:** a coluna começa em 975 px, e a tabela termina em 991. Ela e o botão de detalhes só aparecem rolando a tabela para o lado.
- **Correção:** usar os cartões até 1279 px, ou pôr "Situação" logo depois do nome.
- **Muda algo aprovado:** não nos frames, que são de 1280 px. Muda a Tech-spec 29 §6.8.
- **Corrigido** (`89ccc6cc`): de 640 a 1279 px, "Situação" e o botão de detalhes vêm logo depois do nome, à vista sem rolar. O botão foi junto porque, com o achado 18, é por ele que se chega ao motivo.

**8. Uma linha igual por produção sem limites, no resultado** · média
- **Onde:** `components/RecipeImportResult.vue`.
- **Reproduzir:** importar 80 produções sem mínimo e máximo.
- **Esperado:** resolver tudo num lugar.
- **Observado:** 80 linhas com o mesmo texto, 10 à vista, cada uma abrindo uma aba.
- **Correção:** a partir de 3, juntar em "80 produções estão sem estoque mínimo e máximo", com link para a lista de limites pendentes que o Estoque já tem.
- **Muda algo aprovado:** sim, o frame 06 e a Tech-spec 29.
- **Corrigido** (`89ccc6cc`): a partir de 3, uma linha só, com link para o Estoque filtrado por "Limites pendentes".

**9. "Cadastrar insumo" abre o cadastro sem o nome** · média
- **Onde:** aviso de insumos que faltam.
- **Reproduzir:** clicar em "Cadastrar insumo" ao lado de "Pinoli".
- **Esperado:** o nome já preenchido.
- **Observado:** campo vazio. A pessoa redigita, e um nome diferente mantém o erro.
- **Correção:** levar o nome no endereço e preencher o campo.
- **Muda algo aprovado:** sim. A Tech-spec 29 deixou isso fora, e mexe no `inventory`.
- **Corrigido** (`670406ff` e `89ccc6cc`): o link leva o nome, e o cadastro abre com ele preenchido.

**10. A conferência se perde ao recarregar, cancelar ou sair** · média
- **Onde:** `ImportRecipesView.vue`.
- **Reproduzir:** desmarcar algumas fichas e recarregar a página, ou clicar em "Cancelar" e voltar.
- **Esperado:** um aviso antes de perder o que foi feito.
- **Observado:** a tela volta ao envio sem perguntar. O arquivo continua com a pessoa, mas o que ela desmarcou se perde.
- **Correção:** perguntar antes de sair só quando ela tiver desmarcado algo.
- **Muda algo aprovado:** acrescenta um diálogo à Tech-spec 29.
- **Corrigido** (`89ccc6cc`): "Sair da conferência?" ao sair, cancelar ou recarregar, só quando há ficha desmarcada. No recarregar, o texto é o do navegador.

**11. Os 4 números empilhados empurram a conferência no celular** · baixa
- **Onde:** cartões de situação, em 390 px.
- **Reproduzir:** abrir a prévia em 390 px.
- **Esperado:** chegar logo às fichas.
- **Observado:** cerca de 530 px só com os 4 cartões.
- **Correção:** 2 por linha.
- **Muda algo aprovado:** não.
- **Corrigido** (`11aec42b`): de 520 para 256 px. No celular os cartões perdem o ícone, e a legenda quebra a linha em vez de ser cortada.

**12. A barra de ações ocupa um quinto da tela do celular** · baixa
- **Onde:** `BaseActionBar`, em 390 px.
- **Reproduzir:** rolar a prévia em 390 × 844.
- **Esperado:** mais espaço para as fichas.
- **Observado:** cerca de 165 px fixos, com "Cancelar" acima do botão principal.
- **Correção:** "Cancelar" e o botão principal lado a lado, com a contagem em cima.
- **Muda algo aprovado:** não, mas mexe num componente de todas as telas.
- **Corrigido** (`bb6e3163`): de 166 para 110 px na importação e de 118 para 70 px na ficha. Botões que não cabem lado a lado, e barras com três botões, continuam um por linha.

**13. O aviso de fichas desmarcadas junto pode ficar fora da vista** · baixa
- **Onde:** topo do cartão da conferência.
- **Reproduzir:** numa lista longa, desmarcar uma produção do fim da página.
- **Esperado:** ver o aviso perto de onde se clicou.
- **Observado:** ele aparece acima da tabela. Só a contagem da barra muda à vista.
- **Correção:** mostrar o aviso junto da barra fixa.
- **Muda algo aprovado:** sim, a posição no frame.
- **Corrigido** (`89ccc6cc`): o aviso fica preso acima da barra, com "Marcar de novo".

**14. Produções que se usam uma à outra mostram o mesmo erro duas vezes** · baixa
- **Onde:** detalhe da ficha com erro.
- **Reproduzir:** "Ciclo Um" usa "Ciclo Dois", que usa "Ciclo Um".
- **Esperado:** um erro, que se resolve num lugar só.
- **Observado:** além do próprio erro, cada ficha diz que está bloqueada pela outra e pede para corrigi-la também.
- **Correção:** não listar o bloqueio entre fichas do mesmo ciclo.
- **Muda algo aprovado:** não nas telas. Muda a Tech-spec 26.
- **Corrigido** (`89838c4a`): as produções do mesmo ciclo mostram só o erro do ciclo. Quem está fora dele continua bloqueado.

**15. Números inteiros podem aparecer como "8," no Excel** · baixa
- **Onde:** formato `0.###` das colunas de quantidade do modelo.
- **Reproduzir:** digitar 8 em "Quantidade produzida", no Excel em português.
- **Esperado:** "8".
- **Observado:** não verificado no Excel. É o efeito conhecido desse formato.
- **Correção:** formato "Geral".
- **Muda algo aprovado:** sim, o formato das células do modelo.
- **Corrigido** (`168a4314`): formato "Geral". **Não verificado no Excel**, que não existe neste ambiente.

**16. Clicar no menu durante a gravação não dá retorno** · baixa
- **Onde:** saída bloqueada enquanto cadastra.
- **Reproduzir:** cadastrar 200 fichas e clicar em "Estoque".
- **Esperado:** entender por que a tela não mudou.
- **Observado:** nada acontece. A barra só diz "Não feche esta página.", o que já dizia antes do clique.
- **Correção:** destacar esse texto ao bloquear a saída.
- **Muda algo aprovado:** não.
- **Corrigido** (`4a14798c`): o texto ganha destaque a cada tentativa, e o leitor de tela o lê de novo. Abaixo de 1024 px, o menu que cobria a barra fecha.

**17. Markup vazio deixa todo prato "Com aviso"** · baixa
- **Onde:** prévia, decisão 8 do acordo.
- **Reproduzir:** enviar pratos sem markup.
- **Esperado:** "Com aviso" separa o que vale conferir.
- **Observado:** quem não usa markup vê todos os pratos com aviso, e avisos como o de insumo sem custo se perdem no meio.
- **Correção:** tratar o markup padrão como informação no detalhe, sem mudar a situação.
- **Muda algo aprovado:** sim, a decisão 8 e os frames 03 e 04.
- **Corrigido** (`89838c4a`): o prato sem markup fica "Pronto". O detalhe mostra "2,80, padrão do sistema".

**18. O texto abaixo da situação** · pedido do usuário em 2026-12-30
- **Onde:** coluna "Situação" da prévia e cartões do celular.
- **Pedido:** abaixo do selo não precisa dizer o problema; a pessoa abre os detalhes e vê.
- **Correção:** tirar "3 erros para corrigir", "Usa Pesto Genovês, que tem erro" e "1 aviso". Fica "Abrir ficha", que é uma ação.
- **Muda algo aprovado:** sim, os frames 02 a 05 e a Tech-spec 29.
- **Corrigido** (`89ccc6cc`): os detalhes já mostravam tudo, inclusive o bloqueio por outra ficha. O botão se chama "Ver detalhes de {ficha}" para o leitor de tela. "Está inativa" continua na ficha já cadastrada, porque não é um problema a corrigir.

**19. Outros botões que levam o foco ao sumir** · baixa, achado ao corrigir o 2
- **Onde:** "Escolher arquivo", "Tentar de novo", "Ver todos" e "Importar outro arquivo", na importação.
- **Observado:** o mesmo do achado 2: o Tab recomeça do topo da página.
- **Muda algo aprovado:** não.
- **Corrigido** (`4a14798c`): o foco vai para o título do cartão do arquivo, a conferência, a primeira linha nova ou o título da página.

**20. "Corrija os erros no Excel" sem nenhum erro** · baixa, achado ao repetir o V7
- **Onde:** barra da prévia, quando todas as fichas do arquivo já estão cadastradas.
- **Reproduzir:** enviar de novo um arquivo já importado por inteiro.
- **Observado:** 0 com erro, 5 já cadastradas, e a barra diz "Corrija os erros no Excel e envie de novo."
- **Correção sugerida:** nesse caso, "Todas as fichas deste arquivo já estão cadastradas."
- **Muda algo aprovado:** sim, um texto da Tech-spec 29 §6.5.
- **Corrigido** (`d7d8ebf5`): o texto sugerido, aprovado pelo usuário. Se ainda houver ficha com erro, a barra continua pedindo para corrigir.

## 5. Decisões

- **Limite de 200 fichas quando o arquivo só tem produções:** decidido em 2026-12-30, fica em 200. Esse extremo faz 4.229 consultas em 6,0 s ([acordo](./ACORDO-IMPORTACAO.md) §6).
- **Em aberto: prato de 1 porção com rendimento antigo.** O consumo esperado sai errado, e a tela não deixa corrigir ([acordo](./ACORDO-IMPORTACAO.md) §7).

## 6. Nomes novos (2026-12-30)

Produção virou **preparo**, ingrediente virou **insumo** e "Preço no cardápio" virou **preço de venda**, na tela, na planilha e nas mensagens ([acordo](./ACORDO-IMPORTACAO.md) decisões 40 e 41). Commits `e54ec54b` e `d7d8ebf5`.

| Conferido | Resultado |
|-----------|-----------|
| V1 a V9 inteiros, em 390 e 1280 px | Passaram. V8 com um modelo da versão 1 de verdade, um CSV e a planilha vazia |
| Concordância nas duas abas: detalhes, filtros vazios, avisos, diálogo e resultado | Certa |
| Busca por "produç", "ingrediente", "cardápio" e "receita" no texto da tela, nas células, nas fórmulas e nas dicas | Nada sobrou |
| Modelo vazio e preenchido recalculados no LibreOffice | Sem erro de fórmula |
| Suítes, depois da última mudança | Backend 4.157 e frontend 3.860 passaram; lint, `vue-tsc` e build sem erros |
| Abertura no Excel | **Não verificada**: o modelo novo foi enviado ao usuário |
