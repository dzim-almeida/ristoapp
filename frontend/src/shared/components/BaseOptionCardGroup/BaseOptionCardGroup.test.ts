import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { Boxes, ChefHat, Shield } from '@lucide/vue'
import { afterEach, describe, expect, it } from 'vitest'
import { nextTick, ref } from 'vue'

import BaseOptionCard from './BaseOptionCard.vue'
import BaseOptionCardGroup from './BaseOptionCardGroup.vue'

let mounted: VueWrapper | undefined

afterEach(() => {
  mounted?.unmount()
  mounted = undefined
  document.body.innerHTML = ''
})

function mountGroup(groupProps = '', model = ref<string | null>(null), cookProps = '') {
  mounted = mount(
    {
      components: { BaseOptionCardGroup, BaseOptionCard },
      setup: () => ({ model, Shield, Boxes, ChefHat }),
      template: `
        <BaseOptionCardGroup v-model="model" legend="Cargo" ${groupProps}>
          <BaseOptionCard value="admin" title="Administrador" description="Acesso irrestrito." :icon="Shield" tone="brand" />
          <BaseOptionCard value="stockist" title="Estoquista" description="Entradas e saídas." :icon="Boxes" tone="violet" />
          <BaseOptionCard value="cook" title="Cozinheiro" description="Fichas técnicas." :icon="ChefHat" tone="amber" ${cookProps} />
        </BaseOptionCardGroup>`,
    },
    { attachTo: document.body },
  )
  return model
}

const radios = () => [...document.querySelectorAll<HTMLElement>('[role="radio"]')]
const radio = (title: string) => radios().find((r) => r.textContent?.includes(title))!

/**
 * What reka-ui does after an arrow key: the roving focus moves to the next radio, and
 * the radio focused while an arrow is held gets checked (in a setTimeout). jsdom does
 * not move the roving focus, so the test moves it; the browser check covers the rest.
 */
async function arrowTo(target: HTMLElement): Promise<void> {
  document.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }))
  target.focus()
  await new Promise((resolve) => setTimeout(resolve, 0))
  await flushPromises()
  await nextTick()
  document.dispatchEvent(new KeyboardEvent('keyup', { key: 'ArrowRight', bubbles: true }))
}

describe('BaseOptionCardGroup', () => {
  it('moves the selection with the arrow keys', async () => {
    // case 18
    const model = mountGroup('', ref('admin'))
    radio('Administrador').focus()

    await arrowTo(radio('Estoquista'))

    expect(model.value).toBe('stockist')
    expect(radio('Estoquista').getAttribute('aria-checked')).toBe('true')
    expect(radio('Administrador').getAttribute('aria-checked')).toBe('false')
  })

  it('paints the selected card in its own tone', async () => {
    // case 19
    mountGroup('', ref('stockist'))
    await flushPromises()

    const card = radio('Estoquista')
    expect(card.className).toContain('bg-violet-soft')
    expect(card.className).toContain('border-violet-border')
    expect(radio('Cozinheiro').className).not.toContain('bg-amber-soft')
  })

  it('draws the strong emphasis with the solid border of the tone', async () => {
    // Manual test 2026-10-26: the recipe type cards
    mountGroup('', ref('cook'), 'emphasis="strong"')
    await flushPromises()

    const card = radio('Cozinheiro')
    expect(card.className).toContain('border-amber')
    expect(card.className).not.toContain('border-amber-border')
    expect(card.className).toContain('bg-amber-soft')
  })

  it('exposes aria-invalid and aria-required on the group', () => {
    // case 20
    mountGroup(':invalid="true" :required="true"')

    const group = document.querySelector('[role="radiogroup"]')!
    expect(group.getAttribute('aria-invalid')).toBe('true')
    expect(group.getAttribute('aria-required')).toBe('true')
    expect(group.getAttribute('aria-label')).toBe('Cargo')
  })

  it('links each card to its description', () => {
    // case 21
    mountGroup()

    const describedBy = radio('Estoquista').getAttribute('aria-describedby')!
    expect(document.getElementById(describedBy)?.textContent).toBe('Entradas e saídas.')
  })

  it('puts the title beside the radio mark when there is no icon', () => {
    // Revision of the inventory valuation cards: no empty row above the title
    mounted = mount(
      {
        components: { BaseOptionCardGroup, BaseOptionCard },
        setup: () => ({ Shield }),
        template: `
          <BaseOptionCardGroup legend="Regra">
            <BaseOptionCard value="plain" title="Custo médio" description="Média das entradas." />
            <BaseOptionCard value="icon" title="Com ícone" :icon="Shield" />
          </BaseOptionCardGroup>`,
      },
      { attachTo: document.body },
    )

    // Two-column grid: the mark is always in the first row; the text shares it without an
    // icon, and goes to a full-width second row below the icon
    const text = (title: string) => radio(title).querySelector('[data-part="text"]')!
    expect(text('Custo médio').className).not.toContain('col-span-2')
    expect(text('Com ícone').className).toContain('col-span-2')
    expect(radio('Custo médio').querySelector('[data-part="mark"]')!.className).toContain('row-start-1')
  })

  it('shows a badge beside the radio mark when given, in the first row', () => {
    // Sales 10 (user decision 2026-11-19): "Avisa depois de 9 dias" of the rhythm dialog
    mounted = mount(
      {
        components: { BaseOptionCardGroup, BaseOptionCard },
        template: `
          <BaseOptionCardGroup legend="Ritmo">
            <BaseOptionCard value="weekly" title="Semanal" description="Lanço as vendas toda semana.">
              <template #badge><span>Avisa depois de 9 dias</span></template>
            </BaseOptionCard>
            <BaseOptionCard value="daily" title="Diário" />
          </BaseOptionCardGroup>`,
      },
      { attachTo: document.body },
    )

    const badge = radio('Semanal').querySelector('[data-part="badge"]')!
    expect(badge.textContent).toBe('Avisa depois de 9 dias')
    expect(badge.className).toContain('row-start-1')
    expect(radio('Semanal').querySelector('[data-part="mark"]')).not.toBeNull()
    expect(radio('Diário').querySelector('[data-part="badge"]')).toBeNull()
  })

  it('keeps a disabled card focusable but never selected', async () => {
    // case 22
    const model = mountGroup('', ref('stockist'), ':disabled="true"')
    const cook = radio('Cozinheiro')
    radio('Estoquista').focus()

    await arrowTo(cook)
    cook.click()
    await flushPromises()

    expect(cook.getAttribute('aria-disabled')).toBe('true')
    expect(document.activeElement).toBe(cook)
    expect(model.value).toBe('stockist')
  })
})

describe('BaseOptionCardGroup compact (UI-07)', () => {
  function mountCompact(model = ref<string | null>('purchase'), wasteProps = '') {
    mounted = mount(
      {
        components: { BaseOptionCardGroup, BaseOptionCard },
        setup: () => ({ model, Shield, Boxes, ChefHat }),
        template: `
          <BaseOptionCardGroup v-model="model" legend="Tipo" :columns="2" size="compact">
            <BaseOptionCard value="purchase" title="Entrada" description="Recebimento / Compra" :icon="Shield" tone="success" />
            <BaseOptionCard value="production_use" title="Saída" description="Consumo / Requisição" :icon="Boxes" tone="brand" />
            <BaseOptionCard value="waste" title="Perda" description="Validade / Descarte" :icon="ChefHat" tone="brand" ${wasteProps} />
          </BaseOptionCardGroup>`,
      },
      { attachTo: document.body },
    )
    return model
  }

  it('shows the choice by a 2 px border and a solid icon, with no radio mark', () => {
    // UI-07 case 07
    mountCompact()

    const entry = radio('Entrada')
    expect(document.querySelector('[data-part="mark"]')).toBeNull()
    expect(entry.className).toContain('border-2')
    expect(entry.className).toContain('border-success')
    expect(entry.querySelector('[aria-hidden="true"]')!.className).toContain('bg-success')
    expect(radio('Saída').querySelector('[aria-hidden="true"]')!.className).toContain('bg-danger-soft')
  })

  it('keeps the default cards as they are', () => {
    // UI-07 case 08
    mountGroup('', ref('admin'))

    expect(document.querySelectorAll('[data-part="mark"]')).toHaveLength(3)
    expect(radio('Administrador').className).not.toContain('border-2')
  })

  it('moves with the arrow keys and skips a disabled card', async () => {
    // UI-07 case 09
    const model = mountCompact(ref('purchase'), 'disabled')
    radio('Entrada').focus()

    await arrowTo(radio('Saída'))
    expect(model.value).toBe('production_use')

    await arrowTo(radio('Perda'))
    expect(model.value).toBe('production_use')
  })
})
