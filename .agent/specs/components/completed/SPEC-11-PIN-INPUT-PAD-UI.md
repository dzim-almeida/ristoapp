# UI 11 — Entrada de PIN: campo e teclado na tela

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Frontend (`shared/components`, `shared/composables`, Storybook) |
| Dependências | UI-01 |
| Bloqueia     | Operational 07, Production 19 |
| Referência   | [acordo do `operational`](../../../docs/operational/ACORDO.md) decisões 16, 36, 45; Figma "PIN Usuário" ([LINKS](../../../docs/operational/figma/LINKS.md)); previews `svg/03`, `svg/21`; série do `operational` ([roteiro](../../operational/ROTEIRO-IMPLEMENTACAO.md)) |

**Revisão 1 (2026-11-13, implementação):**

- **Fonte visual:** plano B da skill `design` (Figma MCP sem autorização na sessão): `docs/operational/figma/PIN Usuário (Light).svg`. Casas de 18 px com borda de 2 px (`border-strong` sobre `surface-subtle`), cheias com `text`; teclas de 3 colunas, raio 12 px, `surface-muted` com borda `border`, 64 px de altura no celular e 76 px a partir de `sm` (o SVG tem 75 px).
- **`PinInput`:** o campo real (`type="password"`) fica sobre as casas, invisível, e recebe foco, teclado físico e colagem. A prop `onScreenPad` usa `inputmode="none"` (o teclado do sistema não abre quando o `PinPad` digita). `complete` dispara quando o valor chega a 4 dígitos, digitado ou vindo do teclado na tela. Expõe `focus()`.
- **`PinPad`:** a última linha é "Limpar", "0" e "Apagar" (ícone `Delete`).
- Fora da lista: `shared/components/index.test.ts` (contagem do barril e props obrigatórias).
- Verificação visual no Storybook em 390 × 844, 768 × 1024 e 1280 × 800, sem rolagem horizontal (1440 × 900 tem a mesma largura útil do 1280 nas stories centralizadas).

## 1. Objetivo

Componentes base de entrada de PIN de 4 dígitos ("Meu PIN", Operational 07; identificação do aparelho, Production 19): `PinInput` (quatro casas mascaradas, teclado físico); `PinPad` (teclado numérico na tela, só em toque); `useTouchInput` (detecta toque com `(pointer: coarse)`).

## 2. Escopo

**Dentro:**
- `PinInput`: `v-model` de até 4 dígitos, casas com ponto quando preenchidas, `inputmode="numeric"`, `autocomplete="off"`, só aceita dígitos, estados `error` e `disabled`, evento `complete` no quarto dígito.
- `PinPad`: teclas 0–9, "Limpar" e apagar; emite `digit`, `clear` e `backspace`; estado `disabled`.
- `useTouchInput`: `matchMedia('(pointer: coarse)')`, reativo a mudanças. Histórias no Storybook.

**Fora:** regras de PIN, chamadas de API e mensagens de erro de negócio.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/PinInput/PinInput.vue` (+ `.stories.ts`, `.test.ts`) | criar | Campo |
| `frontend/src/shared/components/PinPad/PinPad.vue` (+ `.stories.ts`, `.test.ts`) | criar | Teclado |
| `frontend/src/shared/composables/useTouchInput.ts` (+ `.test.ts`) | criar | Detecção de toque |
| `frontend/src/shared/components/index.ts` | alterar | Exportar |

## 6. Especificação técnica

- Só props e eventos: sem API nem store (`shared/` não importa de `features/`).
- O teclado na tela só aparece em toque; no computador o PIN é digitado no teclado físico (premissa 3 da série).
- A11y: o `PinInput` tem rótulo acessível e anuncia "dígito N de 4"; as teclas do `PinPad` são botões com nome ("Apagar", "Limpar"). Tokens do `style.css`, alvos de toque de no mínimo 44 px.

## 9. Critérios de aceite

- [x] `PinInput` aceita só dígitos, mascara e emite `complete` no quarto.
- [x] `PinPad` emite os eventos e respeita `disabled`.
- [x] `useTouchInput` reage à troca da mídia.
- [x] Histórias para os estados vazio, parcial, erro e desativado.
- [x] Verificação visual em 390 × 844, 768 × 1024, 1280 × 800 e 1440 × 900.

## 10. Casos de teste

1. Letra digitada no `PinInput` é ignorada.
2. Quarto dígito emite `complete` com o valor.
3. `PinPad` emite `digit`, `clear` e `backspace`.
4. `disabled` bloqueia os dois.
5. `useTouchInput` muda de `false` para `true` quando a mídia muda.
