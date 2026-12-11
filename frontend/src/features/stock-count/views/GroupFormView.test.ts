import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseInput, BaseTooltipProvider } from '@/shared/components'

import { GROUP_EDIT_ROUTE_NAME, GROUP_NEW_ROUTE_NAME, GROUPS_ROUTE_NAME, OVERVIEW_ROUTE_NAME } from '../constants'
import { CATEGORIES, group, groupItem, GROUP_ITEMS } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { signIn } from '../test-support/test-utils'
import GroupFormView from './GroupFormView.vue'

let wrapper: VueWrapper | undefined
let router: Router

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
  signIn('admin')
  vi.spyOn(stockCountService, 'listCategoryOptions').mockResolvedValue(CATEGORIES)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function mountForm(path: string) {
  const empty = { render: () => null }
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: empty },
      { path: '/contagem/grupos', name: GROUPS_ROUTE_NAME, component: empty },
      { path: '/contagem/grupos/novo', name: GROUP_NEW_ROUTE_NAME, component: GroupFormView },
      { path: '/contagem/grupos/:groupId', name: GROUP_EDIT_ROUTE_NAME, component: GroupFormView },
    ],
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  await flushPromises()
}

const saveButton = () => wrapper!.findAll('[data-part="form-actions"] button').at(-1)!

describe('GroupFormView', () => {
  it('blocks the save with an empty list and shows its block', async () => {
    // Stock-Count 08 · case 25
    await mountForm('/contagem/grupos/novo')

    expect(wrapper!.get('h1').text()).toBe('Criar Grupo de Insumos')
    expect(wrapper!.text()).toContain('Nenhum insumo no grupo')
    expect(wrapper!.get('[data-part="selected-count"]').text()).toBe('0 insumos selecionados')
    expect(saveButton().text()).toBe('Salvar grupo')
    expect(saveButton().attributes()).toHaveProperty('disabled')
    expect(wrapper!.get('[data-part="routines-notice"]').text()).toContain('Este grupo ainda não está em nenhuma rotina.')
  })

  it('asks before leaving with changes', async () => {
    // Stock-Count 08 · case 26
    await mountForm('/contagem/grupos/novo')

    wrapper!.getComponent(BaseInput).vm.$emit('update:modelValue', 'Bebidas')
    await flushPromises()
    await router.push({ name: GROUPS_ROUTE_NAME })
    await flushPromises()

    expect(router.currentRoute.value.name).toBe(GROUP_NEW_ROUTE_NAME)
    const dialog = document.querySelector('[role="alertdialog"]')!
    expect(dialog.textContent).toContain('Descartar as alterações?')
    ;[...dialog.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Descartar')!.click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(GROUPS_ROUTE_NAME)
  })

  it('leaves without asking when nothing changed', async () => {
    await mountForm('/contagem/grupos/novo')

    await router.push({ name: GROUPS_ROUTE_NAME })
    await flushPromises()

    expect(router.currentRoute.value.name).toBe(GROUPS_ROUTE_NAME)
  })

  it('shows "Grupo não encontrado" for a group that does not exist', async () => {
    // Stock-Count 08 · case 27
    vi.spyOn(stockCountService, 'getGroup').mockRejectedValue(new ApiError(404, 'GROUP_NOT_FOUND', 'Grupo não encontrado.'))
    await mountForm(`/contagem/grupos/${group().id}`)

    expect(wrapper!.text()).toContain('Grupo não encontrado')
    expect(wrapper!.text()).toContain('Voltar para Grupos de Insumos')
  })

  it('loads the group to edit, and an inactive item blocks the save', async () => {
    vi.spyOn(stockCountService, 'getGroup').mockResolvedValue(
      group({ items: [...GROUP_ITEMS, groupItem({ item_id: 'a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d', position: 4, name: 'Licor Antigo', is_active: false })] }),
    )
    await mountForm(`/contagem/grupos/${group().id}`)

    expect(wrapper!.get('h1').text()).toBe('Editar Grupo de Insumos')
    expect(wrapper!.text()).toContain('Última alteração por Marcos Silva em 12/11/2026.')
    expect(wrapper!.get('[data-part="routines-notice"]').text()).toContain('Rotinas vinculadas: Bebidas e Bar')
    expect(wrapper!.findAll('[data-part="item-row"]')).toHaveLength(4)
    expect(wrapper!.text()).toContain('Insumo inativo: remova para salvar')
    expect(saveButton().text()).toBe('Salvar alterações')
    expect(saveButton().attributes()).toHaveProperty('disabled')
  })

  it('saves the edit and keeps the form on a network failure', async () => {
    vi.spyOn(stockCountService, 'getGroup').mockResolvedValue(group())
    const update = vi.spyOn(stockCountService, 'updateGroup').mockRejectedValueOnce(new Error('Network Error'))
    await mountForm(`/contagem/grupos/${group().id}`)

    wrapper!.getComponent(BaseInput).vm.$emit('update:modelValue', 'Bebidas do Bar')
    await flushPromises()
    await saveButton().trigger('click')
    await flushPromises()

    expect(update).toHaveBeenCalledWith(group().id, { name: 'Bebidas do Bar' })
    expect(wrapper!.text()).toContain('Erro ao salvar')
    expect(wrapper!.text()).toContain('Não foi possível salvar. Verifique sua conexão e tente novamente.')
    expect(wrapper!.getComponent(BaseInput).props('modelValue')).toBe('Bebidas do Bar')

    update.mockResolvedValue(group({ name: 'Bebidas do Bar' }))
    await wrapper!.findAll('button').find((button) => button.text() === 'Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(GROUPS_ROUTE_NAME)
  })

  it('saves once the name refused by the first submit is fixed', async () => {
    vi.spyOn(stockCountService, 'getGroup').mockResolvedValue(group())
    const update = vi.spyOn(stockCountService, 'updateGroup').mockResolvedValue(group({ name: 'Bebidas do Bar' }))
    await mountForm(`/contagem/grupos/${group().id}`)

    wrapper!.getComponent(BaseInput).vm.$emit('update:modelValue', '')
    await flushPromises()
    await saveButton().trigger('click')
    await flushPromises()
    expect(update).not.toHaveBeenCalled()

    wrapper!.getComponent(BaseInput).vm.$emit('update:modelValue', 'Bebidas do Bar')
    await flushPromises()
    await saveButton().trigger('click')
    await flushPromises()
    expect(update).toHaveBeenCalledWith(group().id, { name: 'Bebidas do Bar' })
  })
})
