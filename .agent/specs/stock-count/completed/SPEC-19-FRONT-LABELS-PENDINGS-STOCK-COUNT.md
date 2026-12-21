# Stock-Count 19 — Medição com etiquetas e conferência com pendências (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-04) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Stock-Count 28 (dados que faltavam do Figma), Stock-Count 15 (marco, leitura única das etiquetas, pote), Stock-Count 16 (pendências, avisos e "Validar e baixar") |
| Bloqueia     | Stock-Count 20 (resultado depois de baixar) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 108 a 115, 119 e 120; [Stock-Count 15](./SPEC-15-MARKER-LABELS-STOCK-COUNT.md) §4 e Revisão 2; [Stock-Count 16](./SPEC-16-VALIDATE-AND-WRITE-OFF-STOCK-COUNT.md) §4 e §5; Figma E02b, E03, E04, E05b a E10b, E11, F01b, F02 a F06, F12, F14 a F16 em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md); revista pela Revisão 8 do acordo (D1, D2, D3, D6 e D8) e pelo grupo 3 da rodada 5 (2026-12-06; Revisão 6) |

> **Revisão 1 (2026-12-03) — escrita em conjunto:** o usuário pediu para escrever todas as specs pendentes de uma vez. As perguntas abertas ficaram com a recomendação, a confirmar na revisão do conjunto: (1) "Potes pesados" e "· {n} potes" do E02b ficam de fora: a API não traz esse número, e uma spec de tela não muda o backend (D1); (2) "Lançar a compra que faltou" (F03) e "Nova Entrada" (F16) abrem Movimentações em nova aba, e as pendências recarregam ao voltar (D2); (3) as resoluções de sobra e de etiqueta achada ficam na tela até "Validar e baixar", que as manda juntas (D3).


> **Revisão 2 (2026-12-03) — respostas da revisão do conjunto:** (1) a D1 deixa de valer: "Potes pesados" (cartão do progresso, soma de `pots_weighed`) e "· {n} potes" no cartão da categoria entram, com a Stock-Count 28 como dependência; (2) os `MovedItems*` são apagados nesta spec, com os casos deles em `ReviewDialogs.test.ts` e `ResultParts.test.ts` (aprovado pelo usuário). As outras decisões da Revisão 1 continuam a confirmar.


> **Revisão 3 (2026-12-04) — implementação:** o que ficou diferente do texto, por falta no contrato ou por ser de `shared` (perguntas abertas ao usuário, sem mexer em `shared`):
> 1. **Fora da API, omitidos:** o selo "{n} sem leitura" e "Devolvida e não achada" por insumo e o "· {n} etiquetas" na coluna INSUMOS / GRUPO do F01b (o resultado não traz etiquetas por item); LIDA POR / QUANDO e "Ver lote →" no cartão da etiqueta achada (a pendência traz só `portion_id`, `lot_code`, `label` e `label_code`); o código da outra contagem no motivo da recontagem (o `reason` vem sem código: sai o texto genérico); o nome do insumo e a validade no painel do pote (E08b); a quantidade de semi-preparado no rodapé da tabela ("{q} de semi-preparado"), que diz só "{n} etiquetas sem leitura".
> 2. **Janela do F05:** "Janela: até {corte}"; o resumo não traz o último corte validado (§9.7 já previa).
> 3. **Selos da coluna ALERTAS:** "Recontagem pendente", "Sobra acima da tolerância" (verde "Sobra aceita" depois de resolvida), "Etiqueta usada achada" ("Etiqueta resolvida"), "Dentro da tolerância" e "Sobra aceita" (`surplus_status`) e "Sem custo". `ItemAlerts` passa a receber a lista de selos; `ResultTable` ganha `alertsOf` e `expectedOf` (no lugar de `isAccepted`); o resultado concluído usa os selos do próprio item.
> 4. **Conferência:** os cartões do F01b substituem o `ExecutionHeaderCard` na conferência; com a leitura das pendências falhando, aparece "Não foi possível carregar as pendências" com "Tentar novamente" e "Validar e baixar" fica desabilitado (achado da revisão). Uma pendência de recontagem nunca se resolve na tela: "Pedir recontagem" abre o `RecountDialog` de hoje.
> 5. **Leitura das etiquetas:** o diálogo não abre em tela cheia no celular (o `BaseDialog` não tem essa opção; é de `shared`); a contagem "Lidas · {n} em {m} insumos" é da sessão do diálogo.
> 6. **Arquivos de apoio fora da tabela da §4:** `service.listAllExecutionItems` e a chave `allItems` (soma de etiquetas e potes no progresso e na conferência), `ORDER_ROUTE_NAME` ("Ver OP"), `utils.cutMoment`, `resultAlerts` e `pendingAlert`; testes novos `components/ReviewPendings.test.ts` (casos 12 a 15) e `components/ValidateDialog.test.ts` (caso 16). O filtro "Movimentados" do resultado continua (é filtro do resultado, não o aceite).

> **Revisão 4 (2026-12-04), [verificação de 2026-12-04](../../../docs/stock-count/archive/VERIFICACAO-CONTAGEM-E-ETIQUETA.md):** (1) F3: o `useCountLabelReading` lia o erro com `instanceof ApiError`, mas o service repassa o `AxiosError` cru; toda recusa virava "Tente novamente" e o painel do peso do pote (E08b) não abria. Agora lê `toApiError(error).code`; sem resposta da API (rede, corpo inesperado) segue "Tente novamente". (2) F1: o cartão do semi-preparado contado pelas etiquetas (ou por "Não há etiquetas") mostra "Contado", como a API; sem parte sem lote, o TOTAL diz "{n} etiquetas · {m} potes" ou "Sem etiquetas", no lugar de "PENDENTE" e "—".

> **Revisão 5 (2026-12-04) — verificação ponta a ponta, F16 e F19:** depois de uma leitura boa (ou do pedido de peso), "Digitar código" esvazia o número do lote e o da porção, para a próxima não ser digitada em cima. O status do insumo conta só as leituras deste diálogo e diz isso: "Contado · {n} etiqueta(s) lida(s) agora".

> **Revisão 6 (2026-12-06) — [Revisão 8 do acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md#revisão-8--conferência-validação-e-estorno-da-leitura-2026-12-06) (D1, D2, D3, D6 e D8) e grupo 3 da rodada 5 do design (respostas 2A e 3A; frames em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md), "Rodada 5 · bloco 5"):** revisão formal, só de documento; o código desta spec não muda aqui. As telas novas são da [Stock-Count 32](./SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md) e o seletor de modo do leitor, da [Inventory 42](../../inventory/completed/SPEC-42-FRONT-QR-ONLY-TYPED-ADMIN-INVENTORY.md). Os frames da rodada 5 são propostas que aguardam aprovação. O que deixa de valer:
>
> **Revisão 7 (2026-12-06) — frontend pendente:** o backend de D3 (`kept_surpluses`, Stock-Count 16, Revisão 5) já existe; os textos, as opções da pendência e o que a Revisão 6 pede nesta spec continuam **sem código no frontend**, para a sessão de revisão das specs de frontend (Stock-Count 32). O contrato de `discards`, `read_reversals` e `password` ainda não existe no backend (bloqueios na Revisão 5 da Stock-Count 16).
> 1. **Textos (D1, D2).** "Não lida" e "sem leitura", quando falam da etiqueta, viram **"não encontrada"**: selos "{n} sem leitura" e "Sem leitura" e rodapé "{n} etiquetas e {m} pote sem leitura" do F01b (§3, §9.5). "Sobra" vira **"diferença"** no card de pendência (F14, F15) e no F03 ("{insumo}: sobra de {q}"). Saem os textos que contradizem a 154, a D4 e a Q5A: no E11, "as etiquetas guardadas saem como 'saída sem leitura'" e "devolver ou justificar"; no F01b, "{q} de semi-preparado sai como saída sem leitura"; o E04 ganha a etiqueta não encontrada (E04n). Textos novos: os do E04n e do E11n.
> 2. **Card de pendência da diferença (D3; F14n-A2 e F15n).** Só a diferença positiva vira pendência, resolvida no próprio card: "Entrada na sobra" (custo médio, decisão 87) ou "Manter o estoque atual" (sem motivo). O `ResolveSurplusDialog` (F03, §9.6) com "Aceitar sem explicação" deixa de ser o caminho; se a "Entrada na sobra" guarda justificativa depende do contrato pendente (Stock-Count 16, Revisão 4, item 7).
> 3. **Sem movimentações nas pendências (D6).** Sai "Lançar a compra que faltou" do F03 (§9.6) e, com ele, a parte da D2 desta spec que abria Movimentações a partir de uma pendência. "Nova Entrada" e "Ver entradas →" do F16 são **avisos**, não pendências, e a D6 não fala deles: ficam como estão, a confirmar com o usuário.
> 4. **"Estoque atual" (D8).** "Esperado" vira "Estoque atual" nas telas que a rodada 5 refaz: coluna ESPERADO da conferência (F01n-3, F02n), ESPERADO e ESPERADO NO MARCO da gaveta (F14n-A2, F15n) e "saldo esperado" da medição (E05n, E06n). Nas telas aprovadas das rodadas 1 a 4 que esta spec implementou e a rodada 5 não refaz, a troca fica para o usuário confirmar.
> 5. **Progresso e Medição (grupo 3, 2A; E02n, E05n, E06n, E09n e M-A).** Progresso: botão principal "Continuar em {categoria}" (a próxima categoria pendente); só dois contadores, "{n} de {m} insumos contados" e "{k} pendentes" (saem "Etiquetas lidas" e "Potes pesados" do §9.1 e da Revisão 2; "Excluídos" só aparece quando for maior que zero); "Ler etiquetas da contagem" no cabeçalho, para a contagem inteira; cartão de categoria sem botão ("Continuar"/"Revisar" saem; o cartão inteiro é o alvo, com uma seta) e com o chip "CONTADA" ou "FALTAM {n}"; "Enviar contagem" num rodapé no fim da tela. Medição: cartão em duas faixas (M-A), com os metadados numa linha e "Mostrar detalhes"; as etiquetas lidas viram um resumo ("{n} etiquetas lidas", "{n} de {m} etiquetas lidas · faltam {k}"), e só a "já usada" continua como chip; o pote vira uma linha de peso como as outras; "Sem lote (só se houver)" vira "Quantidade sem etiqueta"; sai o "Salvo às {hh:mm}" de cada linha.
> 6. **Leitor (grupo 3, 3A; E07n, E07n-admin, E10n).** O estoquista vê só a câmera, com "QR danificado ou ilegível? Chame o administrador para ler a etiqueta."; o admin mantém a aba "Digitar código". **Conflito registrado:** o §3 (E07b), o §9.4, o caso 8 e o primeiro critério de aceite descrevem "Digitar código" para todos, contra a Q8A e a decisão 165. A correção é a da decisão 165 (tela pela Inventory 42). **Pendente de decisão do usuário:** a checagem de papel no backend. Hoje `GET /inventory/labels/by-code` (`inventory/routers/label_uses.py:28`) e a leitura da contagem por código (`POST /stock-count/executions/{id}/labels` com `code`, `stock_count/schemas/items.py:59`) aceitam o código de qualquer papel; esconder a aba não impede o estoquista de chamar a rota. Opções: guarda no backend (mudança de permissão) ou só a tela (é o que a Inventory 42 D2 registra hoje).
> 7. **Etiqueta já usada achada (grupo 3, 3A; F04n).** O `FoundLabelDialog` (§3, §9.6) perde "Devolver pela contagem" e fica só com a justificativa ("A porção continua usada. Nada é gravado."); a correção da leitura vai para o estorno no modal D06c-3b, com senha, registrado na pendência e lançado na validação (D5). **Pendente de decisão do usuário:** se o F04n tem campo de justificativa (mínimo de 10 caracteres, por analogia com o descarte) ou vira só uma confirmação. **Conflito registrado:** a decisão 155 (Q5A) e a Stock-Count 31 D4 mantêm "Devolver pela contagem" para a etiqueta que saiu por contagem ou descarte; o F04n tira a opção para todas.

> **Revisão 8 (2026-12-07), revisão de frontend (decisões 168 a 178 da Revisão 9 do acordo):** fecha as pendências das Revisões 6 e 7 desta spec. Código não alterado nesta revisão.
> 1. **Checagem de papel (decisão 168, item 6 da Revisão 6):** aprovada a guarda no backend para `GET /inventory/labels/by-code` e para a leitura por código da contagem, além de esconder a aba do estoquista. A guarda é mudança de permissão de outro módulo (Inventory 42); a implementação não foi verificada nesta revisão.
> 2. **Devolver pela contagem (decisão 174, item 7 da Revisão 6):** o `FoundLabelDialog` mantém "Devolver pela contagem" só para etiqueta que saiu por contagem ou descarte; nos demais casos é só justificativa. Vale a decisão 174, e não a remoção total do item. **Em aberto:** o tamanho mínimo da justificativa.
> 3. **Entrada na sobra sem custo (decisão 175, item 2 da Revisão 6):** sem custo médio, "Entrada na sobra" fica desabilitada e só "Manter o estoque atual" aparece. **Em aberto:** se a "Entrada na sobra" com custo guarda justificativa.
> 4. **Texto de QR danificado (decisão 177, item 6 da Revisão 6):** vale o texto único "Não conseguiu ler? Peça ao admin para ler esta etiqueta." em todas as telas, no lugar de "QR danificado ou ilegível? Chame o administrador para ler a etiqueta.".
> 5. **Contrato de validação (decisão 172, Revisão 7):** `discards`, `read_reversals` e `password` já existem no backend (`62fac45` e `3c18829`), então deixam de estar bloqueados. O corpo de "Validar e baixar" precisa incluí-los na implementação.
> 6. **Estorno da leitura (decisão 170):** risco aceito, sem mudança de tela. Recarregar a página antes de validar faz a leitura estornada voltar a valer.
> 7. **"Esperado" → "Estoque atual" (A3, item 4 da Revisão 6):** a troca está feita no Figma nos frames da Rodada 2 · F e na Rodada 5 (2026-12-07). **Em aberto:** o "saldo esperado" dos frames da Rodada 2 · E (ver a [Stock-Count 10](./SPEC-10-FRONT-PROGRESS-MEASUREMENT-STOCK-COUNT.md)).

> **Revisão 9 (2026-12-07), confirmação do usuário sobre as pendências da Revisão 8:** (1) **Rótulo (item 7):** na Rodada 2 · E, "Saldo esperado: X" vira "Estoque atual: X" (10 textos trocados no Figma em 2026-12-07). As frases "o saldo esperado…" da mesma rodada não mudaram e seguem como pendência de redação. (2) **Devolver ou justificar (item 2):** a justificativa tem **mínimo de 10 caracteres** (máximo de 500, como no descarte). Caso de teste que depende disso: caso 14 (`FoundLabelDialog`: devolver e justificar), já com 10 a 500. (3) **Entrada na sobra com custo (item 3):** **não exige justificativa** (decisão 175). Caso de teste que depende disso: caso 13 (`ResolveSurplusDialog`, "aceitar exige justificativa"): a regra deixa de valer para a entrada na sobra com custo, que é lançada sem justificativa; o caso é ajustado na implementação. Nenhum código mudou nesta revisão.


> **Revisão (2026-12-21):** "Ler etiquetas da contagem" vale para quem tem cartão não enviado com insumo semi-preparado (`item.groups`); numa contagem sem cartões segue a regra do responsável da contagem; `CARD_NOT_YOURS` vira linha recusada ([Stock-Count 56](./SPEC-56-FRONT-CARD-PROGRESS-FINALIZE-STOCK-COUNT.md) §8.1). O diálogo de envio com o corte virou o de finalização, com o corte "ao finalizar".

---

> **Revisão 10 (2026-12-07) — Inventory 42:** "Digitar código" só para o admin no app e na contagem (decisão 165; a guarda no servidor para o estoquista é a 168, opção A). Este texto mostra a aba para todos até a Inventory 42, que aplica a regra no app e na contagem. Vale sobre as linhas 60 e 217 (E07b), que mostram a aba para todos.
> **Revisão 11 (2026-12-07), [Stock-Count 32](./SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md) (concluída em parte):** conferência com etiquetas não encontradas classificadas no card (descartada ou saída sem leitura), pote irregular ainda sem tela (sem frame), etiqueta usada achada resolvida pelo estorno da leitura (D06c-3b, senha na validação) ou pela justificativa (F04n), resultado sem Causa e "Estoque atual".

> **Revisão 12 (2026-12-21), [Stock-Count 58](./SPEC-58-FRONT-REVIEW-CARD-RECOUNT-HISTORY-STOCK-COUNT.md):** sai o aviso "recontado depois do corte" (`recounted_after_cut`): o servidor deixou de emiti-lo na Stock-Count 51 (D2), e o schema, o texto e a fixture dos avisos ficam com quatro tipos.


## 1. Objetivo

A contagem passa a ler etiquetas: uma leitura só para a contagem inteira, em qualquer ordem (R17), cada etiqueta entra no insumo dela e o deixa contado; o pote do lote inteiro pede o peso na leitura (110, 120). O envio é o corte da semana (119). A conferência ganha as pendências que impedem validar (113), os avisos que não impedem e o "Validar e baixar", que grava a baixa (114).

## 2. Escopo

**Dentro do escopo**

- Progresso (E02b): "Ler etiquetas", contadores e cartões de categoria com as etiquetas lidas.
- Enviar (E03, E04): o corte.
- Medição (E05b, E06b, E09b): etiquetas do insumo, pote, "Sem lote (só se houver)", "Não há etiquetas", `ITEM_MOVED_WHILE_MEASURING`.
- Diálogo "Ler etiquetas" (E07b, E08b, E10b).
- Conferência (F01b, F02), gavetas de pendências e avisos (F14 a F16), "Resolver sobra" (F03), etiqueta já usada achada (F04), "Validar e baixar" (F05) e a pendência nova (F06).
- Saída do aceite de "itens movimentados" (`MovedItemsDrawer`, `MovedItemsNotice`, `accepted_moved_item_ids`).

**Fora do escopo**

- Resultado depois de validar e estorno: Stock-Count 20. Relatório: Stock-Count 21.
- A leitura de etiqueta da cozinha (sai do estoque): Inventory 32. Aqui nada sai do estoque ao ler.

## 3. Inventário do Figma

| Frame | O que entra | Componente |
|-------|-------------|------------|
| E02b | Cabeçalho com "Ler etiquetas" (secundário) e "Enviar contagem"; cartões RESPONSÁVEL, MODALIDADE, INICIADA, ORIGEM ("Todos os insumos" na rotina de todos) e INSTRUÇÕES; "{n} de {total} insumos contados" com barra e "Salvo automaticamente às {hh:mm}"; contadores Contados, Pendentes, Etiquetas lidas, Excluídos; "Categorias" / "Abra uma categoria para medir os insumos. "Ler etiquetas" vale para a contagem inteira."; cartão de categoria com selo COMPLETO/PARCIAL, "{n} de {m} insumos", "{n} etiquetas lidas" ou "sem etiquetas", "Continuar"/"Revisar" | `ExecutionProgressView`, `ProgressSummary`, `GroupProgressCard` |
| E03 | "Enviar a contagem {código}?" / "{nome} · completa"; INSUMOS, ETIQUETAS LIDAS; aviso âmbar "O primeiro envio é o corte da semana" / "Produções, leituras, descartes e compras recebidas depois de agora são da semana seguinte. Reenviar depois de uma recontagem não muda o corte."; "Corte: hoje, {data} às {hora}" (no reenvio, o corte gravado); "Voltar" e "Enviar contagem" | `SubmitDialog` |
| E04 | O mesmo com os itens pendentes | `SubmitPendingDialog` |
| E05b | Medição cega: aviso informativo "Contagem cega: o saldo esperado não é mostrado. Leia as etiquetas em qualquer ordem: cada uma entra sozinha no insumo dela."; semi com "{n} etiquetas lidas" e chips "Porção {n} {lote}" com "×"; chip âmbar "Porção 3 {lote} já usada" e "Porção 3 está como usada e foi achada na geladeira: o administrador decide na conferência."; "Sem lote (só se houver)" com campo; lote inteiro: "Lote inteiro: ao ler a etiqueta, o peso do pote é pedido." e "Pote lido e pesado {lote} · Vence …" com peso editável; semi sem leitura: "Nenhuma etiqueta lida" e "Não há etiquetas"; abas Todos, Pendentes, Contados | `MeasureView`, `MeasureItemCard`, `ItemLabelsBlock` |
| E06b | Medição aberta: as etiquetas que faltam aparecem apagadas, sem saldo | `ItemLabelsBlock` |
| E07b | "Ler etiquetas" / "Leia em qualquer ordem. Cada etiqueta entra sozinha no insumo dela."; abas "Ler QR Code" e "Digitar código"; câmera contínua; "LIDAS · {n} EM {m} INSUMOS" / "Cada leitura já conta. Nada sai do estoque aqui."; linha ok "{insumo}" / "{porção} {lote}" / "Contado · {n} etiquetas neste insumo" com "Remover"; linha âmbar "Já usada. Fica como pendência para o administrador."; linha vermelha "Este insumo não está nesta contagem. A etiqueta não foi lida."; "Concluir leitura · {n} etiquetas" | `CountLabelReadingDialog` |
| E08b | "Pote lido: informe o peso" / "{insumo} · {lote}"; "Etiqueta do lote inteiro · vence …"; "Peso do conteúdo" com unidade; "Desconte o peso do pote vazio. Zero é um peso válido: o pote acabou."; "Não ler" e "Salvar e continuar lendo" | `CountPotWeightPanel` |
| E09b, E10b | Os mesmos no celular, em tela cheia | — |
| E11 | Estados: `ITEM_MOVED_WHILE_MEASURING` no cartão com "Medir de novo" ("As medições deste insumo serão apagadas e ele volta a pendente."); `LABEL_WEIGHT_REQUIRED`, `LABEL_WEIGHT_NOT_ALLOWED`; "Etiqueta trocada." / "Leia a etiqueta nova, colada por cima desta."; "Esta etiqueta já foi usada." / "Fica como pendência para o administrador devolver ou justificar."; "Etiqueta já lida nesta contagem."; semi sem etiqueta "Nenhuma etiqueta lida. Se não há nenhuma, conclua o insumo: as etiquetas guardadas saem como "saída sem leitura"." com "Concluir insumo"; os estados de salvar, conflito, vazio, carregar e permissão de hoje | Vários |
| F01b | Conferência: "Resolva as pendências, confira o que vai ser gravado e valide. Ao validar, o estoque é baixado."; "Validar e baixar" (desabilitado com pendência); cartões RESPONSÁVEL, CORTE ("{data} · {hora}" / "primeiro envio"), COMPOSIÇÃO ("Completa"/"Parcial", "{n} insumos · {m} etiquetas"), ORIGEM; faixa vermelha "{n} pendências para resolver" / "Sem resolver todas, não dá para validar." com "Ver detalhes"; faixa âmbar "{n} avisos" / "Não impedem a validação." com "Ver detalhes"; cartões ACURACIDADE, FALTAS, SOBRAS, LÍQUIDO; colunas INSUMOS / GRUPO (com "· {n} etiquetas" ou "· pote"), ESPERADO ("15 + entrada 10"), FÍSICO, DIFERENÇA, VALOR EST., CAUSA, ALERTAS (Sobra acima da tolerância, Dentro da tolerância, "{n} sem leitura", Devolvida e não achada, Sem leitura); rodapé da tabela "{n} etiquetas e {m} pote sem leitura" / "{q} de semi-preparado sai como saída sem leitura" e "{n} de {total} insumos sem diferença" / "iguais ao esperado" | `ReviewView`, `ReviewHeaderCards`, `ReviewBanners`, `ResultTable`, `ReviewTableInsights` |
| F02 | Pendências resolvidas: faixa verde e "Validar e baixar" habilitado | `ReviewBanners` |
| F14, F15 | Gaveta "Pendências para resolver" / "Sem resolver todas, a contagem não pode ser validada." com "{n} de {m} resolvidas"; cartões: recontagem ("a {código} gravou este insumo depois do marco", ESPERADO NO MARCO, CONTADO, "Pedir recontagem"); sobra (ESPERADO, CONTADO, SOBRA, "Resolver" e "Pedir recontagem"); etiqueta achada (LIDA POR, QUANDO, "Ver lote →", "Devolver" e "Justificar"); resolvida com o que foi escolhido e "Desfazer"; rodapé "As pendências resolvidas ficam na trilha." | `PendingsDrawer` |
| F03 | "{insumo}: sobra de {q}" / "Acima da tolerância de {t} ({%} do marco)."; REFERÊNCIA, FÍSICO, SOBRA; opções "Lançar a compra que faltou", "Pedir recontagem", "Excluir o insumo da contagem", "Aceitar sem explicação" com Justificativa (mínimo 10); botão conforme a opção | `ResolveSurplusDialog` |
| F04 | "{porção} já foi usada" / "{insumo} · {lote} · {q}"; "Lida por {nome} em {data} às {hora}, na {OP}" / "Achada por {nome} nesta contagem às {hora}"; "Devolver pela contagem" ("Entra {q} como sobra da contagem e a etiqueta volta a "Guardada".") e "Justificar" ("A porção continua usada. Nada é gravado."); nota "Se um cozinheiro devolver esta etiqueta antes da validação, a pendência some sozinha." | `FoundLabelDialog` |
| F05 | "Validar e baixar o estoque?" / "{nome} · {código} · completa"; SAI, SOBRAS, INSUMOS, CORTE; caixa "Todas as compras da janela estão lançadas"; "Janela: de {início} a {corte}. Fica na trilha com seu nome e a hora."; aviso "Grava tudo ou nada. Depois de validada, a contagem não muda mais: para desfazer, estorne a contagem inteira."; "Voltar" e "Validar e baixar" | `ValidateDialog` |
| F06 | "Apareceu uma pendência" / "A contagem não foi validada e nada foi gravado."; a pendência nova; "Resolva e valide de novo. As pendências já resolvidas continuam resolvidas."; "Ver pendências" | `ValidateDialog` (estado) |
| F16 | Gaveta "Avisos da contagem" / "Não impedem a validação. Confira antes de baixar."; consumo abaixo do estimado ("Saíram {real} e as OPs estimam {estimado}. Falta lançar uma compra?", "Nova Entrada"); OP aberta no corte ("O que já foi retirado aparece nesta semana e se corrige na seguinte.", "Ver OP →"); OP concluída durante a medição ("O semi produzido é da semana do corte em que a OP concluiu."); recontado depois do corte ("A diferença depois do corte se corrige na semana seguinte."); entradas depois do marco ("{item}, {q}, recebida antes: entra no esperado." / "recebida depois: fica para a semana seguinte.", "Ver entradas →"); rodapé "Os avisos continuam no resultado." | `WarningsDrawer` |
| F12 | Estados da conferência e os textos dos erros do §7 | — |

Sobra de design (não entra): E02, E05 a E10 (substituídos pelos "b"); F01 e F01c (propostas não escolhidas).

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/stock-count/schemas/item.schema.ts` | alterar | `measured_at`, `labels_read`; `countLabelSchema`, `countLabelReadSchema` (§8) |
| `features/stock-count/schemas/execution.schema.ts` | alterar | `cut_at`, `completeness`, `missing_items` |
| `features/stock-count/schemas/result.schema.ts` | alterar | `written_quantity`, `written_value`, `surplus_status`; resumo com `labels_missing` e `items_without_difference` |
| `features/stock-count/schemas/pendings.schema.ts` | criar | `PendingsOut` (§8) |
| `features/stock-count/schemas/review-actions.schema.ts` | alterar | Corpo da validação (§8); sai `accepted_moved_item_ids` |
| `features/stock-count/service.ts` | alterar | `readCountLabel`, `listItemLabels`, `removeItemLabel`, `getPendings`; `saveMeasurements` com `restart`; `validate` com o corpo novo |
| `features/stock-count/constants.ts`, `utils.ts`, `fixtures.ts` | alterar | Chaves, textos das pendências e avisos, fixtures |
| `features/stock-count/composables/useCountLabelReading.ts` | criar | Estado do diálogo (§10.1) |
| `features/stock-count/composables/useItemLabels.ts` | criar | Lista e remoção por insumo |
| `features/stock-count/composables/usePendings.ts` | criar | Query e as resoluções da tela (§10.2) |
| `features/stock-count/composables/useMeasurementAutosave.ts` | alterar | `ITEM_MOVED_WHILE_MEASURING` e `restart` |
| `features/stock-count/composables/useSubmitExecution.ts` | alterar | Corte |
| `features/stock-count/composables/useValidateExecution.ts` | alterar | Corpo e erros novos; sai `MOVED_ITEMS_NOT_ACKNOWLEDGED` |
| `features/stock-count/components/CountLabelReadingDialog.vue`, `CountPotWeightPanel.vue`, `ItemLabelsBlock.vue`, `SubmitDialog.vue`, `ReviewHeaderCards.vue`, `ReviewBanners.vue`, `ReviewTableInsights.vue`, `PendingsDrawer.vue`, `WarningsDrawer.vue`, `ResolveSurplusDialog.vue`, `FoundLabelDialog.vue` | criar | §9 |
| `features/stock-count/components/ProgressSummary.vue`, `GroupProgressCard.vue`, `SubmitPendingDialog.vue`, `MeasureItemCard.vue`, `MeasurementRow.vue`, `ItemAlerts.vue`, `ResultTable.vue`, `ResultItemDrawer.vue`, `ValidateDialog.vue`, `CauseSelect.vue` | alterar | §9 |
| `features/stock-count/components/MovedItemsDrawer.vue`, `MovedItemsNotice.vue` | apagar | Saem com o aceite de movimentados |
| `features/stock-count/views/ExecutionProgressView.vue`, `MeasureView.vue`, `ReviewView.vue` | alterar | §9 |
| `features/stock-count/README.md` | alterar | Arquivos novos |
| Stories das três views | alterar | Etiquetas, pote e pendências |
| Testes do §13 | alterar | — |

Conferido no código (2026-12-03): a validação de hoje manda `accepted_moved_item_ids` e trata `MOVED_ITEMS_NOT_ACKNOWLEDGED`, que a Stock-Count 16 tirou; `CauseInput` aceita só `breakage`, `waste`, `unlogged_consumption` e `unidentified`; a leitura é `POST /stock-count/executions/{id}/labels` (`CountLabelReadOut { label, item }`), a lista e o "×" continuam por insumo; não há atalho de URL para "Nova Entrada" em Movimentações depois da Transactions 20.

### 4.1. Testes existentes que quebram

| Arquivo | O que fazer |
|---------|-------------|
| `schemas/*.test.ts` da execução, do item e do resultado | Campos novos; casos 1 a 4 |
| `components/MeasureItemCard.test.ts`, `GroupProgressCard.test.ts`, `ResultTable.test.ts` (e `ValidateDialog.test.ts`, criar) | Etiquetas, alertas e validação nova; casos 5 a 16 |
| `views/ExecutionProgressView.test.ts`, `MeasureView.test.ts`, `ReviewView.test.ts` | Sem movimentados; casos 17 a 23 |
| `components/ReviewDialogs.test.ts`, `ResultParts.test.ts` | Saem os casos de `MovedItemsDrawer` e `MovedItemsNotice` |

## 5. Contrato consumido

| Rota | Uso |
|------|-----|
| `POST /stock-count/executions/{id}/labels` `{ code }` ou `{ lot_id, portion_number }`, `weight?`, `weight_unit?` | Ler (201 `CountLabelReadOut`) |
| `GET .../items/{item_id}/labels`, `DELETE .../items/{item_id}/labels/{portion_id}` | Etiquetas do insumo e "×"/"Remover" |
| `PATCH .../items/{item_id}` `{ version, measurements, restart }` | Medir, "Não há etiquetas" (`measurements: []`) e "Medir de novo" |
| `POST .../submit` | Envio; a resposta traz `cut_at` |
| `GET .../pendings` (admin) | Pendências, avisos, completude |
| `POST .../items/{item_id}/recount`, `.../exclude` | "Pedir recontagem" e "Excluir o insumo" (rotas de hoje) |
| `POST .../validate` `{ purchases_attested, causes, accepted_surpluses, found_labels }` | Validar e baixar |
| `GET .../result`, `.../result/summary` | Conferência |

## 6. Rotas e navegação

Sem rota nova. "Ver lote →" leva a `producao-lote`; "Ver OP →" a `producao-ordem`; "Ver entradas →" e "Nova Entrada" abrem `movimentacoes` em nova aba (D2); "Ver movimentações deste insumo →" abre `movimentacoes` com o insumo no filtro, em nova aba.

## 7. Ações e erros

| Ação | Sucesso | Erro → texto |
|------|---------|--------------|
| Ler etiqueta | Linha ok no topo; o insumo vira contado e o progresso recarrega | `LABEL_ITEM_NOT_IN_COUNT` → linha vermelha com a mensagem da API; `PORTION_REPLACED` → "Etiqueta trocada." / "Leia a etiqueta nova, colada por cima desta."; `LABEL_WEIGHT_REQUIRED` → abre o painel do pote; `LABEL_WEIGHT_NOT_ALLOWED` → "Esta etiqueta não é pesada."; `LOT_NOT_FOUND`, `PORTION_NOT_FOUND` → "Etiqueta não encontrada."; `NOT_RESPONSIBLE`, `ITEM_EXCLUDED`, `ITEM_NOT_EDITABLE`, `EXECUTION_STATUS_INVALID` → a mensagem da API |
| Mesma etiqueta de novo | "Etiqueta já lida nesta contagem." (neutro), sem linha nova | — |
| Etiqueta já usada | Linha âmbar "Já usada. Fica como pendência para o administrador." | — |
| Remover / "×" | A etiqueta sai; o insumo continua contado | `LABEL_NOT_READ` → "Esta etiqueta não foi lida nesta contagem." e a lista recarrega |
| Salvar medição | Como hoje | `ITEM_MOVED_WHILE_MEASURING` → aviso no cartão com "Medir de novo", que salva com `restart: true` e as parcelas vazias |
| Enviar | Como hoje, com o corte | Como hoje |
| Validar e baixar | Vai ao resultado (Stock-Count 20) | `PURCHASES_NOT_ATTESTED` → na caixa; `VALIDATION_PENDINGS` → F06 com as pendências de `details` e a query de pendências recarrega; `SURPLUS_WITHOUT_COST` → "Há sobra em insumo sem custo médio. Lance a Entrada antes de validar." com os nomes; `COUNT_BALANCE_NEGATIVE` → "A baixa deixaria o estoque negativo. Peça a recontagem dos insumos." com os nomes; `PENDING_ITEM_INVALID` → a mensagem e as pendências recarregam |

## 8. Schemas

```ts
export const countLabelSchema = z.object({
  portion_id: z.uuid(),
  lot_id: z.uuid(),
  lot_code: z.string().min(1),
  label: z.string().min(1),
  label_code: z.string().min(1),
  portioning: z.enum(['whole', 'portions']),
  read_at: z.string().nullable(), // null: expected and not read (open count only)
  read_by_name: z.string().nullable(),
  weight: decimalTextSchema.nullable(),
  already_used: z.boolean(),
})
export const countLabelReadSchema = z.object({ label: countLabelSchema, item: refSchema })

export const pendingSchema = z.object({
  kind: z.enum(['recount', 'surplus_above_tolerance', 'used_label_found']),
  item: refSchema,
  label: z.object({ portion_id: z.uuid(), lot_code: z.string(), label: z.string(), label_code: z.string() }).nullable(),
  quantity: decimalTextSchema.nullable(),
  tolerance: decimalTextSchema.nullable(),
  reason: z.enum(['other_count', 'reversal', 'unexplained_line', 'unlotted_changed', 'no_marker']).nullable(),
})
export const warningSchema = z.object({
  kind: z.enum(['order_open_at_cut', 'order_completed_while_measuring', 'recounted_after_cut', 'consumption_below_estimate', 'purchase_after_marker']),
  item: refSchema.nullable(),
  order: z.object({ id: z.uuid(), code: z.string(), recipe_name: z.string() }).nullable(),
  real: decimalTextSchema.nullable(),
  estimated: decimalTextSchema.nullable(),
  received_at: z.string().nullable(),
})
export const pendingsSchema = z.object({
  cut_at: z.string(),
  required: z.array(pendingSchema),
  warnings: z.array(warningSchema),
  completeness: z.enum(['complete', 'partial']),
  missing_items: z.number().int(),
})
```

`refSchema` é o `{ id, name }` de hoje do `common.schema.ts`. O corpo da validação:

```ts
export interface ValidateBody {
  purchases_attested: boolean
  causes: { item_id: string; cause: 'breakage' | 'waste' | 'unlogged_consumption' | 'unidentified' }[]
  accepted_surpluses: { item_id: string; reason: string }[]
  found_labels: { portion_id: string; action: 'return' | 'justify'; reason?: string }[]
}
```

## 9. Componentes e telas

### 9.1. Progresso (`ExecutionProgressView`)

- "Ler etiquetas" (secundário, `ScanLine`) para o responsável com a execução `in_progress` e ao menos um semi-preparado na contagem; abre `CountLabelReadingDialog`.
- `ProgressSummary`: Contados, Pendentes, Etiquetas lidas (soma de `labels_read`), Excluídos (D1).
- `GroupProgressCard`: "{n} etiquetas lidas" (soma dos itens do grupo) ou "sem etiquetas".
- ORIGEM "Todos os insumos" na rotina de todos (Stock-Count 26).

### 9.2. Enviar

`SubmitDialog` (E03) no lugar da confirmação de hoje: INSUMOS e ETIQUETAS LIDAS, o aviso do corte, e "Corte: hoje, {data} às {hora}" (primeiro envio, hora de agora) ou "Corte: {data gravada}" (reenvio, `cut_at` da execução). `SubmitPendingDialog` (E04) ganha o mesmo aviso.

### 9.3. Medição

- Aviso informativo do E05b no topo (cega) ou com "o saldo esperado aparece ao lado" (aberta, texto de hoje).
- `MeasureItemCard` do semi-preparado: `ItemLabelsBlock` com "{n} etiquetas lidas" e os chips (`label` curto, `lot_code`, "×" para o responsável); chip âmbar com "já usada" e o texto do E05b; na aberta, as que faltam apagadas (`read_at` nulo). Lote inteiro: o bloco "Pote lido e pesado" com o peso editável (`BaseDecimalInput` + unidade; mudar o peso relê a etiqueta com o peso novo).
- Campo "Sem lote (só se houver)": a parcela de hoje, com o rótulo novo.
- Semi sem leitura: "Nenhuma etiqueta lida" e "Não há etiquetas", que salva `measurements: []` (D1 da Stock-Count 15).
- `ITEM_MOVED_WHILE_MEASURING`: aviso âmbar do E11 no cartão com "Medir de novo".

### 9.4. `CountLabelReadingDialog` (E07b, E08b, E10b)

`BaseDialog` (tela cheia no celular, `usePhone`). Abas "Ler QR Code" (`BaseQrScanner`, `parseLotQr`) e "Digitar código" (`BaseLotCodeInput` + número da porção, "Ler"). Lista "Lidas · {n} em {m} insumos", mais nova no topo, com os três tons do E07b; "Remover" chama o `DELETE` do insumo. `LABEL_WEIGHT_REQUIRED` abre `CountPotWeightPanel` no lugar da câmera (pausa a leitura); "Salvar e continuar lendo" relê com o peso; "Não ler" volta à câmera. "Concluir leitura · {n} etiquetas" fecha e invalida itens e progresso.

### 9.5. Conferência (`ReviewView`)

- `ReviewHeaderCards`: RESPONSÁVEL, CORTE, COMPOSIÇÃO (`pendings.completeness`, "{n} insumos · {m} etiquetas"; "Parcial" com "{missing_items} insumos fora"), ORIGEM.
- `ReviewBanners`: pendências (vermelha; verde "Pendências resolvidas" quando todas têm resolução) e avisos (âmbar), cada uma com "Ver detalhes".
- `ResultTable`: coluna ALERTAS com os selos do F01b, pelo item do resultado e pelas pendências (`surplus_status`, `labels_missing` do item, pendência de etiqueta achada); ESPERADO com "{marco} + entrada {q}" quando o item tem entrada depois do marco (aviso `purchase_after_marker`). `CauseSelect` só com as quatro causas.
- `ReviewTableInsights`: o rodapé da tabela do F01b com `labels_missing` e `items_without_difference` do resumo.
- "Validar e baixar" desabilitado enquanto houver pendência sem resolução.

### 9.6. Pendências e avisos

- `PendingsDrawer` (`BaseDrawer`): cartões por `kind` com os textos do F14; o texto da recontagem sai do `reason` (`other_count` "a {código} gravou este insumo depois do marco" quando a API manda o código no item; senão "outra contagem gravou este insumo depois do marco"; `reversal` "um estorno mudou este insumo depois do marco"; `unexplained_line` "um movimento sem explicação mudou este insumo"; `unlotted_changed` "o sem lote mudou durante a medição"; `no_marker` "a medição é de antes da série: meça de novo"). "Pedir recontagem" abre o `RecountDialog` de hoje.
- `ResolveSurplusDialog` (F03): "Lançar a compra que faltou" (abre Movimentações, D2, e não resolve), "Pedir recontagem" (`RecountDialog`), "Excluir o insumo da contagem" (`ExcludeItemDialog`), "Aceitar sem explicação" com a justificativa (10 a 500), que marca a pendência como resolvida na tela.
- `FoundLabelDialog` (F04): "Devolver pela contagem" ou "Justificar" (justificativa de 10 a 500), resolvida na tela.
- Resolvida: o cartão mostra a escolha e "Desfazer" (F15); o progresso "{n} de {m} resolvidas".
- `WarningsDrawer` (F16): um cartão por aviso, com os textos do §3.

### 9.7. `ValidateDialog` (F05, F06)

Cartões SAI (soma das faltas em R$), SOBRAS, INSUMOS, CORTE; a caixa das compras (obrigatória para habilitar); a janela "de {último corte validado ou início} a {corte}" (o início vem do resumo; sem ele, só "até {corte}"); o aviso de tudo ou nada. Manda o corpo do §8 com as causas da tabela e as resoluções guardadas. `VALIDATION_PENDINGS` vira o estado F06; "Ver pendências" fecha e abre a gaveta.

## 10. Dados

### 10.1. `useCountLabelReading(executionId)`

Guarda as leituras da sessão do diálogo (`{ status: 'ok' | 'used' | 'refused', label?, item?, message? }`), o pedido de peso pendente e as mutações de ler e remover. Uma leitura repetida da mesma `portion_id` não duplica a linha.

### 10.2. `usePendings(executionId)`

Query de `GET /pendings` (admin, `awaiting_validation`), com `refetchOnWindowFocus` (D2). As resoluções de sobra e de etiqueta ficam num `reactive` da tela, por `item_id` e `portion_id` (D3); uma pendência que some da resposta perde a resolução; uma resolução cujo alvo continua na resposta é mantida depois do F06.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Sem "Potes pesados" e "· {n} potes" | `ItemOut` e a execução não trazem o número de potes; a spec de tela não muda o contrato. Fica como pedido de backend, se o usuário quiser |
| D2 | "Lançar a compra que faltou", "Nova Entrada" e "Ver entradas" abrem Movimentações em nova aba | Movimentações não tem atalho de URL para a Entrada; a nova aba não perde as resoluções da conferência, e as pendências recarregam ao voltar |
| D3 | Resoluções na tela até "Validar e baixar" | O contrato recebe tudo no `validate`; "Desfazer" é só tirar da lista |
| D4 | Mudar o peso do pote na medição relê a etiqueta com o peso novo | É a mesma rota: "ler de novo atualiza a leitura (e o peso)" (Stock-Count 15 §4) |
| D5 | Saem o aviso e a gaveta de "itens movimentados" | A Stock-Count 16 trocou o aceite pelas pendências de recontagem |

## 12. Critérios de aceite

- [x] Ler etiquetas da contagem inteira pelo QR e pelo código, com o pote pedindo o peso; cada etiqueta deixa o insumo contado.
- [x] A medição mostra as etiquetas do insumo, o pote, "Sem lote" e "Não há etiquetas"; "Medir de novo" resolve `ITEM_MOVED_WHILE_MEASURING`.
- [x] O envio mostra o corte.
- [x] A conferência mostra corte, composição, pendências, avisos e os alertas; validar só com tudo resolvido e as compras confirmadas.
- [x] A pendência nova no validar mostra o F06 e mantém as resoluções.
- [x] Nenhuma tela diz saldo na contagem cega.
- [x] Os casos da §13 passam; `npm run test`, `vue-tsc` e `lint` limpos.

## 13. Casos de teste

**Schemas**
1. `countLabelReadSchema` e `pendingsSchema` aceitam as respostas das Stock-Count 15 e 16.
2. Execução com `cut_at`, `completeness` e `missing_items`; item com `labels_read` e `measured_at`.
3. Resultado com `written_*` e `surplus_status`; resumo com `labels_missing` e `items_without_difference`.
4. Corpo da validação sem `accepted_moved_item_ids`.

**`composables/useCountLabelReading.test.ts`**
5. Ler ok, já usada e recusada geram as três linhas; repetida não duplica.
6. `LABEL_WEIGHT_REQUIRED` pede o peso; "Salvar e continuar lendo" relê com `weight` e `weight_unit`.
7. Remover chama o `DELETE` do insumo da leitura.

**Componentes**
8. `CountLabelReadingDialog`: "Lidas · 4 em 3 insumos" e "Concluir leitura · 4 etiquetas"; "Digitar código" lê pelo código.
9. `ItemLabelsBlock`: chips, chip âmbar com o texto, "×"; na aberta, as que faltam apagadas.
10. `MeasureItemCard`: "Não há etiquetas" salva parcelas vazias; `ITEM_MOVED_WHILE_MEASURING` mostra "Medir de novo", que manda `restart: true`.
11. `SubmitDialog`: primeiro envio com a hora de agora; reenvio com o `cut_at`.
12. `PendingsDrawer`: os três tipos; resolver e desfazer mudam "{n} de {m} resolvidas".
13. `ResolveSurplusDialog`: aceitar exige justificativa; recontagem e exclusão abrem os diálogos de hoje.
14. `FoundLabelDialog`: devolver e justificar.
15. `WarningsDrawer`: os cinco avisos com os textos.
16. `ValidateDialog`: habilita só com a caixa; manda causas e resoluções; `VALIDATION_PENDINGS` vira F06.

**Views**
17. Progresso: "Ler etiquetas" só para o responsável e com semi; contadores e etiquetas por grupo.
18. Medição cega não mostra saldo nem quantidade da etiqueta.
19. Conferência: faixas, cartões de cabeçalho e rodapé da tabela.
20. "Validar e baixar" desabilitado com pendência e habilitado com todas resolvidas.
21. `SURPLUS_WITHOUT_COST` e `COUNT_BALANCE_NEGATIVE` mostram os nomes.
22. Estoquista na conferência: sem pendências (rota de admin) e sem validar, como hoje.
23. Sem "itens movimentados" na tela.
