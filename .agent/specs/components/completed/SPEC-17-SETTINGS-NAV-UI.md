# UI 17 — Card de navegação com status e abas de rota

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-01) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | UI-01 a UI-04 (tokens, `BaseIconTile`, `BaseCard`) |
| Bloqueia     | NAV-03, Settings 04, telas das páginas de Configurações |
| Referência   | [acordo do `settings`](../../../docs/settings/ACORDO.md) decisões 2, 3 e 7; Figma "00 · Configurações" (`1433:2031`) e as abas de grupo de "01 · Meu Perfil" (`1433:2257`) |

> **Aprovação (2026-12-01):** escrita e aprovada na série de Configurações com as recomendações do agente (instrução do usuário: parar só em decisão importante).

> **Revisão 1 (2026-12-01, implementação):** frame lido pelo Figma MCP (`1433:2051`, `1439:1656`, `1433:2280`). Divergências, com a spec valendo sobre o frame (precedência combinada com a coordenação da série):
> - **Abas:** o frame tem 52 px de altura, texto 16 semibold e inativa `#5B6D83`; ficou o da spec (44 px, 14 semibold, `text-muted`), igual às abas atuais do `SettingsView` (Operational 06).
> - **Ponto do status:** o frame usa `#16A34A` (ok) e `#D97706` (atenção), sem token. Ficaram os tokens existentes mais próximos, `bg-success` (`#10B981`) e `bg-strength-fair` (`#F59E0B`); criar tokens mexeria no `style.css`, fora dos arquivos afetados. O ponto é decorativo, o texto carrega o estado.
> - **Seta:** a spec cita `text-subtle`, que não existe; ficou `text-placeholder` (slate-400).
> - **Ícone:** `BaseIconTile` `look="soft"` (fundo `danger-soft`, igual ao `#FEF2F2` do frame); raio 8 px contra 10 px do frame.
> - `BaseRouteTabs` usa o `RouterLink` em modo `custom`: o `aria-current` segue o `active` recebido, não o casamento exato da rota.
> - Fora da lista: nenhum arquivo de produção. `index.test.ts` passou a montar com um router (os dois componentes usam `RouterLink`).

---

## 1. Objetivo

Criar dois componentes base para as telas de Configurações:
- `BaseNavCard`: o card clicável da página inicial, com ícone, título, descrição, linha de status e seta;
- `BaseRouteTabs`: a linha de abas ligadas a rotas, que hoje está escrita direto no `SettingsView.vue` (Operational 06), extraída para reuso nas abas de grupo.

## 2. Escopo

**Dentro do escopo:** os dois componentes, exportados pelo `shared/components/index.ts`, com testes e stories.
**Fora do escopo:** a página inicial (Settings 04) e o layout de Configurações (NAV-03).

## 3. Inventário do Figma

| Elemento | Detalhe |
|----------|---------|
| Card | Fundo branco, borda `border`, raio 12, padding 16, altura igual na linha (grid) |
| Ícone | `BaseIconTile` 40 × 40, fundo vermelho claro, ícone 20 em `primary` |
| Título | 14 semibold, `text` |
| Descrição | 12 regular, `text-muted`, até 2 linhas |
| Status | Ponto de 6 px + texto 12 medium; verde = ok, laranja = pede atenção |
| Seta | `ChevronRight` 16, `text-subtle` |
| Abas | Altura 44, sublinhado `primary` de 2 px na ativa, texto 14 semibold; inativa `text-muted` |

## 4. Componentes

### 4.1. `BaseNavCard`

```ts
interface BaseNavCardProps {
  to: RouteLocationRaw
  title: string
  description: string
  icon: Component
  status?: { text: string; tone: 'ok' | 'attention' } | null  // null: no status line (e.g. still loading)
}
```

- Renderiza um `RouterLink` (elemento `a`) que ocupa o card inteiro, com foco visível (`focus-visible:ring-4`) e área de toque de pelo menos 44 px (decisão do documento de origem).
- O texto do status é lido pelos leitores de tela. O ponto colorido é decorativo (`aria-hidden`) e nunca é a única informação (RN-CFG-14–20: estado também por texto).
- Sem `status`, a linha não ocupa espaço.

### 4.2. `BaseRouteTabs`

```ts
interface RouteTab { label: string; to: RouteLocationRaw; active: boolean }
interface BaseRouteTabsProps { tabs: RouteTab[]; label: string }  // label: aria-label of the nav
```

- `nav` com `aria-label`; aba ativa com `aria-current="page"`; rolagem horizontal no celular (mesmo comportamento do `SettingsView` atual).
- Com uma aba ou nenhuma, não renderiza nada (decisão 3).

## 5. Arquivos afetados

| Arquivo | Ação |
|---------|------|
| `frontend/src/shared/components/BaseNavCard/{BaseNavCard.vue,BaseNavCard.test.ts,BaseNavCard.stories.ts}` | criar |
| `frontend/src/shared/components/BaseRouteTabs/{BaseRouteTabs.vue,BaseRouteTabs.test.ts,BaseRouteTabs.stories.ts}` | criar |
| `frontend/src/shared/components/index.ts` e `index.test.ts` | alterar (exportações) |
| `frontend/src/shared/components/README.md` | alterar (duas linhas) |

## 6. Critérios de aceite

- [x] Os dois componentes exportados, com stories (estados com e sem status, tom `attention`, uma aba e várias abas).
- [x] Navegação por teclado: `Tab` chega a cada card e aba, e `Enter` navega.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passando.

## 7. Casos de teste

1. `BaseNavCard` renderiza um link para `to`, com título, descrição e ícone.
2. Com `status`, mostra o texto e aplica a cor do tom; o ponto tem `aria-hidden="true"`.
3. Sem `status`, não há linha de status.
4. `BaseRouteTabs` com três abas: a ativa tem `aria-current="page"`; as outras, não.
5. `BaseRouteTabs` com uma aba: não renderiza nada.
6. `BaseRouteTabs` usa o `label` como `aria-label` do `nav`.
