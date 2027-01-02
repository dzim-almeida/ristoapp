import { VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, routerKey } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import ImportItemsView from './ImportItemsView.vue'
import { importService } from '../import-service'

vi.mock('../import-service', () => ({
  importService: { preview: vi.fn(), confirm: vi.fn() },
}))

type Role = 'admin' | 'stockist' | 'cook'

function signIn(role: Role): void {
  useAuthStore().setSession({
    access_token: 'a.b.c',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Helena', email: 'h@ristoapp.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
  })
}

beforeEach(() => {
  setActivePinia(createPinia())
  signIn('admin')
})

it('confirms only selected valid rows and immediately returns to stock', async () => {
  const file = new File(['Nome'], 'insumos.csv')
  const mapping = { name: 'Nome' }
  vi.mocked(importService.preview).mockResolvedValueOnce({
    headers: ['Nome'],
    mapping,
    file_hash: 'preview-hash',
    missing: [],
    rows: [
      {
        line: 2, status: 'valid', values: { name: 'Tomate', group: 'Carnes e Aves', category: 'Hortifrúti', correction_factor: '1,25' },
        original_group: 'CARNES', original_category: 'HORTIFRÚTI', errors: [],
      },
      { line: 3, status: 'duplicate', values: { name: 'Cebola' }, errors: ['Nome já cadastrado.'] },
      {
        line: 4, status: 'invalid', values: { name: 'Sal', group: 'Mercearia' },
        errors: ['Cadastre o grupo «Mercearia» em Grupos para importar este insumo.'],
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
  expect(wrapper.text()).toContain('Na planilha: CARNES')
  expect(wrapper.text()).toContain('Na planilha: HORTIFRÚTI')
  expect(wrapper.text()).toContain('Fator de Correção')
  expect(wrapper.text()).toContain('1,25')
  // Case 38: the import creates and reactivates nothing
  expect(wrapper.text()).not.toContain('Criar categoria')
  expect(wrapper.text()).not.toContain('Reativar categoria')
  expect(wrapper.findAll('input[type="checkbox"]')).toHaveLength(1)
  await wrapper.get('input[type="checkbox"]').setValue(true)
  await wrapper.findAll('button').find((button) => button.text() === 'Cadastrar 1 insumo')!.trigger('click')
  await flushPromises()

  expect(importService.confirm).toHaveBeenCalledWith(file, mapping, 'preview-hash', [2])
  expect(router.currentRoute.value.path).toBe('/estoque')
  expect(history.state.inventoryNotice).toBe('1 insumo cadastrado com sucesso.')
  wrapper.unmount()
})

const GROUP_ERROR_PREVIEW = {
  headers: ['Nome', 'Grupo', 'Categoria'],
  mapping: { name: 'Nome', group: 'Grupo', category: 'Categoria' },
  file_hash: 'preview-hash',
  missing: [],
  rows: [{
    line: 2, status: 'invalid' as const, values: { name: 'Sal', group: 'Inexistente', category: '' },
    errors: ['Cadastre o grupo «Inexistente» em Grupos para importar este insumo.'],
  }],
}

async function mountWithGroupError(role: Role) {
  signIn(role)
  vi.mocked(importService.preview).mockResolvedValueOnce(GROUP_ERROR_PREVIEW)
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
  await wrapper.get('[data-part="dropzone"]').trigger('drop', { dataTransfer: { files: [new File(['Nome'], 'insumos.csv')] } })
  await flushPromises()
  return wrapper
}

it('shows the API text of a group error and "Abrir Grupos" only to the admin', async () => {
  // Inventory 49 · case 37
  const admin = await mountWithGroupError('admin')
  expect(admin.text()).toContain('Cadastre o grupo «Inexistente» em Grupos')
  expect(admin.findAll('a').find((anchor) => anchor.text().includes('Abrir Grupos'))?.attributes('href')).toBe('/estoque/grupos')
  admin.unmount()

  const stockist = await mountWithGroupError('stockist')
  expect(stockist.text()).toContain('Cadastre o grupo «Inexistente» em Grupos')
  expect(stockist.text()).not.toContain('Abrir Grupos')
  stockist.unmount()
})

it('maps the "Grupo" column as required and the "Categoria" one as optional', async () => {
  // Inventory 49 · case 36
  const wrapper = await mountWithGroupError('admin')
  const labels = wrapper.findAll('label').map((label) => label.text())

  expect(labels).toContain('Grupo')
  expect(labels.find((text) => text.startsWith('Categoria'))).toContain('opcional')
  expect(wrapper.find('th').exists()).toBe(true)
  expect(wrapper.findAll('th').map((cell) => cell.text())).toContain('Grupo')
  wrapper.unmount()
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
