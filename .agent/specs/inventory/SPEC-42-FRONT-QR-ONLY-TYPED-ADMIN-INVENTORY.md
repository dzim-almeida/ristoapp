# Inventory 42 — Leitor só QR pela câmera; código digitado só para o admin (tela)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (aguarda a rodada de design da série ADR-003) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 41 (diálogo de leitura do app já sem quantidade) |
| Bloqueia     | Operational 13, Stock-Count 32 |
| Referência   | [Acordo](../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisão 165 (Revisão 7; P10C e 19C); [ADR-003](../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.7 (26) e §5.3; frames A02, A04, B02, D08, D09, E07b e E10b em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md); UI-08 (`BaseQrScanner`); resposta do usuário de 2026-12-06: Q8A (aplicada) |

## 1. Objetivo

O leitor fica **só QR** (já é: `qr-decoder.ts`, linhas 33 e 59, com `formats: ['qr_code']`). Muda quem pode **digitar o código**: **só o admin** (165). O cozinheiro, no aparelho, lê pela câmera; o estoquista, no app e na contagem, também. Código de barras fica para depois, com configuração (19C).

## 2. Escopo

**Dentro do escopo**
- Os três diálogos de leitura: `LabelReadingDialog` (app), `DeviceLabelReadingDialog` (aparelho) e `CountLabelReadingDialog` (contagem). A aba "Digitar código" só aparece para o admin; no aparelho, nunca.
- Mensagem quando a câmera não está disponível, para quem não pode digitar (§10.1).

**Fora do escopo**
- `BaseQrScanner` e `qr-decoder.ts`: sem mudança (já só QR).
- Código de barras e a configuração QR ou barras: série futura.
- O servidor: a leitura digitada e a lida pela câmera chegam iguais (`lot_id` e porção, ou `code`); não há como o servidor distinguir (D2).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/inventory/components/LabelReadingDialog.vue` | alterar | Aba "Digitar código" só para admin (hoje linha 35, para todos) |
| `frontend/src/features/inventory/device/DeviceLabelReadingDialog.vue` | alterar | Sai a aba "Digitar código" (hoje linha 64) |
| `frontend/src/features/stock-count/components/CountLabelReadingDialog.vue` | alterar | Aba só para admin (hoje linha 30) |
| `frontend/src/features/inventory/components/LabelCodeLookup.vue` | alterar | Só montado quando a aba existe |
| Testes dos três diálogos | alterar | §16 |

Os três leem o papel pela store da sessão (`features/auth/store.ts`), como a regra 3 do frontend permite.

## 4. Inventário do Figma

**Pendente.** A rodada de design confirma o A02 e o B02 sem "Digitar código", e o D08, o D09 e o E07b com a aba só para o admin. O A04 (digitar no aparelho) sai. Textos propostos em §10.

## 5. Estrutura de arquivos

```
frontend/src/features/
├── inventory/components/LabelReadingDialog.vue         alterar
├── inventory/components/LabelCodeLookup.vue            alterar
├── inventory/device/DeviceLabelReadingDialog.vue       alterar
└── stock-count/components/CountLabelReadingDialog.vue  alterar
```

## 6. Rota e navegação

Sem mudança.

## 7. Contrato consumido

Sem mudança: `GET /inventory/labels/by-code` (`code` ou `lot_id` e porção) e as rotas de leitura de hoje.

## 8. Schemas

Sem mudança.

## 9. Dados

Sem mudança: as mesmas consultas de leitura e de etiqueta por código.

## 10. Componentes

### 10.1. Seletor de modo

`modes` passa a ser calculado: `{ value: 'camera', ... }` para todos e `{ value: 'code', ... }` só quando o papel da sessão (store de `auth`, o mesmo campo que os guardas de rota leem) é `admin` e a tela não é do aparelho. Com um modo só, o seletor não aparece. Sem câmera e sem o modo de código, a mensagem de §11.

## 11. Ações e erros

| Situação | Mensagem na tela (proposta) |
|----------|-----------------------------|
| Câmera negada ou ausente, cozinheiro ou estoquista | "A câmera não está disponível. Libere a câmera neste aparelho para ler as etiquetas." |
| Câmera negada ou ausente, admin | A de hoje, com a aba "Digitar código" |
| Etiqueta com QR danificado, cozinheiro ou estoquista (contagem e app) | "Não conseguiu ler? Peça ao admin para ler esta etiqueta pelo código." (D3) |

## 12. Especificação técnica

- **Modos:** câmera para todos; "Digitar código" só quando o papel da sessão é `admin` e a rota não é do aparelho (`meta.device`).
- **Um modo só:** o `BaseSegmentedControl` do seletor não é montado.
- **Sem câmera e sem código:** o diálogo mostra a mensagem da tabela de ações e erros e nenhum campo.

## 13. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O estoquista também lê só pela câmera, no app e na contagem | Resposta Q8A do usuário (2026-12-06): o estoquista lê como o cozinheiro; o código digitado fica só com o admin (165) |
| D3 | Etiqueta com QR danificado: quem resolve é o admin | Consequência da Q8A: o estoquista não digita. Na contagem, antes do envio, o admin assume a contagem (medir exige ser o responsável efetivo, `access.require_responsible`, decisão 12) e lê a etiqueta pelo código; depois do envio, a etiqueta que ninguém leu aparece como não lida e o admin a classifica na validação (Q4C; Stock-Count 31 D7) |
| D2 | A restrição é só de tela | O corpo da leitura é o mesmo pelos dois modos; separar no servidor pediria campo novo no contrato, que a 165 não pede |

## 14. Ajustes em outras specs

- **Inventory 32**, **Stock-Count 19** e **Operational 10** (concluídas): nota de revisão "'Digitar código' só para o admin; no aparelho, só a câmera (Inventory 42; decisão 165)".

## 15. Critérios de aceite

- [ ] No aparelho não há "Digitar código".
- [ ] No app e na contagem, só o admin vê "Digitar código".
- [ ] Sem câmera, cozinheiro e estoquista veem a mensagem de §11.
- [ ] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` verdes.

## 16. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `DeviceLabelReadingDialog.test.ts` | Abrir | Só a câmera; sem seletor |
| 02 | `LabelReadingDialog.test.ts` | Admin; estoquista | Com "Digitar código"; sem |
| 03 | `CountLabelReadingDialog.test.ts` | Admin; estoquista | Com "Digitar código"; sem |
| 04 | `LabelReadingDialog.test.ts` | Estoquista com câmera negada | Mensagem de §11 |
| 05 | `CountLabelReadingDialog.test.ts` | Admin digita o código | Mesma chamada de hoje |
| 06 | `CountLabelReadingDialog.test.ts` | Estoquista abre "Não conseguiu ler?" | Mensagem de D3, sem campo de código |
