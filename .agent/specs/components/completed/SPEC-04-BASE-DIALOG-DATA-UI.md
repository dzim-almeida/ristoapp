# Spec UI-04 — Diálogo, seleção e dados (Light)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-01) — revisão 2 |
| Camada       | Frontend (Vue 3 + TypeScript + Tailwind 4) |
| Dependências | UI-01 (tokens e primitivos), UI-02 (`reka-ui` e convenções do menu), UI-03 (`BaseIconButton`, `BaseTooltip`, camadas) |
| Bloqueia     | Team 04, Team 05 |
| Referência   | `docs/team/figma/` ([`LINKS.md`](../../../docs/team/figma/LINKS.md)): "Gestão de Equipe" (`225-2`), "Cadastro de Membro da Equipe" (`225-458`), "Modal de Senha Provisória" (`225-762`); [acordo do `team`](../../../docs/team/claude/MEMORY.md) decisões 23, 26 e 28 |

> **Revisão 7 (2026-11-26) — `BaseTable` em cartões ([Stock-Count 13](../../stock-count/completed/SPEC-13-FRONT-RESPONSIVE-STOCK-COUNT.md), responsivo das contagens):** prop `stacked` (padrão `false`) e slot `card`. Com os dois, a lista vira cartões (`<ul aria-label="{caption}">`, um `<li data-part="card">` por linha, `rowMuted` em `text-text-muted`), com três esqueletos de bloco ao carregar e o slot `empty` sem linhas. Sem a prop ou sem o slot, nada muda. `groupOf` e `rowExpanded` continuam só da tabela. A tela decide quando (no celular). Testes em `BaseTable.test.ts`; story `Cartoes`.

> **Revisão 6 (2026-10-08) — `BaseSelect` destacado (decisão do usuário, Inventory 05 Revisão 3):** prop `highlighted`: um filtro em uso fica com borda e texto do valor no mesmo vermelho, `primary` (4,83:1 no branco), `font-medium` e fundo branco; o erro (`invalid`) tem prioridade. O `text-text` saiu da base do gatilho e vai com cada estado: no CSS gerado ele vencia o vermelho, e o texto do filtro destacado ficava escuro. `data-highlighted` no gatilho. Substitui o selo "Filtro ativo" das listas. Teste em `BaseSelect.test.ts`.

> **Revisão 5 (2026-10-08) — tom `danger-solid` do `BaseBadge` (decisão do usuário, Inventory 07 Revisão 5):** fundo e borda `danger` (#DC2626) com texto branco (4,83:1). É o estado mais grave de uma escala; o primeiro uso é o nível "Sem estoque", que antes dividia o tom `danger` (vermelho-claro) com "Crítico". Teste em `BaseBadge.test.ts`.

> **Revisão 4 (2026-10-08) — `BaseOptionCard` sem ícone (decisão do usuário):** o cartão vira uma grade de duas colunas (`1fr auto`). A marca do rádio fica sempre na primeira linha, à direita. Sem `icon`, o título e a descrição dividem essa linha com a marca, sem a linha vazia de 18 px + 12 px que empurrava o título para baixo (Método de valoração do `inventory`). Com `icon`, nada muda: ícone e marca na primeira linha, texto numa segunda linha de largura inteira. Teste em `BaseOptionCardGroup.test.ts`.

> **Revisão 3 (2026-10-08) — ação no fim da lista do `BaseSelect` ([Inventory 07](../../inventory/completed/SPEC-07-FRONT-ADD-ITEM-INVENTORY.md) Revisão 3, decisão do usuário):** prop `action` (`SelectAction`: `label` e `icon` opcional) e evento `action`. A ação é o último item da lista, depois de um separador, em `font-semibold` e `text-brand` (4,86:1 também no destaque). Escolhê-la não muda o valor: a lista fecha e o evento sai só depois de o foco voltar ao gatilho, para um diálogo aberto por ela devolver o foco ao select. Testes em `BaseSelect.test.ts`.

> **Revisão 2 (2026-10-01) — densidade do `BaseTable` ([Team 04](../../team/completed/SPEC-04-FRONT-LIST-TEAM.md), decisão do usuário):** a tabela da equipe rolava ~30 px na horizontal numa janela de 1280 px com a sidebar aberta (cartão de 958 px). O `BaseTable` vira um *container* (`@container`) e as células usam `px-4 @5xl:px-6`: 16 px enquanto a tabela tem menos de 1024 px e os 24 px do Figma a partir daí. Depende da largura da tabela, não da janela, porque a sidebar ocupa 256 px ou 72 px. Medido no navegador: sem rolagem com cartão de 958, 1024 e 1118 px. Abaixo disso, continua a rolagem com a coluna fixa (R5, D7). Teste em `BaseTable.test.ts`.

> **Revisão 1 (2026-10-01) — implementação e medidas do Figma MCP** (frames `225-2`, `225-458`, `225-762`; a spec delega as medidas finas ao MCP, §3):

> **Revisão 2 (2026-10-14) — UI-07:** `BaseOptionCard` ganhou o tamanho `compact` (pelo `size` do grupo) e o tom `success`; `BaseIconTile` ganhou a prop `look` (`outline` padrão, `soft`, `solid`) e o tom `success`. O tamanho `default` e o `look` `outline` não mudaram.
> 1. **Tom violeta** com o hex do Figma: texto `#4f46e5`, fundo `#f6edff`, borda `#c2a8e6` (a §7 sugeria `#7c3aed`). Contrastes: violeta 4,7:1, âmbar 4,8:1, info 5,6:1 sobre o fundo suave.
> 2. **`BaseBadge` `brand` (§10.10, ponto a relatar):** o selo "Administrador" do Figma tem borda `#fb7185` e texto `#ef4444`, que fica em cerca de 3,6:1 sobre o fundo (abaixo de AA). O tom `brand` atual (borda `primary-soft-border`, texto `primary-hover`, cerca de 6:1) foi **mantido**, como a §10.10 pede ("nenhum tom existente muda"). O mesmo vale para o selo "ATIVO": texto `#059669` no Figma (cerca de 3,6:1 em 10 px), tom `success` atual mantido.
> 3. **`BaseStatCard`:** raio 12, padding 16, rótulo 12 px `text-muted` e valor 24 px bold em Inter, como no Figma (a §10.7 falava em raio 16, 13 px e `font-heading text-3xl`). O valor fica em `text-text`; o Figma pinta cada número com um tom muito escuro do cargo.
> 4. **`BaseOptionCard`:** raio 12 e `gap` de 14 px do Figma; o selecionado tem borda de 1 px mais um `ring-1 ring-inset` no tom (2 px no total, §10.6); a descrição do cartão selecionado usa `text-body`, porque `text-muted` sobre o fundo colorido fica abaixo de 4,5:1 (axe). O ícone usa o `BaseIconTile` de 40 px (o Figma tem 36).
> 5. **`BaseSelect`:** 44 px e o visual do `BaseInput` (§10.4, área de toque), não os 34 px brancos da barra de filtros do Figma. O placeholder é texto real e usa `text-muted` (o `placeholder` passaria abaixo de 4,5:1). A raiz é uma `div` em volta da `SelectRoot` da Reka, que não tem elemento próprio.
> 6. **`BaseTable`:** cabeçalho com 11 px, `tracking-wider`, fundo `surface-muted` (Figma) e texto `text-muted` (o `#94a3b8` do Figma fica em cerca de 2,6:1).
> 7. **`BaseDialog`:** `shadow-popover` (§10.1; o Figma usa uma sombra mais forte), ícone no `BaseIconTile` de 40 px (o Figma tem 48 com borda vermelha), título no `font-heading` das regras de base e descrição em 14 px. No lugar de uma prop `initialFocus`, o evento `openAutoFocus` (como o `closeAutoFocus` do `BaseDrawer`).
> 8. **`BaseCopyButton` `on-dark`:** fundo `white/5` e borda `white/20` (§10.8, "borda clara e texto branco"), sem tokens novos para o `#1e293b`/`#334155` do Figma; 36 px de altura.
> 9. **`BaseConfirmDialog` `neutral`:** sem o ícone; o confirmar é o primário vermelho nos dois tons, porque o `BaseButton` não tem outra ênfase.
> 10. **`BasePagination`:** anterior e próximo são `BaseIconButton` (focáveis com `aria-disabled` nas pontas), e não os `PaginationPrev`/`PaginationNext` da Reka, que usam o `disabled` nativo. Precisa de um `BaseTooltipProvider` acima, como todo `BaseIconButton`.
> 11. **Testes:** o jsdom não move o foco da `RovingFocus` da Reka; os casos 18 e 22 movem o foco no teste e a navegação por setas foi conferida no navegador. O `index.test.ts` trata o `BaseOptionCard` como parte de grupo e a `BasePagination` como exceção (raiz conferida no próprio teste). A story `BaseSelect/Open` desliga a regra `aria-hidden-focus`: com a lista aberta, a Reka esconde a página e mantém o foco na lista.
> 12. **D4, a validar com o design pelas stories:** paginação, select aberto, carregamento e vazio.

> **Revisão 7 (2026-11-19) — Sales 10:** `BaseOptionCard` (variante padrão) ganha o espaço opcional `badge`, ao lado da marca do rádio na primeira linha e depois do texto na ordem de leitura, pedido pelo diálogo do ritmo de Vendas (Sales 10, frame `663:558`); decisão do usuário. Sem o espaço, o cartão não muda.

> **Revisão 8 (2026-11-20) — Sales 12:** `BaseTable` ganha `groupOf(row, index)` e o espaço `group`: uma linha na largura toda (`th` com `scope="colgroup"`) antes da linha que abre um grupo, pedida pelos grupos do pareamento de Vendas (frame `649:2`); decisão do usuário. Sem `groupOf`, a tabela não muda.

> **Revisão 9 (2026-11-20) — UI 14:** `BaseTable` ganha o espaço `header-{key}` (com `column`): o conteúdo de uma célula do cabeçalho, para o marcador de saldo desatualizado ao lado de "SALDO" (Inventory 26). O padrão continua o rótulo, e `hideLabel` segue só para leitor de tela.

---

## 1. Objetivo

Criar os primitivos que as telas de equipe precisam e que ainda não existem, de forma genérica, para servirem também aos próximos módulos (estoque, compras):

| Componente | Onde aparece no Figma |
|------------|-----------------------|
| `BaseDialog` | "Senha Provisória Gerada" |
| `BaseConfirmDialog` | Não desenhado. Confirmação de desativar, excluir e gerar nova senha (Team 04) |
| `BaseSelect` | Filtros "Todos os Cargos" e "Todos os Status" |
| `BaseTable` | Lista de colaboradores |
| `BasePagination` | Não desenhado (a lista do Figma cabe numa página) |
| `BaseOptionCardGroup` | "Cargo / Nível de Permissão" (Administrador, Estoquista, Cozinheiro) |
| `BaseStatCard` | "Total de Colaboradores", "Administradores", "Estoquistas", "Cozinheiros" |
| `BaseCopyButton` | "Copiar Senha" |
| `BaseSkeleton` | Não desenhado. Carregamento da tabela e dos indicadores |

E ampliar dois existentes: `BaseBadge` (tons de cargo e status, ponto de status) e `BaseIconTile` (tons dos indicadores).

## 2. Escopo

**Dentro do escopo**
- Tokens novos (§7), os nove componentes acima e as ampliações do `BaseBadge` e do `BaseIconTile`.
- Stories, testes unitários e verificação de acessibilidade (axe), como nas UI-01 a UI-03.

**Fora do escopo**
- Qualquer texto, cargo ou regra do `team`. Os componentes não sabem o que é um "cozinheiro"; a Team 04 e a Team 05 os configuram.
- O painel escuro da senha ("SENHA TEMPORÁRIA" com o texto em verde): é uma composição da Team 05 com o `BaseCopyButton`, não um primitivo.
- Ordenação por coluna, seleção de linhas e colunas redimensionáveis na tabela.
- Tema escuro.

---

## 3. Inventário: o que o Figma mostra

| Elemento | Detalhe visível (1280 × 1024) |
|----------|-------------------------------|
| Indicador | Cartão branco, borda, raio ~16 px, rótulo em 13 px `text-body`, número grande em `font-heading` bold, ícone num quadrado de 40 px à direita, em cor por cargo: neutro, vermelho, violeta, âmbar |
| Filtros | Busca (`BaseInput` com lupa, já existe), dois selects de 44 px com seta, contador "Exibindo N membros" à direita |
| Tabela | Cabeçalho em maiúsculas pequenas `text-muted`, linhas de ~64 px separadas por borda, avatar + nome + e-mail na primeira coluna, selo de cargo com ícone, selo de status em pílula maiúscula com ponto, data, ações (`⋮` ou cadeado) |
| Selo de cargo | Borda e texto na cor do cargo, fundo suave: vermelho (Administrador), violeta (Estoquista), âmbar (Cozinheiro); cinza para linha inativa |
| Selo de status | Pílula verde "ATIVO" com ponto; cinza "INATIVO" |
| Cartões de opção | Três colunas, ícone em quadrado colorido, título, descrição em duas linhas, rádio no canto; o selecionado ganha fundo e borda violeta |
| Diálogo | ~512 px, raio ~16 px, ícone em quadrado vermelho + título, X no canto, corpo, rodapé com fundo cinza e botão à direita |
| Copiar | Botão escuro com ícone `Copy` e texto "Copiar Senha" sobre fundo `slate-900` |

**Medidas finas** (cores exatas, espaçamentos, tamanhos de fonte) são lidas pelo Figma MCP na implementação (skill `design` §1.1), como na UI-03 revisão 3. Os valores desta spec são o ponto de partida.

---

## 4. Recomendações

| # | Recomendação | Motivo |
|---|--------------|--------|
| R1 | **Reka UI** para diálogo (`Dialog`), confirmação (`AlertDialog`), select (`Select`), cartões de opção (`RadioGroup`) e paginação (`Pagination`) | Foco preso e devolvido, `Esc`, setas do teclado e papéis ARIA corretos, como nas UI-02 e UI-03. Já instalada |
| R2 | **Tabela em `<table>` nativa**, sem Reka | Uma tabela de dados não precisa de comportamento; a semântica nativa é a mais acessível |
| R3 | **`BaseConfirmDialog` separado do `BaseDialog`** | Confirmação destrutiva usa `role="alertdialog"`, não fecha clicando fora e foca o botão de cancelar. Misturar isso no `BaseDialog` encheria a API de exceções |
| R4 | **Cores por "tom", nunca por domínio** | `tone="violet"`, e não `tone="stockist"`. Mesmo princípio da UI-01 (R7): a feature escolhe o tom |
| R5 | **Tabela que rola na horizontal abaixo de 768 px**, sem versão em cartões | É o comportamento mais simples que não quebra; uma lista em cartões para celular é decisão de tela (Team 04), se o design pedir |

---

## 5. Dependências novas

Nenhuma. `reka-ui` (UI-02) e `@lucide/vue` (UI-01) já estão instaladas.

| Ícone (`@lucide/vue`) | Uso |
|-----------------------|-----|
| `ChevronDown`, `Check` | Select |
| `ChevronLeft`, `ChevronRight`, `Ellipsis` | Paginação |
| `Copy`, `Check`, `TriangleAlert` | Copiar e confirmação |

---

## 6. Estrutura de arquivos

```
frontend/src/shared/
├── assets/style.css                      # ALTERAR — tokens da §7
└── components/
    ├── index.ts                          # ALTERAR — exportar os novos
    ├── index.test.ts                     # ALTERAR — exceções de elemento raiz (diálogos teleportados)
    ├── BaseBadge/BaseBadge.vue           # ALTERAR — tons e prop dot (§10.10)
    ├── BaseIconTile/BaseIconTile.vue     # ALTERAR — tons (§10.11)
    ├── BaseDialog/                       # CRIAR — .vue, .stories.ts, .test.ts
    ├── BaseConfirmDialog/                # CRIAR
    ├── BaseSelect/                       # CRIAR
    ├── BaseTable/                        # CRIAR — BaseTable.vue + types.ts
    ├── BasePagination/                   # CRIAR
    ├── BaseOptionCardGroup/              # CRIAR — BaseOptionCardGroup.vue + BaseOptionCard.vue
    ├── BaseStatCard/                     # CRIAR
    ├── BaseCopyButton/                   # CRIAR
    └── BaseSkeleton/                     # CRIAR
```

Cada pasta segue a UI-01: componente, story e teste lado a lado.

---

## 7. Tokens de design — `shared/assets/style.css`

```css
:root {
  /* Tons de apoio (cargos, status, indicadores). Hex exatos do Figma na implementação:
     a paleta do Tailwind 4 difere do Figma (skill `design` §2.1). */
  --rs-violet: #7c3aed;           --rs-violet-soft: #f5f3ff;  --rs-violet-border: #ddd6fe;
  --rs-amber: #b45309;            --rs-amber-soft: #fffbeb;   --rs-amber-border: #fde68a;
  --rs-info: #0369a1;             --rs-info-soft: #f0f9ff;    --rs-info-border: #bae6fd;
  --rs-secret: #0f172a;           /* fundo do painel de segredo (slate-900) */
  --rs-secret-text: #34d399;      /* texto do segredo (emerald-400): cerca de 9:1 sobre --rs-secret */
}

@theme inline {
  --color-violet: var(--rs-violet);   --color-violet-soft: var(--rs-violet-soft);   --color-violet-border: var(--rs-violet-border);
  --color-amber: var(--rs-amber);     --color-amber-soft: var(--rs-amber-soft);     --color-amber-border: var(--rs-amber-border);
  --color-info: var(--rs-info);       --color-info-soft: var(--rs-info-soft);       --color-info-border: var(--rs-info-border);
  --color-secret: var(--rs-secret);   --color-secret-text: var(--rs-secret-text);
}

@theme {
  --animate-dialog-in: dialog-in 180ms ease-out;
  --animate-dialog-out: dialog-out 140ms ease-in;
  @keyframes dialog-in  { from { opacity: 0; transform: scale(0.96); } to { opacity: 1; transform: scale(1); } }
  @keyframes dialog-out { from { opacity: 1; transform: scale(1); } to { opacity: 0; transform: scale(0.96); } }
}
```

- **Contraste mínimo de 4,5:1** para todo texto de tom sobre o fundo suave correspondente. O âmbar do texto é o 700 (o 600 do Figma fica abaixo de 4,5:1 sobre o fundo suave); ver D3.
- O fundo escurecido do diálogo reaproveita o `bg-overlay` da UI-03.
- **Camadas:** diálogos em `z-40`, como a gaveta (UI-03 §7.1). O conteúdo do select abre em `z-50`, como os menus.

---

## 8. Convenções

Valem as convenções da §8 das UI-01, UI-02 e UI-03. Além delas:

- **Teleporte:** `BaseDialog`, `BaseConfirmDialog` e o conteúdo do `BaseSelect` são renderizados no `body` (portal da Reka). O `index.test.ts` registra as exceções de elemento raiz, como o `BaseDropdownMenu`.
- **Estados de foco e destaque** dos itens do select seguem o aprendizado da UI-02: um só estilo em `data-highlighted:`, igual para teclado e mouse (`docs/components/learn/2026-09-29-reka-roving-focus-no-focus-visible-style.md`).
- **Opção desabilitada focável** (cartão de opção, item de select): `aria-disabled` com `as-child`, nunca o `disabled` da Reka (`docs/components/learn/2026-09-29-reka-disabled-focusable-item.md`).
- **Testes que abrem e fecham diálogos e selects:** `attachTo: document.body` e `vi.waitFor` para o foco devolvido (`docs/components/learn/2026-09-29-reka-async-close-in-tests-and-browser.md`).
- **Movimento:** animações desligadas com `motion-reduce:animate-none`.
- **Toque:** áreas clicáveis de no mínimo 44 × 44 px (D1 da UI-01).

---

## 9. Divergências do Figma e decisões

| # | Divergência | Decisão adotada |
|---|-------------|-----------------|
| D1 | Rodapé do diálogo com fundo cinza e borda | Mantido: slot `footer` com fundo `surface-muted` e borda superior |
| D2 | Selo de status com ponto, sem texto alternativo | Prop `dot` no `BaseBadge`; o ponto é decorativo, o texto do selo carrega o significado |
| D3 | Âmbar do cargo "Cozinheiro" | Texto em âmbar 700 (`--rs-amber`), para 4,5:1 sobre o fundo suave. A borda e o ícone podem usar o tom do Figma |
| D4 | Paginação, select aberto, estados de carregamento e vazio não desenhados | Definidos nesta spec (§10.4, §10.5, §10.9, §10.3). **Validar com o design** pelas stories |
| D5 | Cartão de opção selecionado em violeta para "Estoquista" | O selecionado usa o **tom da própria opção** (vermelho para Administrador, violeta para Estoquista, âmbar para Cozinheiro). O Figma mostra só um caso |
| D6 | Diálogo sem foco inicial definido | Foco no primeiro elemento focável do corpo (no caso da senha, o botão "Copiar Senha"). Quem usa pode mudar com `initialFocus` |
| D7 | Tabela sem comportamento no celular | Rola na horizontal (R5), com a primeira coluna fixa à esquerda (`sticky left-0`) para o nome não sumir |
| D8 | Texto da senha no Figma em fonte mono verde sobre fundo escuro | Tokens `secret` e `secret-text` (§7), usados pela Team 05. Contraste de cerca de 9:1 |

---

## 10. Especificação

Ordem sugerida: tokens → `BaseSkeleton` → ampliações de `BaseBadge` e `BaseIconTile` → `BaseStatCard` → `BaseCopyButton` → `BaseDialog` → `BaseConfirmDialog` → `BaseSelect` → `BaseOptionCardGroup` → `BaseTable` → `BasePagination` → stories → testes.

### 10.1. `BaseDialog`

Envolve `DialogRoot`, `DialogPortal`, `DialogOverlay`, `DialogContent`, `DialogTitle`, `DialogDescription` e `DialogClose` da Reka.

| Prop / model | Tipo | Padrão | Descrição |
|--------------|------|--------|-----------|
| `v-model:open` | `boolean` | `false` | Aberto ou fechado |
| `title` | `string` | — | Título visível e nome acessível (obrigatório) |
| `description` | `string` | — | Texto curto abaixo do título, ligado por `aria-describedby` |
| `icon` | `Component` | — | Ícone num `BaseIconTile` à esquerda do título |
| `iconTone` | tons do `BaseIconTile` | `'brand'` | Cor do ícone |
| `size` | `'sm' \| 'md' \| 'lg'` | `'md'` | 400, 512 ou 640 px, nunca mais que `100vw - 32px` |
| `dismissible` | `boolean` | `true` | Com `false`, não fecha com `Esc`, clique fora nem X: só por uma ação do rodapé |
| `closeLabel` | `string` | `'Fechar'` | Nome do X |

| Slot | Uso |
|------|-----|
| `default` | Corpo |
| `footer` | Ações, alinhadas à direita, sobre fundo `surface-muted` (D1) |

| Evento | Quando |
|--------|--------|
| `close` | Depois de fechar, por qualquer meio. A Team 05 usa para descartar a senha (decisão 26) |

- Painel `bg-surface`, `rounded-2xl`, `shadow-popover`, centralizado; no celular, encosta 16 px nas laterais. Corpo com rolagem própria se passar da altura da tela (`max-h-[calc(100dvh-32px)]`).
- X com o `BaseIconButton` (`hoverTone="brand"`, UI-03 revisão 5), no canto superior direito, alinhado ao título.
- **Comportamento (Reka):** foco preso, rolagem da página travada, foco devolvido a quem abriu.

### 10.2. `BaseConfirmDialog`

Envolve o `AlertDialog` da Reka.

| Prop / model | Tipo | Padrão | Descrição |
|--------------|------|--------|-----------|
| `v-model:open` | `boolean` | `false` | |
| `title` | `string` | — | Pergunta, verbo primeiro ("Desativar o acesso de Marcos Silva?") |
| `confirmLabel` | `string` | — | Texto do botão de confirmar ("Desativar") |
| `cancelLabel` | `string` | `'Cancelar'` | |
| `tone` | `'danger' \| 'neutral'` | `'danger'` | `danger`: botão de confirmar vermelho e ícone `TriangleAlert` |
| `loading` | `boolean` | `false` | Botão de confirmar com `BaseSpinner`; os dois botões ficam bloqueados e o diálogo não fecha |

| Slot | Uso |
|------|-----|
| `default` | Consequência, numa ou duas frases ("Ele sai do sistema em até 15 minutos.") |

| Evento | Quando |
|--------|--------|
| `confirm` | Clique em confirmar. **Não fecha sozinho**: quem usa fecha quando a ação terminar, para mostrar erro no lugar se ela falhar |

- `role="alertdialog"`. Não fecha clicando fora. `Esc` e "Cancelar" fecham (a não ser com `loading`).
- **Foco inicial no "Cancelar"**: o `Enter` acidental não executa a ação destrutiva.

### 10.3. `BaseSkeleton`

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `shape` | `'line' \| 'circle' \| 'block'` | `'line'` | |
| `width`, `height` | classes Tailwind | por forma | Ex.: `w-32`, `h-4` |

- Fundo `surface-strong`, `animate-pulse` (desligado com `motion-reduce`). `aria-hidden="true"`: quem usa anuncia o carregamento (ex.: `aria-busy` na tabela).

### 10.4. `BaseSelect`

Envolve `SelectRoot`, `SelectTrigger`, `SelectValue`, `SelectPortal`, `SelectContent`, `SelectViewport`, `SelectItem`, `SelectItemText` e `SelectItemIndicator` da Reka.

| Prop / model | Tipo | Padrão | Descrição |
|--------------|------|--------|-----------|
| `v-model` | `string \| null` | `null` | Valor escolhido |
| `options` | `SelectOption[]` | — | Opções, na ordem |
| `placeholder` | `string` | — | Texto com `null` quando não há opção para `null` |
| `label` | `string` | — | Nome acessível quando não há `BaseField` em volta (filtros) |
| `leadingIcon` | `Component` | — | Ícone à esquerda |
| `invalid`, `disabled` | `boolean` | `false` | Como no `BaseInput` |

```ts
export interface SelectOption {
  value: string | null   // null = "todos" / sem filtro
  label: string
  disabled?: boolean
}
```

- **Gatilho** com o mesmo visual do `BaseInput` (44 px, `rounded-xl`, estados da UI-01 §10.4) e `ChevronDown` à direita.
- **Lista** com `shadow-popover`, `rounded-xl`, largura mínima igual à do gatilho, item com `Check` no selecionado, destaque `data-highlighted:` igual ao menu (UI-02 revisão 4).
- **Valor `null`:** a Reka não aceita string vazia como valor de item. O componente converte `null` num valor interno reservado (`__null__`) e devolve `null` no `v-model`. Assim, "Todos os Cargos" é uma opção comum com `value: null`.
- Dentro de um `BaseField`, herda `id`, `aria-describedby` e `aria-invalid`, como o `BaseInput`.
- Teclado da Reka: abre com `Enter`, `Espaço` e setas; busca por digitação; `Esc` fecha e devolve o foco.

### 10.5. `BasePagination`

Envolve `PaginationRoot`, `PaginationList`, `PaginationListItem`, `PaginationEllipsis`, `PaginationPrev` e `PaginationNext` da Reka.

| Prop / model | Tipo | Padrão | Descrição |
|--------------|------|--------|-----------|
| `v-model:page` | `number` | `1` | Página atual, a partir de 1 |
| `pageSize` | `number` | — | Itens por página |
| `total` | `number` | — | Total de itens (`meta.total_items` da CORE-01) |
| `label` | `string` | `'Paginação'` | Nome do `<nav>` |

- `<nav aria-label>`: botões anterior e próximo (`BaseIconButton`, com "Página anterior" e "Próxima página"), números com reticências (1 … 4 5 6 … 12), página atual com `aria-current="page"` e destaque `primary`.
- Texto "Página 2 de 12" ao lado, que no celular substitui os números.
- **Com uma página só, não aparece.** Com `total = 0`, também não.
- Anterior e próximo ficam desabilitados (focáveis, `aria-disabled`) na primeira e na última página.

### 10.6. `BaseOptionCardGroup` e `BaseOptionCard`

Envolve `RadioGroupRoot` e `RadioGroupItem` da Reka.

| `BaseOptionCardGroup` | Tipo | Padrão | Descrição |
|-----------------------|------|--------|-----------|
| `v-model` | `string \| null` | `null` | Opção escolhida |
| `legend` | `string` | — | Título do grupo (`<fieldset>` + `<legend>`, ou `aria-labelledby` de um título existente) |
| `columns` | `1 \| 2 \| 3` | `3` | Colunas a partir de 768 px; abaixo, sempre 1 |
| `invalid` | `boolean` | `false` | Borda `danger` nos cartões não escolhidos e `aria-invalid` no grupo |
| `required` | `boolean` | `false` | `aria-required` |

| `BaseOptionCard` | Tipo | Padrão | Descrição |
|------------------|------|--------|-----------|
| `value` | `string` | — | |
| `title` | `string` | — | Nome da opção |
| `description` | `string` | — | Texto abaixo, ligado por `aria-describedby` |
| `icon` | `Component` | — | Ícone num `BaseIconTile` |
| `tone` | tons do `BaseIconTile` | `'neutral'` | Cor do ícone e do estado selecionado (D5) |
| `disabled` | `boolean` | `false` | Focável e não selecionável (§8) |

- Cartão `rounded-2xl`, borda `border`, fundo `surface`, altura igual entre os cartões da linha; círculo de rádio no canto superior direito.
- Selecionado: fundo `{tone}-soft`, borda `{tone}-border` de 2 px (sem mudar o tamanho do cartão), rádio preenchido no tom.
- Hover: borda `border-strong`. Foco: anel neutro da UI-01 no cartão inteiro.
- Teclado da Reka: `Tab` entra no grupo, setas trocam a opção.
- Dentro de um `BaseField`, a mensagem de erro do campo fica ligada ao grupo.

### 10.7. `BaseStatCard`

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `label` | `string` | — | Rótulo ("Administradores") |
| `value` | `number \| string` | — | Valor |
| `icon` | `Component` | — | Ícone num `BaseIconTile` à direita |
| `tone` | tons do `BaseIconTile` | `'neutral'` | |
| `loading` | `boolean` | `false` | Mostra um `BaseSkeleton` no lugar do valor |

- `BaseCard` de raio 16 px, rótulo em `text-sm text-body`, valor em `font-heading text-3xl font-bold text-text` com números tabulares (`tabular-nums`).
- Semântica: o rótulo e o valor formam um par (`<dl>` com `<dt>` e `<dd>`). Uma linha de indicadores é uma lista (`<ul>`) montada por quem usa.
- Números formatados com `Intl.NumberFormat('pt-BR')` quando `value` é número.

### 10.8. `BaseCopyButton`

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `value` | `string` | — | Texto a copiar |
| `label` | `string` | `'Copiar'` | Texto do botão |
| `copiedLabel` | `string` | `'Copiado!'` | Texto por 2 s depois de copiar |
| `variant` | `'secondary' \| 'on-dark'` | `'secondary'` | `on-dark`: borda clara e texto branco, para o painel escuro do Figma |

| Evento | Quando |
|--------|--------|
| `copied` | Cópia feita |
| `error` | A Clipboard API falhou ou não existe |

- Usa `navigator.clipboard.writeText`. Depois de copiar, troca o ícone para `Check` e o texto para `copiedLabel` por 2 s, e anuncia "Copiado" numa região `aria-live="polite"` (decisão 26: confirmação visível).
- **Falha** (navegador sem permissão, contexto sem HTTPS): o texto vira "Não foi possível copiar" por 3 s e o evento `error` sai, para quem usa selecionar o texto e orientar a cópia manual. Nunca finge sucesso.
- O componente **não guarda** o valor além da prop e nunca o loga.

### 10.9. `BaseTable`

Componente genérico (`<script setup lang="ts" generic="Row">`).

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `columns` | `TableColumn[]` | — | Colunas, na ordem |
| `rows` | `Row[]` | — | Linhas |
| `rowKey` | `(row: Row) => string` | — | Chave estável de cada linha |
| `caption` | `string` | — | Nome da tabela para leitores de tela (`<caption class="sr-only">`) |
| `loading` | `boolean` | `false` | Mostra `skeletonRows` linhas de `BaseSkeleton` e `aria-busy="true"` |
| `skeletonRows` | `number` | `5` | |
| `rowMuted` | `(row: Row) => boolean` | — | Linha com texto atenuado (o Figma atenua a linha inativa) |
| `stickyFirstColumn` | `boolean` | `true` | Primeira coluna fixa ao rolar na horizontal (D7) |

```ts
export interface TableColumn {
  key: string
  label: string
  align?: 'start' | 'end' | 'center'
  width?: string          // classe Tailwind, ex.: 'w-32'
  hideLabel?: boolean     // cabeçalho só para leitores de tela (ex.: "Ações")
}
```

| Slot | Uso |
|------|-----|
| `cell-{key}` | Conteúdo da célula; recebe `{ row }`. Sem o slot, mostra `row[key]` como texto |
| `empty` | Conteúdo quando `rows` está vazio e não está carregando (ex.: `BaseEmptyState` da NAV-01) |

- `<table>` dentro de um contêiner `overflow-x-auto` com borda e `rounded-2xl`. Cabeçalho `<th scope="col">` em `text-xs font-semibold uppercase tracking-wide text-muted`, fundo `surface`. Linhas com `border-t border-border`, altura mínima de 64 px, hover `bg-surface-muted`.
- Sem linha clicável: as ações ficam em botões dentro das células, cada uma com nome próprio.
- Linha atenuada (`rowMuted`): texto em `text-muted`, sem mudar a semântica.

### 10.10. `BaseBadge` — ampliação (ALTERAR)

| Mudança | Detalhe |
|---------|---------|
| Tons novos | `violet`, `amber`, `info`: fundo `{tone}-soft`, borda `{tone}-border`, texto `{tone}` |
| Tom `brand` com borda | O selo "Administrador" do Figma: fundo `primary-soft`, borda `primary-soft-border`, texto `brand`. Conferir se o `brand` atual já tem esse visual; se não, ajustar sem mudar as telas da UI-01 |
| Prop `dot` | Ponto de 6 px na cor do texto, à esquerda, decorativo (D2) |

Nenhum tom existente muda de visual.

### 10.11. `BaseIconTile` — ampliação (ALTERAR)

Tons novos `violet` e `amber` (fundo `{tone}-soft`, borda `{tone}-border`, ícone `{tone}`), além dos atuais `brand` e `neutral`.

---

## 11. Storybook

Uma story por estado relevante de cada componente, com o axe ligado (regras de página exceto `region`, como na UI-03):

- `BaseDialog`: padrão, com ícone, sem `dismissible`, conteúdo longo com rolagem, celular.
- `BaseConfirmDialog`: `danger`, `neutral`, `loading`.
- `BaseSelect`: fechado, aberto (`play`), com valor `null`, inválido, desabilitado, com opção desabilitada.
- `BasePagination`: 1 página (vazio), 3 páginas, 12 páginas no meio, celular.
- `BaseOptionCardGroup`: as três opções do Figma (com textos de exemplo), nenhuma escolhida, inválido, com opção desabilitada, celular.
- `BaseStatCard`: os quatro tons, carregando.
- `BaseCopyButton`: padrão, `on-dark` sobre `bg-secret`, sucesso e falha (Clipboard simulada).
- `BaseTable`: dados de exemplo genéricos com avatar e selos, carregando, vazia, linha atenuada, rolagem horizontal no celular.
- `BaseBadge` e `BaseIconTile`: todos os tons, com e sem `dot`.

Os textos de exemplo das stories não usam nomes de domínio fixos no componente: ficam só na story.

## 12. Critérios de aceite

- [x] Os nove componentes novos exportados pelo `index.ts`; `index.test.ts` com as exceções de elemento raiz justificadas.
- [x] Só `shared/components/` importa `reka-ui` (`npm run lint`).
- [x] Diálogos prendem e devolvem o foco, travam a rolagem e respeitam `dismissible`; o `BaseConfirmDialog` foca "Cancelar", não fecha clicando fora nem enquanto `loading`, e não fecha sozinho no `confirm`.
- [x] `BaseSelect` aceita `null` como valor de opção e devolve `null` no `v-model`; abre e navega pelo teclado.
- [x] `BaseOptionCardGroup` funciona com setas, mostra o estado selecionado no tom da opção e expõe `aria-invalid`/`aria-required`.
- [x] `BasePagination` some com uma página, desabilita anterior e próximo nas pontas e marca a atual com `aria-current`.
- [x] `BaseTable` renderiza colunas e slots, estados de carregamento (`aria-busy`) e vazio, e rola na horizontal com a primeira coluna fixa.
- [x] `BaseCopyButton` copia, confirma por 2 s e anuncia; na falha, avisa e emite `error`, sem fingir sucesso.
- [x] Contraste de 4,5:1 em todos os textos dos tons novos.
- [x] Axe sem violações em todas as stories.
- [x] Animações desligadas com movimento reduzido.

## 13. Casos de teste

Um arquivo `*.test.ts` por componente (Vitest + @vue/test-utils + jsdom).

| # | Componente | Cenário | Resultado esperado |
|---|------------|---------|--------------------|
| 01 | `BaseDialog` | Abrir | Foco no primeiro elemento focável do corpo; `role="dialog"`, `aria-labelledby` no título |
| 02 | `BaseDialog` | `Esc`, clique fora e X | Fecha e emite `close`; foco volta ao gatilho |
| 03 | `BaseDialog` | `dismissible=false` + `Esc` e clique fora | Continua aberto; sem X |
| 04 | `BaseDialog` | Com `description` | `aria-describedby` aponta para ela |
| 05 | `BaseConfirmDialog` | Abrir | `role="alertdialog"`, foco em "Cancelar" |
| 06 | `BaseConfirmDialog` | Clicar em confirmar | Emite `confirm`; continua aberto |
| 07 | `BaseConfirmDialog` | `loading` + `Esc` | Continua aberto; botões bloqueados |
| 08 | `BaseConfirmDialog` | Clique fora | Continua aberto |
| 09 | `BaseSelect` | Escolher uma opção pelo teclado | `v-model` com o valor; lista fecha; foco no gatilho |
| 10 | `BaseSelect` | Escolher a opção `null` | `v-model = null`; gatilho mostra o rótulo dela |
| 11 | `BaseSelect` | Opção desabilitada | Focável pelas setas, não selecionável |
| 12 | `BaseSelect` | Dentro de `BaseField` com erro | `aria-invalid` e `aria-describedby` no gatilho |
| 13 | `BaseSelect` | Só com `label` | Nome acessível do gatilho igual ao `label` |
| 14 | `BasePagination` | `total=20`, `pageSize=20` | Nada renderizado |
| 15 | `BasePagination` | 12 páginas, página 6 | 1 … 5 6 7 … 12; `aria-current` na 6 |
| 16 | `BasePagination` | Clicar em "Próxima página" | `update:page` com 7 |
| 17 | `BasePagination` | Primeira página | "Página anterior" com `aria-disabled`, focável, sem emitir |
| 18 | `BaseOptionCardGroup` | Setas entre as opções | Seleção muda; `aria-checked` certo |
| 19 | `BaseOptionCardGroup` | Opção selecionada com `tone="violet"` | Classes `bg-violet-soft` e `border-violet-border` |
| 20 | `BaseOptionCardGroup` | `invalid` e `required` | `aria-invalid="true"`, `aria-required="true"` |
| 21 | `BaseOptionCardGroup` | Descrição | `aria-describedby` do item aponta para ela |
| 22 | `BaseOptionCardGroup` | Opção desabilitada | Focável, não selecionável |
| 23 | `BaseStatCard` | `value=1234` | "1.234"; `<dt>` com o rótulo e `<dd>` com o valor |
| 24 | `BaseStatCard` | `loading` | Skeleton no lugar do valor |
| 25 | `BaseCopyButton` | Clipboard simulada com sucesso | `writeText` com o valor; texto "Copiado!"; `aria-live` anuncia; volta após 2 s (timers falsos) |
| 26 | `BaseCopyButton` | Clipboard rejeita | "Não foi possível copiar"; emite `error`; nunca "Copiado!" |
| 27 | `BaseCopyButton` | Sem `navigator.clipboard` | Mesmo resultado de 26 |
| 28 | `BaseTable` | Colunas e linhas | `<th scope="col">` com os rótulos; uma `<tr>` por linha com `rowKey` |
| 29 | `BaseTable` | Slot `cell-name` | Conteúdo do slot na coluna; recebe `row` |
| 30 | `BaseTable` | `hideLabel` | Cabeçalho com texto em `sr-only` |
| 31 | `BaseTable` | `loading` | `aria-busy="true"` e `skeletonRows` linhas |
| 32 | `BaseTable` | `rows=[]` sem `loading` | Slot `empty` |
| 33 | `BaseTable` | `rowMuted` | Classe `text-muted` só nas linhas marcadas |
| 34 | `BaseTable` | `caption` | `<caption>` presente |
| 35 | `BaseBadge` | Tons novos e `dot` | Classes do tom; ponto com `aria-hidden` |
| 36 | `BaseIconTile` | Tons novos | Classes do tom |
| 37 | `BaseSkeleton` | Renderizar | `aria-hidden="true"`, classe `motion-reduce:animate-none` |
| 38 | Todos | `index.test.ts` | Elemento raiz único, menos as exceções registradas |

> **Revisão (2026-11-20) — UI 15:** a barra de busca e filtros passa a ser o `BaseFilterBar` (uma linha quando cabe; senão a busca na largura total e os filtros embaixo) e o contador "Exibindo N ..." sai da barra, a pedido do usuário: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](SPEC-15-FILTER-BAR-UI.md).
