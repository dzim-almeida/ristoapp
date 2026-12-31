import { ref } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { IMPORT_EXTENSIONS, IMPORT_MAX_BYTES } from '../constants'
import { salesService } from '../service'
import { usePostingDraftStore } from '../store'
import type { ColumnMapping } from '../types'
import { uploadFileError } from '../utils'

/** What the screen shows of a refused upload (Sales 11 §6). */
export interface ImportFeedback {
  message: string
  /** Headers read or repeated codes, listed under the message. */
  list: string[]
  /** FILE_ALREADY_POSTED: the posting that has the file. */
  postingId: string | null
}

const READ_FAILED = 'Não foi possível ler o arquivo. Tente de novo.'
const PICK_FAILED = 'Não foi possível ler o arquivo. Selecione outra vez.'
const ANSWER_FAILED = 'Não foi possível ler o arquivo com essa escolha. Tente de novo.'
const COLUMN_FIELDS: Exclude<keyof ColumnMapping, 'value_confirmed'>[] = ['code_column', 'name_column', 'quantity_column', 'price_column', 'total_column']

const detail = (error: ApiError, field: string) => error.details.filter((item) => item.field === field).map((item) => item.message)
/** The columns the server recognized in a refused file (Sales 35 §4.2). */
const detectedColumns = (error: ApiError): Record<string, string> =>
  Object.fromEntries(
    error.details
      .filter((item) => item.field?.startsWith('detected.'))
      .map((item) => [item.field!.slice('detected.'.length), item.message]),
  )

/**
 * Sends the cash register report and reads it again with other columns (Sales 11 §8; Sales 37 §7.2).
 * A new file that is refused takes the one read before with it; a failed reread of the same file
 * keeps what was read. Decides by the error code.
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

  function explain(failure: unknown, file: File): void {
    const error = toApiError(failure)
    const field = COLUMN_FIELDS.find((name) => name in error.fields)
    if (error.code === 'IMPORT_COLUMNS_NOT_FOUND') {
      if (field) {
        columnErrors.value = { [field]: error.fields[field] }
        return
      }
      // The choice of the columns opens with the file kept (Sales 37 §8.3)
      draft.setRefused({ file, headers: detail(error, 'headers'), detected: detectedColumns(error) })
      return
    }
    const known = error.code.startsWith('IMPORT_') || error.code === 'FILE_ALREADY_POSTED'
    feedback.value = {
      message: known ? error.message : READ_FAILED,
      list: error.code === 'IMPORT_DUPLICATED_CODES' ? error.details.map((item) => item.message) : [],
      postingId: error.code === 'FILE_ALREADY_POSTED' ? (error.details[0]?.field ?? null) : null,
    }
  }

  function clearFeedback(): void {
    feedback.value = null
    columnErrors.value = {}
    answerError.value = null
  }

  async function send(file: File, { mapping, fresh }: { mapping?: ColumnMapping; fresh: boolean }): Promise<boolean> {
    reading.value = true
    clearFeedback()
    try {
      // No trailing undefined: a mapping only when the admin chose one
      const result = mapping ? await salesService.importFile(file, mapping) : await salesService.importFile(file)
      draft.setImport(result, file)
      return true
    } catch (failure) {
      if (fresh) {
        draft.clearImport()
        draft.setRefused(null)
      }
      explain(failure, file)
      return false
    } finally {
      reading.value = false
    }
  }

  function refuse(message: string): false {
    draft.clearImport()
    draft.setRefused(null)
    clearFeedback()
    feedback.value = { message, list: [], postingId: null }
    return false
  }

  /** A new file: the columns come from the profile or the header. */
  async function upload(chosen: File): Promise<boolean> {
    if (reading.value) return false
    const problem = uploadFileError(chosen, IMPORT_MAX_BYTES, IMPORT_EXTENSIONS)
    if (problem) return refuse(problem)
    reading.value = true
    let copy: File
    try {
      // A copy in memory: Chrome refuses to send a file saved again after it was chosen, and reading it
      // again with other columns would blame the connection (Tech-spec 29 §5)
      copy = new File([await chosen.arrayBuffer()], chosen.name, { type: chosen.type })
    } catch {
      reading.value = false
      return refuse(PICK_FAILED)
    }
    return send(copy, { fresh: true })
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
    upload,
    /** The same file (read or refused) with the columns the admin chose; the period stays (§10). */
    resend: (mapping: ColumnMapping) => {
      const file = draft.refused?.file ?? draft.file
      return file && !reading.value ? send(file, { mapping, fresh: false }) : Promise.resolve(false)
    },
    clearFeedback,
  }
}
