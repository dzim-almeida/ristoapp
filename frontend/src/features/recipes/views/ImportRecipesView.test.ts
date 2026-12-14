import { VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { recipeImportService } from '../import-service'
import { RECIPE_CATEGORIES_ROUTE_NAME, RECIPES_OVERVIEW_ROUTE_NAME } from '../route'
import ImportRecipesView from './ImportRecipesView.vue'

vi.mock('../import-service', () => ({
  recipeImportService: { preview: vi.fn(), confirm: vi.fn() },
}))

function signIn(role: Role): void {
  setActivePinia(createPinia())
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  })
}

it.each(['xlsx', 'csv'])('maps %s ingredient columns, selects valid dishes and returns after saving', async (extension) => {
  signIn('admin')
  const file = new File(['template'], `fichas.${extension}`)
  const mapping = { ingredient: 'Ingrediente', unit: 'Unidade', gross: 'Quantidade Bruta' }
  const row = { id: 1, name: 'Croqueta', category: 'Entrada', portions: '16', items: 5, price: '11,41',
    status: 'valid' as const, errors: [], warnings: [], composition: [] }
  const headers = ['Ingrediente', 'Unidade', 'Quantidade Bruta']
  vi.mocked(recipeImportService.preview).mockResolvedValueOnce({
    headers, mapping: { ...mapping, ingredient: '' }, file_hash: 'original', missing: ['ingredient'], rows: [],
  }).mockResolvedValueOnce({
    headers, mapping, file_hash: 'mapped', missing: [], rows: [row, {
      ...row, id: 2, name: 'Pastel', status: 'invalid', errors: ['Insumo ativo não encontrado no Estoque.'],
    }, {
      ...row, id: 3, name: 'Doce', status: 'invalid',
      errors: ['Cadastre a categoria «Doces» no grupo Pratos em Categorias de Ficha para importar esta ficha.'],
    }],
  })
  vi.mocked(recipeImportService.confirm).mockResolvedValueOnce(1)
  const history = createMemoryHistory()
  const router = createRouter({ history, routes: [
    { path: '/fichas-tecnicas/importar', component: ImportRecipesView },
    { path: '/fichas-tecnicas/categorias', name: RECIPE_CATEGORIES_ROUTE_NAME, component: { render: () => null } },
    { path: '/fichas-tecnicas', name: RECIPES_OVERVIEW_ROUTE_NAME, component: { render: () => null } },
  ] })
  await router.push('/fichas-tecnicas/importar')
  const wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(ImportRecipesView)) },
    { global: { plugins: [VueQueryPlugin, router] } })
  const button = (label: string) => wrapper.findAll('button').find((node) => node.text() === label)!
  await wrapper.get('[data-part="dropzone"]').trigger('drop', { dataTransfer: { files: [file] } })
  await flushPromises()
  expect(wrapper.text()).toContain('Selecione uma coluna.')
  wrapper.getComponent({ name: 'BaseSelect' }).vm.$emit('update:modelValue', 'column:Ingrediente')
  await wrapper.vm.$nextTick()
  await button('Atualizar prévia').trigger('click')
  await flushPromises()
  expect(recipeImportService.preview).toHaveBeenLastCalledWith(file, mapping)
  expect(wrapper.text()).toContain('Insumo ativo não encontrado')
  expect(wrapper.text()).toContain('Cadastre a categoria «Doces» no grupo Pratos')
  // Tech-spec 21 case 24: the category is not created nor reactivated here; the admin is sent to the screen, on Pratos
  const link = wrapper.get('a[target="_blank"]')
  expect(link.text()).toContain('Abrir Categorias de Ficha')
  expect(link.attributes('href')).toBe('/fichas-tecnicas/categorias?grupo=pratos')
  expect(wrapper.text()).toContain('A categoria precisa estar ativa e no grupo Pratos; os insumos, ativos.')
  expect(wrapper.text()).not.toContain('Reativar categoria')
  expect(wrapper.findAll('button').some((node) => node.text() === 'Atualizar prévia')).toBe(false)
  expect(wrapper.findAll('input[type="checkbox"]')).toHaveLength(1)
  await button('Selecionar válidas').trigger('click')
  await button('Cadastrar 1 ficha').trigger('click')
  await flushPromises()
  expect(recipeImportService.confirm).toHaveBeenCalledWith(file, mapping, 'mapped', [1])
  expect(router.currentRoute.value.name).toBe(RECIPES_OVERVIEW_ROUTE_NAME)
  expect(history.state.recipeImportNotice).toContain('1 ficha técnica cadastrada')
  wrapper.unmount()
})

it('shows only the text of a category error to the stockist, with no link', async () => {
  signIn('stockist')
  const file = new File(['template'], 'fichas.csv')
  const row = { id: 1, name: 'Doce', category: 'Doces', portions: '16', items: 5, price: '11,41', status: 'invalid' as const,
    errors: ['Peça a um administrador. Cadastre a categoria «Doces» no grupo Pratos para importar esta ficha.'],
    warnings: [], composition: [] }
  vi.mocked(recipeImportService.preview).mockResolvedValueOnce({
    headers: ['Ingrediente'], mapping: { ingredient: 'Ingrediente', unit: 'Ingrediente', gross: 'Ingrediente' }, file_hash: 'h',
    missing: [], rows: [row],
  })
  const router = createRouter({ history: createMemoryHistory(), routes: [
    { path: '/fichas-tecnicas/importar', component: ImportRecipesView },
    { path: '/fichas-tecnicas/categorias', name: RECIPE_CATEGORIES_ROUTE_NAME, component: { render: () => null } },
    { path: '/fichas-tecnicas', name: RECIPES_OVERVIEW_ROUTE_NAME, component: { render: () => null } },
  ] })
  await router.push('/fichas-tecnicas/importar')
  const wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(ImportRecipesView)) },
    { global: { plugins: [VueQueryPlugin, router] } })
  await wrapper.get('[data-part="dropzone"]').trigger('drop', { dataTransfer: { files: [file] } })
  await flushPromises()

  expect(wrapper.text()).toContain('Peça a um administrador.')
  expect(wrapper.find('a[target="_blank"]').exists()).toBe(false)
  wrapper.unmount()
})
