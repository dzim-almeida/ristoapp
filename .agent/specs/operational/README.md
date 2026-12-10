# Specs do Modo Operacional (`operational`) — RistoApp

Índice das specs do Dispositivo Operacional e do Modo Operacional. O acordo, com as decisões numeradas (revisão 1, 2026-11-13), está em [`../../docs/operational/ACORDO.md`](../../docs/operational/ACORDO.md). Os previews de tela estão em [`../../docs/operational/previews/`](../../docs/operational/previews/README.md).

## Premissas transversais (valem para todas as specs)

1. **Os previews são referência de fluxo e inspiração visual, não versão final.** Na implementação, cada tela é verificada contra o sistema de design (tokens do `style.css`, componentes de `shared/components/`) e contra o comportamento descrito na spec. Não se copia HTML, SVG nem classes dos previews.
2. **Responsividade obrigatória.** As telas são pensadas para tablet e celular, com verificação em tempo real nos tamanhos de referência (§ abaixo). Desktop também funciona, com layout adaptado.
3. **Teclado na tela só em dispositivos de toque.** O teclado numérico de PIN na tela aparece somente quando a mídia `(pointer: coarse)` casa (tablet e celular). Em computadores, o PIN é digitado no teclado físico, em um campo mascarado com `inputmode="numeric"`. Nunca há teclado na tela em desktop.
4. **Verificação de design em tempo real.** Cada spec de frontend tem um critério de aceite de verificação no navegador (skill `verify`) em, no mínimo: celular 390 × 844, tablet na vertical 768 × 1024, tablet na horizontal 1280 × 800 e desktop 1440 × 900. A tela não pode ter rolagem horizontal em nenhum deles.
5. **Componentes reutilizáveis em `shared/`.** Teclado de PIN, faixa de seleção e a casca do aparelho vivem em `shared/` como componentes apresentacionais (série UI: UI 11 a 13), porque `shared/` não importa de `features/`. A composição com serviços e store fica em cada feature.
6. **Cada módulo na sua spec.** Mudança em outro módulo é spec desse módulo (skill `spec` §2.4). As telas de produção e de fichas do aparelho ficam em `features/production` e `features/recipes`, porque uma feature não importa componentes de outra (`rules/frontend-architecture.md`). A ordem da série está no [roteiro](./ROTEIRO-IMPLEMENTACAO.md).

## Mapa

Specs do módulo `operational`:

| Spec | Arquivo | Camada | Situação | Depende de |
|------|---------|--------|----------|------------|
| Operational 01 | [`SPEC-01-DEVICE-OPERATIONAL.md`](./completed/SPEC-01-DEVICE-OPERATIONAL.md) | Backend | Concluída | CORE-02, Auth 17 |
| Operational 02 | [`SPEC-02-PIN-OPERATIONAL.md`](./completed/SPEC-02-PIN-OPERATIONAL.md) | Backend | Concluída | 01, Auth 17 |
| Operational 03 | [`SPEC-03-DEVICE-READ-OPERATIONAL.md`](./completed/SPEC-03-DEVICE-READ-OPERATIONAL.md) | Backend | Concluída | 01, 02, Inventory 22, Tech-spec 15, Production 17 |
| Operational 04 | [`SPEC-04-DECLARED-WRITES-OPERATIONAL.md`](./completed/SPEC-04-DECLARED-WRITES-OPERATIONAL.md) | Backend | Concluída | 03, Inventory 22, Production 17 |
| Operational 05 | [`SPEC-05-PROTECTED-ACTIONS-OPERATIONAL.md`](./completed/SPEC-05-PROTECTED-ACTIONS-OPERATIONAL.md) | Backend | Concluída | 04 |
| Operational 06 | [`SPEC-06-FRONT-DEVICE-ADMIN-OPERATIONAL.md`](./completed/SPEC-06-FRONT-DEVICE-ADMIN-OPERATIONAL.md) | Frontend | Concluída | 01, 02 |
| Operational 07 | [`SPEC-07-FRONT-MY-PIN-OPERATIONAL.md`](./completed/SPEC-07-FRONT-MY-PIN-OPERATIONAL.md) | Frontend | Concluída | 02, UI 11 |
| Operational 08 | [`SPEC-08-FRONT-DEVICE-PAIRING-OPERATIONAL.md`](./completed/SPEC-08-FRONT-DEVICE-PAIRING-OPERATIONAL.md) | Frontend | Concluída | 01, 03, NAV-02 |
| Operational 09 | [`SPEC-09-DEVICE-LABELS-LOSSES-OPERATIONAL.md`](./completed/SPEC-09-DEVICE-LABELS-LOSSES-OPERATIONAL.md) | Backend | Concluída (2026-12-02) | 05, Inventory 29, 30 e 33, Production 20 (série da contagem e da etiqueta) |
| Operational 11 | [`SPEC-11-BATCH-LEFTOVER-INDEX-OPERATIONAL.md`](./completed/SPEC-11-BATCH-LEFTOVER-INDEX-OPERATIONAL.md) | Backend | Concluída (2026-12-03) | 09 |
| Operational 10 | [`SPEC-10-FRONT-DEVICE-KITCHEN-OPERATIONAL.md`](./completed/SPEC-10-FRONT-DEVICE-KITCHEN-OPERATIONAL.md) | Frontend | Concluída (2026-12-04) | 09, 11, Inventory 32 e 34, Transactions 20, Production 21 |
| Operational 12 | [`SPEC-12-DEVICE-LOSSES-PIN-OPERATIONAL.md`](./completed/SPEC-12-DEVICE-LOSSES-PIN-OPERATIONAL.md) | Backend | Concluída (2026-12-07) | Inventory 38 e 39, Production 22 (série dos ciclos de fechamento, [ADR-003](../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md)) |
| Operational 13 | [`SPEC-13-FRONT-DEVICE-ITEMS-LOSS-OPERATIONAL.md`](./completed/SPEC-13-FRONT-DEVICE-ITEMS-LOSS-OPERATIONAL.md) | Frontend | Concluída (2026-12-07), sem frames aprovados (autorização do usuário) | 12, Inventory 38, 39 e 42, Production 23, Transactions 21 |

A série dos ciclos de fechamento (decisões 142 a 167) tem a ordem no [índice do `stock-count`](../stock-count/README.md#série-dos-ciclos-de-fechamento-adr-003-concluída).

Specs da série em outros módulos (cada uma no índice do seu módulo):

| Spec | Módulo | Camada | O que entrega |
|------|--------|--------|---------------|
| [CORE-02](../core/completed/SPEC-02-TENANT-CONTEXT-CORE.md) | `core` | Backend | `TenantContext`, segredo do pareamento, cookie do aparelho, IP real atrás do proxy |
| [Auth 17](../auth/completed/SPEC-17-OPERATIONAL-CONTRACT-AUTH.md) | `auth` | Backend | `verify_origin`, hash de senha e membro apto no `public.py` |
| [Transactions 15](../transactions/completed/SPEC-15-DEVICE-ID-LEDGER-TRANSACTIONS.md) | `transactions` | Backend | `device_id` no livro-razão e na auditoria |
| [Inventory 22](../inventory/completed/SPEC-22-DEVICE-CONTRACT-INVENTORY.md) | `inventory` | Backend | Leituras por `TenantContext` e `device_id` nas gravações |
| [Tech-spec 15](../tech-spec/completed/SPEC-15-TENANT-READS-TECH-SPEC.md) | `tech-spec` | Backend | Leituras de fichas por `TenantContext` |
| [Production 17](../production/completed/SPEC-17-DEVICE-CONTRACT-PRODUCTION.md) | `production` | Backend | Leituras por `TenantContext`, colunas de dispositivo, `responsible_name` |
| [UI 11](../components/completed/SPEC-11-PIN-INPUT-PAD-UI.md) | `components` | Frontend | `PinInput`, `PinPad`, `useTouchInput` |
| [UI 12](../components/completed/SPEC-12-OPERATOR-PICKER-UI.md) | `components` | Frontend | `OperatorStrip`, `OperatorGrid` |
| [UI 13](../components/completed/SPEC-13-DEVICE-LAYOUT-UI.md) | `components` | Frontend | `DeviceLayout` |
| [NAV-02](../nav/completed/SPEC-02-DEVICE-AREA-NAV.md) | `nav` | Frontend | Cliente HTTP do aparelho e rota-mãe `/dispositivo` |
| [Production 18](../production/completed/SPEC-18-FRONT-RESPONSIBLE-FORMS-PRODUCTION.md) | `production` | Frontend | "Responsável" no app e formulários de ação reutilizáveis |
| [Tech-spec 16](../tech-spec/completed/SPEC-16-FRONT-DEVICE-READ-TECH-SPEC.md) | `tech-spec` | Frontend | Fichas em leitura no aparelho |
| [Production 19](../production/completed/SPEC-19-FRONT-DEVICE-MODE-PRODUCTION.md) | `production` | Frontend | Produção no aparelho: telas, identificação e diálogos |

Ordem e dependências da série inteira: [roteiro](./ROTEIRO-IMPLEMENTACAO.md).

## Roteamento por tarefa

| Tarefa | Spec |
|--------|------|
| Cadastro, pareamento, cookie, revogação, novo código | Operational 01 |
| PIN, contadores, bloqueios, alertas | Operational 02 |
| Rotas de leitura do aparelho, `GET /operators`, LIFO | Operational 03 |
| Cozinheiro declarado; rotas de abertura, separação, devolução, reimpressão | Operational 04 |
| Rotas de concluir, cancelar, descartar, perda de vencidos com PIN | Operational 05 |
| Tela de dispositivos do admin | Operational 06 |
| Meu PIN | Operational 07 |
| Pareamento, desativado e guarda no navegador | Operational 08 |
| `TenantContext`, segredo, cookie, proxy | CORE-02 |
| `device_id` nas gravações de estoque e produção | Transactions 15, Inventory 22, Production 17 |
| Teclado de PIN, faixa de nomes, casca do aparelho | UI 11, UI 12, UI 13 |
| Cliente HTTP do aparelho, rota `/dispositivo` | NAV-02 |
| Telas de produção e diálogos no aparelho | Production 18, Production 19 |
| Fichas no aparelho | Tech-spec 16 |
| Sobra de uma leitura do mesmo lote (`use_index`) | Operational 11 |
| Ler etiqueta, Declarar perda e Movimentações no aparelho (telas) | Operational 10 |
