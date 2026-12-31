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
const ANSWER_FAILED = 'Não foi possível ler o arquivo com essa escolha. Tente de novo.'
const COLUMN_FIELDS: Exclude<keyof ColumnMapping, 'value_confirmed'>[] = ['code_column', 'name_column', 'quantity_column', 'price_column', 'total_column']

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
  /** The answer to "per unit or the total?" being read with the file (Sales 32). */
  const answering = ref<'unit' | 'total' | null>(null)
  const answerError = ref<string | null>(null)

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
    answerError.value = null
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

  /**
   * The same file with the answer as the columns (Sales 32 §7): the server is the only one that reads
   * numbers (ADR-002). A failure keeps the question; a file chosen meanwhile wins.
   */
  async function answerValue(meaning: 'unit' | 'total'): Promise<boolean> {
    const { imported, file } = draft
    if (!imported?.value_question || !file || answering.value) return false
    const { code, name, quantity } = imported.columns
    const column = imported.value_question.column
    answering.value = meaning
    answerError.value = null
    try {
      const result = await salesService.importFile(file, {
        code_column: code,
        name_column: name,
        quantity_column: quantity,
        price_column: meaning === 'unit' ? column : '',
        total_column: meaning === 'total' ? column : '',
        value_confirmed: 'true',
      })
      if (draft.file !== file) return false
      draft.setImport(result, file)
      return true
    } catch {
      answerError.value = ANSWER_FAILED
      return false
    } finally {
      answering.value = null
    }
  }

  return {
    answering,
    answerError,
    answerValue,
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
      answerError.value = null
    },
  }
}
