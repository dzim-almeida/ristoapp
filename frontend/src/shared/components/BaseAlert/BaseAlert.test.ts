import { mount } from '@vue/test-utils'
import { ShieldCheck } from '@lucide/vue'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, nextTick, ref } from 'vue'

import BaseAlert from './BaseAlert.vue'

describe('BaseAlert', () => {
  it('announces a live danger alert immediately', () => {
    // case 22
    const wrapper = mount(BaseAlert, {
      props: { tone: 'danger', live: true },
      slots: { default: 'E-mail ou senha incorretos.' },
    })

    expect(wrapper.attributes('role')).toBe('alert')
    expect(wrapper.text()).toContain('E-mail ou senha incorretos.')
    expect(wrapper.find('svg[aria-hidden="true"]').exists()).toBe(true) // default CircleAlert
  })

  it('announces other live tones politely', () => {
    const wrapper = mount(BaseAlert, { props: { tone: 'success', live: true }, slots: { default: 'Ok' } })

    expect(wrapper.attributes('role')).toBe('status')
  })

  it('has no role when it is not live', () => {
    // case 23
    const wrapper = mount(BaseAlert, { props: { tone: 'neutral' }, slots: { default: 'Informativo' } })

    expect(wrapper.attributes('role')).toBeUndefined()
  })

  it('renders the title with the heading font and the badge slot', () => {
    const wrapper = mount(BaseAlert, {
      props: { title: 'Ambiente dedicado', icon: ShieldCheck },
      slots: { default: 'Texto', badge: '<span class="badge">ISOLADO</span>' },
    })

    const title = wrapper.get('[data-part="title"]')
    expect(title.text()).toBe('Ambiente dedicado')
    expect(title.classes()).toContain('font-heading')
    expect(wrapper.get('.badge').text()).toBe('ISOLADO')
  })

  it('shows no icon by default for the neutral tone', () => {
    const wrapper = mount(BaseAlert, { props: { tone: 'neutral' }, slots: { default: 'Texto' } })

    expect(wrapper.find('svg').exists()).toBe(false)
  })

  it('centers one line of text at the middle of the icon tile', () => {
    // UI 10 · case 1
    const wrapper = mount(BaseAlert, { props: { icon: ShieldCheck }, slots: { default: 'Uma linha' } })

    expect(wrapper.get('[data-part="body"]').classes()).toEqual(expect.arrayContaining(['min-h-8', 'justify-center']))
  })

  it('keeps the body at the top without the icon tile', () => {
    // UI 10 · case 2
    const plain = mount(BaseAlert, { slots: { default: 'Texto' } })
    const danger = mount(BaseAlert, { props: { tone: 'danger' }, slots: { default: 'Texto' } })

    expect(plain.get('[data-part="body"]').classes()).not.toContain('min-h-8')
    expect(danger.get('[data-part="body"]').classes()).not.toContain('min-h-8')
  })

  it('draws the warning tone in amber, with its icon, announced politely', () => {
    // UI 10 · case 3
    const wrapper = mount(BaseAlert, { props: { tone: 'warning', live: true }, slots: { default: 'Atenção' } })

    expect(wrapper.classes()).toEqual(expect.arrayContaining(['border-amber-border', 'bg-amber-soft', 'text-amber']))
    expect(wrapper.find('svg[aria-hidden="true"]').exists()).toBe(true)
    expect(wrapper.attributes('role')).toBe('status')
  })

  it('puts an action at the right only when given', () => {
    // UI 14 · case 13
    const withAction = mount(BaseAlert, { props: { tone: 'warning', title: 'Atrasado' }, slots: { default: 'Texto', actions: '<button>Lançar vendas</button>' } })
    expect(withAction.get('[data-part="actions"]').text()).toBe('Lançar vendas')
    expect(withAction.element.lastElementChild?.getAttribute('data-part')).toBe('actions')
    const without = mount(BaseAlert, { props: { tone: 'warning' }, slots: { default: 'Texto' } })
    expect(without.find('[data-part="actions"]').exists()).toBe(false)
    expect(without.classes()).not.toContain('flex-wrap')
  })

  it('has an info tone, blue, with the Info icon by default', () => {
    // Shared questions of the count series (2026-12-04): the informative notices
    const wrapper = mount(BaseAlert, { props: { tone: 'info', live: true }, slots: { default: 'Rotina salva.' } })

    expect(wrapper.attributes('role')).toBe('status')
    expect(wrapper.classes()).toEqual(expect.arrayContaining(['border-info-border', 'bg-info-soft']))
    expect(wrapper.find('svg[aria-hidden="true"]').exists()).toBe(true)
  })

  describe('scroll to the error (UI 19)', () => {
    const scrollIntoView = vi.fn()

    function place(top: number, bottom: number): void {
      vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockReturnValue({ top, bottom } as DOMRect)
      Element.prototype.scrollIntoView = scrollIntoView
    }

    afterEach(() => {
      vi.restoreAllMocks()
      scrollIntoView.mockClear()
    })

    it('scrolls a live danger alert that is out of sight under the header', () => {
      // case 11
      place(-300, -240)
      mount(BaseAlert, { props: { tone: 'danger', live: true }, slots: { default: 'Erro ao salvar.' } })

      expect(scrollIntoView).toHaveBeenCalledTimes(1)
      expect(scrollIntoView).toHaveBeenCalledWith(expect.objectContaining({ block: 'start' }))
    })

    it('does not scroll when the alert is already in view', () => {
      // case 12
      place(120, 180)
      mount(BaseAlert, { props: { tone: 'danger', live: true }, slots: { default: 'Erro ao salvar.' } })

      expect(scrollIntoView).not.toHaveBeenCalled()
    })

    it('scrolls an alert hidden behind the header', () => {
      // case 13
      place(20, 80)
      mount(BaseAlert, { props: { tone: 'danger', live: true }, slots: { default: 'Erro ao salvar.' } })

      expect(scrollIntoView).toHaveBeenCalledTimes(1)
    })

    it('ignores alerts that are not live danger', () => {
      // case 14
      place(-300, -240)
      mount(BaseAlert, { props: { tone: 'danger' }, slots: { default: 'Fixo' } })
      mount(BaseAlert, { props: { tone: 'success', live: true }, slots: { default: 'Salvo' } })
      mount(BaseAlert, { props: { tone: 'warning', live: true }, slots: { default: 'Atenção' } })

      expect(scrollIntoView).not.toHaveBeenCalled()
    })

    it('can be turned off with scroll=false', () => {
      // case 15
      place(-300, -240)
      mount(BaseAlert, { props: { tone: 'danger', live: true, scroll: false }, slots: { default: 'Erro.' } })

      expect(scrollIntoView).not.toHaveBeenCalled()
    })

    it('scrolls again when the text changes, but not when it stays', async () => {
      // case 16
      place(-300, -240)
      const message = ref('Primeiro erro.')
      const other = ref(0)
      const Host = defineComponent({
        components: { BaseAlert },
        setup: () => ({ message, other }),
        template: '<BaseAlert tone="danger" live :data-n="other">{{ message }}</BaseAlert>',
      })
      mount(Host)
      expect(scrollIntoView).toHaveBeenCalledTimes(1)

      other.value = 1
      await nextTick()
      expect(scrollIntoView).toHaveBeenCalledTimes(1)

      message.value = 'Segundo erro.'
      await nextTick()
      expect(scrollIntoView).toHaveBeenCalledTimes(2)
    })

    it('does not move the page behind a dialog', () => {
      // case 17
      place(-300, -240)
      const dialog = document.createElement('div')
      dialog.setAttribute('role', 'dialog')
      document.body.append(dialog)
      mount(BaseAlert, { attachTo: dialog, props: { tone: 'danger', live: true }, slots: { default: 'Erro.' } })

      expect(scrollIntoView).not.toHaveBeenCalled()
      dialog.remove()
    })
  })

  describe('floating notice (UI 20)', () => {
    const shown = (el: Element) => (el as HTMLElement).style.display !== 'none'

    afterEach(() => vi.useRealTimers())

    it('sits at the bottom center, above the action bar', () => {
      // case 18
      const wrapper = mount(BaseAlert, { props: { tone: 'success', live: true, floating: true }, slots: { default: 'Salvo.' } })

      expect(wrapper.classes()).toEqual(expect.arrayContaining(['fixed', 'bottom-24', 'mx-auto', 'max-w-md', 'z-50']))
      expect(wrapper.attributes('role')).toBe('status')
    })

    it('clears itself after the duration', async () => {
      // case 19
      vi.useFakeTimers()
      const wrapper = mount(BaseAlert, { props: { tone: 'success', live: true, floating: true, duration: 3000 }, slots: { default: 'Salvo.' } })
      expect(shown(wrapper.element)).toBe(true)

      await vi.advanceTimersByTimeAsync(2999)
      expect(shown(wrapper.element)).toBe(true)
      await vi.advanceTimersByTimeAsync(2)
      expect(shown(wrapper.element)).toBe(false)
      // the update caused by hiding does not bring it back
      await vi.advanceTimersByTimeAsync(10_000)
      expect(shown(wrapper.element)).toBe(false)
    })

    it('comes back with a new text and counts the time again', async () => {
      // case 20
      vi.useFakeTimers()
      const message = ref('Primeiro.')
      const Host = defineComponent({
        components: { BaseAlert },
        setup: () => ({ message }),
        template: '<BaseAlert tone="success" live floating :duration="3000">{{ message }}</BaseAlert>',
      })
      const wrapper = mount(Host)
      await vi.advanceTimersByTimeAsync(3500)
      expect(shown(wrapper.element)).toBe(false)

      message.value = 'Segundo.'
      await vi.advanceTimersByTimeAsync(0)
      expect(shown(wrapper.element)).toBe(true)
      expect(wrapper.text()).toBe('Segundo.')
      await vi.advanceTimersByTimeAsync(2000)
      expect(shown(wrapper.element)).toBe(true)
      await vi.advanceTimersByTimeAsync(1500)
      expect(shown(wrapper.element)).toBe(false)
    })

    it('is not a fixed alert: a non-floating alert never clears itself', async () => {
      // case 21
      vi.useFakeTimers()
      const wrapper = mount(BaseAlert, { props: { tone: 'success', live: true }, slots: { default: 'Fixo.' } })

      await vi.advanceTimersByTimeAsync(60_000)
      expect(wrapper.text()).toBe('Fixo.')
      expect(wrapper.classes()).not.toContain('fixed')
    })

    it('does not scroll a floating danger alert', () => {
      // case 22
      const scrollIntoView = vi.fn()
      Element.prototype.scrollIntoView = scrollIntoView
      vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockReturnValue({ top: -300, bottom: -240 } as DOMRect)
      mount(BaseAlert, { props: { tone: 'danger', live: true, floating: true }, slots: { default: 'Erro.' } })

      expect(scrollIntoView).not.toHaveBeenCalled()
      vi.restoreAllMocks()
    })

    describe('over the action bar (verification of the import, finding 6)', () => {
      let bar: HTMLElement
      let barTop = 0
      const BAR_HEIGHT = 118
      const ALERT_HEIGHT = 54

      beforeEach(() => {
        vi.stubGlobal('innerHeight', 844)
        bar = document.createElement('div')
        bar.dataset.actionBar = ''
        document.body.append(bar)
        vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
          return (this === bar ? { top: barTop, bottom: barTop + BAR_HEIGHT } : { top: 0, bottom: 0 }) as DOMRect
        })
        vi.spyOn(HTMLElement.prototype, 'offsetHeight', 'get').mockReturnValue(ALERT_HEIGHT)
      })
      afterEach(() => {
        bar.remove()
        vi.unstubAllGlobals()
        vi.restoreAllMocks()
      })
      const bottom = (el: Element) => (el as HTMLElement).style.bottom
      const open = async () => {
        const wrapper = mount(BaseAlert, { props: { tone: 'success', live: true, floating: true }, slots: { default: 'Salvo.' } })
        await nextTick()
        return wrapper
      }

      it('sits above a bar taller than its usual place', async () => {
        barTop = 710
        expect(bottom((await open()).element)).toBe('144px') // 844 - 710 + 10
      })

      it('keeps its place over a bar that does not reach it, and without a bar', async () => {
        barTop = 774 // one row of small buttons, as on a computer
        expect(bottom((await open()).element)).toBe('')
        barTop = 200 // a short page: the bar is far above
        expect(bottom((await open()).element)).toBe('')
        bar.remove()
        expect(bottom((await open()).element)).toBe('')
      })

      it('follows the bar when the page scrolls', async () => {
        barTop = 710
        const wrapper = await open()
        barTop = 640 // the end of the page: the footer pushes the bar up
        window.dispatchEvent(new Event('scroll'))
        await nextTick()
        expect(bottom(wrapper.element)).toBe('214px')
      })

      it('leaves an alert of the page where it is', async () => {
        barTop = 710
        const wrapper = mount(BaseAlert, { props: { tone: 'danger', live: true }, slots: { default: 'Erro.' } })
        await nextTick()
        expect(bottom(wrapper.element)).toBe('')
      })
    })
  })
})
