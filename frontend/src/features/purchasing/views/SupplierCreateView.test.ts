import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { supplierService } from '../service'
import type { Supplier } from '../types'
import SupplierCreateView from './SupplierCreateView.vue'

const CREATED: Supplier = {
  id: '8b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
  name: 'Alvorada',
  description: null,
  is_active: true,
  vendors: [],
  item_count: 0,
  created_at: '2026-12-15T14:03:11.204Z',
  updated_at: '2026-12-15T14:03:11.204Z',
}

let wrapper: VueWrapper | undefined
let router: Router

async function mountView() {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/estoque/fornecedores', name: 'estoque-fornecedores', component: { render: () => null } },
      { path: '/estoque/fornecedores/novo', name: 'estoque-fornecedor-novo', component: SupplierCreateView },
      { path: '/estoque/fornecedores/:supplierId', name: 'estoque-fornecedor', component: { render: () => null } },
    ],
  })
  await router.push('/estoque/fornecedores/novo')
  // The view is the page of the route: it is rendered by a RouterView, so onBeforeRouteLeave works
  const Shell = defineComponent({ setup: () => () => h(BaseTooltipProvider, () => h(RouterView)) })
  wrapper = mount(Shell, {
    attachTo: document.body,
    global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  await flushPromises()
}

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

const button = (text: string) => wrapper!.findAll('button').find((b) => b.text() === text)
const dialogButton = (text: string) => Array.from(document.body.querySelectorAll('[role="alertdialog"] button, [role="dialog"] button')).find((b) => b.textContent?.trim() === text) as HTMLElement | undefined

describe('SupplierCreateView (Purchasing 02 §9.5)', () => {
  it('goes back to the list from "Voltar para Fornecedores" and "Cancelar" when the form is empty', async () => {
    // case 23
    await mountView()
    await button('Voltar para Fornecedores')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('estoque-fornecedores')
    wrapper!.unmount()

    await mountView()
    await button('Cancelar')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('estoque-fornecedores')
  })

  it('asks "Descartar o cadastro?" when there is typed data: stay, then discard', async () => {
    // case 24
    await mountView()
    await wrapper!.get('input[name="name"]').setValue('Alvorada')

    await button('Cancelar')!.trigger('click')
    await flushPromises()
    expect(document.body.textContent).toContain('Descartar o cadastro?')
    expect(router.currentRoute.value.name).toBe('estoque-fornecedor-novo')

    dialogButton('Continuar editando')!.click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('estoque-fornecedor-novo')

    await button('Cancelar')!.trigger('click')
    await flushPromises()
    dialogButton('Descartar')!.click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('estoque-fornecedores')
  })

  it('does not ask for confirmation after a successful save', async () => {
    // case 25
    vi.spyOn(supplierService, 'createSupplier').mockResolvedValue(CREATED)
    await mountView()
    await wrapper!.get('input[name="name"]').setValue('Alvorada')
    await wrapper!.get('input[name="name"]').trigger('blur')

    await wrapper!.get('form').trigger('submit')
    await flushPromises()

    expect(document.body.textContent).not.toContain('Descartar o cadastro?')
    expect(router.currentRoute.value.name).toBe('estoque-fornecedor')
    expect(router.currentRoute.value.params.supplierId).toBe(CREATED.id)
  })
})
