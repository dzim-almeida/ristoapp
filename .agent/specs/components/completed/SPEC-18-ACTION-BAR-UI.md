# UI 18 — Barra de ações flutuante (`BaseActionBar`)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (`shared/components` e o módulo `purchasing`) |
| Dependências | UI-01 (`BaseButton`), Purchasing 07, 08 e 09 (as barras que viram o modelo) |
| Bloqueia     | Inventory 57, Tech-spec 22, Production 25, Stock-Count 40 e 41 (telas que passam a usar a barra); UI-20 (o aviso flutua acima da barra) |
| Referência   | Pedido do usuário (2026-12-19): "o módulo de compra tem um footer móvel interessante; quero esse footer em todas as telas com botões no final da página"; `PurchaseDraftBar`, `PurchaseListFormBar` e `SupplierSaveBar` na `feat/purchasing` |

> **Revisão 1 (2026-12-30) — [verificação da importação](../../../docs/tech-spec/VERIFICACAO-IMPORTACAO.md), achado 12:** abaixo de 640 px, `status` fica em cima e `start` e `end` ficam lado a lado quando cabem (§6.1 e §7 previam um por linha). Com duas ações em `end`, tudo segue um por linha, na ordem antiga. Um `status` vazio deixa de ocupar uma linha. A raiz ganha `data-action-bar`, usado pela UI 20.

---

## 1. Objetivo

O módulo de compras tem três barras com o mesmo desenho (cartão `sticky bottom-4`, botão destrutivo à esquerda, texto de estado no meio, ações à direita), cada uma copiada à mão; as outras telas com botões no fim usam um `<footer>` solto que some da vista quando a página é mais alta que a tela. Esta spec cria **um componente só**, `BaseActionBar`, e o aplica ao módulo de compras; as telas dos outros módulos migram nas specs deles.

## 2. Escopo

**Dentro:** `BaseActionBar` em `shared/components`, com testes, story e linha no README da pasta; as três barras de compras montadas sobre ele, sem mudar props, eventos nem textos; Novo fornecedor (`SupplierCreateForm`) e Recebimento da compra (`PurchaseActionsBar`) passam a usar a barra flutuante.

**Fora:** telas de Estoque, Fichas técnicas, Produção e Contagem (Inventory 57, Tech-spec 22, Production 25, Stock-Count 40 e 41); Importações (insumos, fichas, movimentações), Trocar unidade base, Equipe, Vendas e Meu PIN (ficam como estão, decisão do usuário); Login, cadastro, troca de senha e diálogos (layout próprio); o editor de entrega dentro do recebimento (`DeliveryLinesEditor`, inline numa seção).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/BaseActionBar/BaseActionBar.vue`, `.test.ts`, `.stories.ts` | criar | O componente (§6.1); casos 01 a 08 |
| `frontend/src/shared/components/index.ts`, `index.test.ts`, `README.md` | alterar | Exportação, contagem (59 para 60) e linha da pasta |
| `frontend/src/features/purchasing/components/PurchaseDraftBar.vue` | alterar | Usa `BaseActionBar`; mesma API |
| `frontend/src/features/purchasing/components/PurchaseListFormBar.vue` | alterar | Idem; mantém `data-part="form-bar"` |
| `frontend/src/features/purchasing/components/SupplierSaveBar.vue` | alterar | Idem |
| `frontend/src/features/purchasing/components/SupplierCreateForm.vue` | alterar | O `BaseCard` de botões vira `BaseActionBar` |
| `frontend/src/features/purchasing/components/PurchaseActionsBar.vue` | alterar | Usa `BaseActionBar` (flutuante, D6); mantém `data-part="actions-bar"` e o aviso de cancelamento bloqueado |
| `.agent/specs/purchasing/completed/SPEC-09-*.md` | alterar | Revisão na D1 ("barra no fim, não fixa") |
| Testes das cinco barras e das telas que as montam | alterar | Só se um seletor depender da classe do cartão |

## 6. Especificação técnica

### 6.1. `BaseActionBar`

Uso: `<BaseActionBar label="Ações da compra">` com `#start` (`BaseButton ghost sm` "Descartar"), `#status` ("Alterações não salvas") e `#end` (`BaseButton secondary sm` "Salvar rascunho" e `BaseButton sm` "Fazer compra").

| Prop | Padrão | Efeito |
|------|--------|--------|
| `sticky` | `true` | `sticky bottom-4 z-10`; `false` deixa o cartão no fluxo, no fim do conteúdo |
| `label` | — | Com valor, a raiz vira `role="group"` com `aria-label`; sem valor, nenhum papel |

| Espaço | Conteúdo |
|--------|----------|
| `start` | Ação destrutiva ou de saída (Descartar, Excluir, Cancelar, Voltar) |
| `status` | Texto curto de estado, num `<p aria-live="polite">` que só existe se o espaço for usado |
| `end` | Ações de avanço, a secundária antes da primária |

Visual (o das barras de hoje): `rounded-2xl border border-border/90 bg-surface p-4 shadow-popover`. Interior em coluna até 640 px e em linha a partir daí (`sm:flex-row sm:items-center sm:justify-between`). O `end` é `flex-col-reverse` no celular (primária em cima) e `sm:flex-row` no desktop, sempre `sm:ml-auto` (à direita mesmo sem `start`). Os filhos diretos de `start` e `end` ocupam a largura toda no celular (`max-sm:*:w-full`). Atributos extras (`data-part`, `class`) caem na raiz. O `BaseCard` não corta conteúdo (`overflow`), então o `sticky` funciona dentro de telas que envolvem o formulário num cartão; a barra deve ser filha direta do bloco que cresce com o conteúdo.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Um componente com três espaços (`start`, `status`, `end`), sem props de botão | As três barras diferem só no conteúdo; ícone, `loading` e tooltip continuam do `BaseButton` |
| D2 | `sticky bottom-4`, não `fixed` | É o que as barras de compras já fazem: acompanha o fim do conteúdo e só gruda na janela enquanto a página é mais alta; sem espaço extra no fim |
| D3 | `sticky` é prop (`true` por padrão) | Mantém a saída para uma tela que peça a barra no fluxo |
| D4 | `end` sempre à direita, com `start` ausente | `PurchaseListFormBar` usava um `<span>` escondido para isso |
| D5 | Sem mudar props nem eventos das barras de compras | Os testes das views continuam valendo |
| D6 | **Recomendado:** Recebimento da compra e Novo fornecedor também flutuam | O pedido é "todas as telas com botões no fim"; a Purchasing 09 D1 fixou "não fixa" só para diferenciar do rascunho; vira Revisão na spec 09 |

## 8. Ajustes em outras specs

Purchasing 09: nota de revisão na D1 (barra flutuante, 2026-12-19).

## 9. Critérios de aceite

- [x] `BaseActionBar` exportado em `shared/components` e listado no README da pasta
- [x] As cinco barras de compras usam o componente, sem `sticky bottom-4` copiado nelas
- [x] Nenhum teste existente de compras mudou de significado; os que mudaram estão listados na spec concluída
- [x] `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `npm run test` limpos, uma vez, no fim
- [ ] No navegador (skill `verify`; **não feito nesta sessão**), a 375 px e a 1280 px: a barra gruda no fim da janela numa página alta e fica no fim do conteúdo numa página curta, em Nova compra, Lista de compra, Editar e Novo fornecedor e Recebimento

## 10. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 01 | `BaseActionBar.test.ts` | Renderiza `start`, `status` e `end` nesta ordem |
| 02 | idem | Por padrão a raiz tem `sticky`, `bottom-4` e `z-10` |
| 03 | idem | Com `sticky=false` não tem nenhuma das três classes |
| 04 | idem | O `<p aria-live="polite">` só existe com o espaço `status` |
| 05 | idem | Com `label`, a raiz tem `role="group"` e `aria-label`; sem, nenhum dos dois |
| 06 | idem | Sem `start`, o `end` mantém `sm:ml-auto` |
| 07 | idem | `data-part` e `class` passados caem na raiz |
| 08 | `index.test.ts` | O barrel exporta `BaseActionBar` (60 componentes) |
| 09 | `SupplierSaveBar.test.ts` | Os testes de hoje seguem passando sobre o novo componente |
| 10 | `PurchaseReceive.test.ts` e `PurchaseDialogs.test.ts` (já existentes) | Sem `canClose` nem `cancelVisible`, nada é desenhado |
