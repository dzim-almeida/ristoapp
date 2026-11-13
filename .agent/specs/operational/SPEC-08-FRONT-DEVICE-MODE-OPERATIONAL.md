# Operational 08 — Modo do dispositivo no navegador

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Operational 03, 05 |
| Bloqueia     | — |
| Referência   | [acordo](../../docs/operational/ACORDO.md) decisões 34 a 38, 41, 44, 45, 47; [previews](../../docs/operational/previews/README.md) (`svg/01` a `svg/14`, `svg/24`, `svg/25`) |

## 1. Objetivo

Área própria do dispositivo: guarda de rota separada da sessão, cliente HTTP com o token do aparelho, seleção de cozinheiro na ordem LIFO, identificação em duas etapas dentro do próprio diálogo, menus de ação nas tabelas e estados de PIN, com responsividade para tablet e celular e verificação visual em tempo real.

## 2. Escopo

**Dentro do escopo**
- Rota `/dispositivo` com guarda própria, independente de `features/auth/route.ts`.
- Tela de pareamento do aparelho (código de 6 caracteres) e armazenamento do token (decisão P4, ver §6).
- Cliente HTTP com cabeçalho `X-Operational-Device-Token`.
- Visão geral de produção, detalhe da OP, nova produção com responsável provisório, separação e devolução como hoje, fichas em leitura.
- Diálogos de conclusão, cancelamento, perda, descarte e perda de vencidos em duas etapas.
- Estados de PIN: incorreto, cozinheiro bloqueado, dispositivo bloqueado.
- Menu "⋯" nas tabelas, com cadeado nas ações protegidas.

**Fora do escopo**
- Telas de administração: Operational 06.
- Devolução com tela própria (adiada, P9).
- Design para celular do modo do dispositivo como versão final (adiado, P10): esta spec exige responsividade mínima, mas o refinamento visual fica para revisão.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/operational/route.ts` | alterar | Rotas do modo dispositivo, com guarda própria |
| `frontend/src/features/operational/guards/deviceGuard.ts` | criar | Confere o token do aparelho; sem token vai para o pareamento |
| `frontend/src/features/operational/deviceStore.ts` | criar | Token e id do dispositivo (estado, não persistência além do definido em §6) |
| `frontend/src/features/operational/deviceClient.ts` | criar | Cliente HTTP com `X-Operational-Device-Token` |
| `frontend/src/features/operational/service.ts` | alterar | Chamadas de pareamento, cozinheiros, seleção e ações protegidas |
| `frontend/src/features/operational/views/DevicePairView.vue` | criar | Pareamento |
| `frontend/src/features/operational/views/DeviceHomeView.vue` | criar | Casca do modo com menu reduzido |
| `frontend/src/features/operational/components/OperatorStep.vue` | criar | Etapa de identificação: faixa LIFO, "Outros", PIN |
| `frontend/src/features/operational/components/OperatorGrid.vue` | criar | Grade completa dentro do diálogo |
| `frontend/src/features/operational/components/ProtectedActionDialog.vue` | criar | Diálogo em duas etapas genérico para as ações protegidas |
| `frontend/src/features/operational/composables/useOperatorOrder.ts` | criar | Busca e ordem LIFO, sem reordenar com a tela aberta |
| `frontend/src/features/production/components/*` | alterar | Dialogs de concluir, cancelar, perda e nova produção usam `ProtectedActionDialog` e `OperatorStep` |
| `frontend/src/features/inventory/components/*` (descarte, perda de vencidos) | alterar | Mesmo uso |
| `frontend/src/shared/components/PinPad/PinPad.vue` | usar | Criado na spec 07 |
| `frontend/src/shared/components/PinInput/PinInput.vue` | usar | Criado na spec 07 |
| `frontend/src/shared/components/OperatorChips/OperatorChips.vue` | criar | Faixa de recentes, sem dados de API (props) |
| `frontend/src/shared/components/ActionMenu/ActionMenu.vue` | criar | Menu "⋯" com itens que podem ter cadeado |
| `frontend/src/features/operational/**/*.test.ts` | criar | Testes desta spec |

Nota sobre `shared/`: `OperatorChips`, `ActionMenu`, `PinPad` e `PinInput` recebem dados por props e emitem eventos, sem chamar API nem store, para respeitar `shared/` não importar de `features/`.

## 4. Contrato consumido

| Ação | Endpoint | Erros tratados |
|------|----------|----------------|
| Parear | `POST /api/operational/devices/pair` | código inválido, expirado; contagem de tentativas |
| Listar cozinheiros | `GET /api/operational/operators` | dispositivo revogado (`403`): tela de desativado |
| Registrar seleção | `POST /api/operational/devices/me/selections` | sem tratamento especial |
| Verificar PIN (tela) | `POST /api/operational/operators/{id}/verify-pin` | `401 INVALID_PIN`, `423 OPERATOR_BLOCKED`, `423 DEVICE_BLOCKED`, `409 PIN_NOT_SET` |
| Concluir, cancelar, perda, descarte, perda de vencidos | rotas da spec 05 | os mesmos erros de PIN |
| Abrir pedido | rota de abertura da spec 04 | sem PIN |
| Leituras | rotas existentes | `403 DEVICE_REVOKED` |

## 5. Schemas (frontend)

- `OperatorSchema`: `id`, `name`.
- `ProtectedActionSchema`: `operator_id`, `pin` (4 dígitos), `responsible_user_id | null`.
- `DeviceSessionSchema`: `device_id`, `token` (somente em memória ou no armazenamento definido em §6).

## 6. Especificação técnica

**Armazenamento do token (P4 do acordo, pendente):** esta spec não fecha o armazenamento. A recomendação é guardar o token em `IndexedDB` com o campo `token` cifrado por uma chave não exportável (`CryptoKey` com `extractable: false`), porque `localStorage` é legível por qualquer script da página. A decisão é revisada com a equipe antes da implementação. Até lá, a implementação usa só memória e pede o pareamento de novo a cada recarga.

**Guarda:** `deviceGuard` lê o estado do aparelho. Sem token, redireciona para o pareamento. Com token revogado (`403 DEVICE_REVOKED`), mostra a tela de dispositivo desativado. A sessão de cozinheiro nunca é criada nesta área (decisão 34).

**Seleção LIFO (`useOperatorOrder`):** lista os cozinheiros vinda de `GET /operators` (já ordenada pelo servidor). A ordem é congelada enquanto o diálogo está aberto. A busca filtra mantendo a ordem. Ao escolher um cozinheiro, o frontend chama `POST /devices/me/selections`, em segundo plano, sem bloquear a tela.

**Diálogo em duas etapas (`ProtectedActionDialog`):**
- Etapa 1: os dados da ação (formulário atual).
- Etapa 2: `OperatorStep`, com a faixa de recentes (três primeiros) e "Outros", que troca o conteúdo do mesmo diálogo para a grade completa.
- Voltar da etapa 2 mantém os dados da etapa 1.
- Confirmação automática quando o quarto dígito é digitado, em toque e em desktop.

**Entrada do PIN:**
- Em toque (`(pointer: coarse)`): `PinPad` na tela.
- Em desktop: `PinInput` com teclado físico, sem teclado na tela.

**Menu das tabelas:** cada linha tem "⋯". As ações protegidas aparecem com cadeado no menu. Ações sem PIN não têm cadeado.

**Estados de PIN:**
- Incorreto: contagem a partir do segundo erro.
- Cozinheiro bloqueado: a faixa mostra o nome apagado, com o tempo, e o teclado fica desativado até outra escolha.
- Dispositivo bloqueado: sem nomes nem teclado, com o tempo e a consulta de produções liberada.

**Responsividade e verificação em tempo real:**
- Tamanhos obrigatórios: 390 × 844 (celular), 768 × 1024 (tablet vertical), 1280 × 800 (tablet horizontal, referência principal) e 1440 × 900 (desktop).
- Em cada tamanho, a tela não pode ter rolagem horizontal, texto cortado ou botão fora da área visível.
- Verificação feita no navegador durante a implementação, com a skill `verify` ou com Playwright, a cada etapa de tela, e não só ao final.
- Os previews em `docs/operational/previews/` são inspiração. A tela final segue os tokens e componentes do sistema, e não o HTML nem o SVG.

**Testes:** guarda, LIFO com busca, diálogo em duas etapas, PIN em toque e em desktop, estados de bloqueio, e menu com cadeado.

## 7. Decisões desta spec

1. Token não persistido em `localStorage` (motivo: segurança; ver §6).
2. Confirmação automática no quarto dígito (motivo: velocidade na cozinha, decisão de design aceita).
3. Teclado na tela só em toque (motivo: pedido do usuário; desktop usa teclado físico).
4. Ordem congelada com a tela aberta (motivo: evita toque no nome errado).
5. Componentes apresentacionais em `shared/` (motivo: `shared/` não importa de `features/`).

## 8. Ajustes em outras specs

- Dialogs de `production` e `inventory` passam a usar `ProtectedActionDialog`. Ajuste de arquivos em outros módulos, registrado aqui.

## 9. Critérios de aceite

- [ ] Sem token, a área do dispositivo leva ao pareamento; a sessão de cozinheiro nunca é aberta aqui.
- [ ] Revogado (`DEVICE_REVOKED`) mostra a tela de desativado em qualquer leitura ou ação.
- [ ] Seleção mostra os três recentes, "Outros" abre a grade no mesmo diálogo e "Voltar" mantém os dados.
- [ ] Em toque, o teclado aparece e confirma no quarto dígito; em desktop, não há teclado na tela.
- [ ] Abertura não pede PIN; conclusão, cancelamento, perda, descarte e perda de vencidos pedem.
- [ ] Separação e devolução não pedem PIN.
- [ ] Estados de PIN incorreto, cozinheiro bloqueado e dispositivo bloqueado aparecem como especificado.
- [ ] Verificação visual nos quatro tamanhos obrigatórios, feita durante a implementação, sem rolagem horizontal.
- [ ] Nenhuma tela copia HTML ou SVG do preview; a conformidade é com o sistema de design.

## 10. Casos de teste

1. Sem token, a guarda redireciona para o pareamento.
2. Token revogado mostra a tela de desativado.
3. Ordem LIFO: o último selecionado aparece primeiro.
4. Ordem não muda com a tela aberta, mesmo após nova seleção.
5. Busca mantém a ordem LIFO no resultado.
6. Diálogo mantém dados da etapa 1 ao voltar da etapa 2.
7. Em toque, `PinPad` confirma no quarto dígito.
8. Em desktop, `PinInput` não renderiza teclado e aceita só dígitos.
9. Cozinheiro bloqueado desativa o teclado e mostra o tempo.
10. Dispositivo bloqueado esconde nomes e teclado.
11. Menu de linha mostra cadeado só nas ações com PIN.
12. Visual em 390 × 844, 768 × 1024, 1280 × 800 e 1440 × 900, sem rolagem horizontal.
