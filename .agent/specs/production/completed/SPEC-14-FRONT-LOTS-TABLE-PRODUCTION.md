# Production 14 — Tabela de lotes e validade: agrupamento, aviso sem lote e ações (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-10) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Production 08 (página de lotes), Inventory 17 (`POST /lots/{id}/discard`), UI 10 (`BaseTip`) |
| Bloqueia     | — |
| Referência   | [acordo da revisão](../../../docs/production/ACORDO-REVISAO.md) decisões R12 a R15 · [PDF](../../../docs/production/anexos/ESTOQUE_onlinenotepad.io.pdf) seção "Lotes e validades" |

> **Referência recebida (P5, imagens 8 e 9 do acordo §0):** o layout desta spec segue a img 8 (agrupado por insumo, com as colunas da imagem). A img 9 mostra a página atual e o aviso cinza que vira card âmbar.

> **Revisão 1 (2026-11-10) — implementação:** a leitura da imagem 8 mudou ao abrir o código: ela é a **tabela da Separação** (colunas "Lote / Porção", "Separado há", "Responsável", o rodapé do separado e o "Use primeiro", que só existe ali), não a lista de Lotes e Validade, que é paginada por lote na ordem de validade e não tem grupos. Por isso: (1) **Cartão por insumo (R13)** no `SeparationTable.vue`: cada insumo virou um cartão com borda, cabeçalho (nome, categoria, "N lotes", "Separado válido", selo "X vencidos" e a cobertura das OPs ou "Sem OP pendente") e uma tabela própria com as larguras do cabeçalho geral; "Use primeiro" fica na linha do selo de situação; o tempo de validade passou para a coluna da validade. As ações da separação continuam botões ("Devolver", "Registrar perda"): cada linha tem uma ação só, e um menu de um item custaria um clique a mais. (2) **Ações na lista de lotes (R15):** coluna "Ações" no `LotsTable.vue` com o menu `LotActionsMenu.vue` (novo): "Ver detalhes" e, no lote vencido com saldo, "Descartar lote", que abre o `LotDiscardDialog` na própria página e mostra "Lote X descartado: perda de Y lançada." (3) **Aviso sem lote (R14):** o aviso virou `BaseAlert` no tom `warning`, com "Ele não tem validade conhecida: na separação, use o sem lote antes dos lotes." e o botão "Ver insumos sem lote", que abre no próprio aviso a lista de insumos com o que está guardado sem lote. A lista de lotes não tem filtro de "sem lote" (sem lote não é um lote), então o botão não aplica filtro. Fora da lista: `SeparationTable.vue`, `LotActionsMenu.vue`.

> **Revisão 2 (2026-12-04) — Production 21:** a coluna Saldo mostra porções para o cozinheiro e o aparelho, kg só para admin e estoquista; o descarte pelo menu da linha vale para o lote vencido com algo em estoque (saldo no gestor, etiquetas no cozinheiro). Sai o aviso de saldo sem lote.

## 1. Objetivo

Tornar a tabela de lotes legível por insumo, avisar com clareza os semi-preparados sem lote e trazer as duas ações que o PDF pede (ver o detalhe do lote e descartar o vencido pelo modal de perda), sem endpoint novo (R13 a R15).

## 2. Escopo

**Dentro do escopo**
- Tabela de lotes agrupada por insumo: linha de cabeçalho por insumo e linhas de lote abaixo.
- Tag "Use primeiro" in-line na linha do lote quando couber; em tela estreita, na linha de baixo.
- Card âmbar de aviso para semi-preparados sem lote, com botão "Ver sem lote" (filtro *Sem lote*) e tip que recomenda consumir o sem lote primeiro na separação.
- Coluna "Ações" com "Ver detalhe" e "Descartar" (só lote vencido), que abre o `LotDiscardDialog` existente.

**Fora do escopo**
- Endpoints: `POST /lots/{id}/discard` já existe (Inventory 17).
- Filtros de lote: sem mudança além do atalho do card.
- Detalhe do lote: Production 08 (sem mudança aqui).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/production/components/LotsTable.vue` | alterar | Agrupa por insumo; "Use primeiro" in-line; coluna "Ações" |
| `frontend/src/features/production/views/LotsView.vue` | alterar | Card âmbar de sem lote; ligação do botão ao filtro; tip em `BaseTip` |
| `frontend/src/features/production/components/LotsFilters.vue` | conferir | Filtro "Sem lote" aceita a chamada do atalho (sem mudar a lista de opções) |
| `frontend/src/features/production/components/LotDiscardDialog.vue` | conferir | Já é o modal de perda de vencido; reusar sem alterar a API |
| `frontend/src/features/production/components/LotsTable.test.ts`, `views/LotsView.test.ts` | alterar/criar | Casos de §10 |

## 4. Contrato consumido

- `GET /inventory/lots` (lista paginada, Inventory 17) e `GET /inventory/lots/summary`.
- `GET /inventory/items` com `unlotted_quantity` disponível (Production 12) para o card de sem lote.
- `POST /inventory/lots/{lot_id}/discard`: a resposta traz o lote com saldo zero. Erros: `409 lot_not_expired` se o lote não estiver vencido (a tela não oferece o botão nesse caso; o erro é tratado se chegar).

## 5. Schemas

Sem alteração de schema. A tela agrupa os lotes pelo `item.id` que já vem em `LotOut`.

## 6. Especificação técnica

### 6.1. Tabela agrupada por insumo (R13, img 8)

Colunas, na ordem da img 8: LOTE / PORÇÃO · QUANTIDADE · VALIDADE / CONSERVAÇÃO · SITUAÇÃO · SEPARADO HÁ · RESPONSÁVEL · AÇÕES.

Estrutura:
- Linha de grupo (um por insumo): nome do insumo, badge "Semi-preparado", "N lotes", e à direita "Separado válido X" (com a unidade), "N vencidos" em vermelho quando houver, e "Sem OP pendente" ou "N OP pendente". Não é clicável.
- Linhas de lote: código ou "Sem lote" com a subtítulo ("sem etiqueta do sistema"), quantidade, validade ou "Validade desconhecida", situação (`LotStatusBadge`), tempo separado, responsável e ações.
- Linha de lote vencido com fundo levemente vermelho (img 8, "OP-2026-079").
- Ordem: insumos por nome; lotes por validade (PVPS, o mesmo critério do backend). Rodapé: "Ordenado por validade (PVPS): o separado que vence primeiro é consumido primeiro."

"Use primeiro" é um `BaseBadge` `tone="violet"`. Na img 8 ela cai para a linha de baixo, embaixo de "Sem lote". Deve ficar **in-line** ao lado da situação quando cabe; só vai para a linha de baixo em tela estreita (abaixo do breakpoint `md`), sem cortar o texto.

**Ações (R15, img 8):** a coluna mostra um botão de três pontos (`OrderActionsMenu` ou o padrão de menu do projeto), com "Ver detalhe" e, só em lote vencido com saldo, "Descartar". Não são botões soltos na linha.

### 6.2. Card de sem lote (R14)

Card âmbar (`BaseCard` com `tone="warning"`) no lugar do aviso cinza da img 9 ("2 insumos semi-preparados têm saldo sem lote…"), acima da tabela, só para semi-preparados com saldo sem lote disponível (Production 12). O alerta vermelho de "1 lote vencido ainda tem saldo" com "Ver vencidos" (img 9) continua como está. Conteúdo:
- Título: "Semi-preparados sem lote"
- Lista curta: insumo e quantidade disponível.
- Botão "Ver sem lote": aplica o filtro *Sem lote* na tabela.
- `BaseTip` (`variant="card"`, `tone="warning"`): "Consuma o sem lote primeiro na separação. Assim o lote novo fica para quando o sem lote acabar."

Sem saldo sem lote, o card não aparece.

### 6.3. Ações (R15)

Coluna "Ações" com:
- **Ver detalhe**: navega para o detalhe do lote (rota existente de Production 08).
- **Descartar** (só em lote vencido, `status === 'expired'` com saldo > 0): abre `LotDiscardDialog`. O dialog chama `POST /inventory/lots/{id}/discard`.

Lote que não está vencido não mostra "Descartar". Lote vencido com saldo zero não mostra "Descartar".

## 7. Decisões desta spec

1. Layout agrupado por insumo (R13, provisório até P5). Motivo: o PDF diz que a tabela "não define bem a região de cada insumo".
2. "Use primeiro" in-line quando cabe (R13). Motivo: o PDF pede; em tela estreita a quebra evita corte.
3. Card âmbar para sem lote com atalho de filtro (R14). Motivo: o PDF pede o botão e a recomendação de consumo.
4. Descarte reusa o modal e o endpoint existentes (R15). Motivo: a regra de perda já está no backend.

## 8. Ajustes em outras specs

- UI 10 entrega `BaseTip`.
- Production 12 entrega `unlotted_quantity` disponível (o card depende dele).

## 9. Critérios de aceite

- [ ] A tabela mostra um cabeçalho por insumo e as linhas de lote abaixo.
- [ ] "Use primeiro" aparece na linha do lote; em tela estreita, na linha de baixo.
- [ ] Card de sem lote aparece só com saldo; "Ver sem lote" aplica o filtro.
- [ ] Coluna "Ações" tem "Ver detalhe" em todo lote e "Descartar" só em lote vencido com saldo.
- [ ] Descartar confirma pelo modal, chama o endpoint e atualiza a tabela.
- [ ] Testes de §10 passam; `vue-tsc` e lint limpos ao fim da rodada.
- [ ] Verificação no navegador (skill `verify`) com um insumo com lote vencido e um com sem lote.

## 10. Casos de teste

`LotsTable.test.ts`
1. Dois insumos com lotes: dois cabeçalhos de grupo e as linhas certas em cada um.
2. "Use primeiro" está na linha do lote marcado; não está nos demais.
3. Em largura estreita, "Use primeiro" está na linha de baixo (classe de layout).
4. "Descartar" aparece só em lote vencido com saldo.

`LotsView.test.ts`
5. Semi-preparado com sem lote disponível: card âmbar com o insumo e a quantidade.
6. Sem sem lote disponível: card não renderiza.
7. "Ver sem lote" aplica o filtro *Sem lote*.
8. Descartar: abre o modal; confirmar chama `POST /inventory/lots/{id}/discard` e recarrega a tabela.

**Testes existentes a revisar:** `LotsView.test.ts` (asserts de linhas planas) e `LotsTable` (colunas).
