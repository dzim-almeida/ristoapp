# Production 19 — Produção no modo dispositivo

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Operational 03, 04, 05, 08; UI 11, UI 12; NAV-02; Production 18 |
| Bloqueia     | — |
| Referência   | [acordo do `operational`](../../docs/operational/ACORDO.md) decisões 12, 13, 22, 24, 25, 35, 40 a 47, 50, 53; previews `svg/01` a `svg/14`, `svg/24` a `svg/27`; série do `operational` ([roteiro](../operational/ROTEIRO-IMPLEMENTACAO.md)) |

## 1. Objetivo

Levar as telas de produção ao aparelho, dentro de `features/production`, reaproveitando as views, tabelas e formulários do app. As leituras e gravações vão para as rotas `/api/v1/operational/...`, pelo cliente do aparelho. As ações ganham a etapa de identificação:
- nome declarado na abertura, na separação, na devolução e na reimpressão;
- nome e PIN na conclusão, no cancelamento, no descarte e na perda de vencidos.

## 2. Escopo

**Dentro do escopo**
- `productionDeviceRoutes`: produções, detalhe da OP, nova produção, lotes e validade, detalhe do lote e separação, com `meta.device`, `public` e `meta.nav` (Produções).
- Serviço da produção no modo dispositivo: as mesmas funções, apontando para as rotas da Operational 03 a 05 pelo cliente de `shared/api/device`. A view escolhe o serviço pelo `meta.device` da rota (`useProductionApi`).
- `OperatorStep`: etapa de identificação que busca `GET /operators` (Operational 03), congela a ordem com o diálogo aberto, usa `OperatorStrip`, `OperatorGrid`, `PinInput` e `PinPad` (UI 11 e 12) e traduz os erros de PIN em estados de tela.
- `DeviceActionDialog`: diálogo de duas etapas (formulário da Production 18 + `OperatorStep`), com o indicador de etapas em barras.
- Menus "⋯" com cadeado nas ações protegidas.

**Fora do escopo**
- O app web: continua sem seletor e sem PIN (decisão 52).
- Fichas no aparelho: Tech-spec 16.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/production/route.ts` | alterar | `productionDeviceRoutes` |
| `frontend/src/features/production/device/service.ts` | criar | Chamadas às rotas `/api/v1/operational/...`, incluindo `GET /operators` |
| `frontend/src/features/production/composables/useProductionApi.ts` | criar | Escolhe o serviço do app ou do aparelho pela rota |
| `frontend/src/features/production/components/OperatorStep.vue` | criar | Identificação com e sem PIN |
| `frontend/src/features/production/components/DeviceActionDialog.vue` | criar | Diálogo de duas etapas |
| `frontend/src/features/production/composables/usePinErrors.ts` | criar | `INVALID_PIN`, `OPERATOR_BLOCKED` e `DEVICE_BLOCKED` com contagem por `locked_until` |
| `frontend/src/features/production/views/*.vue` e `components/*` (menus, Nova Produção, separação) | alterar | Usar `useProductionApi`; mostrar identificação e cadeados só no modo dispositivo |
| Testes dos arquivos acima | criar ou alterar | |

## 4. Contrato consumido

Leituras da Operational 03; gravações declaradas da Operational 04; ações protegidas da Operational 05; erros de PIN da Operational 02.

## 6. Especificação técnica

**Identificação (decisões 44, 45, 47 e 50):**
- A faixa mostra os três primeiros da ordem LIFO. "Outros" abre a grade no mesmo diálogo.
- Na conclusão e no cancelamento, quem abriu a OP vem marcado e entra na faixa mesmo fora dos três.
- No modo protegido, o quarto dígito envia a ação. O PIN errado limpa os dígitos e mostra as tentativas restantes. O cozinheiro bloqueado aparece apagado, com a contagem. O dispositivo bloqueado esconde nomes e teclado.
- Lista vazia: "Nenhum cozinheiro com PIN. Cada cozinheiro define o PIN em Minha conta › Meu PIN." (tela 27).

**Gravações declaradas:**
- A Nova Produção tem o cartão "Responsável", e o botão de confirmar fica desativado sem nome.
- Na separação, o nome é escolhido ao abrir o diálogo e vale para todas as leituras dele (tela 25). Ao fechar, é esquecido.
- A devolução e a reimpressão seguem o mesmo padrão.

**Ações protegidas:** conclusão (com modo de conservação), cancelamento dos dois tipos ("Registrar perda" para perda), descarte de lote e perda de vencidos, um lote por vez (decisão 53). Erro de PIN mantém o diálogo; erro de estado fecha e atualiza a lista.

**Modo do app:** sem `meta.device`, nada disso aparece. Os testes atuais das views continuam passando.

## 9. Critérios de aceite

- [ ] Produções, detalhe da OP, lotes, separação e Nova Produção funcionam no aparelho pelas rotas `/api/v1/operational/...`.
- [ ] Abertura, separação, devolução e reimpressão pedem só o nome; conclusão, cancelamento, descarte e perda de vencidos pedem nome e PIN.
- [ ] Os estados de PIN e a lista vazia aparecem como nas telas 12 a 14 e 27.
- [ ] No app, as mesmas views não mostram identificação nem cadeado.
- [ ] Verificação no navegador (skill `verify`) nos quatro tamanhos de referência.

## 10. Casos de teste

1. `useProductionApi` escolhe o serviço do aparelho com `meta.device`.
2. Nova Produção sem nome não envia; com nome envia `operator_id`.
3. Separação: duas leituras no mesmo diálogo com o mesmo `operator_id`.
4. Conclusão: quem abriu vem marcado; o quarto dígito envia `operator_id` e `pin`.
5. `INVALID_PIN` limpa o PIN e mostra as tentativas restantes.
6. `OPERATOR_BLOCKED` desativa o teclado até trocar de nome.
7. `DEVICE_BLOCKED` esconde nomes e teclado.
8. Lista vazia mostra a orientação do Meu PIN.
9. OP já encerrada fecha o diálogo e atualiza a lista.
10. Menu "⋯" com cadeado só nas ações protegidas.
11. No app, a view de produções não renderiza `OperatorStep`.
