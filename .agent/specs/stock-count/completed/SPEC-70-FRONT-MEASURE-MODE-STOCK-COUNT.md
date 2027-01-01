# Stock-Count 70 — Modo medição no celular (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 56](./SPEC-56-FRONT-CARD-PROGRESS-FINALIZE-STOCK-COUNT.md), [Stock-Count 57](./SPEC-57-FRONT-COOK-COUNT-CARD-STOCK-COUNT.md) |
| Bloqueia     | nenhuma |
| Referência   | Pedido do usuário de 2026-12-31 (§1); [acordo](../../../docs/stock-count/ACORDO.md) decisão 8; [remodelagem](../../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) decisões 189, 190, 192, 194 e 196. **Sem frame no Figma**: o usuário delegou a tela ("garantir a UX e UI é você") |

## 1. Objetivo

No celular, o teclado do sistema sobe e cobre a lista de medição. O modo medição mostra **um insumo por vez**, com teclado numérico próprio na tela, ajustes rápidos, unidade em um toque e dois botões: "Pular" e "Próximo item". No fim do grupo, a pessoa segue para o próximo grupo sem sair do modo, ou sai. No computador o modo não existe.

> **Aprovação:** o desenho foi fechado pela sessão coordenadora, a pedido do usuário, que delegou a UX e pediu a entrega direto na `develop`. Por isso a spec foi escrita e implementada na mesma sessão.

> **Revisão 1 (2026-12-31), implementação e verificação no navegador:**
> 1. O botão "Medir um por vez" fica acima da ficha da contagem: mais abaixo, a barra fixa do rodapé o cobria em 390×844.
> 2. "N etiquetas lidas" fica sob o nome do semi-preparado; a linha de botões tem "Ver etiquetas" ou "Não há etiquetas", e "Ler etiquetas".
> 3. No peso do pote, o texto de ajuda e o rodapé do diálogo saem enquanto o teclado está aberto, e o botão diz "Salvar peso": senão ele ficava abaixo da dobra.
> 4. `retry` do autosave limpa a mensagem de erro ao reenviar.
> 5. Em telas menores que o previsto (320×568, 360×560) só a parte do meio rola; teclado e botões ficam fixos.

> **Revisão 2 (2026-12-31), revisão da coordenadora:** (1) em 360×640 a barra do rodapé ainda cobria "Medir um por vez". O botão vai logo abaixo do título, sem cartão nem texto, e "Ler etiquetas" fica secundário enquanto o modo é oferecido (substitui o item 1 da Revisão 1). (2) A barra do rodapé fica como está: duas ações de avanço ocupam uma linha cada por regra do `BaseActionBar`, de `shared`. (3) "Não há etiquetas" perde o ícone, que encostava na borda em 640×360.

> **Revisão 3 (2026-12-31), pedido do usuário:** o botão "Mais" e a lista dele saem. Todas as unidades e fardos ficam numa linha que desliza para o lado; a borda com opções fora da vista fica esmaecida e a opção escolhida vai para o meio.

> **Revisão 4 (2026-12-31), pedido do usuário, textos da leitura de etiquetas (também fora do modo):** o peso do pote mostra o nome do insumo e "Lote inteiro · {lote}", lidos de `GET /inventory/labels/by-code`, que já existia; sem resposta, o peso é pedido do mesmo jeito. "Aponte a câmera..." aparece uma vez só, sobre a imagem. O pote lido mostra o peso com a unidade digitada ("Lote inteiro · 2,5 kg").

## 2. Escopo

**Dentro:** `MeasureView` (admin e estoquista) e `CookCardView` (cozinheiro); insumo bruto, revenda e semi-preparado; fim do grupo, envio e próximo grupo; correção do "Medir de novo" do insumo que não é semi-preparado (§6.6).

**Fora:** backend e contrato da API; computador; a lista de medição atual, que continua igual; digitação do código da etiqueta pelo administrador, que é texto e segue com o teclado do sistema.

## 3. Arquivos afetados

Em `frontend/src/features/stock-count/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `utils/keypad.ts` | criar | Texto digitado, ajuste rápido e formatação (funções puras) |
| `composables/useMeasureMode.ts` | criar | Quando o modo existe e o estado no endereço |
| `composables/useMeasureLeaveGuard.ts` | criar | Aviso ao sair, extraído das duas telas, com a espera do salvamento |
| `composables/useMeasureSession.ts` | criar | Fila de insumos, rascunho de cada um e um autosave vivo por insumo visitado |
| `components/MeasureMode.vue` e `MeasureModeEntry.vue`, `MeasureModeItem.vue`, `MeasureModeFinish.vue`, `MeasureKeypad.vue`, `MeasureUnitPicker.vue`, `MeasurePartsDialog.vue` | criar | A tela |
| `composables/useScreen.ts` | alterar | `useHandheld` |
| `composables/useSaveTracker.ts` | alterar | `pending` (há envio em curso ou na espera) |
| `composables/useMeasurementAutosave.ts` | alterar | `restart` do insumo bruto (§6.6) |
| `components/CountLabelReadingDialog.vue`, `CountPotWeightPanel.vue`, `ItemLabelsBlock.vue` | alterar | Peso do pote pelo teclado da tela, dentro do modo |
| `service/items.ts`, `constants.ts` | alterar | Itens do grupo inteiro, em páginas de 100 |
| `views/MeasureView.vue`, `views/CookCardView.vue` | alterar | Entrada, modo e guarda |

## 4. Contrato consumido (sem mudança)

`GET /executions/{id}/items?group_id=`, `PATCH /executions/{id}/items/{item}` (`version`, `measurements`, `restart`), `POST /executions/{id}/labels`, `POST /executions/{id}/cards/{card}/submit`.

## 5. Quando o modo existe

- Aparelho de toque (`pointer: coarse`) com até 767 px de largura, ou até 479 px de altura (celular deitado). Janela estreita ou zoom no computador não mostram o modo.
- O botão "Medir um por vez" só aparece com o grupo editável. O endereço ganha `?modo=medicao`: o voltar do aparelho volta à lista, e recarregar mantém o modo.
- Depois de aberto, o modo não fecha se o aparelho girar e passar do limite de largura.
- No computador, um endereço com `modo=medicao` mostra a lista.

## 6. Especificação técnica

### 6.1. A tela (portrait)

De cima para baixo, sem rolagem em 360×640 e 390×844:

1. Sair, nome do grupo, "Insumo 3 de 12", estado do salvamento e barra de progresso (contados sobre o total).
2. Nome do insumo, código e categoria. "Estoque atual" só quando a API manda `expected` (contagem aberta); o cozinheiro nunca recebe o campo.
3. Valor grande, entre "−" e "+".
4. Unidades e fardos em botões, todos numa linha só, que desliza para o lado quando não cabem (Revisão 3).
5. Insumo comum: as parcelas com o total e "Somar outra". Semi-preparado: "Ver etiquetas" (com leitura) ou "Não há etiquetas" (enquanto nada foi lido nem digitado), e "Ler etiquetas".
6. Teclado: 1 a 9, vírgula, 0 e apagar.
7. Voltar ao insumo anterior, "Pular" e "Próximo item".

Deitado: 1 a 5 à esquerda, 6 e 7 à direita. A altura usa `dvh` e a área segura. Em tela mais baixa que o previsto, só a parte do meio rola; teclado e botões ficam fixos.

### 6.2. Valor

- Nenhum campo de texto na tela: o valor é um elemento de leitura, então o teclado do sistema não tem o que abrir. O teclado físico ou Bluetooth funciona (dígitos, vírgula ou ponto, apagar) e Enter é "Próximo item".
- Até 8 dígitos inteiros e 3 casas. Em g e ml não há vírgula, porque a API só aceita inteiros.
- Ajuste rápido: 1 em un e fardos, 0,1 em kg e L, 50 em g e ml. Nunca abaixo de zero. Em valor vazio, "+" parte de zero e "−" fica desligado.
- Insumo já medido abre com o valor; o primeiro dígito substitui, apagar e ajustar partem dele.
- "Próximo item" fica desligado sem valor. Zero digitado vale; vazio não vira zero. No semi-preparado, a etiqueta lida basta.

### 6.3. Envio

- O que está sendo digitado é um rascunho local. Vai ao servidor em "Próximo item", voltar ao anterior, sair, trocar de grupo ou quando o app vai para segundo plano. **"Pular" descarta o rascunho**: a parcela pela metade não vira contagem.
- O envio é o do `useMeasurementAutosave` (`edit` seguido de `retry`, que envia na hora), com um autosave por insumo visitado, vivo até sair do modo. "Próximo" não espera a resposta.
- Se um envio falha, muda de versão ou o estoque mudou, o insumo entra em "precisa de atenção": faixa no topo com "Ver" e a lista no fim do grupo. Falha de rede é tentada de novo sozinha quando a conexão volta.
- Sair com envio em curso espera até 2,5 s; se sobrou algo não salvo, abre o aviso de saída que já existe.

### 6.4. Ordem e fim do grupo

- Começa no primeiro pendente e segue pelos pendentes, na ordem da contagem. Excluídos ficam fora.
- "Voltar" vai ao insumo anterior da lista, medido ou não; "Próximo" dali retoma os pendentes.
- Sem pendentes não pulados: "Grupo finalizado", com contados e pulados. Com pulados: "Você pulou 3 insumos", com "Medir agora".
- "Enviar grupo" aparece sem pendentes e sem nada a salvar, e abre o diálogo que já existe. Depois de enviar, a pessoa continua no modo.
- "Próximo grupo": o próximo grupo da pessoa, não enviado e **com insumo pendente**, dando a volta na lista. Sem nenhum, o botão não aparece.
- Grupo já todo contado abre direto no fim, com "Revisar medições", que percorre todos os insumos.

### 6.5. Mudanças de fora

- Grupo enviado ou reatribuído durante o modo: a tela diz o que houve e oferece sair (e o próximo grupo). O que não foi salvo é dito.
- Insumo excluído durante o modo: diz que saiu da contagem e deixa seguir.

### 6.6. "Medir de novo" do insumo bruto (correção)

A API recusa `restart` com lista vazia no insumo que não é semi-preparado (`MEASUREMENT_INVALID`, "Informe ao menos uma medição."). Hoje a lista manda sempre a lista vazia, e o insumo fica preso. Passa a ser: o bruto fica em branco na tela e a **próxima medição** vai com `restart: true`. O semi-preparado não muda.

### 6.7. Acessibilidade

Alvos de 44 px ou mais; enquanto o modo está aberto, o resto da página fica inerte; ao trocar de insumo o foco vai ao nome dele, que inclui a posição; erros em `role="alert"`; teclas com nome acessível; sem animação própria.

## 7. Decisões desta spec

1. O modo é uma camada sobre a mesma rota, e não rota nova: guardas, permissões e a tela de "não está com você" continuam valendo.
2. Rascunho local em vez de salvar enquanto digita: com o salvamento a cada pausa, "Pular" às vezes contaria o insumo e às vezes não.
3. Um par de ajuste (−/+), e não vários: com o teclado ao lado, o ajuste é para corrigir ou contar um a um, e a altura vai para teclas maiores.
4. "Próximo grupo" exige pendente: sem isso, com todos contados e não enviados, o botão rodaria em círculo.
5. O peso do pote usa o teclado da tela dentro do modo.

## 8. Ajustes em outras specs

[Stock-Count 19](./SPEC-19-FRONT-LABELS-PENDINGS-STOCK-COUNT.md): nota de revisão com a §6.6.

## 9. Critérios de aceite

- [x] No celular, com o grupo editável, o botão abre o modo; no computador não há botão nem modo.
- [x] Um grupo inteiro é medido sem que nenhum campo de texto receba foco.
- [x] Sem rolagem em 360×640 e 390×844; deitado, o teclado fica ao lado, e girar mantém o que foi digitado.
- [x] Pular, voltar, somar parcelas, trocar unidade e fardo funcionam, com os valores certos no servidor.
- [x] Falha de rede em "Próximo item" não trava nem perde: o insumo fica sinalizado e o reenvio funciona.
- [x] Semi-preparado: etiquetas, "Não há etiquetas" e quantidade sem etiqueta.
- [x] Fim do grupo: enviar, próximo grupo, medir os pulados e sair. Voltar do aparelho e recarregar.
- [x] Contagem cega e cozinheiro nunca veem o estoque atual.
- [x] "Medir de novo" do insumo bruto funciona na lista e no modo.

## 10. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 01 | `utils/keypad.test.ts` | Dígitos, vírgula, zeros à esquerda, limites, apagar; g e ml sem vírgula |
| 02 | `utils/keypad.test.ts` | Texto ↔ decimal da API; milhar na exibição |
| 03 | `utils/keypad.test.ts` | Ajuste por unidade, nunca abaixo de zero |
| 04 | `useMeasurementAutosave.test.ts` | `restart` do bruto vai com a medição seguinte; o do semi continua vazio |
| 05 | `useMeasureMode.test.ts` | Só no celular e com toque; entra, sai e recarrega pelo endereço; girar não fecha |
| 06 | `useMeasureSession.test.ts` | Começa no primeiro pendente, sem excluídos; "Próximo" envia e avança sem esperar |
| 07 | `useMeasureSession.test.ts` | "Pular" não envia nada; os pulados voltam no fim |
| 08 | `useMeasureSession.test.ts` | Parcelas somadas; remover e alterar; parcela vazia não vai |
| 09 | `useMeasureSession.test.ts` | Falha: atenção, reenvio, volta da conexão |
| 10 | `useMeasureSession.test.ts` | Estoque mudou, conflito, item excluído |
| 11 | `useMeasureSession.test.ts` | Semi: etiqueta basta; "Não há etiquetas"; quantidade sem etiqueta |
| 12 | `MeasureMode.test.ts` | Sem campo de texto; teclado, Enter, unidade e fardos na mesma linha, estoque atual só na aberta |
| 13 | `MeasureMode.test.ts` | Fim do grupo: finalizado, pulados, enviado, sem próximo |
| 14 | `MeasureView.test.ts` | Botão só no celular e editável; o modo mede, envia e vai ao próximo grupo; aviso ao sair |
| 15 | `CookCardView.test.ts` | O cozinheiro mede e envia no modo, sem estoque atual |
| 16 | `CountPotWeightPanel.test.ts` | Peso pelo teclado da tela |
