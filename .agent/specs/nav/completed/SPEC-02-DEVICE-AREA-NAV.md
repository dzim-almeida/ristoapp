# NAV-02 — Área do dispositivo: cliente HTTP e rota-mãe

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Frontend (`shared/api`, `router.ts`, `main.ts`) |
| Dependências | NAV-01, UI 13 |
| Bloqueia     | Operational 08, Production 19, Tech-spec 16 |
| Referência   | [acordo do `operational`](../../../docs/operational/ACORDO.md) decisões 34, 38, 51; série do `operational` ([roteiro](../../operational/ROTEIRO-IMPLEMENTACAO.md)) |

> **Revisão 1 (2026-11-13):** implementação.
> - `shared/api/device.ts` exporta `deviceHttp` (base `/api/v1/operational`, `withCredentials`, sem `Authorization` nem renovação), `setDeviceHandlers` e o `deviceState` criado na UI 13. Um `401 DEVICE_NOT_PAIRED` ou `DEVICE_REVOKED` limpa o estado e chama o handler; os outros erros seguem para quem chamou. Não há `shared/api/index.ts`: os imports são por arquivo, como no resto de `shared/api`.
> - Rota-mãe `/dispositivo` (nome `dispositivo`, `DeviceLayout`, `meta.device` e `public`), com as filhas de `productionDeviceRoutes` e `recipesDeviceRoutes` e um curinga que volta para `/dispositivo`, para um endereço desconhecido não cair no not-found do app. `operationalDeviceRoutes` entra antes, em tela cheia.
> - **`main.ts` fica para a Operational 08:** a guarda do aparelho e o registro dos handlers são dela; sem a guarda, não há o que instalar aqui.
> - A guarda do `auth` continua rodando nas rotas do aparelho, que são `public`: ela não pede login e a vigilância de sessão não redireciona rotas públicas.

## 1. Objetivo

Criar a infraestrutura de frontend do aparelho:
- o cliente HTTP do dispositivo em `shared/api`, que usa o cookie e nunca a sessão de usuário;
- o estado do aparelho, lido pelo layout;
- a rota-mãe `/dispositivo`, com o `DeviceLayout`, que junta as rotas que cada feature declara para o aparelho.

## 2. Escopo

**Dentro do escopo**
- `shared/api/device.ts`: instância axios com `withCredentials: true`, sem `Authorization` e sem o interceptor de renovação; `setDeviceHandlers({ onNotPaired, onRevoked })` para a feature registrar o que fazer com `401 DEVICE_NOT_PAIRED` e `401 DEVICE_REVOKED`; estado reativo `deviceState` (`id`, `name`, `status`).
- `RouteMeta.device`: rota do aparelho. As rotas do aparelho também levam `public: true`, para a guarda do `auth` não pedir sessão de usuário.
- `router.ts`: rota `/dispositivo` com `DeviceLayout` e filhas vindas de `productionDeviceRoutes` e `recipesDeviceRoutes`; rotas cheias de `operationalDeviceRoutes` (pareamento e desativado).
- `main.ts`: instala a guarda do dispositivo exportada pelo `operational`, como faz com a guarda do `auth`.

**Fora do escopo**
- A guarda e as telas de pareamento: Operational 08.
- As telas de produção e de fichas: Production 19 e Tech-spec 16.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/api/device.ts` (+ `.test.ts`) | criar | Cliente, handlers e estado |
| `frontend/src/shared/api/index.ts` ou equivalente | alterar | Exportar |
| `frontend/src/router.ts` | alterar | `RouteMeta.device`, rota `/dispositivo` e composição |
| `frontend/src/main.ts` | alterar | Instalar a guarda do dispositivo |
| `frontend/src/features/production/route.ts`, `features/recipes/route.ts`, `features/operational/route.ts` | alterar | Exportar listas vazias (`productionDeviceRoutes`, `recipesDeviceRoutes`, `operationalDeviceRoutes`), preenchidas pelas specs seguintes |

## 6. Especificação técnica

- O cliente do aparelho nunca chama a renovação de sessão: um `401` dele não é sessão expirada.
- O cookie do aparelho só vai para `/api/v1/operational` (`Path` do cookie). Uma sessão de usuário no mesmo navegador continua funcionando.
- O not-found do app não captura `/dispositivo/*`, porque as rotas do aparelho vêm antes da área logada.
- Sem rotas filhas, `/dispositivo` mostra o layout vazio (estado válido até as specs seguintes).

## 9. Critérios de aceite

- [x] Requisições pelo cliente do aparelho não levam `Authorization` e enviam cookies.
- [x] `401 DEVICE_NOT_PAIRED` e `401 DEVICE_REVOKED` chamam os handlers registrados e não a renovação de sessão.
- [x] `/dispositivo` abre sem sessão de usuário e não cai no login.
- [x] As rotas do app continuam iguais, e a suíte do router passa.

## 10. Casos de teste

1. Cliente do aparelho sem `Authorization`, com `withCredentials`.
2. `401 DEVICE_REVOKED` chama `onRevoked`; `401 DEVICE_NOT_PAIRED` chama `onNotPaired`.
3. Rota com `meta.device` e `public` não redireciona ao login.
4. `/dispositivo/qualquer` não cai no not-found do app.

> **Revisão 2 (2026-11-13):** com as rotas da Production 19, `/dispositivo` redireciona para a visão geral da produção do aparelho (`dispositivo-producao-visao-geral`), e o curinga chega lá pelo mesmo caminho. Os casos 3 e 4 do `router.test.ts` passaram a esperar esse destino, ainda dentro da área do aparelho.
