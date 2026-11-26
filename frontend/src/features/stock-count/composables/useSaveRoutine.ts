import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'

import { ROUTINE_ROUTE_NAME, stockCountKeys } from '../constants'
import { NO_GROUP_MESSAGE, toRoutineBody, type RoutineBody, type RoutineFormOutput } from '../schemas/routine-form.schema'
import { stockCountService } from '../service'
import type { Routine } from '../types'
import { formatTime } from '../utils'

/** Where each API error of a save goes (§6). */
export interface RoutineSaveErrors {
  name?: string
  defaultResponsibleId?: string
  groups?: string
  modality?: string
}

/** The saved routine as the body it would have, to compare field by field. */
function savedBody(routine: Routine): RoutineBody {
  return {
    name: routine.name,
    instructions: routine.instructions,
    default_responsible_id: routine.default_responsible.id,
    modality: routine.modality,
    frequency: routine.frequency,
    weekdays: routine.weekdays,
    month_day: routine.month_day,
    scheduled_time: formatTime(routine.scheduled_time),
    group_ids: routine.groups.map((group) => group.id),
    ...(routine.frequency === 'biweekly' ? { starts_on: routine.starts_on } : {}),
  }
}

/** What the edit changed: PATCH sends only that (§9.1). */
function changes(body: RoutineBody, original: Routine): Partial<RoutineBody> {
  const before = savedBody(original)
  const patch: Record<string, unknown> = {}
  for (const key of Object.keys(body) as (keyof RoutineBody)[]) {
    if (JSON.stringify(body[key]) !== JSON.stringify(before[key])) patch[key] = body[key]
  }
  // A locked modality never changes (Stock-Count 03 D7): it is not sent
  if (original.modality_locked) delete patch.modality
  return patch as Partial<RoutineBody>
}

/**
 * Create and edit a routine (Stock-Count 09 §10), with the translation of the API errors. A failure
 * keeps the form as it is: the screen shows each error where it belongs.
 */
export function useSaveRoutine() {
  const router = useRouter()
  const client = useQueryClient()

  const errors = ref<RoutineSaveErrors>({})
  /** ROUTINE_MODALITY_LOCKED: the field goes back to the saved value and stays locked. */
  const modalityLocked = ref(false)
  /** Network or server failure: the "Erro ao salvar" block of frame 11. */
  const saveFailed = ref(false)
  const notFound = ref(false)

  const mutation = useMutation({
    mutationFn: ({ body, original }: { body: RoutineBody; original: Routine | null }) =>
      original ? stockCountService.updateRoutine(original.id, changes(body, original)) : stockCountService.createRoutine(body),
    onSuccess: () => client.invalidateQueries({ queryKey: stockCountKeys.all }),
  })

  function reset(): void {
    errors.value = {}
    saveFailed.value = false
  }

  async function save(values: RoutineFormOutput, original: Routine | null): Promise<boolean> {
    reset()
    try {
      const saved = await mutation.mutateAsync({ body: toRoutineBody(values), original })
      await router.push({
        name: ROUTINE_ROUTE_NAME,
        params: { routineId: saved.id },
        state: { notice: original ? 'Rotina atualizada.' : 'Rotina criada.' },
      })
      return true
    } catch (error) {
      switch (toApiError(error).code) {
        case 'ROUTINE_NAME_TAKEN':
          errors.value = { name: 'Já existe uma rotina com este nome. Escolha outro nome.' }
          break
        case 'ROUTINE_RESPONSIBLE_INVALID':
          errors.value = { defaultResponsibleId: 'Escolha um responsável ativo (administrador ou estoquista).' }
          break
        case 'ROUTINE_NO_ACTIVE_GROUPS':
          errors.value = { groups: NO_GROUP_MESSAGE }
          break
        case 'ROUTINE_GROUP_INVALID':
          errors.value = { groups: 'Algum grupo escolhido não existe ou está inativo.' }
          break
        case 'ROUTINE_MODALITY_LOCKED':
          errors.value = { modality: 'Esta rotina já iniciou contagens. A modalidade não muda depois disso.' }
          modalityLocked.value = true
          break
        case 'ROUTINE_NOT_FOUND':
          notFound.value = true
          break
        default:
          saveFailed.value = true
      }
      return false
    }
  }

  return { save, saving: mutation.isPending, errors, modalityLocked, saveFailed, notFound }
}
