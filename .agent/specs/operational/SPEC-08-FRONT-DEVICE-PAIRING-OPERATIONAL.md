# Operational 08 — Aparelho no navegador: pareamento, guarda e dispositivo desativado

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Operational 01, Operational 03, NAV-02 |
| Bloqueia     | Production 19, Tech-spec 16 |
| Referência   | [acordo](../../docs/operational/ACORDO.md) decisões 4 a 6, 34, 38, 41; [previews](../../docs/operational/previews/README.md) (`svg/15` a `svg/18`) |

> **Revisão 1 (2026-11-13):** a antiga spec 08 ("Modo do dispositivo no navegador") foi dividida. O P4 foi fechado: o token vai em cookie HttpOnly, sem armazenamento no navegador (decisão 38).

> **Revisão 2 (2026-11-13):** as mudanças em outros módulos saíram desta spec para specs dos próprios módulos, na ordem do [roteiro](./ROTEIRO-IMPLEMENTACAO.md) (skill `spec` §2.4).
> - **Casca do aparelho:** vai para a [UI 13](../components/completed/SPEC-13-DEVICE-LAYOUT-UI.md).
> - **Cliente HTTP e rota-mãe `/dispositivo`:** vão para a [NAV-02](../nav/completed/SPEC-02-DEVICE-AREA-NAV.md).
> - **Telas de produção e de fichas no aparelho:** vão para a [Production 19](../production/SPEC-19-FRONT-DEVICE-MODE-PRODUCTION.md) e a [Tech-spec 16](../tech-spec/SPEC-16-FRONT-DEVICE-READ-TECH-SPEC.md), porque uma feature não importa componentes de outra (`rules/frontend-architecture.md`).
> - **O que fica nesta spec:** pareamento, dispositivo desativado, guarda do aparelho e registro dos handlers do cliente.

## 1. Objetivo

Dar ao aparelho a entrada e a saída do Modo Operacional no navegador:
- a tela de pareamento, que troca o código pelo cookie do dispositivo;
- a tela de dispositivo desativado;
- a guarda que confere o aparelho antes de qualquer rota `/dispositivo/*`;
- os handlers que o cliente do aparelho (NAV-02) chama quando recebe `401`.

## 2. Escopo

**Dentro do escopo**
- `operationalDeviceRoutes`: `/dispositivo/parear` e `/dispositivo/desativado`, em tela cheia, com `meta.device` e `public`.
- Guarda do aparelho: chama `GET /device` e preenche o `deviceState` de `shared/api/device`. Sem pareamento, vai para `/dispositivo/parear`. Revogado, vai para `/dispositivo/desativado`.
- Registro de `setDeviceHandlers` em `main.ts`, com redirecionamento para as duas telas.

**Fora do escopo**
- Casca e menu: UI 13. Cliente e rota-mãe: NAV-02.
- Telas de produção e de fichas: Production 19 e Tech-spec 16.
- Telas de administração: Operational 06.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/operational/route.ts` | alterar | `operationalDeviceRoutes` |
| `frontend/src/features/operational/device/guard.ts` (+ `.test.ts`) | criar | Guarda do aparelho |
| `frontend/src/features/operational/device/service.ts` (+ `.test.ts`) | criar | `pair` e `getDevice` pelo cliente da NAV-02 |
| `frontend/src/features/operational/device/views/DevicePairView.vue` (+ `.test.ts`) | criar | Pareamento |
| `frontend/src/features/operational/device/views/DeviceRevokedView.vue` (+ `.test.ts`) | criar | Desativado |
| `frontend/src/features/operational/device/schemas/pair.schema.ts` | criar | Validação do código |
| `frontend/src/main.ts` | alterar | Instalar a guarda e registrar os handlers (ponto de composição) |

## 4. Contrato consumido

| Ação | Endpoint | Erros tratados |
|------|----------|----------------|
| Estado do aparelho | `GET /api/v1/operational/device` | `401 DEVICE_NOT_PAIRED` → pareamento; `401 DEVICE_REVOKED` → desativado |
| Parear | `POST /api/v1/operational/pair` | `400 INVALID_PAIRING_CODE` ("Código inválido ou expirado. Confira os caracteres ou peça um novo código."); `423 PAIRING_BLOCKED` com `locked_until` |

## 5. Schemas (frontend)

- `PairSchema`: `code` com 6 caracteres do alfabeto do código, aceitando hífen e minúsculas, normalizado antes do envio.

## 6. Especificação técnica

- **Pareamento (telas 15 a 17):** tela cheia, sem menu. A mensagem de código inválido é única, sem contador de tentativas. `PAIRING_BLOCKED` mostra a tela de bloqueio com o horário de liberação. Sucesso leva a `/dispositivo`.
- **Desativado (tela 18):** tela cheia, sem ações, com "Peça ao administrador para gerar um novo código para este aparelho."
- **Guarda:** o resultado de `GET /device` fica em cache curto no `deviceState`, para não chamar a cada navegação. Os handlers do cliente limpam o cache.
- **Sessão de usuário:** nunca é aberta nem lida nesta área (decisão 34).

## 7. Decisões desta spec

1. Guarda e handlers no `operational`, cliente em `shared/api` (motivo: as features de produção e de fichas usam o cliente, e só o `operational` sabe o que fazer com um aparelho não pareado).

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [ ] Sem pareamento, qualquer rota `/dispositivo/*` leva ao pareamento; revogado leva à tela de desativado.
- [ ] Pareamento com código certo grava o cookie e abre `/dispositivo`; com código errado mostra a mensagem única.
- [ ] Nenhum token aparece em `localStorage`, `sessionStorage`, IndexedDB ou URL.
- [ ] Um `401` do aparelho nunca dispara a renovação de sessão do app.
- [ ] Verificação visual nos quatro tamanhos de referência, sem rolagem horizontal.

## 10. Casos de teste

1. Guarda sem pareamento redireciona para `/dispositivo/parear`.
2. Guarda com `DEVICE_REVOKED` redireciona para `/dispositivo/desativado`.
3. Pareamento normaliza `k7p-2m9` para `K7P2M9`.
4. `INVALID_PAIRING_CODE` mostra a mensagem única; `PAIRING_BLOCKED` mostra o horário.
5. Sucesso preenche o `deviceState` com o nome do aparelho.
6. Handler de `DEVICE_REVOKED` durante uma leitura leva à tela de desativado.
