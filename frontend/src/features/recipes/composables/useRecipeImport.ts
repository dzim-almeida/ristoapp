import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref, shallowRef } from 'vue'

import { toApiError } from '@/shared/api/errors'
import type { AlertTone } from '@/shared/components'

import { IMPORT_MAX_BYTES, recipeKeys } from '../constants'
import { canEnter, check, initialSelection, uncheck } from '../import-selection'
import { recipeImportService } from '../import-service'
import type { ImportRecipe, RecipeImportPreview, RecipeImportResult } from '../types'

export interface ImportFailure {
  tone: AlertTone
  title?: string
  message: string
  /** What the person can do about it, beside the text. */
  action?: 'template' | 'retry' | 'recheck'
}

/** What went along when a production was unmarked (import decision 37). */
export interface DraggedNotice {
  production: ImportRecipe
  dragged: ImportRecipe[]
}

const TEMPLATE_NAME = 'modelo-fichas-tecnicas.xlsx'
const RECHECK = 'recheck' as const

/** Phases, sending, selection, errors and confirmation of the import (Tech-spec 29 §6). */
export function useRecipeImport() {
  const queryClient = useQueryClient()
  const file = shallowRef<File | null>(null)
  const preview = shallowRef<RecipeImportPreview | null>(null)
  const result = shallowRef<RecipeImportResult | null>(null)
  const selected = shallowRef<ReadonlySet<number>>(new Set())
  const notice = shallowRef<DraggedNotice | null>(null)
  let beforeDrag: ReadonlySet<number> = new Set()

  const reading = ref(false)
  const confirming = ref(false)
  const downloading = ref(false)
  /** The registrations changed, or nobody knows what entered: confirming waits for a new check. */
  const stale = ref(false)
  const uploadFailure = ref<ImportFailure | null>(null)
  const confirmFailure = ref<ImportFailure | null>(null)
  const templateFailure = ref('')
  /** Changes with each file chosen: the screen starts over; checking the same file keeps its place. */
  const fileCount = ref(0)

  const busy = computed(() => reading.value || confirming.value)
  const phase = computed(() => (result.value ? 'result' : preview.value ? 'preview' : 'upload'))
  const recipes = computed<ImportRecipe[]>(() =>
    preview.value ? [...preview.value.productions, ...preview.value.dishes] : [],
  )
  const importable = computed(() => recipes.value.filter(canEnter))

  function reset(): void {
    file.value = null
    preview.value = null
    result.value = null
    selected.value = new Set()
    notice.value = null
    stale.value = false
    uploadFailure.value = null
    confirmFailure.value = null
  }

  /** `unmarked`: what the person had left out, when the same file is checked again (D2). */
  async function read(unmarked: number[] = []): Promise<void> {
    if (!file.value) return
    reading.value = true
    uploadFailure.value = null
    try {
      preview.value = await recipeImportService.preview(file.value)
      selected.value = initialSelection(recipes.value, unmarked)
      notice.value = null
      confirmFailure.value = null
      stale.value = false
    } catch (cause) {
      uploadFailure.value = readFailure(cause)
      // A file the API refuses is not kept: nobody confirms one thinking it is another
      if (uploadFailure.value.action !== 'retry') {
        file.value = null
        preview.value = null
      }
    } finally {
      reading.value = false
    }
  }

  async function choose(chosen: File): Promise<void> {
    if (busy.value) return
    reset()
    fileCount.value += 1
    if (!/\.xlsx$/i.test(chosen.name)) {
      uploadFailure.value = { tone: 'danger', message: 'Envie um arquivo Excel (.xlsx) no modelo do RistoApp.' }
      return
    }
    if (chosen.size > IMPORT_MAX_BYTES) {
      uploadFailure.value = { tone: 'danger', message: 'O arquivo excede o limite de 5 MB.' }
      return
    }
    reading.value = true
    try {
      // A copy in memory: Chrome refuses to send a file that was saved again after being chosen
      // (ERR_UPLOAD_FILE_CHANGED), and "Conferir de novo" would blame the connection
      file.value = new File([await chosen.arrayBuffer()], chosen.name, { type: chosen.type })
    } catch {
      reading.value = false
      uploadFailure.value = { tone: 'danger', message: 'Não foi possível ler o arquivo. Selecione outra vez.' }
      return
    }
    await read()
  }

  /** After a failure without an answer about the file: the same request again. */
  async function retry(): Promise<void> {
    await (preview.value ? recheck() : read())
  }

  async function recheck(): Promise<void> {
    if (busy.value) return
    await read(importable.value.filter((recipe) => !selected.value.has(recipe.id)).map((recipe) => recipe.id))
  }

  function toggle(id: number, marked: boolean): void {
    if (busy.value) return
    notice.value = null
    if (marked) {
      selected.value = check(selected.value, id, recipes.value)
      return
    }
    const before = selected.value
    const outcome = uncheck(before, id, recipes.value)
    selected.value = outcome.selected
    if (outcome.dragged.length === 0) return
    beforeDrag = before
    const byId = new Map(recipes.value.map((recipe) => [recipe.id, recipe]))
    notice.value = { production: byId.get(id)!, dragged: outcome.dragged.map((dragged) => byId.get(dragged)!) }
  }

  function undoDrag(): void {
    if (busy.value || !notice.value) return
    selected.value = beforeDrag
    notice.value = null
  }

  /** The whole file, both tabs, as the count of the bar. */
  function toggleAll(): void {
    if (busy.value) return
    notice.value = null
    const all = selected.value.size === importable.value.length
    selected.value = all ? new Set() : initialSelection(recipes.value)
  }

  async function confirm(): Promise<void> {
    if (!file.value || !preview.value || busy.value || stale.value || selected.value.size === 0) return
    confirming.value = true
    confirmFailure.value = null
    notice.value = null
    try {
      const ids = [...selected.value].sort((a, b) => a - b)
      result.value = await recipeImportService.confirm(file.value, preview.value.file_hash, ids)
      void queryClient.invalidateQueries({ queryKey: recipeKeys.all })
      // Every production created an item of the stock
      void queryClient.invalidateQueries({ queryKey: ['inventory'] })
    } catch (cause) {
      confirmFailure.value = writeFailure(cause)
      stale.value = confirmFailure.value.action === RECHECK
    } finally {
      confirming.value = false
    }
  }

  async function downloadTemplate(): Promise<void> {
    if (downloading.value) return
    downloading.value = true
    templateFailure.value = ''
    try {
      const url = URL.createObjectURL(await recipeImportService.template())
      const link = document.createElement('a')
      link.href = url
      link.download = TEMPLATE_NAME
      link.click()
      URL.revokeObjectURL(url)
    } catch {
      templateFailure.value = 'Não foi possível baixar o modelo Excel. Tente novamente.'
    } finally {
      downloading.value = false
    }
  }

  return {
    file, preview, result, selected, notice, reading, confirming, downloading, stale, uploadFailure, confirmFailure,
    templateFailure, fileCount, busy, phase, recipes, importable, reset, choose, retry, recheck, toggle,
    undoDrag, toggleAll, confirm, downloadTemplate,
  }
}

/** The preview failed. Text and way out come from the code (api-contract §5.4). */
function readFailure(cause: unknown): ImportFailure {
  const error = toApiError(cause)
  if (error.code === 'IMPORT_TEMPLATE_INVALID') {
    return {
      tone: 'danger',
      title: 'Este arquivo não está no modelo atual',
      message: 'Baixe o modelo novo e copie os dados para ele. Nada foi cadastrado.',
      action: 'template',
    }
  }
  if (error.code === 'IMPORT_EMPTY') return { tone: 'warning', message: error.message }
  if (error.code.startsWith('IMPORT_')) return { tone: 'danger', message: error.message }
  return { tone: 'danger', message: error.message, action: 'retry' }
}

/** The confirmation failed. "Nenhuma ficha entrou" only when the server answered so (D3). */
function writeFailure(cause: unknown): ImportFailure {
  const error = toApiError(cause)
  if (error.code === 'IMPORT_CHANGED') {
    return {
      tone: 'warning',
      title: 'Os cadastros mudaram desde a conferência',
      message: 'Nada foi cadastrado. Confira de novo para ver o que mudou.',
      action: RECHECK,
    }
  }
  if (error.status === 0 || error.code === 'UNKNOWN') {
    return {
      tone: 'warning',
      title: 'Não recebemos a resposta do cadastro',
      message: 'As fichas podem ter entrado. Confira de novo: as que entraram aparecem como já cadastradas.',
      action: RECHECK,
    }
  }
  if (error.code === 'INTERNAL_ERROR') {
    return { tone: 'danger', message: 'Não foi possível cadastrar agora, e nenhuma ficha entrou. Tente de novo.' }
  }
  return { tone: 'danger', message: error.message }
}
