import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'
import { useRoute, useRouter, type RouteLocationRaw } from 'vue-router'
import { z } from 'zod'

import { toApiError } from '@/shared/api/errors'

import { GROUPS_ROUTE_NAME, ROUTINE_EDIT_ROUTE_NAME, ROUTINE_NEW_ROUTE_NAME, stockCountKeys } from '../constants'
import { toGroupBody, type GroupBody, type GroupFormOutput } from '../schemas/group-form.schema'
import { stockCountService } from '../service'
import type { Group } from '../types'

/** The only screens ?retorno= may lead to (D4): never a free destination (open redirect). */
const RETURN_ROUTES = [ROUTINE_NEW_ROUTE_NAME, ROUTINE_EDIT_ROUTE_NAME] as const

const firstOf = (value: unknown) => (Array.isArray(value) ? value[0] : value)

/** What the edit changed: PATCH sends only that (§7). */
function changes(body: GroupBody, original: Group): Partial<GroupBody> {
  const patch: Partial<GroupBody> = {}
  if (body.name !== original.name) patch.name = body.name
  if (body.description !== (original.description ?? null)) patch.description = body.description
  const before = original.items.map((item) => item.item_id)
  if (body.item_ids.length !== before.length || body.item_ids.some((id, index) => id !== before[index])) patch.item_ids = body.item_ids
  return patch
}

/**
 * Create and edit a group (Stock-Count 08 §10), with the translation of the API errors. A failure
 * keeps the form as it is: the screen shows the error where it belongs.
 */
export function useSaveGroup() {
  const route = useRoute()
  const router = useRouter()
  const client = useQueryClient()

  const nameError = ref<string | null>(null)
  /** GROUP_ITEM_INACTIVE: the API names the item ("remova {nome} para salvar"). */
  const inactiveItemName = ref<string | null>(null)
  const alert = ref<string | null>(null)
  /** Network or server failure: the "Erro ao salvar" block of frame 11. */
  const saveFailed = ref(false)
  const notFound = ref(false)
  /** Bumped when the list must be read again from the server. */
  const reloadItems = ref(0)

  const mutation = useMutation({
    mutationFn: ({ body, original }: { body: GroupBody; original: Group | null }) =>
      original ? stockCountService.updateGroup(original.id, changes(body, original)) : stockCountService.createGroup(body),
    onSuccess: () => client.invalidateQueries({ queryKey: stockCountKeys.all }),
  })

  /** The routine form of ?retorno= (D4), or null: only the whitelisted names, with a valid id. */
  function returnRoute(): { name: string; params?: { routineId: string } } | null {
    const name = firstOf(route.query.retorno)
    if (!RETURN_ROUTES.includes(name as (typeof RETURN_ROUTES)[number]) || !router.hasRoute(name as string)) return null
    if (name === ROUTINE_NEW_ROUTE_NAME) return { name }
    const routineId = firstOf(route.query.rotina)
    return z.uuid().safeParse(routineId).success ? { name: name as string, params: { routineId: routineId as string } } : null
  }

  /** After a save: the routine with the new group (Stock-Count 09 reads createdGroupId), or the list. */
  function destination(created: Group | null): RouteLocationRaw {
    const back = created ? returnRoute() : null
    if (back && created) return { ...back, state: { createdGroupId: created.id } }
    return { name: GROUPS_ROUTE_NAME, state: { notice: created ? 'Grupo criado.' : 'Grupo atualizado.' } }
  }

  /** "Cancelar" and "Voltar": the routine of ?retorno=, or the list. */
  const backRoute = (): RouteLocationRaw => returnRoute() ?? { name: GROUPS_ROUTE_NAME }

  function reset(): void {
    nameError.value = null
    inactiveItemName.value = null
    alert.value = null
    saveFailed.value = false
  }

  async function save(values: GroupFormOutput, original: Group | null): Promise<boolean> {
    reset()
    try {
      const saved = await mutation.mutateAsync({ body: toGroupBody(values), original })
      await router.push(destination(original ? null : saved))
      return true
    } catch (error) {
      const apiError = toApiError(error)
      switch (apiError.code) {
        case 'GROUP_NAME_TAKEN':
          nameError.value = 'Já existe um grupo com este nome. Escolha outro nome.'
          break
        case 'GROUP_ITEM_INACTIVE':
          inactiveItemName.value = apiError.message.match(/^Insumo inativo: remova (.+) para salvar\.$/)?.[1] ?? null
          alert.value = inactiveItemName.value ? null : apiError.message
          break
        case 'GROUP_ITEM_NOT_FOUND':
        case 'GROUP_ITEM_DUPLICATED':
          alert.value = 'Algum insumo mudou ou saiu do estoque. Revise a lista.'
          reloadItems.value += 1
          break
        case 'GROUP_LIMIT_REACHED':
          alert.value = 'Você chegou ao limite de 200 grupos. Inative ou reaproveite um existente.'
          break
        case 'GROUP_NOT_FOUND':
          notFound.value = true
          break
        default:
          saveFailed.value = true
      }
      return false
    }
  }

  return { save, backRoute, saving: mutation.isPending, nameError, inactiveItemName, alert, saveFailed, notFound, reloadItems }
}
