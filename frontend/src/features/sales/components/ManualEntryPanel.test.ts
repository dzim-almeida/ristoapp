import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { MANUAL_OPTIONS } from '../fixtures'
import { salesService } from '../service'
import { usePostingDraftStore } from '../store'
import ManualEntryPanel from './ManualEntryPanel.vue'
import ProductSearch from './ProductSearch.vue'

let wrapper: VueWrapper | undefined
let queryClient: QueryClient
const CALDO = MANUAL_OPTIONS.unmarked_items[0]!
const caldoOption = { group: 'unmarked' as const, id: CALDO.id, name: CALDO.name, subtitle: 'Insumo · Bebidas · não marcado como revenda', markable: true }

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(salesService, 'searchProductOptions').mockResolvedValue(MANUAL_OPTIONS)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function mountPanel() {
  queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(ManualEntryPanel)) },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  await flushPromises()
  return wrapper
}

describe('ManualEntryPanel', () => {
  it('adds a dish on top and puts the cursor in its quantity', async () => {
    // Sales 13 · case 07
    await mountPanel()
    const recipe = MANUAL_OPTIONS.recipes[1]!
    wrapper!.getComponent(ProductSearch).vm.$emit('add', { group: 'recipe', id: recipe.id, name: recipe.name, subtitle: 'REC-038 · Carnes', markable: false })
    await flushPromises()

    const draft = usePostingDraftStore()
    expect(draft.manualLines.map((line) => line.key)).toEqual([`recipe:${recipe.id}`])
    expect(document.activeElement).toBe(wrapper!.get(`tr[data-key="recipe:${recipe.id}"] input`).element)
    expect(wrapper!.get('[data-part="added-count"]').text()).toBe('Exibindo 1 item adicionado')
    // The search sits in the filter bar and the count in the table footer (user review 2026-11-20)
    expect(wrapper!.find('[data-part="toolbar"] input').exists()).toBe(true)
    expect(wrapper!.get('footer [data-part="added-count"]').text()).toBe('Exibindo 1 item adicionado')
  })

  it('marks an item as resale and then adds it; a refused marking adds nothing', async () => {
    // Sales 13 · case 08
    vi.spyOn(salesService, 'markItemAsResale').mockResolvedValue({ ...CALDO, is_resale: true })
    await mountPanel()
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')

    wrapper!.getComponent(ProductSearch).vm.$emit('add', caldoOption)
    await flushPromises()

    expect(salesService.markItemAsResale).toHaveBeenCalledWith(CALDO.id)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['sales', 'options'] })
    const draft = usePostingDraftStore()
    expect(draft.manualLines).toEqual([
      { key: `resale_item:${CALDO.id}`, kind: 'resale_item', id: CALDO.id, name: CALDO.name, subtitle: 'Insumo · Bebidas', quantity: null },
    ])

    draft.removeLine(`resale_item:${CALDO.id}`)
    vi.mocked(salesService.markItemAsResale).mockRejectedValue(
      new ApiError(422, 'ITEM_NOT_MARKABLE', 'Só insumos comprados ativos em unidades (un) podem ser itens de revenda.'),
    )
    wrapper!.getComponent(ProductSearch).vm.$emit('add', caldoOption)
    await flushPromises()

    expect(draft.manualLines).toEqual([])
    expect(wrapper!.get('[data-part="mark-error"]').text()).toBe('Só insumos comprados ativos em unidades (un) podem ser itens de revenda.')

    vi.mocked(salesService.markItemAsResale).mockRejectedValue(new ApiError(404, 'ITEM_NOT_FOUND', 'Insumo não encontrado.'))
    wrapper!.getComponent(ProductSearch).vm.$emit('add', caldoOption)
    await flushPromises()
    expect(wrapper!.get('[data-part="mark-error"]').text()).toBe('Este insumo não existe mais.')

    vi.mocked(salesService.markItemAsResale).mockRejectedValue(new ApiError(503, 'SERVICE_UNAVAILABLE', 'Fora do ar'))
    wrapper!.getComponent(ProductSearch).vm.$emit('add', caldoOption)
    await flushPromises()
    expect(wrapper!.get('[data-part="mark-error"]').text()).toBe('Não foi possível marcar o insumo. Tente de novo.')
  })
})
