# Production 13 — Separação: código, vencido, descrição da porção e sem lote (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-10) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Production 09 e Production 12 (regras de backend), UI 10 (`BaseTip`) |
| Bloqueia     | — |
| Referência   | [acordo da revisão](../../../docs/production/ACORDO-REVISAO.md) decisões R12, R16 a R19 · [PDF](../../../docs/production/anexos/ESTOQUE_onlinenotepad.io.pdf) seção "Separação" |

> **Revisão 1 (2026-11-10) — implementação:** (1) **Código (R16), causa achada:** o prefixo "OP-AAAA-" nasce dentro do `BaseLotCodeInput`; o `SeparateByCode` só recebia o valor depois de uma edição e o botão "Buscar" montava o código com o prefixo vazio ("008"). O Enter funcionava. Correção: o slot `append` do campo entrega o `submit` do próprio campo e o botão usa esse. Com o número vazio, "Buscar" não busca. (2) **Vencido (R17):** `PortionChips` ganhou `blocked`; no lote vencido todas as porções ficam desligadas com "Lote vencido", somem os atalhos e o campo de quantidade, e aparece "Lote vencido não pode ser separado. Descarte o saldo em Lotes e Validade." (3) **Resumo (R18):** uma informação por linha: o que sai e o total, as porções, o que fica guardado. (4) **Sem lote (R19):** a aba usa `unlotted_stored_quantity` e some do modal quando nenhum insumo tem sem lote guardado; o filtro "Sem lote" da lista da página não mudou (ele filtra o que já está separado). (5) O aviso em linha veio da UI 10. `PortioningFields.vue`, `SeparationFilters.vue`, `SeparationTable.vue` e `SeparationView.vue` não mudaram. Fora da lista: `useSeparate.ts`, `schemas/separation.schema.ts`, `service.ts`.

> **Revisão 2 (2026-12-04) — Production 21:** a separação e a revisão dela saíram do frontend (decisão 88). Esta spec fica como histórico.

## 1. Objetivo

Corrigir a página e o modal de separação nos quatro pontos da revisão: o código correto precisa ser encontrado de primeira (R16), o lote vencido não pode ser escolhido na porção (R17), a descrição da porção deixa de ser texto corrido (R18) e a seção "Sem lote" some quando não há saldo disponível (R19). O tip da página vira `BaseTip` inline (R12).

## 2. Escopo

**Dentro do escopo**
- Busca por código no modal "Separar insumo" (`SeparateByCode.vue`).
- Seleção de porção: lote vencido desabilitado, com motivo visível (`PortionChips.vue`, `PortioningFields.vue`, `SeparateDialog.vue`).
- Card de porção com layout em linhas (`SeparationTable.vue`, `SeparateDialog.vue`).
- Seção "Sem lote" (`SeparateUnlotted.vue`, aba em `SeparationFilters.vue`): usa o saldo disponível de Production 12 e some quando for zero.
- Tip da página de separação em `BaseTip` (UI 10).

**Fora do escopo**
- Regras de backend: Production 12.
- Devolução e etiqueta da sobra: sem mudança.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/production/components/SeparateByCode.vue` | alterar (se R16 for aqui) | Normaliza o código antes da consulta (`trim`, caixa) e não depende do campo de pré-fixo |
| `frontend/src/shared/components/BaseLotCodeInput` (`shared/components/BaseLotCodeInput`) | alterar (se R16 for aqui) | Mesma normalização, se o componente for o responsável |
| `frontend/src/features/production/components/SeparateDialog.vue` | alterar | Card de porção; desabilita porção vencida; tip de UI 10 |
| `frontend/src/features/production/components/PortionChips.vue` | alterar | Porção vencida: `disabled`, motivo "Vencido" no chip |
| `frontend/src/features/production/components/PortioningFields.vue` | alterar | Campos de porção sem texto corrido |
| `frontend/src/features/production/components/SeparateUnlotted.vue` | alterar | Usa `unlotted_quantity` disponível; mensagem de vazio |
| `frontend/src/features/production/components/SeparationFilters.vue` | alterar | Aba/filtro "Sem lote" some sem saldo |
| `frontend/src/features/production/components/SeparationTable.vue` | alterar | Tip de separação inline (R12) |
| `frontend/src/features/production/views/SeparationView.vue` | alterar | Tip em `BaseTip`; passa o estado de "Sem lote" |
| `frontend/src/features/production/**/*.spec.ts`, `views/SeparationView.test.ts` | alterar/criar | Casos de §10 |

## 4. Contrato consumido

- `GET /inventory/lots/by-code?code=` (Production 12 pode alterar a normalização do lado do servidor).
- `GET /production/separations` e `GET /inventory/items` (`unlotted_quantity` disponível, Production 12).
- Erro `409 lot_expired` ao separar vencido: a tela trata como mensagem (já existe), e a porção vencida não chega a ser enviada.

## 5. Schemas

Sem alteração de schema. O tipo de `unlotted_quantity` continua `string | null`.

## 6. Especificação técnica

### 6.1. Código com erro (R16) — evidência das imagens 10 e 11

As imagens mostram o mesmo código, `OP-2026-008`: primeiro "Lote não encontrado" (img 10); depois, sem mudar o lote, o lote aparece (img 11). O campo de prefixo vem preenchido com o ano atual e o número é digitado à parte. A hipótese principal é **estado do campo**: a consulta usa o prefixo anterior até ele ser editado.

1. Reproduzir no modal: digitar `008` com o prefixo `OP-2026-` e clicar em "Buscar" sem tocar no prefixo. Registrar o código enviado a `by-code`.
2. Se a requisição enviar o código certo e a resposta for "não encontrado", a falha está no servidor (Production 12 §6.2). Esta spec para e avisa.
3. Se a requisição enviar um código diferente do que está na tela (prefixo antigo ou montado antes da digitação), a correção é do frontend: montar o código a partir dos dois campos no momento da busca, sem estado defasado. O código gravado no lote não muda.
4. Teste de regressão: digitar prefixo e número e buscar de primeira encontra o lote, sem mexer no prefixo.

### 6.2. Porção de lote vencido (R17, img 11)

Hoje, com o lote "Petit Gateau 2 · OP-2026-008 · Vencido" (img 11), as 12 porções aparecem todas selecionáveis.

- `PortionChips.vue` recebe `disabled` quando `lot.status === 'expired'`. O chip fica sem seleção, com o texto "Vencido" e o motivo em texto de apoio ("Lote vencido não pode ser separado").
- Porção não selecionável não entra no payload.
- O backend continua recusando (Production 12); a tela só antecipa.

### 6.3. Descrição da porção (R18, imagens 12 e 13)

Hoje o resumo "Separar 12 porções · 12 un" vem colado à lista ("…12 unPorção 1, Porção 2, Porção 3…"), e a img 13 repete o problema com "Separar 9 porções" e "Ficam guardados 3 un (Porção 6, 9 e 10)". O card de porção sai do texto corrido e vira linhas:
- Linha 1: nome da porção (ex.: "Porção 250 g") em destaque, com a quantidade à direita.
- Linha 2: validade ou situação ("Vence em 3 dias", "Vencido") em texto menor.
- Linha 3 (opcional): origem (lote de origem), só se houver.

Nenhum texto fica em parágrafo corrido. O texto exato é o que já existe, dividido nas linhas.

### 6.4. Sem lote (R19, img 14)

Hoje o modal lista "Molho Pomodoro · 12 L sem lote" mesmo com o saldo já separado (img 8). A correção é do saldo (Production 12); a tela só usa o valor.

- A seção "Sem lote" usa `unlotted_quantity` como saldo disponível (Production 12).
- Se a lista de insumos com saldo sem lote for vazia, a seção e a aba "Sem lote" não aparecem.
- Se o usuário estiver nessa aba e ela sumir (depois de separar tudo), a tela volta para "Todos".
- O texto de vazio "Nenhum insumo tem saldo sem lote." sai, porque a seção não aparece.

### 6.5. Tip (R12)

O tip da página (`SeparationView.vue`, linha do aviso de separação) usa `BaseTip` com `variant="inline"` quando couber em uma linha e `variant="card"` nos demais casos (decisão de chamada, por CSS da linha única; sem medir texto).

## 7. Decisões desta spec

1. A correção de R16 vai para o frontend (§6.1), pela evidência das imagens 10 e 11. Motivo: o lote existe e é achado na segunda tentativa, sem mudar o código. A reprodução continua obrigatória antes de editar; se a requisição falhar com o código certo, a spec para e volta ao backend.
2. Porção vencida é desabilitada na tela e recusada no backend (R17). Motivo: segurança fica no servidor; a tela só evita o erro.
3. A seção "Sem lote" some sem saldo (R19). Motivo: o PDF pede; uma seção vazia só atrapalha.

## 8. Ajustes em outras specs

- Production 12 entrega `unlotted_quantity` disponível e, se R16 estiver lá, a normalização do código.
- UI 10 entrega `BaseTip`.

## 9. Critérios de aceite

- [ ] Código correto, digitado de primeira, encontra o lote (com o pré-fixo em qualquer estado).
- [ ] Porção de lote vencido aparece desabilitada, com motivo, e não entra no payload.
- [ ] Card de porção mostra nome, quantidade, validade e origem em linhas, sem texto corrido.
- [ ] "Sem lote" aparece só com saldo disponível; sem saldo, a seção e a aba somem.
- [ ] Tip da separação aparece inline quando couber em uma linha.
- [ ] Testes de §10 passam; `vue-tsc` e lint limpos ao fim da rodada.
- [ ] Verificação no navegador (skill `verify`): separar por código correto sem mexer no pré-fixo; lote vencido desabilitado; seção "Sem lote" some após separar tudo.

## 10. Casos de teste

`SeparateByCode.test.ts`
1. Código correto com pré-fixo vazio: consulta enviada com o código, lote encontrado.
2. Código com espaço no fim: consulta enviada sem o espaço.
3. Trocar o pré-fixo não altera o código enviado.

`PortionChips.test.ts`
4. Porção de lote vencido: `disabled`, texto "Vencido" e motivo.
5. Porção válida: selecionável.

`SeparateDialog.test.ts`
6. Porção vencida não entra no payload de separação.
7. Card de porção mostra as linhas nesta ordem: nome, validade, origem.

`SeparateUnlotted.test.ts`
8. Saldo disponível zero: seção não renderiza.
9. Saldo disponível positivo: insumo listado com a quantidade disponível (não o saldo bruto).

`SeparationFilters.test.ts`
10. Sem saldo sem lote: aba "Sem lote" ausente; com saldo: presente.

**Testes existentes a revisar:** `SeparationView.test.ts` e `SeparateUnlotted` (textos de vazio e quantidades de fixture).
