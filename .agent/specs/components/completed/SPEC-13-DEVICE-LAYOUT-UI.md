# UI 13 — Layout do dispositivo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Frontend (`shared/layout`, Storybook) |
| Dependências | UI-03 |
| Bloqueia     | NAV-02 |
| Referência   | [acordo do `operational`](../../../docs/operational/ACORDO.md) decisões 34, 37, 41; previews `svg/24`, `svg/26`; série do `operational` ([roteiro](../../operational/ROTEIRO-IMPLEMENTACAO.md)) |

> **Revisão 1 (2026-11-13):** implementação.
> - **Reaproveitamento sem cópia:** o `DeviceLayout` fornece um escopo de navegação (`NAVIGATION_SCOPE`: `device: true` e a rota inicial `dispositivo`) e monta o próprio `MainLayout`. O `useNavigation` lê esse escopo (padrão: o app) e lista só as rotas com `meta.device` no aparelho e só as sem ele no app. `AppSidebarContent` mostra o `DeviceSidebarCard` e `AppHeader` esconde notificações e o menu de conta quando o escopo é o do aparelho. No app nada muda.
> - **Estado do aparelho antecipado da NAV-02:** `shared/api/device.ts` nasce aqui só com `deviceState`, `setDeviceState` e `clearDeviceState`; a NAV-02 acrescenta o cliente.
> - `RouteMeta.device` e `DEVICE_HOME_ROUTE_NAME` em `MainLayout/navigation.ts`.
> - Cartão: ícone `Tablet` no `BaseAvatar`, "Dispositivo operacional" e o nome; esqueleto (`BaseSkeleton`) sem nome; recolhido, só o ícone com o nome no tooltip.
> - Fora da lista: `AppSidebarContent.vue`, `AppHeader.vue`, `navigation.ts`, `DeviceSidebarCard.vue`, `shared/api/device.ts`.
> - Verificação visual no Storybook em 1440 × 900 e 390 × 844 (gaveta aberta), sem rolagem horizontal; tablet segue a gaveta do `MainLayout` abaixo de 1024 px.

## 1. Objetivo

Criar a casca das telas do aparelho, `DeviceLayout`. Ela tem o mesmo desenho do `MainLayout` (barra lateral, breadcrumb e área de conteúdo), mas mostra só o menu do aparelho e o cartão com o nome do aparelho, sem pessoa, avatar, papel ou conta.

## 2. Escopo

**Dentro do escopo**
- `DeviceLayout.vue`, com menu montado das rotas filhas com `meta.nav`, como o `MainLayout`.
- Cartão inferior com "Dispositivo operacional" e o nome do aparelho, lido do estado do dispositivo em `shared/api/device` (NAV-02). Antes de carregar, o cartão fica em esqueleto.
- Responsivo: no celular, a barra lateral vira gaveta, como no `MainLayout`.

**Fora do escopo**
- Guarda e estado do aparelho: NAV-02 e Operational 08.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/layout/DeviceLayout/DeviceLayout.vue` (+ `.stories.ts`, `.test.ts`) | criar | Casca |
| `frontend/src/shared/layout/MainLayout/useNavigation.ts` | alterar | Aceitar a lista de rotas-base como parâmetro, para o `DeviceLayout` reaproveitar (sem mudar o `MainLayout`) |

## 6. Especificação técnica

- Nenhum nome de pessoa, avatar, papel ou botão de sair (decisão 41).
- O cartão do aparelho usa o ícone de dispositivo e os tokens do cartão de usuário.
- Para não duplicar, reaproveita as peças internas do `MainLayout` (barra, breadcrumb, gaveta) que já existem.

## 9. Critérios de aceite

- [x] O menu mostra só as rotas filhas com `meta.nav`.
- [x] O cartão mostra o nome do aparelho e nunca uma pessoa.
- [x] O `MainLayout` não muda de comportamento.
- [x] Verificação visual nos quatro tamanhos de referência, sem rolagem horizontal.

## 10. Casos de teste

1. Menu com duas rotas filhas renderiza dois itens.
2. Cartão com o nome "Bancada quente".
3. Sem nome carregado, o cartão fica em esqueleto.
4. Nenhum avatar nem menu de conta no DOM.
