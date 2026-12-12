import { VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, routerKey } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import ImportItemsView from './ImportItemsView.vue'
import { importService } from '../import-service'
import { inventoryService } from '../service'

vi.mock('../import-service', () => ({
  importService: { preview: vi.fn(), confirm: vi.fn() },
}))

it('confirms only selected valid rows and immediately returns to stock', async () => {
  const file = new File(['Nome'], 'insumos.csv')
  const mapping = { name: 'Nome' }
  vi.mocked(importService.preview).mockResolvedValueOnce({
    headers: ['Nome'],
    mapping,
    file_hash: 'preview-hash',
    missing: [],
    rows: [
      { line: 2, status: 'valid', values: { name: 'Tomate', category: 'Hortifrúti', correction_factor: '1,25' }, original_category: 'HORTIFRÚTI', errors: [] },
      { line: 3, status: 'duplicate', values: { name: 'Cebola' }, errors: ['Nome já cadastrado.'] },
      {
        line: 4, status: 'invalid', values: { name: 'Sal', category: 'Temperos' }, category_action: 'create',
        can_manage_category: true, errors: ['Cadastre a categoria «Temperos» para importar este insumo.'],
      },
    ],
  })
  vi.mocked(importService.confirm).mockResolvedValueOnce(1)

  const history = createMemoryHistory()
  const router = createRouter({
    history,
    routes: [
      { path: '/estoque/importar', component: ImportItemsView },
      { path: '/estoque/grupos', name: 'estoque-grupos', component: { render: () => null } },
      { path: '/estoque', name: 'estoque-visao-geral', component: { template: '<div />' } },
    ],
  })
  await router.push('/estoque/importar')
  const wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(ImportItemsView)) }, { global: { plugins: [VueQueryPlugin, router] } })
  await wrapper.get('[data-part="dropzone"]').trigger('drop', { dataTransfer: { files: [file] } })
  await flushPromises()

  expect(importService.preview).toHaveBeenCalledWith(file, {})
  expect(wrapper.text()).toContain(file.name)
  expect(wrapper.text()).toContain('Nome já cadastrado.')
  expect(wrapper.text()).toContain('Limites pendentes')
  expect(wrapper.text()).toContain('Na planilha: HORTIFRÚTI')
  expect(wrapper.text()).toContain('Fator de Correção')
  expect(wrapper.text()).toContain('1,25')
  expect(wrapper.findAll('button').some((button) => button.text() === 'Criar categoria')).toBe(true)
  expect(wrapper.findAll('button').some((button) => button.text() === 'Atualizar prévia')).toBe(true)
  expect(wrapper.findAll('input[type="checkbox"]')).toHaveLength(1)
  await wrapper.get('input[type="checkbox"]').setValue(true)
  await wrapper.findAll('button').find((button) => button.text() === 'Cadastrar 1 insumo')!.trigger('click')
  await flushPromises()

  expect(importService.confirm).toHaveBeenCalledWith(file, mapping, 'preview-hash', [2])
  expect(router.currentRoute.value.path).toBe('/estoque')
  expect(history.state.inventoryNotice).toBe('1 insumo cadastrado com sucesso.')
  wrapper.unmount()
})

it('confirms the formatted category before creating it and refreshes the same spreadsheet', async () => {
  const file = new File(['Nome,Categoria'], 'insumos.csv')
  const mapping = { name: 'Nome', category: 'Categoria' }
  const preview = { headers: ['Nome', 'Categoria'], mapping, file_hash: 'preview-hash', missing: [] }
  vi.mocked(importService.preview)
    .mockResolvedValueOnce({
      ...preview,
      rows: [{
        line: 2, status: 'invalid', values: { name: 'Sal', category: 'tEMPEROS E ERVAS' },
        category_action: 'create', can_manage_category: true, errors: ['Cadastre a categoria.'],
      }],
    })
    .mockResolvedValueOnce({
      ...preview,
      rows: [{
        line: 2, status: 'valid', values: { name: 'Sal', category: 'Temperos e ervas' }, errors: [],
      }],
    })
  const create = vi.spyOn(inventoryService, 'createCategory').mockResolvedValue({
    id: 'category-id', name: 'Temperos e ervas', is_active: true, item_count: 0,
    created_at: '2026-12-11T12:00:00Z', updated_at: '2026-12-11T12:00:00Z',
  })
  const wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(ImportItemsView)) }, {
    attachTo: document.body,
    global: { plugins: [VueQueryPlugin], stubs: { RouterLink: true }, provide: { [routerKey]: { replace: vi.fn() } } },
  })
  try {
    await wrapper.get('[data-part="dropzone"]').trigger('drop', { dataTransfer: { files: [file] } })
    await flushPromises()
    expect(wrapper.get('tbody tr').text()).toContain('Temperos e ervas')
    await wrapper.findAll('button').find((button) => button.text() === 'Criar categoria')!.trigger('click')
    await flushPromises()

    const dialog = document.querySelector('[role="dialog"]')!
    expect(dialog.textContent).toContain('Confirmar nova categoria')
    expect(dialog.querySelector<HTMLInputElement>('input[name="name"]')?.value).toBe('Temperos e ervas')
    expect(create).not.toHaveBeenCalled()

    dialog.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }))
    await flushPromises()

    expect(create).toHaveBeenCalledWith('Temperos e ervas')
    expect(importService.preview).toHaveBeenLastCalledWith(file, mapping)
    expect(wrapper.get('tbody tr').text()).toContain('Temperos e ervas')
    expect(wrapper.find('input[type="checkbox"]').exists()).toBe(true)
  } finally {
    wrapper.unmount()
    create.mockRestore()
  }
})

it('rejects an unsupported file and requires a new preview after remapping', async () => {
  vi.mocked(importService.preview).mockClear()
  const file = new File(['Nome'], 'insumos.xlsx')
  const firstPreview = {
    headers: ['Nome', 'Produto'],
    mapping: { name: 'Nome' },
    file_hash: 'original-hash',
    missing: [],
    rows: [{ line: 2, status: 'valid' as const, values: { name: 'Tomate' }, errors: [] }],
  }
  vi.mocked(importService.preview)
    .mockResolvedValueOnce(firstPreview)
    .mockResolvedValueOnce({ ...firstPreview, mapping: { name: 'Produto' }, file_hash: 'updated-hash' })

  const wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(ImportItemsView)) }, {
    global: { plugins: [VueQueryPlugin], stubs: { RouterLink: true }, provide: { [routerKey]: { replace: vi.fn() } } },
  })
  const target = wrapper.get('[data-part="dropzone"]')
  await target.trigger('drop', { dataTransfer: { files: [new File(['PDF'], 'insumos.pdf')] } })
  expect(wrapper.text()).toContain('Escolha um arquivo CSV ou Excel')
  expect(importService.preview).not.toHaveBeenCalled()

  await target.trigger('drop', { dataTransfer: { files: [file] } })
  await flushPromises()
  await wrapper.get('input[type="checkbox"]').setValue(true)
  wrapper.findAllComponents({ name: 'BaseSelect' })[0]!.vm.$emit('update:modelValue', 'column:Produto')
  await flushPromises()

  expect(wrapper.text()).toContain('Atualize a prévia')
  expect(wrapper.find('input[type="checkbox"]').exists()).toBe(false)
  await wrapper.findAll('button').find((button) => button.text() === 'Atualizar prévia')!.trigger('click')
  await flushPromises()

  expect(importService.preview).toHaveBeenLastCalledWith(file, { name: 'Produto' })
  expect((wrapper.get('input[type="checkbox"]').element as HTMLInputElement).checked).toBe(false)
  wrapper.unmount()
})

it('paginates at 20 rows and brings selected rows with missing limits to the top', async () => {
  const rows = Array.from({ length: 21 }, (_, index) => ({
    line: index + 2,
    status: 'valid' as const,
    values: { name: `Insumo ${index + 1}`, min_stock: index === 20 ? '' : '1', max_stock: '10' },
    errors: [],
  }))
  vi.mocked(importService.preview).mockResolvedValueOnce({
    headers: ['Nome'], mapping: { name: 'Nome' }, file_hash: 'preview-hash', missing: [], rows,
  })
  const wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(ImportItemsView)) }, {
    global: { plugins: [VueQueryPlugin], stubs: { RouterLink: true }, provide: { [routerKey]: { replace: vi.fn() } } },
  })
  const file = new File(['Nome'], 'insumos.csv')
  await wrapper.get('[data-part="dropzone"]').trigger('drop', { dataTransfer: { files: [file] } })
  await flushPromises()

  expect(wrapper.find('[aria-label="Etapas da importação"]').exists()).toBe(false)
  expect(wrapper.findAll('tbody tr')).toHaveLength(20)
  expect(wrapper.get('footer [data-part="range"]').text()).toContain('Exibindo 1 a 20 de 21 linhas')
  expect(wrapper.text()).not.toContain('Insumo 21')
  await wrapper.findAll('button').find((button) => button.text() === 'Selecionar válidas')!.trigger('click')

  expect(wrapper.get('tbody tr').text()).toContain('Insumo 21')
  expect(wrapper.get('tbody tr').text()).toContain('Limites pendentes')
  expect(wrapper.text()).toContain('1 insumo selecionado está sem mínimo ou máximo')
  expect(wrapper.text()).toContain('21 de 21 linhas válidas selecionadas')
  wrapper.unmount()
})

it('points "Reativar categoria" to the groups screen', async () => {
  // Inventory 48 · case 72 (transitional: Inventory 49 rewrites the block)
  const file = new File(['Nome,Categoria'], 'insumos.csv')
  vi.mocked(importService.preview).mockResolvedValueOnce({
    headers: ['Nome', 'Categoria'],
    mapping: { name: 'Nome', category: 'Categoria' },
    file_hash: 'preview-hash',
    missing: [],
    rows: [{
      line: 2, status: 'invalid', values: { name: 'Sal', category: 'Temperos' },
      category_action: 'reactivate', can_manage_category: true, errors: ['A categoria está inativa.'],
    }],
  })
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/estoque/importar', component: ImportItemsView },
      { path: '/estoque/grupos', name: 'estoque-grupos', component: { render: () => null } },
      { path: '/estoque', name: 'estoque-visao-geral', component: { template: '<div />' } },
    ],
  })
  await router.push('/estoque/importar')
  const wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(ImportItemsView)) }, { global: { plugins: [VueQueryPlugin, router] } })
  try {
    await wrapper.get('[data-part="dropzone"]').trigger('drop', { dataTransfer: { files: [file] } })
    await flushPromises()

    const link = wrapper.findAll('a').find((anchor) => anchor.text().includes('Reativar categoria'))
    expect(link?.attributes('href')).toBe('/estoque/grupos')
  } finally {
    wrapper.unmount()
  }
})
