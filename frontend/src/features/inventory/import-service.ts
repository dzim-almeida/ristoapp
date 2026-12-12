import { z } from 'zod'

import { http } from '@/shared/api/client'
import { successEnvelope } from '@/shared/api/envelope'

const rowSchema = z.object({
  line: z.number(),
  status: z.enum(['valid', 'duplicate', 'invalid']),
  values: z.record(z.string(), z.string()),
  errors: z.array(z.string()),
  // What the spreadsheet wrote when it differs from the name registered (Inventory 47 §6.7)
  original_group: z.string().optional(),
  original_category: z.string().optional(),
})
const previewSchema = z.object({
  file_hash: z.string(),
  headers: z.array(z.string()),
  mapping: z.record(z.string(), z.string()),
  rows: z.array(rowSchema),
  missing: z.array(z.string()),
})
const confirmSchema = z.object({ created: z.number() })
export type ImportPreview = z.infer<typeof previewSchema>

function body(file: File, mapping: Record<string, string>, hash?: string, lines?: number[]): FormData {
  const form = new FormData()
  form.append('file', file)
  form.append('mapping', JSON.stringify(mapping))
  if (hash) form.append('file_hash', hash)
  if (lines) form.append('lines', JSON.stringify(lines))
  return form
}

export const importService = {
  async template(): Promise<Blob> {
    const { data } = await http.get<Blob>('/inventory/items/import/template', { responseType: 'blob' })
    return data
  },
  async preview(file: File, mapping: Record<string, string>): Promise<ImportPreview> {
    const { data } = await http.post<unknown>('/inventory/items/import/preview', body(file, mapping), {
      headers: { 'Content-Type': undefined }, timeout: 60_000,
    })
    return successEnvelope(previewSchema).parse(data).data
  },
  async confirm(file: File, mapping: Record<string, string>, hash: string, lines: number[]): Promise<number> {
    const { data } = await http.post<unknown>('/inventory/items/import/confirm', body(file, mapping, hash, lines), {
      headers: { 'Content-Type': undefined }, timeout: 60_000,
    })
    return successEnvelope(confirmSchema).parse(data).data.created
  },
}
