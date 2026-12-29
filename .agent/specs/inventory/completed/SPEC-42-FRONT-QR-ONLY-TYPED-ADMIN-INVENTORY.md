# Inventory 42 — Leitor só QR pela câmera; código digitado só para o admin (tela)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07), com pendências (Revisão 1) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 41 (diálogo de leitura do app já sem quantidade) |
| Bloqueia     | Operational 13, Stock-Count 32 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisão 165 (Revisão 7; P10C e 19C); [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.7 (26) e §5.3; frames A02, A04, B02, D08, D09, E07b e E10b em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md); UI-08 (`BaseQrScanner`); resposta do usuário de 2026-12-06: Q8A (aplicada) |

> **Revisão 1 (2026-12-07) — guarda no servidor (decisão 168, opção A):** o usuário confirmou na sessão a guarda no backend. Ela vale só para o código digitado do estoquista: `GET /inventory/labels/by-code` com `code` e o `POST /stock-count/executions/{id}/labels` com `code` respondem 403 `FORBIDDEN_ROLE`, antes da checagem de responsável. A leitura pela câmera (`lot_id` e porção) não muda. Nenhuma outra rota, migração ou contrato novo. O cozinheiro segue com o `GET` como hoje (a 168 diz "só o admin", mas a guarda pedida foi só para o estoquista; ver o ponto aberto abaixo).
>
> **Pontos abertos desta revisão (não resolvidos aqui):**
> - **Caminho de digitar no app:** a aba "Digitar código" do app acha o lote por `GET /inventory/lots/by-code` e lê a porção por `GET /inventory/labels/by-code` com `lot_id` e número. A guarda do `labels/by-code` só pega o `code`, então o estoquista ainda consegue digitar pelo app. Fechar esse caminho pede guarda também em `lots/by-code` (fora da 168 como está escrita) ou tirar o código da rota de lote do app.
> - **Cozinheiro no `labels/by-code` com `code`:** continua permitido, como já era. A 168 diz "só o admin", mas a premissa de que o cozinheiro já estava fora dessa rota não confere: hoje ele lê por código. Os testes antigos de leitura por código do cozinheiro dependem disso.
> - **Aparelho não alterado:** o `DeviceLabelReadingDialog.vue` e a pasta `device/` ficam para a Operational 13, por instrução do coordenador. A aba "Digitar código" ainda aparece no aparelho até lá (§2, §10.1, critério 1 e teste 01 não cumpridos).
> - **Câmera negada (§11, teste 04):** a mensagem de §11 não entrou. O `BaseQrScanner` escreve o próprio texto de câmera bloqueada e sem câmera, e este diz "ou use Digitar código", que o estoquista não tem. A spec mantém o `BaseQrScanner` sem mudança (§2). Precisa de decisão: mudar o componente compartilhado (texto por prop) ou aceitar o texto atual.
> - **Aviso de QR danificado (D3):** entrou o texto de §11 ("Não conseguiu ler? Peça ao admin para ler esta etiqueta pelo código."). O frame E07n traz outro texto ("QR danificado ou ilegível? Chame o administrador para ler a etiqueta."). Mantido o texto da §11, como pediu o usuário.
> - **Frames:** conferidos em §4.


> **Revisão 2 (2026-12-07) — brecha aceita pelo usuário:** a decisão 168 vale para `GET /inventory/labels/by-code` com `code` e para o `POST` da contagem com `code`. A rota `GET /inventory/lots/by-code` continua aberta ao estoquista, porque atende também a leitura pela câmera e o servidor não distingue a digitada (D2). Divergência aceita pelo usuário em 2026-12-07; fica para uma spec futura se o usuário quiser fechar. Nenhuma mudança de código nesta revisão.

> **Revisão 3 (2026-12-07) — decisão 168 aplicada no servidor como está escrita: o código digitado é só do admin.** O usuário decidiu aplicar o controle de acesso. Muda o que as Revisões 1 e 2 deixaram aberto (elas ficam como estão):
> - `GET /inventory/labels/by-code` com `code`: **só o admin**. Estoquista e cozinheiro recebem 403 `FORBIDDEN_ROLE`, sem dado da etiqueta. A guarda saiu do `services/label_uses.py` (onde só barrava o estoquista) para o router, para não pegar a rota espelho do aparelho (`GET /operational/inventory/labels`), que usa o mesmo serviço. A leitura por `lot_id` e porção segue aberta a todos os papéis.
> - `GET /inventory/lots/by-code`: **só o admin** (`AdminContext`). Fecha o caminho de digitar no app (ponto aberto da Revisão 1) e a brecha aceita na Revisão 2. A resposta do admin não muda.
> - `POST /stock-count/executions/{id}/labels` com `code`: sem mudança. Só admin e estoquista chegam nele (`StockCountMemberContext`) e o estoquista já recebe 403, então a regra já vale.
> - Frontend: o app e a contagem já mostravam a aba só para o admin (Revisão 1). O **aparelho** perdeu a aba "Digitar código" (a Operational 13 não a tinha removido): `DeviceLabelReadingDialog` lê só pela câmera; saíram `lookup` e `findLot` do `useDeviceLabelReading`, a prop `mode` do `DeviceReadList` e as props `device` e `included` do `LabelCodeLookup`, que só o aparelho usava.
> - **Pontos abertos da Revisão 1:** "Caminho de digitar no app" **fechado**; "Cozinheiro no `labels/by-code` com `code`" **fechado** (agora 403); "Aparelho não alterado" **fechado** (aba removida; critério 1 e teste 01 cumpridos). **Seguem abertos:** o texto de câmera negada ou ausente (o `BaseQrScanner` ainda manda "usar Digitar código", inclusive no aparelho); o aviso de QR danificado (D3); e a rota espelho do aparelho `GET /operational/inventory/lots/by-code` (e o `code` em `GET /operational/inventory/labels`), que continua respondendo ao código digitado para o aparelho. O aparelho nunca é admin, então a 168 literal pediria fechá-las; ficou fora do pedido (outra rota, outro módulo) e sem nenhum chamador no frontend depois desta revisão, salvo `readByLabel`, que não tem quem o chame hoje.
> - Testes antigos alterados (backend): `test_label_lookup_api.py` (casos 25, 26, 27, 28 e 30: o cozinheiro por código passou a ser o admin por código, ou o cozinheiro por QR onde o caso mede o que o cozinheiro vê; o teste do estoquista virou o de estoquista e cozinheiro, mais o de `lots/by-code`) e `test_operational_device_read.py` (caso 2: o `lots/by-code` saiu da lista que compara o app com o aparelho, porque o app agora recusa o cozinheiro; a rota do aparelho tem asserção própria). Frontend: o teste F7 do `DeviceLabelReadingDialog` (modo digitado) foi trocado por "só a câmera".

> **Revisão 4 (2026-12-07) — a guarda da decisão 168 no aparelho.** O usuário confirmou na sessão aplicar a guarda também nas rotas do aparelho que a Revisão 3 deixou abertas:
> - `GET /operational/inventory/lots/by-code`: **sempre 403** `FORBIDDEN_ROLE`. A rota é só de código digitado, e o aparelho tem o perfil de cozinheiro (`DeviceReadContext.role`), nunca o de admin.
> - `GET /operational/inventory/labels` com `code`: 403 `FORBIDDEN_ROLE`, sem dado da etiqueta. Com `lot_id` e porção (o QR), segue 200.
> - A regra é a mesma das duas rotas do app (`role != admin`, no router, erro `typed_code_admin_only` no `operational/errors.py`, porque o módulo só entra no `inventory` pelo `public.py`). O admin não chega a estas rotas: elas só aceitam o cookie do aparelho, e o token de usuário do app volta 401 (decisão 52). Por isso "admin 200" não existe aqui; o teste confere os três papéis em 401 e o aparelho em 403.
> - Nenhuma tela do aparelho depende de digitar código: a aba saiu na Revisão 3 e o único chamador de `GET /operational/inventory/lots/by-code` no frontend é `readByLabel` (`useDeviceLabelReading`, `deviceInventoryService.getLotByCode`), que nenhuma tela chama (nenhum `request` com `lotCode` é montado). Ele passaria a receber 403. Fica como código morto a remover numa limpeza futura; o frontend não mudou nesta revisão.
> - **Pontos abertos:** o texto de câmera do `BaseQrScanner` segue aberto (fora do pedido). O ponto "rota espelho do aparelho" da Revisão 3 está **fechado**.
> - Testes antigos alterados (backend): `test_operational_labels.py` (caso 08: a leitura por código do aparelho saiu; fica a por QR) e `test_operational_device_read.py` (caso 2: o `lots/by-code` do aparelho passou de 200 para 403). Novo: `test_typed_code_is_the_admins_on_the_device`.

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

**Conferido em 2026-12-07 (leitura, sem edição no Figma).** O desenho não bate com a spec em vários pontos:
- **A02 (aparelho, etapa 1):** tem a aba "Digitar código". A spec diz que não tem. Desenho com a aba a mais.
- **B02 (estados do aparelho):** textos "Câmera bloqueada" e "Aparelho sem câmera" mandam usar "Digitar código", que não deveria existir no aparelho. Desenho com texto a mais.
- **D08 e D09 (app):** mostram a aba, sem versão de estoquista. A spec diz "só admin". Não dá para confirmar a regra pelo desenho.
- **E07b (contagem, desktop) e E10b (celular):** mostram a aba para todos. A spec cita o E07b como "só admin". Desenho sem a regra.
- **E07n (estoquista, só câmera, `1883:8283`) e E07n-admin (`1883:8373`):** o E07n não tem aba e traz o aviso de QR danificado (texto diferente da §11, ver Revisão 1). O E07n-admin tem a aba. Bate com a D1 e com §10.1.
- **E10n (celular do estoquista, `1883:8450`):** não conferido nesta sessão.

Textos propostos em §10.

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
| D2 | Restrição de tela, mais a guarda do servidor da decisão 168 (opção A, Revisão 1) | A guarda recusa só o `code` do estoquista (403 `FORBIDDEN_ROLE`) nas duas rotas da 168. Não cria campo novo no contrato nem muda a leitura pela câmera; a guarda não cobre o caminho de lote do app (Revisão 1) |

## 14. Ajustes em outras specs

- **Inventory 32**, **Stock-Count 19** e **Operational 10** (concluídas): nota de revisão "'Digitar código' só para o admin; no aparelho, só a câmera (Inventory 42; decisão 165)".

## 15. Critérios de aceite

- [ ] No aparelho não há "Digitar código". **Não cumprido:** `device/` fica para a Operational 13 (Revisão 1).
- [x] No app e na contagem, só o admin vê "Digitar código". Estoquista: sem a aba nos dois diálogos (Revisão 1: o caminho de lote do app segue aberto).
- [ ] Sem câmera, cozinheiro e estoquista veem a mensagem de §11. **Não cumprido:** o texto de câmera é do `BaseQrScanner` (Revisão 1).
- [x] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` verdes. **Feito em 2026-12-07:** lint e `vue-tsc` sem erro; testes do frontend com 2535 passando e 0 falhando nas linhas do reporter, mas o resumo do vitest não saiu (o processo travou na finalização, nas três tentativas de rodar a suíte; a execução de cada arquivo tocado passa). O backend passou inteiro: 2769 testes.

## 16. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `DeviceLabelReadingDialog.test.ts` | Abrir | Só a câmera; sem seletor. **Não feito:** aparelho fica para a Operational 13 |
| 02 | `LabelReadingDialog.test.ts` | Admin; estoquista | Com "Digitar código"; sem. **Feito** (`LabelReadingDialog.test.ts`, bloco "who types the code") |
| 03 | `CountLabelReadingDialog.test.ts` | Admin; estoquista | Com "Digitar código"; sem. **Feito** |
| 04 | `LabelReadingDialog.test.ts` | Estoquista com câmera negada | Mensagem de §11. **Não feito:** texto de câmera é do `BaseQrScanner` (Revisão 1) |
| 05 | `CountLabelReadingDialog.test.ts` | Admin digita o código | Mesma chamada de hoje. **Feito:** o teste "reads by the typed code" já existia e roda com sessão de admin |
| 06 | `CountLabelReadingDialog.test.ts` | Estoquista abre "Não conseguiu ler?" | Mensagem de D3, sem campo de código. **Feito** (o texto aparece sob o scanner, sem campo) |
