# Production 19 — Produção no modo dispositivo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Operational 03, 04, 05, 08; UI 11, UI 12; NAV-02; Production 18 |
| Bloqueia     | — |
| Referência   | [acordo do `operational`](../../../docs/operational/ACORDO.md) decisões 12, 13, 22, 24, 25, 35, 40 a 47, 50, 53; previews `svg/01` a `svg/14`, `svg/24` a `svg/27`; série do `operational` ([roteiro](../../operational/ROTEIRO-IMPLEMENTACAO.md)) |

> **Revisão 1 (2026-12-07):** a conclusão no aparelho tem duas etapas (dados com o check das etiquetas lidas, e responsável e PIN); a perda pelo lote e o descarte vencido com justificativa usam o `DeviceActionDialog` com o PIN no fim (Production 23 §10.3 e §10.4). O "Declarar perda" do cabeçalho do aparelho sai (Production 23 §3).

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

- [x] Produções, detalhe da OP, lotes, separação e Nova Produção funcionam no aparelho pelas rotas `/api/v1/operational/...`.
- [x] Abertura, separação, devolução e reimpressão pedem só o nome; conclusão, cancelamento, descarte e perda de vencidos pedem nome e PIN.
- [x] Os estados de PIN e a lista vazia aparecem como nas telas 12 a 14 e 27.
- [x] No app, as mesmas views não mostram identificação nem cadeado.
- [x] Verificação no navegador (skill `verify`) nos quatro tamanhos de referência.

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

> **Revisão 1 (2026-11-13):** implementação.

> **Revisão 2 (2026-12-04) — Operational 10:** `OperatorStep`, `usePinErrors` e a lista de cozinheiros (`useOperators`, `operatorsService`) saíram para `shared/`, e a montagem da etiqueta (`labels.ts`) foi para `shared/utils/lot-label.ts`; "Lotes e Validade" virou item próprio do menu do aparelho, em `/dispositivo/lotes`, com os mesmos nomes de rota.
> - **Serviço:** `service.ts` virou a fábrica `createProductionService(client)`. As rotas do aparelho têm os mesmos caminhos sob `/api/v1/operational`, então `device/service.ts` é a fábrica com `deviceHttp`, mais `listOperators`. As gravações aceitam um `operator` opcional (`operator_id`, e `pin` nas protegidas), que o app nunca passa: as chamadas do app continuam com os mesmos argumentos.
> - **`useProductionApi`:** pela rota (`meta.device`), devolve o serviço, `key()` (as chaves do aparelho ganham o prefixo `device` e nunca se misturam com as do app) e `routeName()` (o mesmo nome com o prefixo `dispositivo-`; a ficha técnica vira `dispositivo-ficha`). Lê a rota com `inject(routeLocationKey, null)`, como na Tech-spec 16.
> - **Rotas:** `/dispositivo/producao` (visão geral, `nova`, `separacao`, `lotes`, `lotes/:lotId`, `:orderId`), com "Produções" na ordem 10 do menu do aparelho. Só "Produções" entra no menu, como nos previews; lotes e separação ficam nas abas. `router.ts` ganhou o `redirect` de `/dispositivo` para a visão geral (a NAV-02 deixava o layout vazio "até as specs seguintes").
> - **Identificação:** `OperatorStep` (faixa LIFO, grade "Outros", PIN com teclado e estados de erro), `usePinErrors`, `useOperators` (lê `GET /operators` a cada abertura e congela a lista com o diálogo aberto), `StepBars` (barras e "Etapa N de 2", anunciado) e `DeviceActionDialog` (formulário da Production 18 + PIN; erro de PIN fica na etapa 2, erro dos dados volta à etapa 1, erro de estado fecha). Os diálogos de concluir, cancelar, descartar e perda de vencidos escolhem a versão do aparelho pelo `useProductionApi`.
> - **Quem abriu vem marcado:** a OP só traz `responsible_name`; a marcação casa pelo nome e só quando ele é único na lista. Um `id` de quem abriu exigiria mudar o contrato (fora do escopo).
> - **Gravações declaradas:** Nova Produção com o cartão "Responsável" (confirmar desativado sem nome); separação e devolução pedem o nome na etapa 1 do próprio diálogo (`provideDeclaredOperator` vale para todas as leituras e o "Desfazer"); reimpressão no detalhe do lote pede o nome em `DeclaredOperatorDialog`; as etiquetas logo depois da conclusão e da devolução usam quem concluiu ou devolveu.
> - **Limitações do aparelho:** a aba "Sem lote" da separação não aparece, porque a Operational 03 não expõe o detalhe do item, de onde vem o saldo sem lote. As etiquetas impressas no aparelho saem sem o nome da empresa, porque `GET /device` não o traz.
> - **Sem sessão de usuário:** na verificação, o navegador com sessão do admin abria a sessão também em `/dispositivo` (o guard de auth chama `/auth/refresh`), e o detalhe do lote mostrava "Registrar Saída". Agora `canSeeValues`, `canSeeMovements` e o nome da empresa das etiquetas nunca leem a sessão no aparelho. O guard de auth continua chamando `/auth/refresh` nessas rotas: pendência fora do escopo (feature `auth`), registrada para decisão.
> - **Arquivos fora da lista:** `router.ts` (redirect da home do aparelho), `router.test.ts` (dois casos da NAV-02 com o novo destino), `features/recipes/route.ts` (comentário da ordem do menu), composables de leitura e escrita da produção, `constants.ts` (`DEVICE_RECIPE_ROUTE_NAME`), `schemas/operator.schema.ts`, `types.ts` (`Operator`, `OperatorIdentity`), `useDeclaredOperator.ts`, `useOperators.ts`, `StepBars.vue`, `DeclaredOperatorDialog.vue`, os componentes com links (`routeName`) e `LabelsPreviewDialog`/`LeftoverLabelDialog` (prop `operator`).
> - **Verificação no navegador**, na stack local com o aparelho pareado: home → Produções; lista, detalhe, Nova Produção ("Responsável"), separação (tela 25, sem "Sem lote") e lote pelas rotas `/api/v1/operational/...`; menu "⋯" com cadeado só em Concluir e Cancelar; conclusão com PIN errado ("Restam 4 tentativas", dígitos limpos) e depois certo ("Concluída por Marcos Silva"); reimpressão com nome declarado (`label-prints` 201). Sem rolagem horizontal em 390, 768 e 1440 px. As capturas de tela falharam porque o painel estava oculto; a verificação foi por medições e texto da página.
