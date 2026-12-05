# Verificação ponta a ponta — série da baixa pela contagem e pela etiqueta

_Feita em 2026-12-04 (skill `verify`), a pedido do usuário, na `feat/count-and-label`. Fase 1: só o relatório, sem corrigir código. Fase 2: correções aprovadas pelo usuário (seção abaixo do resumo). Cenário: [planejamento §4](./PLANEJAMENTO-CONTAGEM-E-ETIQUETA.md). Auditoria das telas contra o Figma: [anexo](./anexos/AUDITORIA-FIGMA-CONTAGEM-E-ETIQUETA.md)._

## Resumo

| Resultado | O quê |
|-----------|-------|
| ✅ Cálculos | Saldos, valores, baixa da contagem, CMV da semana (R$ 140,00, "Exato") e estorno batem com o planejamento |
| ✅ Fluxo | Cadastro, rotina, contagem cega, envio com corte, validação com atestado, compra, OP sem reserva, conclusão com porções, aparelho com PIN no fim, leitura dentro da OP, contagem completa com etiquetas, relatório, perdas declaradas, estorno, permissões por papel |
| ❌ Bloqueia o uso no restaurante (corrigido na fase 2) | **F3:** o pote de lote inteiro não pode ser pesado pela tela de leitura da contagem, e toda recusa da leitura vira "Tente novamente" |
| ⚠️ Confunde quem usa | F1, F2, F4 e F5 (abaixo), mais o G-1 da auditoria do Figma |
| Não verificado | Câmera e QR, impressão física, CMV por período em dias diferentes, vendas, devolução e sobra no aparelho, cancelar OP com perda, ~45 frames do Figma e o responsivo (detalhes no fim) |

## Fase 2 (2026-12-04): correções

O usuário escolheu corrigir F1–F5 e o G-1. No F5, escolheu "sem padrão" no lugar da sugestão da tabela: a sugestão contrariava a decisão 46 do [acordo dos lotes](../production/ACORDO-LOTES.md). Só frontend; nada commitado.

| Achado | Correção | Verificado |
|--------|----------|------------|
| F3 | `toApiError` na leitura e na remoção; o teste rejeita com um `AxiosError` de verdade | Teste e navegador: CT-0003, lote 002 sem porção abre "Pote lido: informe o peso"; 4 kg salvos |
| F1 | O cartão do semi segue o status da API e mostra "{n} etiqueta(s) · {m} pote(s)" ou "Sem etiquetas" | Teste e navegador: Molho "1 etiqueta · CONTADO", Base "1 etiqueta · 1 pote", progresso 2 de 4 |
| F2 | Faixa de vendas fora da Conferência e do Resultado | Teste e navegador: o Resultado da CT-0002 não tem a faixa |
| F4 | Coluna "Saiu" (o `real` e o valor) antes de "Lido" | Teste e navegador: a coluna aparece no relatório da CT-0001. Os valores são zero, porque é a primeira contagem; a CT-0002 foi estornada e não tem relatório |
| G-1 | Legenda "produção da semana" | Só teste: sem semana fechada, a cascata não aparece |
| F5 | Concluir a OP sem opção marcada; enviar sem escolher mostra "Escolha "Lote inteiro" ou "Porcionar"." | Só teste |

**Novo achado (F16, baixa):** depois de uma leitura certa no modo digitado, os campos do lote e da porção guardam o código anterior. Quem digita o próximo lote sem apagar gera "002001" e recebe "Etiqueta não encontrada.". Para ler porções do mesmo lote, guardar o lote ajuda; a porção poderia esvaziar e o lote vir selecionado.

**Ambiente:** o Vite do contêiner não vê as edições feitas no Windows (sem polling no volume). Para ver uma correção no navegador, reinicie o contêiner do frontend.

**Checagens completas do frontend:** lint limpo. Vitest: 2515 passaram, 5 falharam, nenhuma nos arquivos da fase 2. Duas são de fuso horário em `production/components/order-detail.test.ts`; uma é do `StockCountView.test.ts` ("Cannot set property button"); duas são tempo esgotado sob carga (`ReviewView`, `ItemDetailView`) e passam sozinhas. `vue-tsc` acusa 2 erros anteriores em `movements/device/DeviceDeclaredLossHost.vue:38` (vem da Operational 10) e deve quebrar o `vue-tsc -b` do CI.

**Código morto:** com o OK do usuário, saiu o código do aviso de vendas que ficou sem uso depois do F2 (ver o CHANGELOG).

**Decisões do usuário (2026-12-04):** I-1, o estoquista vê os valores em R$ no Estoque; E-1, a tela diz "Grupos"; F9, o insumo sem ficha é julgado. Nos três casos, o código fica como está. P17: as vendas são lançadas toda semana. P23 e P25 seguem abertas.

**Novos achados, das prints de 2026-12-04:**

| # | Gravidade | Onde | O que acontece |
|---|-----------|------|----------------|
| F17 | Média | CMV por período | Abre na semana atual (30/11 a 06/12) e mostra "Período inválido", porque a semana termina depois de hoje. O admin cai num erro ao abrir a tela |
| F18 | Baixa | Movimentações | O card "Estornos" diz "0 estornos no mês", mas a tabela tem duas linhas "Estorno", do estorno da CT-0002. Confirmar o que o card conta |
| F19 | Baixa | "Ler etiquetas" da contagem | A linha da leitura diz "1 etiqueta neste insumo", mas o insumo já tinha outra leitura; o card mostra "2 etiquetas". O diálogo conta só as leituras feitas nele |

**Ficou de fora da fase 2:** F6–F8, F10–F19 e as pendências P23 e P25 com o cliente. Tratados na fase 3, abaixo.

## Fase 3 (2026-12-04): demais correções

Pedido do usuário: "Faça as correções necessárias". Trilha leve. O F9 ficou fora (decidido). Nada commitado.

| Achado | Correção | Verificado |
|--------|----------|------------|
| F6 | Aparelho: a conferência explica como devolver e oferece "Ler etiqueta para devolver" | Teste |
| F7 | Aparelho: o modo de leitura fica lembrado; a grade marca "lida agora"; vazio próprio do modo código | Teste |
| F8 | Vazio do CMV: "O CMV começa na primeira contagem completa. Outra, num dia seguinte, fecha a primeira semana." | Teste |
| F10 | "Composição: Definida na validação" antes da validação | Teste |
| F11 | Corte "ao enviar, hoje (data)" antes do envio; dia e hora sem quebra na validação; o aviso do estorno não repete o título | Teste |
| F12 | Mínimo 0 nunca está "abaixo do mínimo", no card e no filtro (backend) | Teste do backend |
| F13 | Leitura de etiqueta mostra "Lote {código}" na coluna Motivo. A lista segue a data mostrada (decisão do usuário; Inventory 29, Revisão 4) | Teste e navegador (lote) |
| F14 | **Não reproduzido.** Links, itens do menu, campos do semi e "Não há etiquetas" têm nome (texto, `aria-label` ou `label`). A árvore da ferramenta do navegador não nomeia pelo conteúdo: até o botão "Nova Entrada" aparece como `generic` | Navegador (DOM) e código |
| F15 | "Nova contagem" abre em "Todos os insumos"; horário da rotina seleciona ao focar; medição estornada diz "Contagem estornada"; Fichas do cozinheiro sem "custo" no subtítulo | Teste |
| F16 | Campos do código esvaziam depois de uma leitura boa | Teste |
| F17 | Fim do período limitado a hoje no pedido | Teste |
| F18 | O card "Estornos" conta um por documento estornado (contagem ou lançamento), não por linha (decisão do usuário; Transactions 03, Revisão 4) | Teste do backend |
| F19 | "Contado · {n} etiqueta(s) lida(s) agora" | Teste |
| Movimentações | Abas no `BaseSegmentedControl` do Figma (pedido do usuário); subtítulo da aba Perdas | Teste |

**Checagens completas:** backend `pytest` 2603 passaram e 1 falhou (o caso 03 da Inventory 29, pela mudança de ordem do F13, depois desfeita; os arquivos de movimentações rodaram de novo e passam). Frontend: Vitest 2522 passaram e 1 falhou (texto antigo do corte em `ExecutionProgressView.test.ts`, corrigido e rodado de novo); `vue-tsc` e lint limpos. Os três testes antigos que falhavam passam: dois de fuso em `order-detail.test.ts` (agora em hora local) e o do menu "+" (sem o `pointerdown`, que o jsdom recusa).

## Ambiente

- Opção B da skill `verify`: o Docker do usuário (`docker compose`), com frontend em 5173, backend em 8000 e Postgres em 5432. O banco local estava numa revisão antiga e foi levado ao head `76c98ea50f7d` com `alembic upgrade head`. Nenhum `downgrade`.
- Commit verificado: `f3d3cdf` (a branch local foi alinhada ao `origin/feat/count-and-label` com `git reset --keep`, a pedido do usuário).
- Navegador: o painel do app (Chromium), fuso `America/Sao_Paulo`. Dados de apoio pela API, com um cliente no scratchpad (fora do repositório).
- **Limite do painel:** "Imprimir etiquetas" chama `window.print()`, e o diálogo de impressão trava a aba do painel. Contorno: `window.print` trocado por um stub a cada carga completa. A impressão é gravada no servidor antes do `window.print`, então as etiquetas ficaram marcadas como impressas.

## Contas e dados (fictícios)

- Empresa de teste nova (CNPJ fictício gerado `57323918000199`). Admin `verif.admin@example.com`, estoquista `verif.estoque@example.com`, cozinheiro `verif.cozinha@example.com` ("Caio Cozinheiro"), com PIN. Aparelho da cozinha pareado. Senhas e PIN **não registrados**. As contas e os dados **ficam no banco local**.
- Insumos: Tomate (kg, R$ 8), Refrigerante lata (un, R$ 3), sub-receitas Molho de tomate (5 kg, 10 porções de 0,5 kg, 8 kg de tomate) e Base de molho (4 kg, lote inteiro, 2 porções de molho).
- Estado final: CT-0001 concluída; CT-0002 validada e **estornada** (teste do estorno), então os saldos voltaram a Tomate 35 kg e Refri 48. Uma perda declarada "Em aberto" (0,5 kg de Tomate).

## Fluxos

Valores esperados: planejamento §4 (S0 a S11).

| # | Fluxo | Esperado | Resultado | Evidência |
|---|-------|----------|-----------|-----------|
| S0 | Cadastro do admin, insumos com saldo inicial, equipe, fichas | Tomate 20 kg (R$ 160), Refri 48 (R$ 144) | ✅ | Movimentações: "Saldo inicial" +20 kg R$ 160,00 e +48 un R$ 144,00 |
| S0 | Rotina "Todos os insumos" e primeira contagem completa (CT-0001), cega, pelo estoquista | Sem R$ na tela do estoquista; envio vira o corte; admin valida com atestado | ✅ | Estoquista só vê "Sem saldo na tela"; trilha "Contagem enviada (corte)"; validação com "Atestado: todas as compras da janela estão lançadas" |
| S1 | Compra de 10 kg de tomate por R$ 80 | Tomate 30 kg | ✅ | MV-C95AD6CD +10 kg R$ 80,00. O preço é em reais, não em centavos: digitar "800" deu R$ 800 e o app avisou "9900% acima" |
| S3 | OP do molho, 5 kg em 10 porções | A OP não reserva nem baixa o bruto; conclusão gera o lote a R$ 12,80/kg | ✅ | Tomate seguiu 30 kg; "Entrada de produção" +5 kg R$ 64,00 (R$ 12,80/kg); prévia das etiquetas |
| S4–S5 | Aparelho: lê 4 + 1 porções, PIN no fim | Uma gravação só, com nome e PIN; "Já lida agora" na repetida | ✅ | Cinco "Leitura de etiqueta" −0,5 kg R$ 6,40, gravadas juntas; aviso "Já lida agora"; PIN pelo teclado funciona |
| S6–S7 | OP da base no aparelho, 2 porções lidas dentro da OP, conclusão em lote inteiro de 4 kg | "Usar primeiro"; base R$ 12,80 (R$ 3,20/kg), validade 06/12 | ✅ | Dois "Consumo em produção" −0,5 kg; "Entrada de produção" +4 kg R$ 12,80 |
| S7 | Saldos antes da contagem | Tomate 30 (R$ 240), Refri 48 (R$ 144), Molho 1,5 (R$ 19,20), Base 4 (R$ 12,80) | ✅ | API dos insumos, exatamente esses valores |
| S9 | Contagem completa CT-0002 pelo app: Tomate 16 kg, Refri 28, porções 8, 9 e 10 do Molho por código digitado, pote da Base pesado (4 kg) | Etiquetas entram sozinhas no insumo; o pote pede o peso | ❌ parcial | As três porções entraram ("Porção 10 de 10 · OP-2026-001"). O **pote** falhou com "Não foi possível ler a etiqueta. Tente novamente.", porque a API respondeu `422 LABEL_WEIGHT_REQUIRED` e a tela não abriu o painel do peso (**F3**). O pote foi lido pela API com 4 kg para seguir |
| S9 | Enviar a contagem | Corte no primeiro envio; resumo com insumos, etiquetas e potes | ✅ | "4 insumos · 4 etiquetas lidas · 1 pote pesado"; "Corte: hoje, 04/12/2026 às 15:34" |
| S10 | Compra de 5 kg de tomate depois do corte | Fica para a semana seguinte, com aviso na conferência | ✅ | Compra pela API (MV-4492039F, R$ 40,00, saldo 35 kg). Conferência: "Entrada lançada depois do marco: Tomate · 5 kg, recebida depois: fica para a semana seguinte." |
| S11 | Conferência e "Validar e baixar" | Esperado no corte: Tomate 30, físico 16, −14 kg (−R$ 112); Refri −20 (−R$ 60); Molho e Base iguais | ✅ | Exatamente esses valores; "Composição: Completa · 4 insumos · 4 etiquetas"; "2 linhas gravadas" |
| S11 | Saldos depois da validação | Tomate 21 kg (R$ 168), Refri 28 (R$ 84), Molho 1,5 (R$ 19,20), Base 4 (R$ 12,80) | ✅ | API e tela de Estoque: total R$ 284,00, todos "contado hoje" |
| S11 | Relatório da contagem e CMV da semana | CMV R$ 140,00; Tomate saiu 14, estimado 8; Molho saiu 3,5, estimado 1; Refri 20 | ✅ cálculo, ⚠️ exibição | Cascata "Confere: 216,80 − 76,80 = R$ 140,00", selo "Exato". Tomate: saiu 14 kg, estimado 8 kg, não explicado 6 kg (R$ 48, 42,9%). API do Molho: `real` 3,5, `estimated` 1, `unexplained` 2,5. A tela do Molho mostra "Lido 2,5 kg", e o 1 kg lido dentro da OP não aparece em coluna nenhuma (**F4**) |
| — | Movimentações do admin | Linhas da contagem, das leituras e da produção | ✅ | 15 linhas; "Saídas no mês R$ 216,80"; "Consumo da contagem" −14 kg R$ 112,00 e −20 un R$ 60,00 com "Contagem CT-0002" |
| — | CMV por período | Valor do período | Não verificado | As duas contagens foram no mesmo dia operacional. Pela Stock-Count 23 (D2), vale o último corte e a janela entre eles fica sem dia: "Ainda não há CMV" é a regra, não um bug. A spec tem o teste 05 com este cenário (R$ 140 em 7 dias) |
| — | Cozinheiro declara perda pelo app | Não baixa o estoque; aparece em "Perdas declaradas" | ✅ | "Perda declarada: 0,5 kg de Tomate."; Tomate seguiu R$ 168,00; aba com "R$ 4,00 · Estragou · Caio Cozinheiro · App · Em aberto" |
| — | Estorno da CT-0002 com justificativa e senha | O estoque volta ao de antes; a contagem deixa de ser corte | ✅ | "Contagem estornada. 2 linhas desfeitas."; Tomate R$ 280 (35 kg), Refri R$ 144; "contado há" voltou à CT-0001 |
| — | Papéis | Cozinheiro sem R$ nem saldo; sem Estoque nem CMV | ✅ | Estoque e CMV pela URL dão "Acesso negado"; `/inventory/movements` e `/stock-count/cmv` respondem `403 FORBIDDEN_ROLE`; itens, lotes e "minhas movimentações" vêm sem chave de custo ou saldo; ficha só para leitura e sem R$ |
| — | Celular (375 px), medição | Sem rolagem horizontal da página | ✅ (amostra) | `scrollWidth` = 375 |

### Console e rede

- Erros vistos: o `422 LABEL_WEIGHT_REQUIRED` do F3 e um `409` de uma carga anterior, cuja requisição saiu do buffer da aba antes de ser lida (origem não identificada).
- Câmera bloqueada no painel: a tela mostra uma mensagem clara (comportamento certo).

## Achados

Ordem: o que impede o uso no restaurante, depois o que engana o usuário, depois detalhes.

| # | Gravidade | Onde | Esperado × observado | Correção sugerida |
|---|-----------|------|----------------------|-------------------|
| F3 | **Alta** | `frontend/src/features/stock-count/composables/useCountLabelReading.ts:84` e `:121` | O código testa `error instanceof ApiError`, mas o cliente HTTP lança o `AxiosError` cru (as outras telas usam `toApiError`). Toda recusa cai em "Não foi possível ler a etiqueta. Tente novamente.": o painel "Pote lido: informe o peso" nunca abre (o lote inteiro não entra na contagem pela tela), e "insumo fora da contagem", "já usada" e "código errado" ficam sem a mensagem certa. Os testes simulam um `ApiError` pronto e escondem o problema | `toApiError(error)` nos dois pontos, com teste que rejeita com um `AxiosError` de verdade |
| F2 | **Alta** | Conferência e Resultado (faixa da UI-14) | A faixa "Nenhuma venda foi lançada ainda… Lance as vendas antes de ajustar o estoque" aparece até na contagem concluída e na estornada. Pela decisão 118, as vendas são só análise: a faixa leva o admin a achar que precisa lançar vendas antes de validar | Tirar a faixa da conferência e do resultado, ou trocar o texto pelo da regra nova (o relatório já diz "Sem vendas para comparar") |
| G-1 | **Alta** | `stock-count/components/WeekCmvCascade.vue:28` (auditoria do Figma) | Legenda fixa "molho e base" em "Semi produzido", para qualquer empresa. Neste cenário coincidiu com os dados; em outro restaurante, a legenda mente | Legenda pelos dados da semana ou genérica |
| I-1 | **Alta, decisão** | `InventoryView.vue:31`, `ItemDetailView.vue:57` (auditoria do Figma) | O estoquista vê R$ no Estoque (`canViewCosts = !cook`). O frame J03 diz "sem valores em R$", e o N02 diz o contrário | O usuário decide qual frame vale |
| F1 | Média | Medição da contagem, cartão do semi-preparado | Com etiquetas lidas (ou "Não há etiquetas"), o cartão segue "PENDENTE" com total "—", enquanto as abas dizem "Contados (4)" e o progresso "4 de 4". A API devolve `counted`. O estoquista acha que falta medir | O cartão do semi segue o status da API e mostra o total lido (porções e potes) |
| F4 | Média | Relatório, tabela "Semi-preparado" | Molho: "Lido 2,5 kg", "Estimado OPs 1 kg", "Não explicado 2,5 kg (71,4%)": a conta não fecha para quem lê. A API traz `real` 3,5 (inclui o 1 kg lido dentro da OP da base), e a tela não o mostra. Na cascata, esse 1 kg aparece como "Outros +R$ 12,80", e não em "Semi que saiu" (o planejamento junta os R$ 44,80). O total do CMV está certo | Coluna "Saiu" (o `real`) na tabela do semi, ou a leitura na OP como parte do "Lido" |
| F5 | Média | Diálogo de concluir a OP | Vem com "Lote inteiro" marcado, mesmo com a ficha em 10 porções, e não calcula o número de porções. Um clique distraído gera lote sem porções (e etiquetas erradas) | Padrão pela ficha: porcionado com o número da ficha |
| F6 | Média | Aparelho, leitura dentro da OP, etapa "Confira as etiquetas lidas" | O texto diz "Devolva as que não foram usadas", mas a linha não tem botão de devolver | Botão por linha ou texto que diga onde devolver |
| F7 | Média | Aparelho, grade de porções e "Digitar código" | Porção incluída fica só destacada, sem "lida agora"; no modo digitado aparece "Aponte a câmera para a primeira etiqueta"; o diálogo reabre sempre no QR | Marcar a porção, texto por modo e lembrar o último modo |
| F8 | Média | CMV por período, estado vazio | Com duas contagens completas no mesmo dia, a tela diz "O CMV começa na primeira contagem completa. A segunda fecha a primeira semana.", o que não é verdade nesse caso (D2) | Texto para "contagens no mesmo dia" |
| F9 | Baixa, decisão | Relatório, Refrigerante | Insumo sem ficha nenhuma (`use` nulo) é julgado: "não explicado 20 un, 100%", enquanto o cartão diz "Os de uso direto mostram o que saiu, sem não explicado". Segue a Stock-Count 18 §151, mas a revenda sem ficha de venda aparece como 100% suspeita | Decidir se `use` nulo é julgado |
| F10 | Baixa | Resultado do estoquista | "Composição —", enquanto o admin vê "Completa · 4 insumos" | Mostrar a composição também ao estoquista |
| F11 | Baixa | Diálogos de envio, validação e estorno | O corte no diálogo (15:19) difere da trilha (15:20), porque o diálogo mostra a hora em que abriu. A mensagem de sucesso sai duas vezes (aviso e faixa). No diálogo de validação, a linha de resumo rola na horizontal e corta "Sex 04/12 · 15:3…" | "Corte: ao enviar" no diálogo, uma mensagem só e resumo em duas linhas |
| F12 | Baixa | Estoque | "Abaixo do mínimo" contou a Base com mínimo 0 e saldo 0 | Não contar com mínimo 0 |
| F13 | Baixa | Movimentações | A compra das 15:35 aparece abaixo das linhas da contagem das 15:34 (ordem pela gravação, data pelo fato). As leituras de etiqueta não mostram o código do lote | Ordenar pela data mostrada e mostrar o lote |
| F14 | Baixa | Acessibilidade | Os links do menu lateral (app e aparelho) e os itens do menu "Ações da contagem" não têm nome acessível; os campos do semi e o "Não há etiquetas" não aparecem na árvore de interativos | `aria-label` e papéis certos |
| F15 | Baixa | Outros | Contagem avulsa abre com "Grupos / Nenhum grupo ativo" no lugar de "Todos os insumos". No celular, a medição da contagem estornada diz "Contagem concluída" sem "estornada". O campo de horário da rotina vem com 08:00 e a máscara corta o que se digita por cima (sem apagar, "08:30" vira "08:00"). Fichas do cozinheiro: o subtítulo fala em "controle de custos (CMV)". "Painel" e "Compras" do menu abrem "em desenvolvimento" | Ajustes de texto e padrão |

### Auditoria contra o Figma

Feita lendo o código e capturando os frames, sem rodar o app. Relatório completo no [anexo](./anexos/AUDITORIA-FIGMA-CONTAGEM-E-ETIQUETA.md): 2 altas (G-1 e I-1, acima), 17 médias e 26 baixas. As médias, em resumo:

- **Aparelho, leitura (A-2, A-3, A-6, A-8, A-10, A-11):** os painéis não substituem a lista; a lista não mostra o código do lote; "Incluir a devolução" × "Devolver ao estoque"; o descarte não tem "Sai como perda" e usa "Descartar lote" × "Continuar"; os cabeçalhos depois do PIN diferem.
- **OP (C-2, C-4):** os cartões da OP concluída e o subtítulo "O bruto não saiu do estoque: ele sai na contagem." diferem do C09.
- **Lotes (D-1, D-2, D-3):** falta o selo "Usar primeiro" na lista; o subtítulo e a faixa dos vencidos diferem.
- **Contagem (E01-1, E01-2, E-1, E-2, F-1):** falta a coluna "Composição" e a faixa da última contagem completa na Visão Geral; "Grupos" × "Categorias" (decisão); a origem diz "Prevista {dia}" no lugar de "Todos os insumos"; falta o aviso "Valores em R$ e custos aparecem só para o administrador." ao estoquista.
- **Vendas (K-1):** "Nada foi baixado." no erro de confirmação é texto da regra antiga.
- **Validade a revisar (M-1, M-2):** texto e corpo do cartão diferem.

## Não verificado

- **Câmera e QR:** o painel bloqueia a câmera. Toda leitura foi por código digitado.
- **Impressão física:** `window.print` trocado por stub (limite do painel). A marcação "impressa" no servidor foi verificada.
- **CMV por período com selo exato ou rateado:** as duas contagens caíram no mesmo dia operacional (D2). Mexer nas datas do banco distorceria o cenário, porque as linhas do saldo inicial também são de hoje.
- **Fluxos secundários:** importação de vendas, devolução e sobra no aparelho, perda com PIN no aparelho, cancelar OP com perda, contagem corretiva.
- **Retorno visual depois do PIN no aparelho:** sem confirmação clara na tela; não deu para separar o comportamento do atraso do painel.
- **Figma:** cerca de 45 frames secundários, os frames responsivos (E09b, E10b, D07, D08) e os estados de erro e vazios (detalhes no anexo).
- **Responsivo:** só uma amostra (medição a 375 px, sem rolagem horizontal).
- ~~**`downgrade -1` da Stock-Count 22**~~: verificado em 2026-12-05 no banco do Docker: desceu para `b3d81f0c6a27` recriando as duas tabelas vazias, subiu de novo ao head `76c98ea50f7d`, o `alembic check` saiu sem operações e as porções (2 substituídas, 16 guardadas, 42 usadas) e as 382 linhas do livro ficaram iguais.

## Pendências com o cliente

P23 (valores provisórios) e P25 (mais de 1.000 insumos), do [registro de progresso](./PROGRESSO-CONTAGEM-E-ETIQUETA.md) §6. A P17 e as decisões I-1, E-1 e F9 foram respondidas em 2026-12-04 (fase 2, acima).
