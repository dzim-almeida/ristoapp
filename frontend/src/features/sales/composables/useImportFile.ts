import { ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { usePostingDraftStore } from '../store'
import { salesService } from '../service'
import type { ColumnMapping } from '../types'

/** What the screen shows of a refused upload (Sales 11 §6). */
export interface ImportFeedback {
  message: string
  /** Headers read or repeated codes, listed under the message. */
  list: string[]
  /** FILE_ALREADY_POSTED: the posting that has the file. */
  postingId: string | null
}

const READ_FAILED = 'Não foi possível ler o arquivo. Tente de novo.'
const COLUMN_FIELDS: (keyof ColumnMapping)[] = ['code_column', 'name_column', 'quantity_column', 'price_column', 'total_column']

/**
 * Sends the cash register report and reads it again with other columns (Sales 11 §8). The
 * previous file stays until a new one is read without error (§10). Decides by the error code.
 */
export function useImportFile() {
  const draft = usePostingDraftStore()
  const reading = ref(false)
  const feedback = ref<ImportFeedback | null>(null)
  /** Errors per column field ("code_column"), from IMPORT_COLUMNS_NOT_FOUND with a field. */
  const columnErrors = ref<Partial<Record<keyof ColumnMapping, string>>>({})

  function explain(failure: unknown): void {
    const error = toApiError(failure)
    const field = COLUMN_FIELDS.find((name) => name in error.fields)
    if (error.code === 'IMPORT_COLUMNS_NOT_FOUND' && field) {
      columnErrors.value = { [field]: error.fields[field] }
      return
    }
    const known = error.code.startsWith('IMPORT_') || error.code === 'FILE_ALREADY_POSTED'
    const listed = error.code === 'IMPORT_COLUMNS_NOT_FOUND' || error.code === 'IMPORT_DUPLICATED_CODES'
    feedback.value = {
      message: known ? error.message : READ_FAILED,
      list: listed ? error.details.map((detail) => detail.message) : [],
      postingId: error.code === 'FILE_ALREADY_POSTED' ? (error.details[0]?.field ?? null) : null,
    }
  }

  async function send(file: File, mapping?: ColumnMapping): Promise<boolean> {
    reading.value = true
    feedback.value = null
    columnErrors.value = {}
    try {
      // No trailing undefined: a mapping only when the admin chose one
      const result = mapping ? await salesService.importFile(file, mapping) : await salesService.importFile(file)
      draft.setImport(result, file)
      return true
    } catch (failure) {
      explain(failure)
      return false
    } finally {
      reading.value = false
    }
  }

  return {
    reading,
    feedback,
    columnErrors,
    /** A new file: the columns come from the profile or the header. */
    upload: (file: File) => send(file),
    /** The same file with the columns the admin chose; the period stays (§10). */
    resend: (mapping: ColumnMapping) => (draft.file ? send(draft.file, mapping) : Promise.resolve(false)),
    clearFeedback: () => {
      feedback.value = null
      columnErrors.value = {}
    },
  }
}
