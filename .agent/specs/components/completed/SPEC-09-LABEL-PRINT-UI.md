# UI 09 — Etiqueta 60×40 e impressão pelo navegador

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-06) |
| Camada       | Frontend (Vue 3 + TypeScript + Tailwind 4) |
| Dependências | UI-01 (tokens) |
| Bloqueia     | Production 08, Production 09, Production 10 |
| Referência   | [Acordo da parte 3](../../../docs/production/batch/ACORDO.md) decisões 74 a 77, 79, 91; [roteiro](../../production/ROTEIRO-IMPLEMENTACAO-PARTE-3.md) passo 9; frame `537-2` ([`figma/LINK.md`](../../../docs/production/batch/figma/LINK.md)); preview `Etiqueta da Sobra (Light).svg` |

> **Revisão 1 (2026-11-06):** implementação.
> - **`qrcode@1.5.4`** instalado com a confirmação do usuário (MIT). O `BaseQrCode` usa `create()` da biblioteca e desenha um quadrado por módulo num `<path>`, em vez de `toString()` + `v-html`: nenhum HTML gerado entra na página e o QR fica pronto no primeiro render, o que a impressão precisa. Conferido no navegador: o QR da etiqueta é lido de volta pelo leitor da UI 08.
> - **QR de cerca de 17 mm** (§6.1), maior que no frame `537-2` (84 px = 11,7 mm na escala da prévia): o link da decisão 79 em nível M precisa de módulos maiores para a câmera do tablet. A coluna da direita leva "Porção X de Y" em cima e o QR embaixo; o resto do layout segue o frame.
> - **Medidas em `mm`** num estilo `scoped` do `BaseLabel`, todas múltiplas de `--label-mm` (`scale` × 1 mm): a impressão sai no tamanho real e a prévia amplia sem mudar as proporções. Preto puro no branco (impressora térmica), sem tokens de cor.
> - **`@page` só durante a impressão:** o `useLabelPrint` acrescenta `@page { size: 60mm 40mm; margin: 0 }` num `<style>` enquanto imprime e o remove no `afterprint`, para outras impressões do app não herdarem a página de etiqueta. O `print.css` fica com as regras que escondem o app e quebram uma etiqueta por página.
> - **Acessibilidade:** a etiqueta é uma imagem (`role="img"`) com o nome "Etiqueta: {título}, {porção}, {validade}"; o contêiner de impressão é `aria-hidden`.
> - **Verificado:** impressão para PDF no Chromium (story `PrintSheet`, `--print-to-pdf`): 3 páginas de 169,92 × 113,04 pt (60 × 40 mm), uma etiqueta por página com todas as linhas. Axe sem violações nas 7 stories.
> - **Arquivos fora da lista:** nenhum de produção; `shared/components/index.test.ts` passou a contar 45 componentes; regra `frontend-architecture` §1 ganhou `shared/composables/` (§8).

---

## 1. Objetivo

Dar ao sistema uma etiqueta sanitária padrão e o jeito de imprimi-la pelo navegador (decisões 75 e 76):

1. **`BaseQrCode`**: desenha um QR Code a partir de um texto;
2. **`BaseLabel`**: a etiqueta de 60×40 mm do frame `537-2`, com os campos como props, sem regra de lote;
3. **`useLabelPrint`**: imprime uma lista de etiquetas, uma por página de 60×40 mm.

O conteúdo da etiqueta de lote (que campo vai onde) é montado na feature `production` (Production 08 a 10); `shared/` não conhece lote (regra `frontend-architecture` §2).

## 2. Escopo

**Dentro do escopo**
- `BaseQrCode`, `BaseLabel`, `useLabelPrint` e a folha de impressão (`@page`).
- Dependência `qrcode` (os tipos `@types/qrcode` já estão no projeto), instalada com a confirmação do usuário.

**Fora do escopo**
- Prévia com os cartões por etiqueta e o diálogo: Production 10 (usa `BaseLabel` em escala).
- Folha A4 e Bluetooth (decisões 75 e 76).

## 3. Inventário do Figma (`537-2`)

| Elemento | Prop de `BaseLabel` |
|----------|---------------------|
| "MOLHO DE TOMATE BASE - 2 L" | `title` (a feature monta nome em maiúsculas e quantidade) |
| "Lote OP-2026-084" | `lotLine` |
| "Porção 2 de 4" | `portionLine` |
| "Fabricação: 03/11/26 14:32" | `producedLine` |
| "VALIDADE 06/11/26 14:32" em caixa | `expiryLine` (destaque) |
| "Refrigerado (0 a 5 °C)" | `conservationLine` (o texto vem do modo: "até 4 °C", decisão 52) |
| QR à direita | `qrValue` |
| "Resp.: Ana Souza · Lote 9.5 L" e "Restaurante Bella Massa" | `footerLines` (vírgula decimal; o nome da empresa vem da sessão, decisão 91) |
| "Etiqueta de 60 × 40 mm, em escala ampliada" | Legenda da prévia (feature) |

## 4. Estrutura de arquivos

```
shared/components/BaseQrCode/BaseQrCode.vue · .test.ts · .stories.ts
shared/components/BaseLabel/BaseLabel.vue · .test.ts · .stories.ts
shared/composables/useLabelPrint.ts · useLabelPrint.test.ts     # new folder shared/composables
shared/assets/print.css                                         # @page 60mm 40mm, print-only rules
shared/components/index.ts
```

`shared/composables/` é pasta nova: o composable não é de nenhuma feature e não é componente. Acrescentar a linha na árvore da regra `frontend-architecture` (§1).

## 5. Contrato consumido

Nenhum endpoint.

## 6. Componentes

### 6.1. `BaseQrCode`

- Props: `value: string`, `size?: number` (px na tela), `label: string` (texto alternativo, obrigatório).
- Gera SVG com `qrcode` (`toString(value, { type: 'svg', errorCorrectionLevel: 'M', margin: 0 })`), sanitizado como SVG de texto (sem `v-html` de entrada do usuário: o valor vem da feature).
- Na etiqueta, o QR ocupa cerca de 18 mm; o link da decisão 79 cabe em nível M.

### 6.2. `BaseLabel`

- Props da §3 e `scale?: number` (1 = 60×40 mm reais; a prévia usa escala ampliada).
- Medidas em `mm` no CSS, para a impressão sair no tamanho certo; fontes do sistema; preto no branco (impressora térmica).
- `title` em uma linha com corte por reticências; `expiryLine` em caixa com borda de 0,4 mm.

### 6.3. `useLabelPrint`

```ts
export interface PrintableLabel extends BaseLabelProps { key: string }

export function useLabelPrint(): {
  print(labels: PrintableLabel[]): Promise<void> // renders a print-only container, calls window.print(), cleans up
  printing: Readonly<Ref<boolean>>
}
```

- Monta um contêiner só de impressão com uma `BaseLabel` por página (`break-after: page`), espera as fontes e os QR, chama `window.print()` e remove o contêiner no `afterprint`.
- `print.css`: `@page { size: 60mm 40mm; margin: 0 }` e esconde o resto do app na impressão.
- Não sabe se a impressora imprimiu: quem chama registra o pedido antes (Inventory 19, decisão 77).

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | `BaseLabel` é genérica (linhas como props): `shared/` não conhece lote, e a etiqueta pode servir a outros documentos depois. |
| D2 | Impressão por `window.print()` com `@page` de 60×40 mm; o usuário escolhe a impressora no diálogo do navegador (decisão 76). |
| D3 | `shared/composables/` nasce nesta spec; a regra de arquitetura ganha a pasta. |

## 8. Ajustes em outras specs

Nenhum. A regra `frontend-architecture` §1 ganha `shared/composables/`.

## 9. Critérios de aceite

- [x] `qrcode` instalado com a confirmação do usuário.
- [x] `BaseLabel` reproduz o `537-2` com vírgula decimal e o texto do modo.
- [x] `useLabelPrint` imprime N etiquetas, uma por página; a impressão para PDF no Chromium sai em 60×40 mm.
- [x] Stories sem violações do axe.
- [ ] Impressora térmica real: **não verificado no container**; teste do usuário (decisão 87).

## 10. Casos de teste

**`BaseQrCode.test.ts`**
1. Gera um SVG para o valor; muda quando o valor muda.
2. Tem o texto alternativo.

**`BaseLabel.test.ts`**
3. Mostra todas as linhas da §3.
4. Validade em destaque (caixa).
5. Título longo corta com reticências.
6. `scale` muda o tamanho sem mudar as proporções.

**`useLabelPrint.test.ts`**
7. Monta uma página por etiqueta e chama `window.print` uma vez.
8. Remove o contêiner depois do `afterprint`.
9. `printing` verdadeiro durante a impressão.
10. Lista vazia não chama `window.print`.
