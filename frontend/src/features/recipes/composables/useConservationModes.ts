// Conservation modes in the recipes module (Tech-spec 11): the list, the options of the
// "Validade" block, the form, the status and the deletion. Same design as the recipe
// categories (Tech-spec 05); every write reloads the whole feature (§8).
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, onScopeDispose, ref, shallowRef, watch, type Ref } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { CATEGORY_OPTIONS_STALE_MS, CONSERVATION_MODE_GONE_NOTICE, NOTICE_MS, recipeKeys, SEARCH_DEBOUNCE_MS } from '../constants'
import { CONSERVATION_MODE_TEXT_MAX, type ConservationModeBody } from '../schemas/conservation-mode.schema'
import { recipesService } from '../service'
import type { ConservationMode, ConservationModeAction, ConservationModeFilters, SuggestedConservationModes } from '../types'

/** Page of the mode list; keeps the current rows while the next ones load. */
export function useConservationModes(filters: Ref<ConservationModeFilters>) {
  return useQuery({
    queryKey: computed(() => recipeKeys.conservationModes(filters.value)),
    queryFn: () => recipesService.listConservationModes(filters.value),
    placeholderData: keepPreviousData,
  })
}

/** Active modes: the "Validade" block and the count of active ones. */
export function useConservationModeOptions(enabled: Ref<boolean> = ref(true)) {
  return useQuery({
    queryKey: recipeKeys.conservationModeOptions,
    queryFn: () => recipesService.listConservationModeOptions(),
    staleTime: CATEGORY_OPTIONS_STALE_MS,
    enabled,
  })
}

/** Search, status and page of the list. Local: at most 10 active modes (decision 52). */
export function useConservationModeFilters() {
  const filters = ref<ConservationModeFilters>({ search: '', status: null, page: 1 })
  const searchText = ref('')
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  function applySearch(): void {
    const search = searchText.value.trim().slice(0, CONSERVATION_MODE_TEXT_MAX)
    if (search !== filters.value.search) filters.value = { ...filters.value, search, page: 1 }
  }
  watch(debouncedSearch, applySearch)

  return {
    filters,
    searchText,
    hasActiveFilters: computed(() => Boolean(filters.value.search || filters.value.status)),
    applySearch,
    setStatus: (status: ConservationModeFilters['status']) => (filters.value = { ...filters.value, status, page: 1 }),
    setPage: (page: number) => (filters.value = { ...filters.value, page }),
    clear: () => {
      searchText.value = ''
      filters.value = { search: '', status: null, page: 1 }
    },
  }
}

/** Creation or edition of a mode; the errors are handled by the form dialog. */
export function useSaveConservationMode() {
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: ({ modeId, body }: { modeId: string | null; body: ConservationModeBody }) =>
      modeId ? recipesService.updateConservationMode(modeId, body) : recipesService.createConservationMode(body),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: recipeKeys.all }),
    gcTime: 0,
  })
  return {
    save: (modeId: string | null, body: ConservationModeBody): Promise<ConservationMode> => mutation.mutateAsync({ modeId, body }),
    pending: computed(() => mutation.isPending.value),
    reset: () => mutation.reset(),
  }
}

/** Notice of "Usar modos sugeridos": created and skipped ones. */
export function suggestedModesNotice(result: SuggestedConservationModes): string {
  const created = result.created.length
  const skipped = result.skipped.length
  if (created === 0) return 'Todos os modos sugeridos já existem.'
  const head = created === 1 ? '1 modo sugerido foi criado.' : `${created} modos sugeridos foram criados.`
  if (skipped === 0) return head
  return `${head} ${skipped} já ${skipped === 1 ? 'existia' : 'existiam'}.`
}

/** "Usar modos sugeridos": Refrigerado, Congelado and Quente (decision 52). */
export function useSuggestedConservationModes() {
  const queryClient = useQueryClient()
  const mutation = useMutation({ mutationFn: () => recipesService.createSuggestedConservationModes(), gcTime: 0 })

  async function suggest(): Promise<{ message: string; tone: 'success' | 'danger' }> {
    try {
      const result = await mutation.mutateAsync()
      await queryClient.invalidateQueries({ queryKey: recipeKeys.all })
      return { message: suggestedModesNotice(result), tone: 'success' }
    } catch (error) {
      return { message: toApiError(error).message, tone: 'danger' }
    } finally {
      mutation.reset()
    }
  }

  return { suggest, pending: computed(() => mutation.isPending.value) }
}

type Pending =
  | { kind: 'deactivate'; mode: ConservationMode }
  | { kind: 'delete'; mode: ConservationMode }
  /** Deleting an active mode in use: explain and offer to deactivate (§10). */
  | { kind: 'explain'; mode: ConservationMode; body: string }

export interface ModeConfirmation {
  title: string
  body: string
  confirmLabel: string
  tone: 'danger' | 'neutral'
}

const IN_USE_BODY = 'Este modo é usado por fichas e não pode ser excluído. Inative-o.'
const IN_USE_INACTIVE_BODY = 'Este modo é usado por fichas e não pode ser excluído. Ele já está inativo e não aparece em novas fichas.'

function inUseTitle(mode: ConservationMode): string {
  if (mode.recipe_count === 0) return `${mode.name} está em uso`
  const noun = mode.recipe_count === 1 ? 'ficha' : 'fichas'
  return `${mode.name} tem ${mode.recipe_count} ${noun}`
}

/** Status and deletion of the modes, as the recipe categories (Tech-spec 11 §10). */
export function useConservationModeActions() {
  const queryClient = useQueryClient()

  const pending = shallowRef<Pending | null>(null)
  const explanation = shallowRef<{ title: string; body: string } | null>(null)
  const dialogError = ref<string | null>(null)
  const notice = ref<string | null>(null)
  const noticeTone = ref<'success' | 'danger'>('success')
  /** Counts the deletions: the view moves the focus to the table title. */
  const removals = ref(0)

  const mutation = useMutation({ mutationFn: (run: () => Promise<unknown>) => run(), gcTime: 0 })
  const busy = computed(() => mutation.isPending.value)

  let noticeTimer: ReturnType<typeof setTimeout> | undefined
  function say(message: string, tone: 'success' | 'danger' = 'success'): void {
    clearTimeout(noticeTimer)
    notice.value = message
    noticeTone.value = tone
    noticeTimer = setTimeout(() => (notice.value = null), NOTICE_MS)
  }
  onScopeDispose(() => clearTimeout(noticeTimer))

  const reload = () => queryClient.invalidateQueries({ queryKey: recipeKeys.all })

  const confirmation = computed<ModeConfirmation | null>(() => {
    const current = pending.value
    if (!current) return null
    const { mode } = current
    switch (current.kind) {
      case 'deactivate':
        return {
          title: `Inativar ${mode.name}?`,
          body: 'O modo deixa de aparecer para novas fichas. As fichas, ordens e lotes que já o usam continuam com ele.',
          confirmLabel: 'Inativar',
          tone: 'danger',
        }
      case 'delete':
        return {
          title: `Excluir ${mode.name}?`,
          body: 'O modo será excluído. Esta ação não pode ser desfeita.',
          confirmLabel: 'Excluir',
          tone: 'danger',
        }
      case 'explain':
        return { title: inUseTitle(mode), body: current.body, confirmLabel: 'Inativar', tone: 'neutral' }
    }
    return null
  })

  async function handleError(error: ApiError, current: Pending | null): Promise<string | null> {
    if (error.code === 'CONSERVATION_MODE_NOT_FOUND') {
      pending.value = null
      say(CONSERVATION_MODE_GONE_NOTICE)
      await reload()
      return null
    }
    if (error.code === 'CONSERVATION_MODE_IN_USE' && current?.kind === 'delete') {
      // Used by orders or lots, or a recipe linked after the list loaded: the API text
      const { mode } = current
      pending.value = null
      if (mode.is_active) pending.value = { kind: 'explain', mode, body: error.message }
      else explanation.value = { title: inUseTitle(mode), body: error.message }
      await reload()
      return null
    }
    // CONSERVATION_MODE_LIMIT_REACHED, FORBIDDEN_ROLE, network, 5xx
    return error.message
  }

  async function run(work: () => Promise<unknown>, current: Pending | null): Promise<true | string | null> {
    try {
      await mutation.mutateAsync(work)
      return true
    } catch (error) {
      return handleError(toApiError(error), current)
    } finally {
      mutation.reset()
    }
  }

  /** "Editar" is opened by the view; the rest is handled here. */
  function request(action: Exclude<ConservationModeAction, { kind: 'edit' }>, mode: ConservationMode): void {
    if (busy.value) return
    dialogError.value = null
    switch (action.kind) {
      case 'deactivate':
        pending.value = { kind: 'deactivate', mode }
        return
      case 'reactivate':
        // Loses nothing and is undone with one click: no confirmation
        void (async () => {
          const result = await run(() => recipesService.setConservationModeStatus(mode.id, true), null)
          if (result === true) {
            say(`${mode.name} foi reativado.`)
            await reload()
          } else if (result) {
            say(result, 'danger')
          }
        })()
        return
      case 'delete':
        if (mode.recipe_count === 0) pending.value = { kind: 'delete', mode }
        else if (mode.is_active) pending.value = { kind: 'explain', mode, body: IN_USE_BODY }
        else explanation.value = { title: inUseTitle(mode), body: IN_USE_INACTIVE_BODY }
        return
    }
  }

  async function confirm(): Promise<void> {
    const current = pending.value
    if (!current || busy.value) return
    dialogError.value = null
    const { mode } = current
    const deleting = current.kind === 'delete'
    const work = deleting
      ? () => recipesService.deleteConservationMode(mode.id)
      : () => recipesService.setConservationModeStatus(mode.id, false)
    const result = await run(work, current)
    if (result !== true) {
      if (result) dialogError.value = result
      return
    }
    pending.value = null
    if (deleting) {
      say(`${mode.name} foi excluído.`)
      removals.value += 1
    } else {
      say(`${mode.name} foi inativado.`)
    }
    await reload()
  }

  function cancel(): void {
    if (busy.value) return
    pending.value = null
    dialogError.value = null
  }

  return {
    confirmOpen: computed(() => pending.value !== null),
    confirmation,
    confirm,
    cancel,
    explanation,
    closeExplanation: () => (explanation.value = null),
    request,
    busy,
    dialogError,
    notice,
    noticeTone,
    removals,
    announce: say,
  }
}
