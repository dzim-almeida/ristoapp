# UI 08 — Leitor de QR Code e campo de código do lote

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-06) |
| Camada       | Frontend (Vue 3 + TypeScript + Tailwind 4) |
| Dependências | UI-01 (`BaseInput`, `BaseField`, tokens), UI-04 (`BaseDialog`) |
| Bloqueia     | Production 09, Production 10, Transactions 14 |
| Referência   | [Acordo da parte 3](../../../docs/production/ACORDO-LOTES.md) decisões 60, 65, 78, 79, V1; [roteiro](../../production/ROTEIRO-IMPLEMENTACAO-PARTE-3.md) passo 8; previews `Separar Insumo - Ler QR Code (Light).svg` e `Separar Insumo - Digitar Código (Light).svg` |

**Revisão 1 (2026-11-06, implementação):**

- **Biblioteca (§6.1):** `qr-scanner` reprovada (última publicação em 2022, fora dos 24 meses). Escolhida `barcode-detector@3.2.3` (MIT, publicada em 2026-10), com o `zxing-wasm@3.1.6` dela; o `.wasm` sai do próprio app (`zxing-wasm/reader/zxing_reader.wasm?url`; nenhum pedido a CDN no Storybook). Instalada com a confirmação do usuário. O detector nativo é usado quando o navegador lê `qr_code`; o ponyfill só carrega quando falta (import dinâmico).
- **D2:** a janela de 2 s conta desde a **última vez que o QR foi visto**, não desde a emissão (com a etiqueta parada na frente da câmera a leitura não se repete a cada 2 s; afastar por 2 s libera uma nova).
- **`BaseLotCodeInput`:** slot `append` para o botão da feature ("Buscar") na mesma linha, prop `error` (mensagem da feature, ex.: "lote não encontrado") e `disabled`. Enter sem número não emite. O prefixo tem nome acessível próprio ("Prefixo do código"); o rótulo do campo aponta para o número.
- **Estados:** `idle` além dos cinco da §6.2 (câmera desligada); falha ao carregar o leitor cai em `unavailable`.
- **Arquivos fora da lista:** nenhum de produção; `shared/components/index.test.ts` passou a contar 43 componentes.

---

## 1. Objetivo

Dois componentes base (Separação, OP e Saída com lote): **`BaseQrScanner`** (câmera com leitura contínua de QR Code, emite o texto lido e mostra o estado) e **`BaseLotCodeInput`** (campo de código com prefixo do ano atual editável, `OP-2026-`, e número; decisão 60). E o utilitário puro `parseLotQr`, que lê o link da etiqueta (`…/l/{lot_id}?p=2&q=2L`, decisão 79).

## 2. Escopo

**Dentro:** `shared/components/BaseQrScanner/`, `shared/components/BaseLotCodeInput/`, `shared/utils/lot-qr.ts`; adaptador de leitura (detector nativo quando existir, biblioteca como alternativa; decisão 78).

**Fora:** o que fazer com o lote lido (features); gerar o QR da etiqueta (UI 09).

## 3. Inventário dos previews

- Área escura com moldura e "Aponte a câmera para o QR Code da etiqueta. A leitura é contínua.": `BaseQrScanner`.
- Campo `OP-2026-` (fundo cinza) + número + "Buscar": `BaseLotCodeInput` (o botão "Buscar" é da feature).
- Lista "Lidos agora": feature (Production 09).

## 4. Estrutura de arquivos

```
shared/components/BaseQrScanner/BaseQrScanner.vue · .test.ts · .stories.ts
shared/components/BaseQrScanner/qr-decoder.ts        # adapter: native BarcodeDetector or library
shared/components/BaseLotCodeInput/BaseLotCodeInput.vue · .test.ts · .stories.ts
shared/utils/lot-qr.ts · lot-qr.test.ts
shared/components/index.ts                            # exports
```

## 5. Contrato consumido

Nenhum endpoint. O texto lido é passado à feature.

## 6. Componentes

### 6.1. Verificação da biblioteca antes de implementar

Decisão 78: conferir versão, licença e manutenção antes de instalar (`AGENT.md` §6.2: só com a confirmação do usuário). Ordem, usar a primeira que passar (licença MIT, publicação no npm nos últimos 24 meses, funciona no Safari do iPad por teste descartável; a 2ª e a 3ª com os mesmos critérios): 1. `qr-scanner`; 2. `barcode-detector` (polyfill da API nativa com `zxing-wasm`, `.wasm` servido pelo próprio app); 3. `@zxing/browser`. Registrar escolha e versão na revisão (feito, Rev. 1). O resto do código fala só com `qr-decoder.ts`, então a troca não muda a interface.

### 6.2. `BaseQrScanner`

- Props: `active: boolean` (liga e desliga a câmera); `paused?: boolean`. Emite `decode(text: string)` a cada QR diferente do último (o mesmo pode ser lido de novo depois de 2 s; Rev. 1 D2).
- Estados: `requesting` ("Permitindo o uso da câmera…"); `scanning` (texto do preview); `denied` ("A câmera foi bloqueada. Libere nas configurações do navegador ou use Digitar código."); `unavailable` ("Este aparelho não tem câmera disponível. Use Digitar código."); `insecure` (fora de HTTPS: mesmo texto do `unavailable`); `idle` (Rev. 1).
- Para a câmera ao desmontar e quando `active` vira `false`; câmera traseira preferida (`facingMode: environment`).
- A11y: `role="region"` com `aria-label="Leitor de QR Code"`; texto de estado em `aria-live="polite"`.

### 6.3. `BaseLotCodeInput`

- `v-model:prefix` (padrão `OP-${ano atual}-`, pelo relógio do aparelho) e `v-model:number` (só dígitos, até 6). Emite `submit(code)` com `prefix + number` ao apertar Enter.
- O prefixo é editável: tocar nele seleciona o texto (lote de outro ano, ex.: congelado de dezembro usado em janeiro).
- `BaseField` com rótulo "Código do lote" e dica "O prefixo vem com o ano atual; edite para lotes de outro ano" (texto do preview). Slot `append`, `error`, `disabled` na Rev. 1.

### 6.4. `parseLotQr`

`LotQr`: `lotId: string` (UUID do caminho); `portionNumber: number | null` (`p`); `quantityLabel: string | null` (`q`, só exibição; o servidor nunca confia, decisão 65). `parseLotQr(text: string): LotQr | null` (`null` quando não é link de lote do RistoApp). Aceita qualquer origem (o link pode ter sido impresso em outro endereço do app); exige o caminho `/l/{uuid}`.

## 7. Decisões desta spec

- **D1** Adaptador próprio (`qr-decoder.ts`) para trocar a biblioteca sem mexer nas telas.
- **D2** O mesmo QR seguido não é emitido duas vezes em 2 s (o servidor recusa a segunda porção, V1).
- **D3** O prefixo é estado separado do número, para a tela manter o prefixo entre leituras.

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] Biblioteca escolhida pela §6.1 e instalada com a confirmação do usuário.
- [x] `BaseQrScanner` com os cinco estados e a câmera desligada ao sair.
- [x] `BaseLotCodeInput` com o prefixo do ano atual editável e Enter.
- [x] `parseLotQr` lê o link da decisão 79 e recusa o resto.
- [x] Stories sem violações do axe.
- [ ] Câmera real: **não verificado no container**; teste do usuário no tablet (decisão 87).

## 10. Casos de teste

**`BaseQrScanner.test.ts`** (câmera e detector simulados)
1. `active` pede a câmera traseira e entra em `scanning`.
2. Permissão negada → `denied` com o texto.
3. Sem `mediaDevices` → `unavailable`.
4. Fora de HTTPS → `insecure`.
5. Um QR lido emite `decode` uma vez; o mesmo em menos de 2 s não emite de novo.
6. `active = false` e desmontar param as faixas da câmera.

**`BaseLotCodeInput.test.ts`**
7. Prefixo padrão com o ano do relógio simulado.
8. Número aceita só dígitos, até 6.
9. Enter emite `submit` com o código completo.
10. Prefixo editado é mantido.

**`lot-qr.test.ts`**
11. Link com `p` e `q`: os três campos.
12. Link sem `p`: `portionNumber = null`.
13. Caminho sem UUID válido, outro caminho ou texto qualquer → `null`.
