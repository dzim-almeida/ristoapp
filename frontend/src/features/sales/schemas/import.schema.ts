// Responses of the import (Sales 02 §5) and of the period check (Sales 04, revision 2).
import { z } from 'zod'

import { daySchema, decimalTextSchema } from './posting.schema'

export const importedFileSchema = z.object({
  name: z.string().min(1),
  size: z.number().int().nonnegative(),
  sha256: z.string().regex(/^[0-9a-f]{64}$/),
  uploaded_at: z.iso.datetime({ offset: true }),
  format: z.enum(['csv', 'xlsx']),
})

export const importColumnsSchema = z.object({
  headers: z.array(z.string()),
  code: z.string(),
  name: z.string(),
  quantity: z.string(),
  price: z.string().nullable(),
  total: z.string().nullable(),
  /** "profile": the saved columns; the screen asks to confirm the others. */
  source: z.enum(['profile', 'detected', 'form']),
})

export const importedRowSchema = z.object({
  line: z.number().int(),
  code: z.string(),
  key: z.string(),
  name: z.string(),
  quantity: decimalTextSchema,
  unit_price: decimalTextSchema.nullable(),
  total: decimalTextSchema.nullable(),
  revenue: decimalTextSchema.nullable(),
})

export const skippedRowSchema = z.object({
  line: z.number().int(),
  code: z.string(),
  name: z.string(),
  reason: z.enum(['INVALID_QUANTITY', 'MISSING_CODE', 'MISSING_NAME']),
})

/** The same file was posted and reversed (decision 23). */
export const postingNoticeSchema = z.object({
  posting_id: z.uuid(),
  code: z.string(),
  confirmed_at: z.iso.datetime({ offset: true }),
  reversed_at: z.iso.datetime({ offset: true }),
})

export const importResultSchema = z.object({
  file: importedFileSchema,
  columns: importColumnsSchema,
  rows: z.array(importedRowSchema),
  skipped: z.array(skippedRowSchema),
  total_units: decimalTextSchema,
  total_revenue: decimalTextSchema.nullable(),
  reversed_postings: z.array(postingNoticeSchema),
})

export const overlapSchema = z.object({
  posting_id: z.uuid(),
  code: z.string(),
  period_start: daySchema,
  period_end: daySchema,
  confirmed_at: z.iso.datetime({ offset: true }),
  created_by_name: z.string(),
})

export const periodCheckSchema = z.object({ overlaps: z.array(overlapSchema) })
