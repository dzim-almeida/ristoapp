import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'

import BaseTooltipProvider from '../BaseTooltip/BaseTooltipProvider.vue'
import BaseDrawer from './BaseDrawer.vue'

let mounted: VueWrapper | undefined

afterEach(() => {
  mounted?.unmount()
  mounted = undefined
  document.body.innerHTML = ''
})

function mountDrawer(open = ref(true)) {
  mounted = mount(
    {
      components: { BaseDrawer, BaseTooltipProvider },
      setup: () => ({ open }),
      template: `
        <BaseTooltipProvider>
          <BaseDrawer v-model:open="open" title="Menu">
            <a href="#painel">Painel</a>
          </BaseDrawer>
        </BaseTooltipProvider>`,
    },
    { attachTo: document.body },
  )
  return open
}

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')

describe('BaseDrawer', () => {
  it('is a dialog named by its title, with the focus inside', async () => {
    // UI-03 case 09
    mountDrawer()
    await flushPromises()

    const panel = dialog()!
    expect(panel).not.toBeNull()
    const title = document.getElementById(panel.getAttribute('aria-labelledby')!)
    expect(title?.textContent).toBe('Menu')
    await vi.waitFor(() => expect(panel.contains(document.activeElement)).toBe(true))
  })

  it('closes with Escape', async () => {
    // UI-03 case 10
    const open = mountDrawer()
    await flushPromises()

    dialog()!.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    await flushPromises()

    expect(open.value).toBe(false)
  })

  it('closes with the close button', async () => {
    const open = mountDrawer()
    await flushPromises()

    document.querySelector<HTMLButtonElement>('button[aria-label="Fechar"]')!.click()
    await flushPromises()

    expect(open.value).toBe(false)
  })

  it('puts the visible title and the close button on one header line', async () => {
    // UI-03 revision 5: the close button no longer collides with the title
    mountDrawer()
    await flushPromises()

    const title = document.getElementById(dialog()!.getAttribute('aria-labelledby')!)!
    const header = title.parentElement!
    expect(header.classList.contains('h-11')).toBe(true)
    // Room for the 44 px close button on the right of a left drawer
    expect(header.classList.contains('pr-16')).toBe(true)
    expect(title.classList.contains('truncate')).toBe(true)
  })

  it('turns the close icon red on hover', async () => {
    mountDrawer()
    await flushPromises()

    const close = document.querySelector<HTMLButtonElement>('button[aria-label="Fechar"]')!
    expect(close.classList.contains('hover:text-brand')).toBe(true)
  })

  describe('panel variant (UI-06)', () => {
    function mountPanel(template: string) {
      mounted = mount(
        {
          components: { BaseDrawer, BaseTooltipProvider },
          setup: () => ({ open: ref(true) }),
          template: `<BaseTooltipProvider>${template}</BaseTooltipProvider>`,
        },
        { attachTo: document.body },
      )
    }

    it('has a title, a linked description, the close button after the title and a fixed footer', async () => {
      // UI-06 case 01
      mountPanel(`
        <BaseDrawer v-model:open="open" variant="panel" side="right" width="lg" title="Nova Movimentação" description="Lance entradas e saídas.">
          <p>Corpo</p>
          <template #footer><button type="button">Confirmar</button></template>
        </BaseDrawer>`)
      await flushPromises()

      const panel = dialog()!
      const description = document.getElementById(panel.getAttribute('aria-describedby')!)
      expect(description?.textContent).toBe('Lance entradas e saídas.')
      const heading = panel.querySelector('h2')!
      const close = panel.querySelector('button[aria-label="Fechar"]')!
      expect(heading.compareDocumentPosition(close) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
      const body = panel.querySelector('[data-part="drawer-body"]')!
      const footer = panel.querySelector('[data-part="drawer-footer"]')!
      expect(footer.textContent).toContain('Confirmar')
      expect(body.contains(footer)).toBe(false)
      expect(body.className).toContain('overflow-y-auto')
    })

    it('has no footer container without the footer slot', async () => {
      // UI-06 case 02
      mountPanel('<BaseDrawer v-model:open="open" variant="panel" side="right" title="Detalhes"><p>Corpo</p></BaseDrawer>')
      await flushPromises()

      expect(dialog()!.querySelector('[data-part="drawer-footer"]')).toBeNull()
      expect(dialog()!.hasAttribute('aria-describedby')).toBe(false)
    })

    it('is 460 px wide from sm and full width below', async () => {
      // UI-06 case 03
      mountPanel('<BaseDrawer v-model:open="open" variant="panel" side="right" width="lg" title="Detalhes"><p>Corpo</p></BaseDrawer>')
      await flushPromises()

      expect(dialog()!.classList).toContain('sm:w-115')
      expect(dialog()!.classList).toContain('w-full')
    })

    it('opens with the focus on the panel and no tooltip open', async () => {
      // UI-07 case 02
      mountPanel('<BaseDrawer v-model:open="open" variant="panel" side="right" width="lg" title="Nova"><input name="first" /></BaseDrawer>')
      await flushPromises()
      await new Promise((resolve) => setTimeout(resolve, 50))

      expect(document.activeElement).toBe(dialog())
      expect(document.querySelector('[role="tooltip"]')).toBeNull()
    })

    it('leaves the close button as the first stop of the keyboard', async () => {
      // UI-07 case 03 (jsdom does not move the focus on Tab: the first tabbable element of the panel)
      mountPanel('<BaseDrawer v-model:open="open" variant="panel" side="right" width="lg" title="Nova"><input name="first" /></BaseDrawer>')
      await flushPromises()

      const tabbable = dialog()!.querySelector<HTMLElement>('button, input, [href], [tabindex]:not([tabindex="-1"])')
      expect(tabbable?.getAttribute('aria-label')).toBe('Fechar')
    })

    it('is 500 px wide with width xl', async () => {
      // UI-06 revision (Transactions 09): room for the price switch of a package
      mountPanel('<BaseDrawer v-model:open="open" variant="panel" side="right" width="xl" title="Nova"><p>Corpo</p></BaseDrawer>')
      await flushPromises()

      expect(dialog()!.classList).toContain('sm:w-125')
    })

    it('comes from the bottom with a handle, a scrolling body and a fixed footer', async () => {
      // UI 22 case 7
      mountPanel(`
        <BaseDrawer v-model:open="open" variant="panel" side="bottom" title="Período">
          <p>Corpo</p>
          <template #footer><button type="button">Aplicar</button></template>
        </BaseDrawer>`)
      await flushPromises()

      const panel = dialog()!
      expect(panel.classList).toContain('bottom-0')
      expect(panel.classList).toContain('max-h-[85dvh]')
      expect(panel.classList).toContain('rounded-t-2xl')
      expect(panel.classList).toContain('data-[state=open]:animate-drawer-bottom-in')
      expect(panel.classList).not.toContain('inset-y-0')
      expect(panel.className).not.toContain('sm:w-')
      const handle = panel.querySelector('[data-part="drawer-handle"]')!
      expect(handle.getAttribute('aria-hidden')).toBe('true')
      expect(handle.compareDocumentPosition(panel.querySelector('h2')!) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
      expect(panel.querySelector('[data-part="drawer-body"]')!.className).toContain('overflow-y-auto')
      expect(panel.querySelector('[data-part="drawer-footer"]')!.className).toContain('safe-area-inset-bottom')
    })

    it('adds the safe area to the body when there is no footer', async () => {
      mountPanel('<BaseDrawer v-model:open="open" variant="panel" side="bottom" title="Período"><p>Corpo</p></BaseDrawer>')
      await flushPromises()

      expect(dialog()!.querySelector('[data-part="drawer-body"]')!.className).toContain('safe-area-inset-bottom')
    })

    it('has no handle at the side', async () => {
      // UI 22 case 8
      mountPanel('<BaseDrawer v-model:open="open" variant="panel" side="right" title="Detalhes"><p>Corpo</p></BaseDrawer>')
      await flushPromises()

      expect(dialog()!.querySelector('[data-part="drawer-handle"]')).toBeNull()
      expect(dialog()!.classList).toContain('inset-y-0')
      expect(dialog()!.innerHTML).not.toContain('safe-area')
    })
  })
})
