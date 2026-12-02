import { mount } from '@vue/test-utils'
import { Star } from '@lucide/vue'
import { describe, expect, it } from 'vitest'
import type { Component } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import * as components from './index'

// Props each component needs to render; the rest renders with defaults
const requiredProps: Record<string, Record<string, unknown>> = {
  BaseBreadcrumb: { items: [{ label: 'Início' }] },
  BaseEmptyState: { title: 'Nada por aqui' },
  BaseField: { label: 'Campo' },
  BaseFilterBar: {},
  BaseIconTile: { icon: Star },
  BaseLink: { href: '/termos' },
  BaseSectionHeader: { title: 'Seção' },
  BaseSegmentedControl: { options: [{ value: 'a', label: 'A' }], modelValue: 'a' },
  BaseSelect: { options: [{ value: null, label: 'Todos' }], label: 'Filtro' },
  BaseStatCard: { label: 'Total', value: 8, icon: Star },
  BaseCopyButton: { value: 'K7QM-9XRT-4HWZ' },
  // UI-06 case 16
  BaseCombobox: { modelValue: null, options: [], search: '' },
  BaseDateRangePicker: { modelValue: { start: null, end: null } },
  // UI-09
  BaseQrCode: { value: 'https://app.ristoapp.com.br/l/x', label: 'QR' },
  BaseLabel: {
    title: 'MOLHO',
    lotLine: 'Lote OP-2026-084',
    producedLine: 'Fabricação',
    expiryLine: 'VALIDADE',
    qrValue: 'https://app.ristoapp.com.br/l/x',
    footerLines: [],
  },
  // UI-08: the camera stays off
  BaseQrScanner: { active: false },
  BaseTable: { columns: [{ key: 'name', label: 'Nome' }], rows: [], rowKey: () => 'x' },
  // UI 11
  PinInput: { label: 'PIN' },
  // UI 12
  OperatorStrip: { options: [{ id: 'a', name: 'Ana' }] },
  OperatorGrid: { options: [{ id: 'a', name: 'Ana' }] },
  // UI 14: late, so the reminder renders
  StaleBalanceCaption: { state: { postedUntil: '2026-11-09', daysBehind: 9, overdue: true } },
  StaleBalanceReminder: { state: { postedUntil: '2026-11-09', daysBehind: 9, overdue: true } },
  // UI 17: two tabs, so the bar renders
  BaseNavCard: { to: '/', title: 'Aparência', description: 'Tema', icon: Star },
  BaseRouteTabs: {
    label: 'Abas',
    tabs: [
      { label: 'A', to: '/', active: true },
      { label: 'B', to: '/', active: false },
    ],
  },
}

// UI 17: the route links need a router
const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', component: { render: () => null } }] })

// Components without a root element of their own, with the reason
const noRootElement: Record<string, string> = {
  // reka-ui renders only the trigger from the slot and the teleported content:
  // positioning classes go on the trigger itself (UI-02 §10.1)
  BaseDropdownMenu: 'renders the trigger slot and teleported content',
  // The tooltip is teleported; the provider only gives context (UI-03 §10.4)
  BaseTooltip: 'renders its trigger slot and teleported content',
  BaseTooltipProvider: 'renders only its slot',
  // Wraps the <button> in a BaseTooltip; classes reach the button through $attrs
  // (checked in BaseIconButton.test.ts)
  BaseIconButton: 'root is the tooltip around the button',
  // The panel and the overlay are teleported (UI-03 §10.5)
  BaseDrawer: 'renders only teleported content',
  // Panel and overlay teleported to the body, like the drawer (UI-04 §8)
  BaseDialog: 'renders only teleported content',
  BaseConfirmDialog: 'renders only teleported content',
  // Its BaseIconButtons need a BaseTooltipProvider above (the layout has one); the
  // single root is checked in BasePagination.test.ts
  BasePagination: 'needs a BaseTooltipProvider above',
  BaseTableFooter: 'needs a BaseTooltipProvider above (its pagination); single root in BaseTableFooter.test.ts',
  // UI 14: the marker is the trigger of a BaseTooltip; describeStaleBalance is a function
  StaleBalanceMarker: 'root is the tooltip around the marker',
  describeStaleBalance: 'a function, not a component',
}

// Parts that only render inside their group (they inject its context): the menu
// items (BaseDropdownMenu.test.ts) and the option card (BaseOptionCardGroup.test.ts)
const menuParts = [
  'BaseOptionCard',
  'BaseDropdownMenuItem',
  'BaseDropdownMenuLabel',
  'BaseDropdownMenuRadioGroup',
  'BaseDropdownMenuRadioItem',
  'BaseDropdownMenuSeparator',
]

const allNames = Object.keys(components) as (keyof typeof components)[]
const names = allNames.filter((name) => !(name in noRootElement) && !menuParts.includes(name))

describe('shared/components', () => {
  it('exports the 57 base components', () => {
    // case 38 of UI-04 (36), case 33 of UI-05 (BaseTextarea, BaseDecimalInput, BaseSegmentedControl)
    // UI-08 (BaseQrScanner, BaseLotCodeInput), UI-09 (BaseQrCode, BaseLabel) UI 11 (PinInput, PinPad) and UI 12 (OperatorStrip, OperatorGrid)
    // UI 14 (StaleBalanceCaption, StaleBalanceMarker, StaleBalanceReminder, describeStaleBalance)
    // UI 15 (BaseFilterBar, BaseTableFooter), UI 17 (BaseNavCard, BaseRouteTabs)
    expect(allNames).toHaveLength(57)
  })

  // A single root element is what lets screens pass positioning classes (UI-01 R7).
  // A template comment before the root, for example, turns it into a fragment.
  it.each(names)('%s passes positioning classes to its root element', (name) => {
    const wrapper = mount(components[name] as Component, {
      props: requiredProps[name] ?? {},
      attrs: { class: 'mt-4' },
      slots: { default: 'conteúdo' },
      global: { plugins: [router] },
    })

    expect(wrapper.element.nodeType).toBe(Node.ELEMENT_NODE)
    expect(wrapper.classes()).toContain('mt-4')
  })
})
