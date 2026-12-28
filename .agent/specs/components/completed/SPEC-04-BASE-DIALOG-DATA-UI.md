# Spec UI-04 — Diálogo, seleção e dados (Light)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-01) — revisão 2 |
| Camada       | Frontend (Vue 3 + TypeScript + Tailwind 4) |
| Dependências | UI-01 (tokens e primitivos), UI-02 (`reka-ui` e convenções do menu), UI-03 (`BaseIconButton`, `BaseTooltip`, camadas) |
| Bloqueia     | Team 04, Team 05 |
| Referência   | `docs/team/figma/` ([`LINKS.md`](../../../docs/team/figma/LINKS.md)): "Gestão de Equipe" (`225-2`), "Cadastro de Membro da Equipe" (`225-458`), "Modal de Senha Provisória" (`225-762`); [acordo do `team`](../../../docs/team/claude/MEMORY.md) decisões 23, 26 e 28 |

**Revisões** (as numerações abaixo se repetem no original, por isso levam a data ou a spec de origem):

- **Rev. 1 (2026-10-01, implementação e medidas do Figma MCP; frames `225-2`, `225-458`, `225-762`):**
  1. **Tom violeta** com o hex do Figma: texto `#4f46e5`, fundo `#f6edff`, borda `#c2a8e6` (a §7 sugeria `#7c3aed`). Contrastes sobre o fundo suave: violeta 4,7:1, âmbar 4,8:1, info 5,6:1.
  2. **`BaseBadge` `brand` (§10.10, a relatar):** o "Administrador" do Figma tem borda `#fb7185` e texto `#ef4444` (~3,6:1, abaixo de AA); o tom `brand` atual (borda `primary-soft-border`, texto `primary-hover`, ~6:1) foi **mantido** ("nenhum tom existente muda"). O selo "ATIVO" (texto `#059669`, ~3,6:1 em 10 px) idem, com o `success` atual.
  3. **`BaseStatCard`:** raio 12, padding 16, rótulo 12 px `text-muted`, valor 24 px bold em Inter (a §10.7 falava em raio 16, 13 px e `font-heading text-3xl`); valor em `text-text`.
  4. **`BaseOptionCard`:** raio 12 e `gap` de 14 px; selecionado com borda de 1 px mais `ring-1 ring-inset` no tom (2 px no total, §10.6); a descrição do selecionado usa `text-body` (`text-muted` fica abaixo de 4,5:1); ícone no `BaseIconTile` de 40 px (o Figma tem 36).
  5. **`BaseSelect`:** 44 px e o visual do `BaseInput` (§10.4), não os 34 px brancos da barra de filtros do Figma; placeholder é texto real em `text-muted`; a raiz é uma `div` em volta da `SelectRoot` (sem elemento próprio).
  6. **`BaseTable`:** cabeçalho com 11 px, `tracking-wider`, fundo `surface-muted` e texto `text-muted` (o `#94a3b8` do Figma dá ~2,6:1).
  7. **`BaseDialog`:** `shadow-popover` (§10.1), ícone no `BaseIconTile` de 40 px (o Figma tem 48 com borda vermelha), título em `font-heading`, descrição em 14 px. No lugar de uma prop `initialFocus`, o evento `openAutoFocus` (como o `closeAutoFocus` do `BaseDrawer`).
  8. **`BaseCopyButton` `on-dark`:** fundo `white/5`, borda `white/20`, 36 px de altura, sem tokens novos para o `#1e293b`/`#334155` do Figma.
  9. **`BaseConfirmDialog` `neutral`:** sem o ícone; o confirmar é o primário vermelho nos dois tons.
  10. **`BasePagination`:** anterior e próximo são `BaseIconButton` (focáveis, `aria-disabled` nas pontas), não `PaginationPrev`/`PaginationNext` da Reka (usam `disabled` nativo). Precisa de um `BaseTooltipProvider` acima.
  11. **Testes:** o jsdom não move o foco da `RovingFocus` da Reka; os casos 18 e 22 movem o foco no teste e a navegação por setas foi conferida no navegador. O `index.test.ts` trata o `BaseOptionCard` como parte de grupo e a `BasePagination` como exceção (raiz conferida no próprio teste). A story `BaseSelect/Open` desliga `aria-hidden-focus` (com a lista aberta a Reka esconde a página e mantém o foco na lista).
  12. **D4, a validar com o design pelas stories:** paginação, select aberto, carregamento e vazio.
- **Rev. 2 (2026-10-01, densidade do `BaseTable`, [Team 04](../../team/completed/SPEC-04-FRONT-LIST-TEAM.md)):** a tabela da equipe rolava ~30 px na horizontal em 1280 px com a sidebar aberta (cartão de 958 px). O `BaseTable` vira *container* (`@container`) e as células usam `px-4 @5xl:px-6` (16 px abaixo de 1024 px de tabela, 24 px do Figma a partir daí; depende da largura da tabela, não da janela). Sem rolagem com cartão de 958, 1024 e 1118 px; abaixo disso continua a rolagem com a coluna fixa (R5, D7). Teste em `BaseTable.test.ts`.
- **Rev. 2 (2026-10-14, UI-07):** `BaseOptionCard` ganhou o tamanho `compact` (pelo `size` do grupo) e o tom `success`; `BaseIconTile` ganhou a prop `look` (`outline` padrão, `soft`, `solid`) e o tom `success`. O tamanho `default` e o `look` `outline` não mudaram.
- **Rev. 3 (2026-10-08, ação no fim da lista do `BaseSelect`, [Inventory 07](../../inventory/completed/SPEC-07-FRONT-ADD-ITEM-INVENTORY.md) R3):** prop `action` (`SelectAction`: `label`, `icon` opcional) e evento `action`. A ação é o último item da lista, depois de um separador, em `font-semibold` e `text-brand` (4,86:1 também no destaque). Escolhê-la não muda o valor: a lista fecha e o evento sai só depois de o foco voltar ao gatilho (um diálogo aberto por ela devolve o foco ao select). Testes em `BaseSelect.test.ts`.
- **Rev. 4 (2026-10-08, `BaseOptionCard` sem ícone):** o cartão vira grade de duas colunas (`1fr auto`); a marca do rádio fica sempre na primeira linha, à direita; sem `icon`, título e descrição dividem essa linha com a marca (sem a linha vazia de 18 px + 12 px). Com `icon` nada muda (ícone e marca na primeira linha, texto numa segunda linha de largura inteira). Teste em `BaseOptionCardGroup.test.ts`.
- **Rev. 5 (2026-10-08, `BaseBadge` `danger-solid`, Inventory 07 R5):** fundo e borda `danger` (#DC2626) com texto branco (4,83:1); estado mais grave de uma escala (primeiro uso: "Sem estoque", que dividia o tom `danger` com "Crítico"). Teste em `BaseBadge.test.ts`.
- **Rev. 6 (2026-10-08, `BaseSelect` destacado, Inventory 05 R3):** prop `highlighted`: filtro em uso fica com borda e texto do valor em `primary` (4,83:1), `font-medium`, fundo branco; o erro (`invalid`) tem prioridade. O `text-text` saiu da base do gatilho e vai com cada estado (no CSS gerado vencia o vermelho). `data-highlighted` no gatilho. Substitui o selo "Filtro ativo" das listas. Teste em `BaseSelect.test.ts`.
- **Rev. 7 (2026-11-19, Sales 10):** `BaseOptionCard` (variante padrão) ganha o espaço opcional `badge`, ao lado da marca do rádio na primeira linha e depois do texto na ordem de leitura (diálogo do ritmo de Vendas, frame `663:558`). Sem o espaço, o cartão não muda.
- **Rev. 7 (2026-11-26, [Stock-Count 13](../../stock-count/completed/SPEC-13-FRONT-RESPONSIVE-STOCK-COUNT.md)):** `BaseTable` ganha `stacked` (padrão `false`) e o slot `card`. Com os dois, a lista vira cartões (`<ul aria-label="{caption}">`, um `<li data-part="card">` por linha, `rowMuted` em `text-text-muted`), com três esqueletos de bloco ao carregar e o slot `empty` sem linhas. Sem a prop ou sem o slot, nada muda. `groupOf` e `rowExpanded` continuam só da tabela. A tela decide quando (no celular). Testes em `BaseTable.test.ts`; story `Cartoes`.
- **Rev. 8 (2026-11-20, Sales 12):** `BaseTable` ganha `groupOf(row, index)` e o espaço `group`: uma linha na largura toda (`th` com `scope="colgroup"`) antes da linha que abre um grupo (frame `649:2`). Sem `groupOf`, a tabela não muda.
- **Rev. 9 (2026-11-20, UI 14):** `BaseTable` ganha o espaço `header-{key}` (com `column`): conteúdo de uma célula do cabeçalho (marcador de saldo desatualizado ao lado de "SALDO", Inventory 26). O padrão continua o rótulo; `hideLabel` segue só para leitor de tela.
- **UI 15 (2026-11-20):** a barra de busca e filtros passa a ser o `BaseFilterBar` e o contador "Exibindo N ..." sai da barra: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](SPEC-15-FILTER-BAR-UI.md).

---

## 1. Objetivo

Criar os primitivos que as telas de equipe precisam, genéricos para servir também a estoque e compras:

| Componente | Onde aparece no Figma |
|------------|-----------------------|
| `BaseDialog` | "Senha Provisória Gerada" |
| `BaseConfirmDialog` | Não desenhado: confirmar desativar, excluir e gerar nova senha (Team 04) |
| `BaseSelect` | Filtros "Todos os Cargos" e "Todos os Status" |
| `BaseTable` | Lista de colaboradores |
| `BasePagination` | Não desenhado (a lista do Figma cabe numa página) |
| `BaseOptionCardGroup` | "Cargo / Nível de Permissão" (Administrador, Estoquista, Cozinheiro) |
| `BaseStatCard` | "Total de Colaboradores", "Administradores", "Estoquistas", "Cozinheiros" |
| `BaseCopyButton` | "Copiar Senha" |
| `BaseSkeleton` | Não desenhado: carregamento da tabela e dos indicadores |

E ampliar `BaseBadge` (tons de cargo e status, ponto de status) e `BaseIconTile` (tons dos indicadores).

## 2. Escopo

**Dentro:** tokens novos (§7), os nove componentes e as ampliações; stories, testes e axe.

**Fora:** qualquer texto, cargo ou regra do `team` (a Team 04 e a Team 05 configuram os componentes); o painel escuro da senha ("SENHA TEMPORÁRIA" em verde), composição da Team 05 com o `BaseCopyButton`; ordenação por coluna, seleção de linhas e colunas redimensionáveis; tema escuro.

---

## 3. Inventário: o que o Figma mostra (1280 × 1024)

- **Indicador:** cartão branco com borda, raio ~16 px, rótulo 13 px `text-body`, número grande `font-heading` bold, ícone num quadrado de 40 px à direita, cor por cargo (neutro, vermelho, violeta, âmbar).
- **Filtros:** busca (`BaseInput` com lupa), dois selects de 44 px com seta, contador "Exibindo N membros" à direita.
- **Tabela:** cabeçalho em maiúsculas pequenas `text-muted`, linhas de ~64 px separadas por borda, avatar + nome + e-mail na primeira coluna, selo de cargo com ícone, selo de status em pílula maiúscula com ponto, data, ações (`⋮` ou cadeado).
- **Selo de cargo:** borda e texto na cor do cargo, fundo suave (vermelho Administrador, violeta Estoquista, âmbar Cozinheiro; cinza para inativa). **Selo de status:** pílula verde "ATIVO" com ponto; cinza "INATIVO".
- **Cartões de opção:** três colunas, ícone em quadrado colorido, título, descrição em duas linhas, rádio no canto; o selecionado ganha fundo e borda violeta.
- **Diálogo:** ~512 px, raio ~16 px, ícone em quadrado vermelho + título, X no canto, corpo, rodapé com fundo cinza e botão à direita. **Copiar:** botão escuro com ícone `Copy` e "Copiar Senha" sobre `slate-900`.

As medidas finas (cores, espaçamentos, fontes) são lidas pelo Figma MCP na implementação (skill `design` §1.1); os valores desta spec são o ponto de partida.

---

## 4. Recomendações

- **R1** Reka UI para diálogo (`Dialog`), confirmação (`AlertDialog`), select (`Select`), cartões de opção (`RadioGroup`) e paginação (`Pagination`): foco preso e devolvido, `Esc`, setas e papéis ARIA.
- **R2** Tabela em `<table>` nativa, sem Reka (a semântica nativa é a mais acessível).
- **R3** `BaseConfirmDialog` separado do `BaseDialog`: confirmação destrutiva usa `role="alertdialog"`, não fecha clicando fora e foca o cancelar.
- **R4** Cores por "tom", nunca por domínio (`tone="violet"`, não `tone="stockist"`); a feature escolhe o tom.
- **R5** Tabela que rola na horizontal abaixo de 768 px, sem versão em cartões (lista em cartões é decisão de tela; ver Rev. 7).

## 5. Dependências novas

Nenhuma (`reka-ui` da UI-02, `@lucide/vue` da UI-01). Ícones: `ChevronDown`, `Check` (select); `ChevronLeft`, `ChevronRight`, `Ellipsis` (paginação); `Copy`, `Check`, `TriangleAlert` (copiar e confirmação).

## 6. Estrutura de arquivos

```
frontend/src/shared/
├── assets/style.css                      # ALTERAR — tokens da §7
└── components/
    ├── index.ts                          # ALTERAR — exportar os novos
    ├── index.test.ts                     # ALTERAR — exceções de elemento raiz (diálogos teleportados)
    ├── BaseBadge/BaseBadge.vue           # ALTERAR — tons e prop dot (§10.10)
    ├── BaseIconTile/BaseIconTile.vue     # ALTERAR — tons (§10.11)
    └── BaseDialog/, BaseConfirmDialog/, BaseSelect/, BaseTable/ (BaseTable.vue + types.ts), BasePagination/,
        BaseOptionCardGroup/ (BaseOptionCardGroup.vue + BaseOptionCard.vue), BaseStatCard/, BaseCopyButton/, BaseSkeleton/   # CRIAR (.vue, .stories.ts, .test.ts)
```

## 7. Tokens de design — `shared/assets/style.css`

`:root` (hex exatos do Figma na implementação, skill `design` §2.1; ver Rev. 1 item 1): `--rs-violet: #7c3aed` / `-soft: #f5f3ff` / `-border: #ddd6fe`; `--rs-amber: #b45309` / `#fffbeb` / `#fde68a`; `--rs-info: #0369a1` / `#f0f9ff` / `#bae6fd`; `--rs-secret: #0f172a` (fundo do painel de segredo, slate-900); `--rs-secret-text: #34d399` (emerald-400, ~9:1 sobre `--rs-secret`). Expostos em `@theme inline` como `violet`, `violet-soft`, `violet-border`, `amber*`, `info*`, `secret`, `secret-text`. `@theme`: `--animate-dialog-in: dialog-in 180ms ease-out` e `--animate-dialog-out: dialog-out 140ms ease-in` (`opacity` e `scale(0.96) ↔ 1`).

- Contraste mínimo de 4,5:1 para texto de tom sobre o fundo suave; o texto do âmbar é o 700 (o 600 do Figma fica abaixo; D3).
- O fundo escurecido do diálogo reaproveita `bg-overlay` (UI-03). Camadas: diálogos `z-40` (como a gaveta, UI-03 §7.1); conteúdo do select `z-50`.

## 8. Convenções

Valem as da §8 das UI-01, UI-02 e UI-03. Além delas:

- **Teleporte:** `BaseDialog`, `BaseConfirmDialog` e o conteúdo do `BaseSelect` vão para o `body`; o `index.test.ts` registra as exceções de elemento raiz.
- **Destaque dos itens do select:** um só estilo em `data-highlighted:`, igual para teclado e mouse (`docs/components/learn/2026-09-29-reka-roving-focus-no-focus-visible-style.md`).
- **Opção desabilitada focável** (cartão de opção, item de select): `aria-disabled` com `as-child`, nunca o `disabled` da Reka (`docs/components/learn/2026-09-29-reka-disabled-focusable-item.md`).
- **Testes que abrem e fecham diálogos e selects:** `attachTo: document.body` e `vi.waitFor` para o foco devolvido (`docs/components/learn/2026-09-29-reka-async-close-in-tests-and-browser.md`).
- Animações desligadas com `motion-reduce:animate-none`; áreas clicáveis de no mínimo 44 × 44 px (UI-01 D1).

## 9. Divergências do Figma e decisões

| # | Divergência | Decisão adotada |
|---|-------------|-----------------|
| D1 | Rodapé do diálogo com fundo cinza e borda | Mantido: slot `footer` com fundo `surface-muted` e borda superior |
| D2 | Selo de status com ponto, sem texto alternativo | Prop `dot` no `BaseBadge`; ponto decorativo, o texto do selo carrega o significado |
| D3 | Âmbar do cargo "Cozinheiro" | Texto em âmbar 700 (`--rs-amber`) para 4,5:1 sobre o fundo suave; borda e ícone podem usar o tom do Figma |
| D4 | Paginação, select aberto, carregamento e vazio não desenhados | Definidos nesta spec (§10.3, §10.4, §10.5, §10.9). **Validar com o design** pelas stories |
| D5 | Cartão selecionado em violeta para "Estoquista" | O selecionado usa o **tom da própria opção** (vermelho Administrador, violeta Estoquista, âmbar Cozinheiro) |
| D6 | Diálogo sem foco inicial definido | Foco no primeiro elemento focável do corpo (na senha, "Copiar Senha"). Quem usa pode mudar com `initialFocus` (**na implementação, o evento `openAutoFocus`**, Rev. 1 item 7) |
| D7 | Tabela sem comportamento no celular | Rola na horizontal (R5), com a primeira coluna fixa (`sticky left-0`) |
| D8 | Texto da senha em fonte mono verde sobre fundo escuro | Tokens `secret` e `secret-text` (§7), usados pela Team 05 |

---

## 10. Especificação

Ordem: tokens → `BaseSkeleton` → ampliações de `BaseBadge` e `BaseIconTile` → `BaseStatCard` → `BaseCopyButton` → `BaseDialog` → `BaseConfirmDialog` → `BaseSelect` → `BaseOptionCardGroup` → `BaseTable` → `BasePagination` → stories → testes.

### 10.1. `BaseDialog`

Envolve `DialogRoot`, `DialogPortal`, `DialogOverlay`, `DialogContent`, `DialogTitle`, `DialogDescription`, `DialogClose`.

- Props: `v-model:open` (`boolean`, padrão `false`); `title` (obrigatório, título visível e nome acessível); `description` (por `aria-describedby`); `icon` (num `BaseIconTile` à esquerda do título); `iconTone` (tons do `BaseIconTile`, padrão `brand`); `size` (`sm`|`md`|`lg`, padrão `md`; 400, 512 ou 640 px, máximo `100vw - 32px`); `dismissible` (padrão `true`; `false` não fecha com `Esc`, clique fora nem X, só por ação do rodapé); `closeLabel` (padrão `'Fechar'`).
- Slots: `default` (corpo); `footer` (ações à direita, fundo `surface-muted`, D1). Evento `close`: depois de fechar por qualquer meio (a Team 05 usa para descartar a senha, decisão 26).
- Painel `bg-surface`, `rounded-2xl`, `shadow-popover`, centralizado (no celular, 16 px de cada lado); corpo com rolagem própria (`max-h-[calc(100dvh-32px)]`). X com `BaseIconButton` (`hoverTone="brand"`) no canto superior direito, alinhado ao título. Comportamento Reka: foco preso, rolagem travada, foco devolvido.

### 10.2. `BaseConfirmDialog`

Envolve o `AlertDialog` da Reka.

- Props: `v-model:open` (padrão `false`); `title` (pergunta, verbo primeiro: "Desativar o acesso de Marcos Silva?"); `confirmLabel` ("Desativar"); `cancelLabel` (padrão `'Cancelar'`); `tone` (`danger`|`neutral`, padrão `danger`: confirmar vermelho e ícone `TriangleAlert`); `loading` (confirmar com `BaseSpinner`, os dois botões bloqueados, o diálogo não fecha). Slot `default`: a consequência, numa ou duas frases.
- Evento `confirm`: clique em confirmar. **Não fecha sozinho**: quem usa fecha quando a ação terminar (para mostrar erro no lugar se falhar).
- `role="alertdialog"`; não fecha clicando fora; `Esc` e "Cancelar" fecham (exceto com `loading`). **Foco inicial no "Cancelar"** (o `Enter` acidental não executa a ação destrutiva).

### 10.3. `BaseSkeleton`

Props: `shape` (`line`|`circle`|`block`, padrão `line`); `width`, `height` (classes Tailwind, por forma). Fundo `surface-strong`, `animate-pulse` (desligado com `motion-reduce`), `aria-hidden="true"` (quem usa anuncia o carregamento, ex.: `aria-busy` na tabela).

### 10.4. `BaseSelect`

Envolve `SelectRoot`, `SelectTrigger`, `SelectValue`, `SelectPortal`, `SelectContent`, `SelectViewport`, `SelectItem`, `SelectItemText`, `SelectItemIndicator`.

- Props: `v-model` (`string | null`, padrão `null`); `options` (`SelectOption[]`: `value: string | null` (`null` = "todos"/sem filtro), `label: string`, `disabled?: boolean`); `placeholder` (com `null` quando não há opção para `null`); `label` (nome acessível sem `BaseField`); `leadingIcon`; `invalid`, `disabled`; `action`, `highlighted` (Rev. 3 e 6).
- **Gatilho** com o visual do `BaseInput` (44 px, `rounded-xl`, estados da UI-01 §10.4) e `ChevronDown` à direita. **Lista** com `shadow-popover`, `rounded-xl`, largura mínima igual à do gatilho, `Check` no selecionado, destaque `data-highlighted:` igual ao menu (UI-02 Rev. 4).
- **Valor `null`:** a Reka não aceita string vazia como valor de item; o componente converte `null` num valor interno reservado (`__null__`) e devolve `null` no `v-model` ("Todos os Cargos" é opção comum com `value: null`).
- Dentro de um `BaseField`, herda `id`, `aria-describedby` e `aria-invalid`. Teclado da Reka: abre com `Enter`, `Espaço` e setas; busca por digitação; `Esc` fecha e devolve o foco.

### 10.5. `BasePagination`

Envolve `PaginationRoot`, `PaginationList`, `PaginationListItem`, `PaginationEllipsis`, `PaginationPrev`, `PaginationNext`.

- Props: `v-model:page` (`number`, padrão `1`, a partir de 1); `pageSize`; `total` (`meta.total_items` da CORE-01); `label` (padrão `'Paginação'`, nome do `<nav>`).
- `<nav aria-label>`: anterior e próximo (`BaseIconButton`, "Página anterior"/"Próxima página"), números com reticências (1 … 4 5 6 … 12), página atual com `aria-current="page"` e destaque `primary`; "Página 2 de 12" ao lado (no celular substitui os números). **Com uma página só, ou `total = 0`, não aparece.** Anterior e próximo ficam desabilitados (focáveis, `aria-disabled`) nas pontas.

### 10.6. `BaseOptionCardGroup` e `BaseOptionCard`

Envolve `RadioGroupRoot` e `RadioGroupItem`.

- **Grupo:** `v-model` (`string | null`, padrão `null`); `legend` (`<fieldset>` + `<legend>`, ou `aria-labelledby` de um título existente); `columns` (`1`|`2`|`3`, padrão `3`, a partir de 768 px; abaixo, 1); `invalid` (borda `danger` nos não escolhidos e `aria-invalid`); `required` (`aria-required`).
- **Cartão:** `value`; `title`; `description` (por `aria-describedby`); `icon` (`BaseIconTile`); `tone` (tons do `BaseIconTile`, padrão `neutral`: cor do ícone e do estado selecionado, D5); `disabled` (focável e não selecionável, §8); `badge` e `compact` (Rev. 7 e Rev. 2 UI-07).
- Cartão `rounded-2xl`, borda `border`, fundo `surface`, altura igual na linha; círculo de rádio no canto superior direito. Selecionado: fundo `{tone}-soft`, borda `{tone}-border` de 2 px (sem mudar o tamanho), rádio preenchido no tom. Hover: borda `border-strong`. Foco: anel neutro no cartão inteiro. Teclado da Reka: `Tab` entra, setas trocam. Dentro de um `BaseField`, o erro do campo fica ligado ao grupo.

### 10.7. `BaseStatCard`

Props: `label`; `value` (`number | string`); `icon` (num `BaseIconTile` à direita); `tone` (padrão `neutral`); `loading` (`BaseSkeleton` no lugar do valor). `BaseCard` de raio 16 px, rótulo `text-sm text-body`, valor `font-heading text-3xl font-bold text-text` com `tabular-nums` (medidas finais na Rev. 1 item 3). Semântica `<dl>` com `<dt>` e `<dd>` (uma linha de indicadores é uma `<ul>` montada por quem usa). Números com `Intl.NumberFormat('pt-BR')`. (Clicável na UI-05.)

### 10.8. `BaseCopyButton`

Props: `value` (texto a copiar); `label` (padrão `'Copiar'`); `copiedLabel` (padrão `'Copiado!'`, por 2 s); `variant` (`secondary`|`on-dark`, padrão `secondary`; `on-dark` borda clara e texto branco). Eventos: `copied` (cópia feita); `error` (a Clipboard API falhou ou não existe).

- Usa `navigator.clipboard.writeText`; depois de copiar troca o ícone para `Check` e o texto para `copiedLabel` por 2 s e anuncia "Copiado" numa região `aria-live="polite"` (decisão 26).
- **Falha** (sem permissão, sem HTTPS): o texto vira "Não foi possível copiar" por 3 s e sai o evento `error` (para o usuário selecionar e copiar à mão). Nunca finge sucesso. O componente **não guarda** o valor além da prop e nunca o loga.

### 10.9. `BaseTable`

Genérico (`<script setup lang="ts" generic="Row">`).

- Props: `columns` (`TableColumn[]`); `rows`; `rowKey` (`(row) => string`); `caption` (`<caption class="sr-only">`); `loading` (`skeletonRows` linhas de `BaseSkeleton` e `aria-busy="true"`); `skeletonRows` (padrão `5`); `rowMuted` (`(row) => boolean`, texto atenuado); `stickyFirstColumn` (padrão `true`, D7); `stacked` (Rev. 7); `groupOf` (Rev. 8).
- `TableColumn`: `key: string`; `label: string`; `align?: 'start' | 'end' | 'center'`; `width?: string` (classe Tailwind, ex.: `w-32`); `hideLabel?: boolean` (cabeçalho só para leitores de tela, ex.: "Ações").
- Slots: `cell-{key}` (recebe `{ row }`; sem o slot, mostra `row[key]` como texto); `empty` (sem linhas e sem `loading`, ex.: `BaseEmptyState` da NAV-01); `card`, `group`, `header-{key}` (Rev. 7, 8, 9).
- `<table>` num contêiner `overflow-x-auto` com borda e `rounded-2xl`; cabeçalho `<th scope="col">` em `text-xs font-semibold uppercase tracking-wide text-muted` (Rev. 1 item 6); linhas com `border-t border-border`, altura mínima de 64 px, hover `bg-surface-muted`. Sem linha clicável: as ações ficam em botões nas células, cada uma com nome próprio. Linha atenuada: `text-muted`, sem mudar a semântica.

### 10.10. `BaseBadge` — ampliação (ALTERAR)

Tons novos `violet`, `amber`, `info` (fundo `{tone}-soft`, borda `{tone}-border`, texto `{tone}`); tom `brand` com borda (selo "Administrador": fundo `primary-soft`, borda `primary-soft-border`, texto `brand`; conferir se o atual já serve, sem mudar as telas da UI-01; ver Rev. 1 item 2); prop `dot` (ponto de 6 px na cor do texto, decorativo, D2); `danger-solid` (Rev. 5). Nenhum tom existente muda de visual.

### 10.11. `BaseIconTile` — ampliação (ALTERAR)

Tons novos `violet` e `amber` (fundo `{tone}-soft`, borda `{tone}-border`, ícone `{tone}`), além de `brand` e `neutral`; `success` e `look` na Rev. 2 (UI-07).

---

## 11. Storybook

Uma story por estado relevante, com axe ligado (regras de página exceto `region`, como na UI-03). Os textos de exemplo ficam só na story, sem nomes de domínio fixos no componente.

- `BaseDialog`: padrão, com ícone, sem `dismissible`, conteúdo longo com rolagem, celular. `BaseConfirmDialog`: `danger`, `neutral`, `loading`.
- `BaseSelect`: fechado, aberto (`play`), valor `null`, inválido, desabilitado, com opção desabilitada. `BasePagination`: 1 página (vazio), 3 páginas, 12 no meio, celular.
- `BaseOptionCardGroup`: as três opções do Figma, nenhuma escolhida, inválido, com opção desabilitada, celular. `BaseStatCard`: os quatro tons, carregando.
- `BaseCopyButton`: padrão, `on-dark` sobre `bg-secret`, sucesso e falha (Clipboard simulada). `BaseTable`: dados genéricos com avatar e selos, carregando, vazia, linha atenuada, rolagem horizontal no celular. `BaseBadge` e `BaseIconTile`: todos os tons, com e sem `dot`.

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
