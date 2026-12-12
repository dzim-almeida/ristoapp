import { VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { recipeImportService } from '../import-service'
import { RECIPE_CATEGORIES_ROUTE_NAME, RECIPES_OVERVIEW_ROUTE_NAME } from '../route'
import ImportRecipesView from './ImportRecipesView.vue'

vi.mock('../import-service', () => ({
  recipeImportService: { preview: vi.fn(), confirm: vi.fn() },
}))

it.each(['xlsx', 'csv'])('maps %s ingredient columns, selects valid dishes and returns after saving', async (extension) => {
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
      ...row, id: 3, name: 'Doce', status: 'invalid', category_action: 'create', can_manage_category: true,
      errors: ['Cadastre a categoria «Doces» para importar esta ficha.'],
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
  expect(wrapper.text()).toContain('Cadastre a categoria «Doces»')
  expect(wrapper.find('a[target="_blank"]').exists()).toBe(false)
  expect(button('Atualizar prévia')).toBeDefined()
  expect(wrapper.findAll('input[type="checkbox"]')).toHaveLength(1)
  await button('Selecionar válidas').trigger('click')
  await button('Cadastrar 1 ficha').trigger('click')
  await flushPromises()
  expect(recipeImportService.confirm).toHaveBeenCalledWith(file, mapping, 'mapped', [1])
  expect(router.currentRoute.value.name).toBe(RECIPES_OVERVIEW_ROUTE_NAME)
  expect(history.state.recipeImportNotice).toContain('1 ficha técnica cadastrada')
  wrapper.unmount()
})
