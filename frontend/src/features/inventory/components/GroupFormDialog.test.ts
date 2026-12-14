import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { AxiosError, AxiosHeaders } from 'axios'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h, nextTick, ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { inventoryService } from '../service'
import type { Group } from '../types'
import GroupFormDialog from './GroupFormDialog.vue'

const GROUP: Group = {
  id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  name: 'Carnes e Aves',
  is_system: false,
  counts_in_cmv: true,
  category_count: 3,
  item_count: 0,
  created_at: '2026-10-07T15:00:00Z',
  updated_at: '2026-10-07T15:00:00Z',
}

function apiError(status: number, code: string, message: string, field: string | null = null): AxiosError {
  const headers = new AxiosHeaders()
  return new AxiosError(message, 'ERR', undefined, undefined, {
    status,
    statusText: '',
    headers,
    config: { headers },
    data: { success: false, error: { code, message, field, details: [] } },
  })
}

function setup(group: Pick<Group, 'id' | 'name'> | null = null) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
  const open = ref(true)
  const saved = vi.fn()
  const gone = vi.fn()
  const wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(GroupFormDialog, {
            open: open.value,
            'onUpdate:open': (value: boolean) => (open.value = value),
            group,
            onSaved: saved,
            onGone: gone,
          }),
        ),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  return { wrapper, open, saved, gone, invalidate }
}

const input = () => document.querySelector<HTMLInputElement>('[role="dialog"] input[name="name"]')!
const dialogText = () => document.querySelector('[role="dialog"]')?.textContent ?? ''
const alertText = () => document.querySelector('[role="dialog"] [role="alert"], [role="dialog"] [role="status"]')?.textContent ?? ''

async function typeName(value: string) {
  input().value = value
  input().dispatchEvent(new Event('input'))
  await nextTick()
}

async function submit() {
  document.querySelector<HTMLFormElement>('[role="dialog"] form')!.dispatchEvent(new Event('submit', { cancelable: true }))
  await flushPromises()
}

afterEach(() => {
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('GroupFormDialog', () => {
  it('creates a group and reloads the inventory', async () => {
    // case 18
    const created = { ...GROUP, name: 'Congelados' }
    const create = vi.spyOn(inventoryService, 'createGroup').mockResolvedValue(created)
    const { open, saved, invalidate } = setup()
    await flushPromises()
    expect(dialogText()).toContain('Novo Grupo')
    expect(dialogText()).toContain('Criar Grupo')

    await typeName('Congelados')
    await submit()

    expect(create).toHaveBeenCalledWith('Congelados')
    expect(saved).toHaveBeenCalledWith(created, true)
    expect(open.value).toBe(false)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it('renames starting from the current name', async () => {
    // case 19
    const rename = vi.spyOn(inventoryService, 'renameGroup').mockResolvedValue({ ...GROUP, name: 'Carnes e Ovos' })
    const { saved } = setup(GROUP)
    await flushPromises()
    expect(dialogText()).toContain('Renomear Grupo')
    expect(input().value).toBe('Carnes e Aves')

    await typeName('Carnes e Ovos')
    await submit()

    expect(rename).toHaveBeenCalledWith(GROUP.id, 'Carnes e Ovos')
    expect(saved).toHaveBeenCalledWith(expect.objectContaining({ name: 'Carnes e Ovos' }), false)
  })

  it('refuses an empty name without calling the API', async () => {
    // case 20
    const create = vi.spyOn(inventoryService, 'createGroup')
    setup()
    await flushPromises()

    await submit()

    expect(dialogText()).toContain('Informe o nome do grupo.')
    expect(create).not.toHaveBeenCalled()
  })

  it('shows a repeated name with the API message on the field and focuses it', async () => {
    // case 21
    const message = 'Já existe um grupo com este nome.'
    vi.spyOn(inventoryService, 'createGroup').mockRejectedValue(apiError(409, 'GROUP_NAME_ALREADY_EXISTS', message, 'name'))
    const { open } = setup()
    await flushPromises()

    await typeName('Carnes')
    await submit()

    expect(dialogText()).toContain(message)
    expect(input().getAttribute('aria-invalid')).toBe('true')
    expect(document.activeElement).toBe(input())
    expect(open.value).toBe(true)
  })

  it('shows the limit error in an alert at the top', async () => {
    // case 22
    const message = 'Limite de 10 grupos atingido. Exclua um grupo sem insumos para criar outro.'
    vi.spyOn(inventoryService, 'createGroup').mockRejectedValue(apiError(409, 'GROUP_LIMIT_REACHED', message))
    const { open } = setup()
    await flushPromises()

    await typeName('Congelados')
    await submit()

    expect(alertText()).toContain(message)
    expect(open.value).toBe(true)
  })

  it('tells "gone" and closes when the group being renamed no longer exists', async () => {
    // case 23
    vi.spyOn(inventoryService, 'renameGroup').mockRejectedValue(apiError(404, 'GROUP_NOT_FOUND', 'Grupo não encontrado.'))
    const { open, gone } = setup(GROUP)
    await flushPromises()

    await submit()

    expect(gone).toHaveBeenCalled()
    expect(open.value).toBe(false)
  })

  it('shows the locked system group in an alert', async () => {
    // case 24
    const message = 'O grupo Produção é mantido pelo sistema e não pode ser alterado.'
    vi.spyOn(inventoryService, 'renameGroup').mockRejectedValue(apiError(409, 'GROUP_SYSTEM_LOCKED', message))
    const { open } = setup(GROUP)
    await flushPromises()

    await submit()

    expect(alertText()).toContain(message)
    expect(open.value).toBe(true)
  })

  it('starts from scratch at each opening', async () => {
    // case 25
    vi.spyOn(inventoryService, 'createGroup').mockRejectedValue(
      apiError(409, 'GROUP_NAME_ALREADY_EXISTS', 'Já existe um grupo com este nome.', 'name'),
    )
    const { open } = setup()
    await flushPromises()
    await typeName('Carnes')
    await submit()

    open.value = false
    await flushPromises()
    open.value = true
    await flushPromises()

    expect(input().value).toBe('')
    expect(dialogText()).not.toContain('Já existe')
  })

  it('does not send twice while saving', async () => {
    // case 26
    let finish!: (group: Group) => void
    const create = vi.spyOn(inventoryService, 'createGroup').mockReturnValue(new Promise<Group>((resolve) => (finish = resolve)))
    setup()
    await flushPromises()
    await typeName('Congelados')

    await submit()
    await submit()

    expect(create).toHaveBeenCalledTimes(1)
    const save = [...document.querySelectorAll('[role="dialog"] button')].find((button) => button.textContent?.includes('Criar Grupo'))
    expect(save?.getAttribute('aria-busy') === 'true' || save?.hasAttribute('disabled')).toBe(true)
    finish({ ...GROUP, name: 'Congelados' })
    await flushPromises()
  })
})
