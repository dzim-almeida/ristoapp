# `frontend/src/features/operational/` — Aparelho compartilhado da cozinha e PIN

> Gestão dos aparelhos (admin), PIN pessoal e o fluxo do próprio aparelho.

## Propósito

Duas partes: as telas de Configurações (aparelhos, código de pareamento, alertas de segurança e meu PIN) e a pasta `device/`, que roda no aparelho pareado, sem sessão de usuário, com guard próprio.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `operationalSettingsRoutes` (Dispositivos operacionais e Meu PIN, páginas de Configurações) e `operationalDeviceRoutes` |
| `views/` | `DevicesView` e `MyPinView` |
| `device/` | Fluxo do aparelho: pareamento, aparelho revogado, tela do aparelho, `guard.ts` (nunca abre sessão de usuário), `service.ts` e `pair.schema.ts` |
| `components/` | Tabela e menu de aparelhos, diálogos de criar e de código de pareamento, alertas de segurança e formulário do PIN |
| `composables/` | `useDevices`, `useDeviceActions` e `useMyPin` |
| `service.ts` | `operationalService`: chamadas de gestão de aparelhos e PIN |
| `schemas/` | Schemas zod de aparelho e do PIN |
| `types.ts` | `Device`, `DeviceStatus`, `PairingCode`, `SecurityAlert`, `DeviceAction` |
| `constants.ts` | Chaves de cache, nomes de rota e rótulos de status |
| `utils.ts` | Código de pareamento, contagem regressiva, minutos de bloqueio e texto dos alertas |

## Dependências

- Camadas, em uma direção só: `views → components/composables → store/service → schemas/types → shared/api` ([regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Usa `shared/` (componentes `Base*`, cliente HTTP, utilitários).
- Usa o cliente do aparelho (`shared/api/device.ts`) e `DeviceLayout`; a sessão de usuário não é aberta no aparelho.
- Nenhuma outra feature importa esta.

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/features/operational`.

## Docs e specs

- [`operational/SUMMARY.md`](../../../../.agent/docs/operational/SUMMARY.md): estado atual
- [`specs/operational/`](../../../../.agent/specs/operational/README.md): índice e ordem das specs
