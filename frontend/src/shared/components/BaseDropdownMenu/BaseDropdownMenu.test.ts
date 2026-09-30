import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { Pencil } from '@lucide/vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { nextTick, ref, type Component, type Plugin } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import BaseDropdownMenu from './BaseDropdownMenu.vue'
import BaseDropdownMenuItem from './BaseDropdownMenuItem.vue'
import BaseDropdownMenuLabel from './BaseDropdownMenuLabel.vue'
import BaseDropdownMenuRadioGroup from './BaseDropdownMenuRadioGroup.vue'
import BaseDropdownMenuRadioItem from './BaseDropdownMenuRadioItem.vue'
import BaseDropdownMenuSeparator from './BaseDropdownMenuSeparator.vue'

const components: Record<string, Component> = {
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseDropdownMenuLabel,
  BaseDropdownMenuRadioGroup,
  BaseDropdownMenuRadioItem,
  BaseDropdownMenuSeparator,
}

let mounted: VueWrapper | undefined

afterEach(() => {
  mounted?.unmount()
  mounted = undefined
  document.body.innerHTML = ''
})

/** Mounts a menu harness attached to the body: the content is teleported there (UI-02 §11). */
function mountMenu(
  template: string,
  setup: () => Record<string, unknown> = () => ({}),
  plugins: Plugin[] = [],
) {
  mounted = mount({ components, setup, template }, { attachTo: document.body, global: { plugins } })
  return mounted
}

const DEFAULT_MENU = `
  <BaseDropdownMenu>
    <template #trigger><button type="button">Ações</button></template>
    <BaseDropdownMenuItem>Editar</BaseDropdownMenuItem>
    <BaseDropdownMenuItem>Duplicar</BaseDropdownMenuItem>
    <BaseDropdownMenuItem>Sair</BaseDropdownMenuItem>
  </BaseDropdownMenu>`

function trigger(): HTMLElement {
  return document.querySelector<HTMLElement>('button')!
}

function items(): HTMLElement[] {
  return [...document.querySelectorAll<HTMLElement>('[role^="menuitem"]')]
}

async function press(element: Element, key: string): Promise<void> {
  element.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }))
  await flushPromises()
  await nextTick()
}

/** Opens with the keyboard: reka-ui opens on pointerdown, not on click (UI-02 §11). */
async function openWithKeyboard(key = 'Enter'): Promise<void> {
  trigger().focus()
  await press(trigger(), key)
}

describe('BaseDropdownMenu', () => {
  it('describes the closed menu on the trigger', () => {
    // case 01
    mountMenu(DEFAULT_MENU)

    expect(trigger().getAttribute('aria-haspopup')).toBe('menu')
    expect(trigger().getAttribute('aria-expanded')).toBe('false')
    expect(document.querySelector('[role="menu"]')).toBeNull()
  })

  it('opens with Enter and focuses the first item', async () => {
    // case 02
    mountMenu(DEFAULT_MENU)

    await openWithKeyboard()

    const menu = document.querySelector('[role="menu"]')
    expect(menu).not.toBeNull()
    expect(menu!.closest('body')).toBe(document.body)
    expect(trigger().getAttribute('aria-expanded')).toBe('true')
    expect(document.activeElement).toBe(items()[0])
  })

  it.each([' ', 'ArrowDown'])('also opens with the %j key', async (key) => {
    // acceptance criterion: opens with click, Enter, Space and the arrow down
    mountMenu(DEFAULT_MENU)

    await openWithKeyboard(key)

    expect(trigger().getAttribute('aria-expanded')).toBe('true')
    expect(document.activeElement).toBe(items()[0])
  })

  it('wraps from the last item to the first with the arrow down', async () => {
    // case 03
    mountMenu(DEFAULT_MENU)
    await openWithKeyboard()

    await press(items()[0], 'End')
    expect(document.activeElement).toBe(items()[2])
    await press(items()[2], 'ArrowDown')

    expect(document.activeElement).toBe(items()[0])
  })

  it('closes with Escape and gives the focus back to the trigger', async () => {
    // case 04
    mountMenu(DEFAULT_MENU)
    await openWithKeyboard()

    await press(items()[0], 'Escape')

    expect(document.querySelector('[role="menu"]')).toBeNull()
    // reka-ui gives the focus back in a setTimeout, after the content unmounts
    await vi.waitFor(() => expect(document.activeElement).toBe(trigger()))
  })

  it('follows v-model:open changed from outside', async () => {
    // case 05
    const open = ref(false)
    mountMenu(
      `<BaseDropdownMenu v-model:open="open">
        <template #trigger><button type="button">Ações</button></template>
        <BaseDropdownMenuItem>Editar</BaseDropdownMenuItem>
      </BaseDropdownMenu>`,
      () => ({ open }),
    )

    open.value = true
    await flushPromises()
    expect(document.querySelector('[role="menu"]')).not.toBeNull()

    open.value = false
    await flushPromises()
    expect(document.querySelector('[role="menu"]')).toBeNull()
  })

  it('gives the open state to the trigger slot', async () => {
    // case 06
    mountMenu(`
      <BaseDropdownMenu>
        <template #trigger="{ open }"><button type="button" :data-open="open">Ações</button></template>
        <BaseDropdownMenuItem>Editar</BaseDropdownMenuItem>
      </BaseDropdownMenu>`)
    expect(trigger().dataset.open).toBe('false')

    await openWithKeyboard()

    expect(trigger().dataset.open).toBe('true')
  })

  it('focuses the item that starts with the typed letter', async () => {
    // case 07
    mountMenu(DEFAULT_MENU)
    await openWithKeyboard()

    await press(items()[0], 's')

    expect(document.activeElement?.textContent).toBe('Sair')
  })
})

describe('BaseDropdownMenuItem', () => {
  it('emits select once and closes the menu on Enter', async () => {
    // case 08
    const onSelect = vi.fn()
    mountMenu(
      `<BaseDropdownMenu>
        <template #trigger><button type="button">Ações</button></template>
        <BaseDropdownMenuItem @select="onSelect">Editar</BaseDropdownMenuItem>
      </BaseDropdownMenu>`,
      () => ({ onSelect }),
    )
    await openWithKeyboard()

    await press(items()[0], 'Enter')

    expect(onSelect).toHaveBeenCalledOnce()
    expect(document.querySelector('[role="menu"]')).toBeNull()
  })

  const WITH_DISABLED = `
    <BaseDropdownMenu>
      <template #trigger><button type="button">Ações</button></template>
      <BaseDropdownMenuItem>Editar</BaseDropdownMenuItem>
      <BaseDropdownMenuItem disabled @select="onSelect">Arquivar</BaseDropdownMenuItem>
      <BaseDropdownMenuItem>Sair</BaseDropdownMenuItem>
    </BaseDropdownMenu>`

  it('keeps a disabled item in the arrow navigation', async () => {
    // case 09
    mountMenu(WITH_DISABLED, () => ({ onSelect: () => {} }))
    await openWithKeyboard()

    await press(items()[0], 'ArrowDown')

    expect(document.activeElement).toBe(items()[1])
    expect(items()[1]!.getAttribute('aria-disabled')).toBe('true')
    expect(items()[1]!.hasAttribute('data-disabled')).toBe(false)
  })

  it('does not select a disabled item and keeps the menu open', async () => {
    // case 10
    const onSelect = vi.fn()
    mountMenu(WITH_DISABLED, () => ({ onSelect }))
    await openWithKeyboard()
    await press(items()[0], 'ArrowDown')

    await press(items()[1]!, 'Enter')

    expect(onSelect).not.toHaveBeenCalled()
    expect(document.querySelector('[role="menu"]')).not.toBeNull()
  })

  it('navigates to the route of an item with to', async () => {
    // case 11
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/', component: { render: () => null } },
        { path: '/sair', name: 'logout', component: { render: () => null } },
      ],
    })
    await router.push('/')
    const push = vi.spyOn(router, 'push')
    mountMenu(
      `<BaseDropdownMenu>
        <template #trigger><button type="button">Conta</button></template>
        <BaseDropdownMenuItem :to="{ name: 'logout' }">Sair</BaseDropdownMenuItem>
      </BaseDropdownMenu>`,
      undefined,
      [router],
    )
    await openWithKeyboard()

    const item = items()[0]!
    expect(item.tagName).toBe('A')
    expect(item.getAttribute('role')).toBe('menuitem')
    expect(item.getAttribute('href')).toBe('/sair')

    await press(item, 'Enter')

    expect(push).toHaveBeenCalledWith({ name: 'logout' })
  })

  it('opens an external href in a new tab', async () => {
    // case 12
    mountMenu(`
      <BaseDropdownMenu>
        <template #trigger><button type="button">Ajuda</button></template>
        <BaseDropdownMenuItem href="https://example.com/suporte">Suporte</BaseDropdownMenuItem>
      </BaseDropdownMenu>`)
    await openWithKeyboard()

    const item = items()[0]!
    expect(item.getAttribute('href')).toBe('https://example.com/suporte')
    expect(item.getAttribute('target')).toBe('_blank')
    expect(item.getAttribute('rel')).toBe('noopener noreferrer')
    expect(item.querySelector('.sr-only')?.textContent).toBe('(abre em nova aba)')
  })

  it('hides the icon from screen readers', async () => {
    // case 13
    mountMenu(
      `<BaseDropdownMenu>
        <template #trigger><button type="button">Ações</button></template>
        <BaseDropdownMenuItem :icon="Pencil">Editar</BaseDropdownMenuItem>
      </BaseDropdownMenu>`,
      () => ({ Pencil }),
    )
    await openWithKeyboard()

    expect(items()[0]!.querySelector('svg')?.getAttribute('aria-hidden')).toBe('true')
  })
})

describe('BaseDropdownMenuRadioGroup', () => {
  function themeMenu(disabled: boolean) {
    return `
      <BaseDropdownMenu>
        <template #trigger><button type="button">Conta</button></template>
        <BaseDropdownMenuRadioGroup v-model="theme" label="Tema" ${disabled ? 'disabled' : ''}>
          <template #aside><span>Em breve</span></template>
          <BaseDropdownMenuRadioItem value="light">Claro</BaseDropdownMenuRadioItem>
          <BaseDropdownMenuRadioItem value="dark">Escuro</BaseDropdownMenuRadioItem>
          <BaseDropdownMenuRadioItem value="system">Sistema</BaseDropdownMenuRadioItem>
        </BaseDropdownMenuRadioGroup>
      </BaseDropdownMenu>`
  }

  function radio(label: string): HTMLElement {
    return items().find((item) => item.textContent?.includes(label))!
  }

  it('is named by the title and the aside together', async () => {
    // case 14
    mountMenu(themeMenu(false), () => ({ theme: ref('light') }))
    await openWithKeyboard()

    const group = document.querySelector('[role="group"]')!
    const labelledBy = group.getAttribute('aria-labelledby')!
    const label = document.getElementById(labelledBy)!
    expect(label.textContent).toContain('Tema')
    expect(label.textContent).toContain('Em breve')
  })

  it('marks only the selected option as checked', async () => {
    // case 15
    mountMenu(themeMenu(false), () => ({ theme: ref('light') }))
    await openWithKeyboard()

    expect(radio('Claro').getAttribute('role')).toBe('menuitemradio')
    expect(radio('Claro').getAttribute('aria-checked')).toBe('true')
    expect(radio('Escuro').getAttribute('aria-checked')).toBe('false')
    expect(radio('Sistema').getAttribute('aria-checked')).toBe('false')
  })

  it('selects another option and closes the menu', async () => {
    // case 16
    const theme = ref('light')
    mountMenu(themeMenu(false), () => ({ theme }))
    await openWithKeyboard()

    await press(radio('Escuro'), 'Enter')

    expect(theme.value).toBe('dark')
    expect(document.querySelector('[role="menu"]')).toBeNull()
  })

  it('never changes the value while disabled', async () => {
    // case 17
    const theme = ref('light')
    mountMenu(themeMenu(true), () => ({ theme }))
    await openWithKeyboard()

    await press(radio('Escuro'), 'Enter')

    expect(theme.value).toBe('light')
    expect(document.querySelector('[role="menu"]')).not.toBeNull()
    for (const label of ['Claro', 'Escuro', 'Sistema']) {
      expect(radio(label).getAttribute('aria-disabled')).toBe('true')
    }
  })

  it('never changes the value to a disabled option of an enabled group', async () => {
    // D2 applied to a single option (§10.6)
    const theme = ref('light')
    mountMenu(
      `<BaseDropdownMenu>
        <template #trigger><button type="button">Conta</button></template>
        <BaseDropdownMenuRadioGroup v-model="theme" label="Tema">
          <BaseDropdownMenuRadioItem value="light">Claro</BaseDropdownMenuRadioItem>
          <BaseDropdownMenuRadioItem value="dark" disabled>Escuro</BaseDropdownMenuRadioItem>
        </BaseDropdownMenuRadioGroup>
      </BaseDropdownMenu>`,
      () => ({ theme }),
    )
    await openWithKeyboard()

    await press(radio('Escuro'), 'Enter')

    expect(theme.value).toBe('light')
  })
})

describe('BaseDropdownMenuLabel', () => {
  it('is skipped by the arrow navigation', async () => {
    // case 18
    mountMenu(`
      <BaseDropdownMenu>
        <template #trigger><button type="button">Ações</button></template>
        <BaseDropdownMenuLabel>Arquivo</BaseDropdownMenuLabel>
        <BaseDropdownMenuItem>Editar</BaseDropdownMenuItem>
        <BaseDropdownMenuItem>Duplicar</BaseDropdownMenuItem>
      </BaseDropdownMenu>`)
    await openWithKeyboard()
    const label = [...document.querySelectorAll('[role="menu"] div')].find((el) => el.textContent === 'Arquivo')!

    expect(document.activeElement?.textContent).toBe('Editar')
    await press(document.activeElement!, 'ArrowUp')
    expect(document.activeElement?.textContent).toBe('Duplicar')
    expect(label.hasAttribute('tabindex')).toBe(false)
  })
})

describe('BaseDropdownMenuSeparator', () => {
  it('is a separator', async () => {
    // case 19
    mountMenu(`
      <BaseDropdownMenu>
        <template #trigger><button type="button">Ações</button></template>
        <BaseDropdownMenuItem>Editar</BaseDropdownMenuItem>
        <BaseDropdownMenuSeparator />
        <BaseDropdownMenuItem>Sair</BaseDropdownMenuItem>
      </BaseDropdownMenu>`)
    await openWithKeyboard()

    expect(document.querySelector('[role="separator"]')).not.toBeNull()
  })
})

describe('menu parts', () => {
  // The index.test.ts guard cannot mount them outside a menu (UI-01 R7)
  it('pass positioning classes to their single root element', async () => {
    mountMenu(
      `<BaseDropdownMenu>
        <template #trigger><button type="button">Conta</button></template>
        <BaseDropdownMenuLabel class="probe-label">Conta</BaseDropdownMenuLabel>
        <BaseDropdownMenuItem class="probe-item">Editar</BaseDropdownMenuItem>
        <BaseDropdownMenuSeparator class="probe-separator" />
        <BaseDropdownMenuRadioGroup v-model="theme" label="Tema" class="probe-group">
          <BaseDropdownMenuRadioItem value="light" class="probe-radio">Claro</BaseDropdownMenuRadioItem>
        </BaseDropdownMenuRadioGroup>
      </BaseDropdownMenu>`,
      () => ({ theme: ref('light') }),
    )
    await openWithKeyboard()

    expect(document.querySelector('.probe-label')?.textContent).toBe('Conta')
    expect(document.querySelector('.probe-item')?.getAttribute('role')).toBe('menuitem')
    expect(document.querySelector('.probe-separator')?.getAttribute('role')).toBe('separator')
    expect(document.querySelector('.probe-group')?.getAttribute('role')).toBe('group')
    expect(document.querySelector('.probe-radio')?.getAttribute('role')).toBe('menuitemradio')
  })
})
