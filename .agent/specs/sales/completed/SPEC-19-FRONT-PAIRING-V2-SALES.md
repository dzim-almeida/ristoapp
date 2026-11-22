# Sales 19 — Pareamento v2: ações com hierarquia, sugestão explicada e desfazer em lote (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-22) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Sales 17, Sales 18, UI 16 |
| Bloqueia     | — |
| Referência   | [Sales 17](./SPEC-17-FRONT-PAIRING-BULK-SALES.md); [Sales 18](./SPEC-18-UNDO-LINKS-SALES.md); [UI 16](../../components/completed/SPEC-16-TABLE-EXPANDED-ROW-UI.md); [mockup v2](https://claude.ai/artifact/U8kdhTeoLaUTTi4xAJP4sE) (versão 5) com o relatório `curva_abc_de_vendas_17_11_2026.csv`, aprovado em 2026-11-22 com as recomendações |

> **Revisão 1 (2026-11-22) — implementação e verificação no app:** (1) Vista no app local com o relatório `curva_abc_de_vendas_17_11_2026.csv` (169 produtos; 8 pratos e 3 itens de revenda de teste para haver sugestões): a 1440 px e a 1280 px, com a barra lateral aberta, a tabela cabe no cartão nas abas Pendentes e Pareados (1118/1118 e 958/958 px). (2) Na aba Pareados a etiqueta cortava o texto e a tabela passava 28 px do cartão: o rótulo agora quebra linha, e a ordem ficou "nome · código", como na sugestão ("Pizza Grande · REC-003"; antes "REC-003 · Pizza Grande"). (3) O diálogo do desfazer usa o singular com um produto ("Desfazer 1 vínculo?", "O produto volta a Pendentes...", "Até ser ligado de novo, fica fora da cobertura."), como o do ignorar. (4) O erro de uma linha aparece na terceira coluna: o "Escolher" fecha a faixa ao escolher, então o erro não ficaria visível nela. (5) Fora da lista: `SuggestionCell.test.ts` (teste novo do caso 03). (6) Testes escritos antes do código (casos 01 a 10 vistos falhar); os testes antigos da Sales 17 que descreviam o layout anterior foram ajustados ao novo (texto da sugestão, "Trocar" abrindo a faixa). Verificação completa: `npm run test` (229 arquivos, 1832 testes), `vue-tsc` e lint. Revisão `code-review`: sem achados bloqueantes.

---

## 1. Objetivo

Resolver os seis pontos que o usuário levantou na tela da Sales 17, vista com o relatório real:

1. botões sem padrão e sem destacar a ação mais relevante;
2. sugestão sob o campo, sem explicar a finalidade;
3. receita sem rótulo e minúscula sob a quantidade;
4. Pareados e Ignorados sem seleção em grupo para desfazer;
5. botões de Pareados e Ignorados diferentes dos pendentes;
6. sem coluna de ações explícita.

## 2. Escopo

**Dentro do escopo:** `PairingTable`, `SuggestionCell`, `usePairing`, `PairingView`, `service.ts`, testes e stories do pareamento.

**Fora do escopo**
- "Aceitar sugestões" na barra de seleção dos pendentes (decisão 2 do mockup: não por enquanto).
- Cartão de cobertura e rodapé da etapa.

## 3. Inventário do mockup (versão 5)

| Parte | O que mostra |
|-------|--------------|
| Colunas | Seleção · "Produto do caixa" · "Qtd." · "Receita" · terceira coluna por aba ("Sugestão do sistema" com ícone de ajuda, "Ligado a", "Situação") · "Ações" (título visível, à direita) |
| Ações | Três posições fixas. Pendentes: "Aceitar" (primário, só com sugestão) · "Escolher" (secundário) · "Ignorar" (discreto). Pareados: — · "Trocar" · "Desfazer". Ignorados: — · "Escolher" · "Desfazer" |
| Sugestão | Destino ("Ficha · Pizza Grande · REC-003" ou "Ignorar o produto" com o ícone de proibido), selo de confiança ("Alta confiança", "Revisar", "Sugere ignorar") e o motivo em uma linha; sem sugestão: "Sem sugestão" |
| Ajuda do cabeçalho | "O sistema compara o nome do produto do caixa com o nome das fichas ativas. Alta confiança: nome igual ou quase igual, entra em \"Aceitar todas\". Revisar: nome parecido, confira antes. Sugere ignorar: preço de R$ 0,01 ou nome entre parênteses, típico de marcadores do caixa." |
| Receita | Valor em texto normal; sem valor: selo âmbar "Sem valor" |
| Escolher / Trocar | Abre uma faixa sob a linha (UI 16): "Ligar {produto} a uma ficha ou item de revenda", a busca e "Cancelar" |
| Seleção | Nas três abas, por linha, grupo e página. Barra cinza neutra (`surface-subtle`, borda `border`): "N produtos selecionados", "Limpar seleção" (discreto) e "Ignorar selecionados" (Pendentes) ou "Desfazer selecionados" (Pareados e Ignorados), em primário |
| Etiquetas | Sem ícone de chapéu nem de caixa: "Ficha"/"Revenda" e o destino; ignorado com o ícone de proibido |
| Diálogo do desfazer | "Desfazer N vínculos?": "Os produtos voltam a Pendentes, com a sugestão do sistema." e "Até serem ligados de novo, ficam fora da cobertura." |

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/sales/service.ts` | alterar | `undoLinks(rows, codes)` → `POST /sales/links/undo` |
| `frontend/src/features/sales/composables/usePairing.ts` | alterar | `undoMany` (`undoing`, `undoError`) |
| `frontend/src/features/sales/components/SuggestionCell.vue` | alterar | Destino, selo e motivo; sem botão |
| `frontend/src/features/sales/components/PairingTable.vue` | alterar | Colunas, ações, faixa do "Escolher", seleção nas três abas, barra cinza |
| `frontend/src/features/sales/views/PairingView.vue` | alterar | Diálogo e erro do desfazer em lote |
| Testes e stories ao lado | alterar | Casos da §14 |

## 6. Contrato consumido

| Rota | Uso |
|------|-----|
| `POST /sales/links/undo` `{ rows, codes }` → `{ applied, result }` | "Desfazer selecionados" (Sales 18) |
| As rotas da Sales 17 | Sem mudança |

Erro do lote: alerta acima da tabela "Nenhum vínculo foi desfeito. {mensagem}".

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Uma ação primária por linha, só "Aceitar" e só com sugestão | Ponto 1; mockup aprovado |
| D2 | Três posições fixas de ação, a primeira vazia quando não há "Aceitar" | Pontos 1, 5 e 6: a coluna fica alinhada entre linhas e abas |
| D3 | Motivo da sugestão pelo `reason` e pela confiança: `SAME_NAME` "Mesmo nome da ficha."; `SIMILAR_NAME` alta "Nome quase igual ao da ficha."; `SIMILAR_NAME` revisar "Nome parecido: confira antes de aceitar."; `PLACEHOLDER_PRICE` "Opção de R$ 0,01: costuma ser marcador do caixa."; `PLACEHOLDER_NAME` "Nome entre parênteses: costuma ser marcador do caixa." | Ponto 2; os códigos já vêm do servidor (Sales 03 §5) |
| D4 | O "Escolher" abre uma linha por vez; abrir outra fecha a anterior; trocar de aba, buscar ou salvar fecha | Mantém a tabela curta |
| D5 | Desfazer em lote sempre confirma; o de uma linha não | Decisão 3 do mockup; como o ignorar (Sales 17 D5) |
| D6 | A seleção vale por aba e é limpa ao trocar de aba ou buscar | Como a Sales 17 D4, agora nas três abas |

## 12. Ajustes em outras specs

- **Sales 17:** nota de revisão apontando para esta spec (colunas, ações, faixa do "Escolher", sugestão em coluna de novo).

## 13. Critérios de aceite

- [x] Colunas "Qtd.", "Receita" e "Ações" com título; "Sem valor" como selo.
- [x] "Sugestão do sistema" com destino, selo, motivo e a ajuda no cabeçalho.
- [x] Ações nas três posições, com "Aceitar" primário; mesmas posições nas três abas.
- [x] "Escolher" e "Trocar" abrem a busca numa faixa sob a linha, com "Cancelar".
- [x] Seleção e "Desfazer selecionados" em Pareados e Ignorados, com confirmação e uma chamada a `/links/undo`.
- [x] Barra de seleção cinza neutra; etiquetas sem ícone de chapéu.
- [x] Testes da §14, `vue-tsc` e lint verdes; tela vista no app com o relatório real, sem rolagem horizontal da tabela a 1440 px.

## 14. Casos de teste

**`usePairing.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `undoMany` com dois produtos | `undoLinks` com as linhas do envio e os dois códigos; o pareamento vira o `result` |
| 02 | `undoMany` com erro | `undoError` "Nenhum vínculo foi desfeito. …"; nada muda; `false` |

**`SuggestionCell.test.ts`** (novo)

| # | Caso | Esperado |
|---|------|----------|
| 03 | Os cinco motivos e a falta de sugestão | Textos da D3, selos "Alta confiança", "Revisar", "Sugere ignorar"; "Sem sugestão" |

**`PairingTable.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 04 | Cabeçalhos | "Produto do caixa", "Qtd.", "Receita", "Sugestão do sistema", "Ações" (visível); em Pareados "Ligado a", em Ignorados "Situação" |
| 05 | Ações de uma linha com e sem sugestão | Com: "Aceitar" (primário), "Escolher", "Ignorar"; sem: a primeira posição vazia |
| 06 | "Escolher" | Faixa sob a linha com o seletor; "Cancelar" fecha; abrir outra linha fecha a primeira |
| 07 | Seleção em Pareados | "Desfazer selecionados" emite `undoMany` com as linhas |
| 08 | Receita sem valor | Selo "Sem valor" |

**`PairingView.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 09 | Desfazer selecionados → confirmar | Diálogo com os dois textos; uma chamada a `undoLinks`; os produtos voltam a Pendentes com a sugestão |
| 10 | Desfazer selecionados com erro | Alerta "Nenhum vínculo foi desfeito. …"; nada muda |
