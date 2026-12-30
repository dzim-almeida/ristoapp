// Import of productions and dishes from the RistoApp workbook (Tech-spec 25 to 27).
import { http } from '@/shared/api/client'
import { successEnvelope } from '@/shared/api/envelope'

import { importPreviewSchema, importResultSchema } from './schemas/import.schema'
import type { RecipeImportPreview, RecipeImportResult } from './types'

const prefix = '/recipes/recipes/import'

function body(file: File, fields: Record<string, string> = {}): FormData {
  const form = new FormData()
  form.append('file', file)
  for (const [name, value] of Object.entries(fields)) form.append(name, value)
  return form
}

// Without the JSON default of the client, axios sends the form with its boundary (api-contract §7.1)
const headers = { 'Content-Type': undefined }

export const recipeImportService = {
  /** GET /recipes/recipes/import/template: the workbook with the lists of the company. */
  async template(): Promise<Blob> {
    const { data } = await http.get<Blob>(`${prefix}/template`, { responseType: 'blob' })
    return data
  },

  /** POST /recipes/recipes/import/preview: every recipe as it would be saved; writes nothing. */
  async preview(file: File): Promise<RecipeImportPreview> {
    const { data } = await http.post<unknown>(`${prefix}/preview`, body(file), { headers, timeout: 60_000 })
    return successEnvelope(importPreviewSchema).parse(data).data
  },

  /** POST /recipes/recipes/import/confirm: the marked recipes, all or none. */
  async confirm(file: File, hash: string, ids: number[]): Promise<RecipeImportResult> {
    const form = body(file, { file_hash: hash, ids: JSON.stringify(ids) })
    const { data } = await http.post<unknown>(`${prefix}/confirm`, form, { headers, timeout: 120_000 })
    return successEnvelope(importResultSchema).parse(data).data
  },
}
