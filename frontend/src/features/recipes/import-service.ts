import { z } from 'zod'

import { http } from '@/shared/api/client'
import { successEnvelope } from '@/shared/api/envelope'

const prefix = '/recipes/recipes/import'
const row = z.object({
  id: z.number().int().positive(),
  name: z.string(),
  category: z.string(),
  can_manage_category: z.boolean().optional(),
  category_action: z.enum(['create', 'reactivate']).optional(),
  portions: z.string(),
  items: z.number().int().nonnegative(),
  price: z.string(),
  status: z.enum(['valid', 'duplicate', 'invalid']),
  errors: z.array(z.string()),
  warnings: z.array(z.string()),
  composition: z.array(z.object({ name: z.string(), unit: z.string(), gross: z.string(), net: z.string() })),
})
const preview = z.object({
  file_hash: z.string(),
  headers: z.array(z.string()),
  mapping: z.record(z.string(), z.string()),
  rows: z.array(row),
  missing: z.array(z.string()),
})
export type RecipeImportPreview = z.infer<typeof preview>

function body(file: File, mapping: Record<string, string>): FormData {
  const form = new FormData()
  form.append('file', file)
  form.append('mapping', JSON.stringify(mapping))
  return form
}

const options = { headers: { 'Content-Type': undefined }, timeout: 60_000 }

export const recipeImportService = {
  async template(): Promise<Blob> {
    const { data } = await http.get<Blob>(`${prefix}/template`, { responseType: 'blob' })
    return data
  },
  async preview(file: File, mapping: Record<string, string>): Promise<RecipeImportPreview> {
    const { data } = await http.post<unknown>(`${prefix}/preview`, body(file, mapping), options)
    return successEnvelope(preview).parse(data).data
  },
  async confirm(file: File, mapping: Record<string, string>, hash: string, ids: number[]): Promise<number> {
    const form = body(file, mapping)
    form.append('file_hash', hash)
    form.append('ids', JSON.stringify(ids))
    const { data } = await http.post<unknown>(`${prefix}/confirm`, form, options)
    return successEnvelope(z.object({ created: z.number().int().nonnegative() })).parse(data).data.created
  },
}
