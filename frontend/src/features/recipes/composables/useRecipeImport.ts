import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { recipeKeys } from '../constants'
import { recipeImportService, type RecipeImportPreview } from '../import-service'

export function useRecipeImport() {
  const queryClient = useQueryClient()
  const file = ref<File | null>(null)
  const mapping = ref<Record<string, string>>({})
  const associations = ref<Record<string, string>>({})
  const preview = ref<RecipeImportPreview | null>(null)
  const selected = ref(new Set<number>())
  const mappingChanged = ref(false)
  const reading = ref(false)
  const confirming = ref(false)
  const downloading = ref(false)
  const uploadError = ref('')
  const error = ref('')

  const busy = computed(() => reading.value || confirming.value)
  const reviewedRows = computed(() => (mappingChanged.value ? [] : preview.value?.rows ?? []))
  const valid = computed(() => reviewedRows.value.filter((row) => row.status === 'valid'))
  const allSelected = computed(() => valid.value.length > 0 && selected.value.size === valid.value.length)

  async function read(chosen: File, columns: Record<string, string>, links: Record<string, string> = {}): Promise<void> {
    reading.value = true
    uploadError.value = ''
    error.value = ''
    try {
      const result = Object.keys(links).length
        ? await recipeImportService.preview(chosen, columns, links)
        : await recipeImportService.preview(chosen, columns)
      associations.value = links
      file.value = chosen
      preview.value = result
      mapping.value = { ...result.mapping }
      mappingChanged.value = false
      selected.value = new Set()
    } catch (cause) {
      uploadError.value = toApiError(cause).message
    } finally {
      reading.value = false
    }
  }

  async function choose(chosen: File): Promise<void> {
    if (busy.value) return
    if (!/\.(csv|xlsx)$/i.test(chosen.name)) {
      uploadError.value = 'Escolha um arquivo CSV ou Excel (.xlsx).'
      return
    }
    if (chosen.size > 5 * 1024 * 1024) {
      uploadError.value = 'O arquivo excede o limite de 5 MB.'
      return
    }
    await read(chosen, {})
  }

  function changeMapping(field: string, column: string | null): void {
    if (busy.value) return
    mapping.value = { ...mapping.value, [field]: column ?? '' }
    mappingChanged.value = true
    selected.value = new Set()
    uploadError.value = ''
  }

  async function refresh(): Promise<void> {
    if (file.value && !busy.value) await read(file.value, mapping.value, associations.value)
  }

  async function associate(key: string, itemId: string): Promise<void> {
    if (!file.value || busy.value || mappingChanged.value) return
    await read(file.value, mapping.value, { ...associations.value, [key]: itemId })
  }

  function toggle(line: number, checked: boolean): void {
    if (checked) selected.value.add(line)
    else selected.value.delete(line)
  }

  function toggleAll(): void {
    selected.value = new Set(allSelected.value ? [] : valid.value.map((row) => row.id))
  }

  async function downloadTemplate(): Promise<void> {
    if (downloading.value) return
    downloading.value = true
    error.value = ''
    try {
      const blob = await recipeImportService.template()
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = 'modelo-ficha-tecnica.xlsx'
      link.click()
      URL.revokeObjectURL(url)
    } catch {
      error.value = 'Não foi possível baixar o modelo Excel. Tente novamente.'
    } finally {
      downloading.value = false
    }
  }

  async function confirm(): Promise<string | undefined> {
    if (!file.value || !preview.value || mappingChanged.value || !selected.value.size || busy.value) return
    confirming.value = true
    error.value = ''
    uploadError.value = ''
    try {
      const count = await recipeImportService.confirm(
        file.value, mapping.value, preview.value.file_hash, [...selected.value],
        ...(Object.keys(associations.value).length ? [associations.value] as const : []),
      )
      file.value = null
      preview.value = null
      mapping.value = {}
      associations.value = {}
      void queryClient.invalidateQueries({ queryKey: recipeKeys.all, refetchType: 'none' })
      return count === 1 ? '1 ficha técnica cadastrada com sucesso.' : `${count} fichas técnicas cadastradas com sucesso.`
    } catch (cause) {
      error.value = toApiError(cause).message
      mappingChanged.value = true
    } finally {
      selected.value = new Set()
      confirming.value = false
    }
  }

  return {
    file, mapping, preview, selected, mappingChanged, reading, confirming, downloading, uploadError,
    error, busy, reviewedRows, valid, allSelected, choose, changeMapping, refresh, associate, toggle,
    toggleAll, downloadTemplate, confirm,
  }
}
