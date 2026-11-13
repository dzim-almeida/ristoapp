# UI 11 — Entrada de PIN: campo e teclado na tela

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (`shared/components`, `shared/composables`, Storybook) |
| Dependências | UI-01 |
| Bloqueia     | Operational 07, Production 19 |
| Referência   | [acordo do `operational`](../../docs/operational/ACORDO.md) decisões 16, 36, 45; Figma "PIN Usuário" ([LINKS](../../docs/operational/figma/LINKS.md)); previews `svg/03`, `svg/21`; série do `operational` ([roteiro](../operational/ROTEIRO-IMPLEMENTACAO.md)) |

## 1. Objetivo

Criar os componentes base de entrada de PIN de 4 dígitos, usados no "Meu PIN" (Operational 07) e na identificação do aparelho (Production 19):
- `PinInput`: quatro casas mascaradas, com teclado físico;
- `PinPad`: teclado numérico na tela, só em toque;
- `useTouchInput`: detecta toque com `(pointer: coarse)`.

## 2. Escopo

**Dentro do escopo**
- `PinInput`: `v-model` de até 4 dígitos, casas com ponto quando preenchidas, `inputmode="numeric"`, `autocomplete="off"`, só aceita dígitos, estados `error` e `disabled`, evento `complete` no quarto dígito.
- `PinPad`: teclas 0–9, "Limpar" e apagar; emite `digit`, `clear` e `backspace`; estado `disabled`.
- `useTouchInput`: `matchMedia('(pointer: coarse)')`, reativo a mudanças.
- Histórias no Storybook.

**Fora do escopo**
- Regras de PIN, chamadas de API e mensagens de erro de negócio.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/PinInput/PinInput.vue` (+ `.stories.ts`, `.test.ts`) | criar | Campo |
| `frontend/src/shared/components/PinPad/PinPad.vue` (+ `.stories.ts`, `.test.ts`) | criar | Teclado |
| `frontend/src/shared/composables/useTouchInput.ts` (+ `.test.ts`) | criar | Detecção de toque |
| `frontend/src/shared/components/index.ts` | alterar | Exportar |

## 6. Especificação técnica

- Os componentes não chamam API nem store, só props e eventos (`shared/` não importa de `features/`).
- O teclado na tela só aparece em toque. No computador, o PIN é digitado no teclado físico, sem teclado na tela (premissa 3 da série).
- Acessibilidade: o `PinInput` tem um rótulo acessível e anuncia "dígito N de 4", e as teclas do `PinPad` são botões com nome ("Apagar", "Limpar").
- Tokens do `style.css`, alvos de toque de no mínimo 44 px.

## 9. Critérios de aceite

- [ ] `PinInput` aceita só dígitos, mascara e emite `complete` no quarto.
- [ ] `PinPad` emite os eventos e respeita `disabled`.
- [ ] `useTouchInput` reage à troca da mídia.
- [ ] Histórias para os estados vazio, parcial, erro e desativado.
- [ ] Verificação visual em 390 × 844, 768 × 1024, 1280 × 800 e 1440 × 900.

## 10. Casos de teste

1. Letra digitada no `PinInput` é ignorada.
2. Quarto dígito emite `complete` com o valor.
3. `PinPad` emite `digit`, `clear` e `backspace`.
4. `disabled` bloqueia os dois.
5. `useTouchInput` muda de `false` para `true` quando a mídia muda.
