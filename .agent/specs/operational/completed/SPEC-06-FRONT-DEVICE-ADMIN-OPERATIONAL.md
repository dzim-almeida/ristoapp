# Operational 06 — Administração de dispositivos: lista, cadastro, código, revogação e alertas

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Operational 01, 02 |
| Bloqueia     | — |
| Referência   | [acordo](../../../docs/operational/ACORDO.md) decisões 2 a 7, 26, 37, 54; [previews](../../../docs/operational/previews/README.md) (`svg/19`, `svg/20`, `svg/28`) |

> **Revisão 1 (2026-11-13):** alinhada à revisão 1 do acordo.
> - **Rotas:** prefixo `/api/v1/operational`.
> - **Cadastro:** já devolve o primeiro código.
> - **Novo código:** sai "Regenerar token", e entra "Gerar novo código", que também reativa um dispositivo revogado (decisão 54).
> - **Status e colunas:** entram o status "Aguardando pareamento" (`pending`) e a coluna "Último uso" (`last_seen_at`).
> - **Alertas:** em `GET /devices/alerts`, com os dois tipos de bloqueio (decisão 26).

> **Revisão 2 (2026-11-13):** implementação, com decisão do usuário.
> - **Abas em Configurações** (decisão do usuário, 2026-11-13): Configurações só redirecionava para Equipe e não tinha caminho para a página nova. `createSettingsRoutes` monta as abas a partir das páginas recebidas (`meta.settingsTabs` no pai) e a `SettingsView` (preguiçosa, como toda página da área logada) mostra a barra "Equipe | Dispositivos operacionais" acima do `RouterView`. A página de Equipe não mudou.
> - Rota `/configuracoes/dispositivos` (`dispositivos`), em `operationalSettingsRoutes`, juntada pelo `router.ts`; o papel `admin` vem do pai.
> - **Código só em memória:** `useDeviceActions` grava o código em `shown` e devolve nada à mutação (`gcTime: 0` e `reset()`), como o `useMemberActions` da equipe.
> - **Tabela e cartões:** `BaseTable` a partir de `md` e lista de cartões no celular, com o menu "⋯" sempre visível. `DeviceActionsMenu` separado (fora da lista).
> - **Erros:** `DEVICE_NAME_TAKEN` no campo nome; `404` e `DEVICE_ALREADY_REVOKED` fecham a confirmação e recarregam a lista; o resto aparece na própria confirmação.
> - Fora da lista: `features/settings/route.ts`, `features/settings/views/SettingsView.vue`, `components/DeviceActionsMenu.vue`, `constants.ts`, `utils.ts`, `composables/useDevices.ts`, `composables/useDeviceActions.ts`, `route.test.ts`.
> - Verificação no app com o backend local: cadastro com código e contagem, lista em 390 × 844 (cartões), 768 × 1024, 1280 × 800 e 1440 × 900 (tabela), sem rolagem horizontal.

## 1. Objetivo

Tela de Configurações em que o admin cadastra dispositivos com nome, mostra o código de pareamento, gera novo código, revoga e acompanha os alertas de bloqueio, com layout responsivo.

## 2. Escopo

**Dentro do escopo**
- Rota `Configurações › Dispositivos operacionais`, só para `admin`.
- Lista com nome, status, pareado em, último uso e menu de ações.
- Diálogo de cadastro (nome obrigatório) que termina mostrando o código.
- Diálogo de código com contagem de 10 minutos.
- "Gerar novo código" e "Revogar", com confirmação.
- Lista de alertas de bloqueio dos últimos 7 dias.

**Fora do escopo**
- Telas do aparelho: Operational 08, Production 19 e Tech-spec 16.
- "Meu PIN": Operational 07.
- Aviso por e-mail (acordo, P7).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/operational/route.ts` | criar | Rota `/configuracoes/dispositivos`, `meta.roles: ['admin']` |
| `frontend/src/features/operational/views/DevicesView.vue` | criar | Monta a página |
| `frontend/src/features/operational/components/DeviceTable.vue` | criar | Tabela em tablet e desktop, cartões no celular |
| `frontend/src/features/operational/components/DeviceCreateDialog.vue` | criar | Cadastro, seguido do código |
| `frontend/src/features/operational/components/PairingCodeDialog.vue` | criar | Código e contagem |
| `frontend/src/features/operational/components/SecurityAlerts.vue` | criar | Alertas |
| `frontend/src/features/operational/service.ts` | criar | Chamadas das rotas de admin |
| `frontend/src/features/operational/schemas/device.schema.ts` | criar | Validação do nome com zod |
| `frontend/src/features/operational/types.ts` | criar | Tipos de dispositivo e alerta |
| `frontend/src/features/operational/**/*.test.ts` | criar | Testes desta spec |

A confirmação de revogar e de novo código usa o `BaseConfirmDialog` de `shared/components/`.

## 4. Contrato consumido

| Ação | Endpoint | Erros tratados na tela |
|------|----------|------------------------|
| Listar | `GET /api/v1/operational/devices` | falha de rede: mensagem com "Tentar de novo" |
| Cadastrar | `POST /api/v1/operational/devices` | `422` no campo nome; `409 DEVICE_NAME_TAKEN` no campo nome |
| Gerar novo código | `POST /api/v1/operational/devices/{id}/pairing-code` | `404`: atualiza a lista |
| Revogar | `POST /api/v1/operational/devices/{id}/revoke` | `409 DEVICE_ALREADY_REVOKED`: atualiza a lista |
| Alertas | `GET /api/v1/operational/devices/alerts` | lista vazia com texto próprio |

## 5. Schemas (frontend)

- `DeviceCreateSchema`: `name` obrigatório, 1 a 60 caracteres depois do `trim`.
- `DeviceRowSchema`: `id`, `name`, `status` (`pending`, `active`, `revoked`), `paired_at`, `last_seen_at`, `revoked_at`.
- `SecurityAlertSchema`: `type`, `device_name`, `operator_name | null`, `locked_until`, `created_at`.

## 6. Especificação técnica

**Status:** "Aguardando pareamento" (`pending`), "Ativo" (`active`), "Revogado" (`revoked`), com `BaseBadge`.

**Menu da linha:**
- Ativo: "Gerar novo código" e "Revogar".
- Aguardando: "Gerar novo código" (o anterior deixa de valer) e "Revogar".
- Revogado: só "Gerar novo código", que reativa o registro.

**Confirmações:** "Gerar novo código" num dispositivo ativo avisa que o aparelho atual para de funcionar na hora e precisa ser pareado de novo. "Revogar" avisa que o aparelho perde o acesso e que as ações já gravadas ficam.

**Código de pareamento:** aparece formatado `K7P-2M9`, com "Expira em mm:ss". Ao zerar, o diálogo mostra "Código expirado" e oferece "Gerar outro código". O código fica só em memória: nunca vai para `localStorage`, URL ou cache do vue-query.

**Alertas:** "Dispositivo "Praça" bloqueado por 10 min" e "Marcos Silva bloqueado por 5 min" (a duração vem de `locked_until − created_at`), com data, hora e o aparelho.

**Responsividade:** no celular, cartões empilhados com o menu de ações visível. Em tablet e desktop, tabela com menu "⋯" por linha. Nenhuma ação some em nenhum tamanho.

**Acessibilidade:** o foco volta ao botão que abriu o diálogo. O fim da contagem é anunciado por `aria-live`.

## 7. Decisões desta spec

1. Código só em memória da tela (motivo: decisão 4, código de uso único).
2. "Gerar novo código" como única forma de trocar o aparelho ou reativar (motivo: decisão 54).
3. Tabela vira cartões no celular (motivo: decisão 37).

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] Só `admin` acessa; os outros papéis são redirecionados.
- [x] Cadastro sem nome não chama a API e mostra o erro no campo; nome repetido mostra o erro do servidor no campo.
- [x] Cadastro válido mostra o código com contagem de 10 minutos e atualiza a lista com "Aguardando pareamento".
- [x] O menu oferece as ações certas para cada status.
- [x] "Gerar novo código" e "Revogar" pedem confirmação com o aviso certo.
- [x] A lista mostra o último uso.
- [x] Os alertas mostram bloqueios de dispositivo e de cozinheiro.
- [x] Verificação visual em 390 × 844, 768 × 1024, 1280 × 800 e 1440 × 900, sem rolagem horizontal, comparada ao sistema de design e não ao HTML do preview.

## 10. Casos de teste

1. Lista renderiza os três status e o último uso.
2. Cadastro vazio mostra erro sem chamar a API.
3. `409 DEVICE_NAME_TAKEN` aparece no campo nome.
4. Cadastro válido abre o código e atualiza a lista.
5. Contagem zerada mostra "Código expirado" e "Gerar outro código".
6. Dispositivo revogado tem só "Gerar novo código" no menu.
7. "Revogar" pede confirmação e atualiza o status.
8. Alertas vazios mostram texto próprio; alertas dos dois tipos aparecem com a duração certa.
9. Visual em 390 × 844: cartões, sem rolagem horizontal.
10. Visual em 1440 × 900: tabela com menu "⋯".

> **Revisão 3 (2026-12-02) — NAV-03:** Dispositivos operacionais fica no grupo Restaurante de Configurações, com `roles: ['admin']` na própria rota e as abas do grupo. O `<h1>` e a descrição saem da `DevicesView` (vêm do `meta` e do `SettingsLayout`), e "Cadastrar dispositivo" vai ao lado do título pelo `PageActions`. O `SettingsView.vue` foi removido. Ver [NAV-03](../../nav/completed/SPEC-03-SETTINGS-NAV.md).
