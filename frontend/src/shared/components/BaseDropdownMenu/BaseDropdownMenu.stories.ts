import type { Meta, StoryObj } from '@storybook/vue3-vite'
import {
  Archive,
  ChevronDown,
  Copy,
  LogOut,
  Monitor,
  Moon,
  Pencil,
  Settings,
  Sun,
  Trash2,
} from '@lucide/vue'
import { ref } from 'vue'

import BaseBadge from '../BaseBadge/BaseBadge.vue'
import BaseButton from '../BaseButton/BaseButton.vue'
import BaseDropdownMenu from './BaseDropdownMenu.vue'
import BaseDropdownMenuItem from './BaseDropdownMenuItem.vue'
import BaseDropdownMenuLabel from './BaseDropdownMenuLabel.vue'
import BaseDropdownMenuRadioGroup from './BaseDropdownMenuRadioGroup.vue'
import BaseDropdownMenuRadioItem from './BaseDropdownMenuRadioItem.vue'
import BaseDropdownMenuSeparator from './BaseDropdownMenuSeparator.vue'

const components = {
  BaseBadge,
  BaseButton,
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseDropdownMenuLabel,
  BaseDropdownMenuRadioGroup,
  BaseDropdownMenuRadioItem,
  BaseDropdownMenuSeparator,
}

const icons = { Archive, ChevronDown, Copy, LogOut, Monitor, Moon, Pencil, Settings, Sun, Trash2 }

const meta = {
  title: 'Base/BaseDropdownMenu',
  component: BaseDropdownMenu,
  parameters: {
    // Room for the open menu below the trigger
    layout: 'padded',
    a11y: {
      // The menu is teleported to <body>, outside the story root: analyze the whole
      // document (UI-02 §12). Page-level rules do not apply to a component story.
      context: 'body',
      config: {
        rules: [
          { id: 'region', enabled: false },
          { id: 'landmark-one-main', enabled: false },
          { id: 'page-has-heading-one', enabled: false },
        ],
      },
    },
  },
} satisfies Meta<typeof BaseDropdownMenu>

export default meta
type Story = StoryObj<typeof meta>

/** Every story starts with the menu open, so axe sees its content. */
function openMenu(template: string, extra: Record<string, unknown> = {}): Story {
  return {
    render: () => ({
      components,
      setup: () => ({ open: ref(true), ...icons, ...extra }),
      template: `<div class="flex min-h-80 justify-end">${template}</div>`,
    }),
  }
}

const ACTIONS_TRIGGER = `
  <template #trigger>
    <BaseButton variant="secondary" :trailing-icon="ChevronDown">Ações</BaseButton>
  </template>`

export const Default = openMenu(`
  <BaseDropdownMenu v-model:open="open">
    ${ACTIONS_TRIGGER}
    <BaseDropdownMenuItem :icon="Pencil">Editar</BaseDropdownMenuItem>
    <BaseDropdownMenuItem :icon="Copy">Duplicar</BaseDropdownMenuItem>
    <BaseDropdownMenuItem :icon="Trash2">Excluir</BaseDropdownMenuItem>
  </BaseDropdownMenu>`)

export const WithLabelsAndSeparators = openMenu(`
  <BaseDropdownMenu v-model:open="open">
    ${ACTIONS_TRIGGER}
    <BaseDropdownMenuLabel>Item</BaseDropdownMenuLabel>
    <BaseDropdownMenuItem :icon="Pencil">Editar</BaseDropdownMenuItem>
    <BaseDropdownMenuItem :icon="Copy">Duplicar</BaseDropdownMenuItem>
    <BaseDropdownMenuSeparator />
    <BaseDropdownMenuLabel>Perigo</BaseDropdownMenuLabel>
    <BaseDropdownMenuItem :icon="Trash2">Excluir</BaseDropdownMenuItem>
  </BaseDropdownMenu>`)

export const DisabledItems = openMenu(`
  <BaseDropdownMenu v-model:open="open">
    ${ACTIONS_TRIGGER}
    <BaseDropdownMenuItem :icon="Pencil">Editar</BaseDropdownMenuItem>
    <BaseDropdownMenuItem :icon="Archive" disabled>
      Arquivar
      <template #trailing><BaseBadge>Em breve</BaseBadge></template>
    </BaseDropdownMenuItem>
    <BaseDropdownMenuItem :icon="Trash2">Excluir</BaseDropdownMenuItem>
  </BaseDropdownMenu>`)

export const RadioGroup = openMenu(
  `
  <BaseDropdownMenu v-model:open="open">
    ${ACTIONS_TRIGGER}
    <BaseDropdownMenuRadioGroup v-model="theme" label="Tema">
      <BaseDropdownMenuRadioItem value="light" :icon="Sun">Claro</BaseDropdownMenuRadioItem>
      <BaseDropdownMenuRadioItem value="dark" :icon="Moon">Escuro</BaseDropdownMenuRadioItem>
      <BaseDropdownMenuRadioItem value="system" :icon="Monitor">Sistema</BaseDropdownMenuRadioItem>
    </BaseDropdownMenuRadioGroup>
  </BaseDropdownMenu>`,
  { theme: ref('light') },
)

export const DisabledGroup = openMenu(
  `
  <BaseDropdownMenu v-model:open="open">
    ${ACTIONS_TRIGGER}
    <BaseDropdownMenuRadioGroup v-model="theme" label="Tema" disabled>
      <template #aside><BaseBadge>Em breve</BaseBadge></template>
      <BaseDropdownMenuRadioItem value="light" :icon="Sun">Claro</BaseDropdownMenuRadioItem>
      <BaseDropdownMenuRadioItem value="dark" :icon="Moon">Escuro</BaseDropdownMenuRadioItem>
      <BaseDropdownMenuRadioItem value="system" :icon="Monitor">Sistema</BaseDropdownMenuRadioItem>
    </BaseDropdownMenuRadioGroup>
  </BaseDropdownMenu>`,
  { theme: ref('light') },
)

export const NavigationItems = openMenu(`
  <BaseDropdownMenu v-model:open="open">
    ${ACTIONS_TRIGGER}
    <BaseDropdownMenuItem to="/login" :icon="LogOut">Sair (rota interna)</BaseDropdownMenuItem>
    <BaseDropdownMenuItem href="https://example.com/ajuda" :icon="Settings">Central de ajuda</BaseDropdownMenuItem>
  </BaseDropdownMenu>`)

export const Alignments: Story = {
  render: () => ({
    components,
    setup: () => ({ start: ref(true), center: ref(true), end: ref(true), ...icons }),
    template: `
      <div class="flex min-h-80 justify-between gap-6">
        <BaseDropdownMenu v-model:open="start" align="start" width="sm">
          <template #trigger><BaseButton variant="secondary">start</BaseButton></template>
          <BaseDropdownMenuItem :icon="Pencil">Editar</BaseDropdownMenuItem>
        </BaseDropdownMenu>
        <BaseDropdownMenu v-model:open="center" align="center" width="sm">
          <template #trigger><BaseButton variant="secondary">center</BaseButton></template>
          <BaseDropdownMenuItem :icon="Pencil">Editar</BaseDropdownMenuItem>
        </BaseDropdownMenu>
        <BaseDropdownMenu v-model:open="end" align="end" width="sm">
          <template #trigger><BaseButton variant="secondary">end</BaseButton></template>
          <BaseDropdownMenuItem :icon="Pencil">Editar</BaseDropdownMenuItem>
        </BaseDropdownMenu>
      </div>`,
  }),
}

const PAGE_RULES = meta.parameters.a11y.config.rules

export const LongList: Story = {
  ...openMenu(`
    <BaseDropdownMenu v-model:open="open" width="sm">
      ${ACTIONS_TRIGGER}
      <BaseDropdownMenuItem v-for="n in 30" :key="n">Unidade {{ n }}</BaseDropdownMenuItem>
    </BaseDropdownMenu>`),
  parameters: {
    a11y: {
      config: {
        rules: [
          ...PAGE_RULES,
          // False positive for a menu: the items use a roving focus (tabindex -1), the
          // arrows move the focus and reka-ui scrolls the focused item into view
          // (checked in the browser: End focuses the last item and scrolls to it)
          { id: 'scrollable-region-focusable', enabled: false },
        ],
      },
    },
  },
}

/**
 * User menu composition with fictitious data (UI-02 D1): the preview for the
 * design to validate the open menu before UI-03.
 */
export const UserMenu = openMenu(
  `
  <BaseDropdownMenu v-model:open="open" align="end" width="md">
    <template #trigger>
      <BaseButton variant="ghost" :trailing-icon="ChevronDown">Ana Souza</BaseButton>
    </template>
    <div class="flex items-center gap-3 px-3 py-2.5">
      <span class="flex size-10 shrink-0 items-center justify-center rounded-full bg-surface-subtle text-sm font-bold text-text-body" aria-hidden="true">AS</span>
      <div class="min-w-0">
        <p class="truncate text-sm font-semibold text-text">Ana Souza</p>
        <p class="truncate text-xs text-text-muted">Chef Executivo</p>
      </div>
    </div>
    <BaseDropdownMenuSeparator />
    <BaseDropdownMenuRadioGroup v-model="theme" label="Tema" disabled>
      <template #aside><BaseBadge>Em breve</BaseBadge></template>
      <BaseDropdownMenuRadioItem value="light" :icon="Sun">Claro</BaseDropdownMenuRadioItem>
      <BaseDropdownMenuRadioItem value="dark" :icon="Moon">Escuro</BaseDropdownMenuRadioItem>
      <BaseDropdownMenuRadioItem value="system" :icon="Monitor">Sistema</BaseDropdownMenuRadioItem>
    </BaseDropdownMenuRadioGroup>
    <BaseDropdownMenuSeparator />
    <BaseDropdownMenuItem to="/login" :icon="LogOut">Sair</BaseDropdownMenuItem>
  </BaseDropdownMenu>`,
  { theme: ref('light') },
)
