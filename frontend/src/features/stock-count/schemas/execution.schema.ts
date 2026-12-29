import { z } from 'zod'

import {
  codeRefSchema,
  daySchema,
  executionOriginSchema,
  executionScopeSchema,
  executionStatusSchema,
  instantSchema,
  modalitySchema,
  refSchema,
} from './common.schema'

/** ExecutionListOut (Stock-Count 04 §5, revision 1): one row of GET /stock-count/executions. */
export const executionListSchema = z.object({
  id: z.uuid(),
  code: z.string(),
  /** Null for counts opened before Stock-Count 49 and by routine occurrences (Pr3). */
  name: z.string().nullable(),
  /** The name, else the code: the server's rule (ADR-004 §2.5). Every screen shows this one. */
  display_name: z.string(),
  /** "closing" fecha o ciclo; "regular" é parcial; "late" é tardia de um fechamento (Stock-Count 29). */
  kind: z.enum(['closing', 'regular', 'late']),
  /** The closing a late count completes: "Tardia de CT-NNNN" (Stock-Count 32 §10.1). */
  closing: codeRefSchema.nullable(),
  /** Closings only, once validated: the items still without a measurement (Stock-Count 32 §10.4). */
  closing_missing_items: z.number().int().nullable(),
  scope: executionScopeSchema,
  origin: executionOriginSchema,
  status: executionStatusSchema,
  modality: modalitySchema,
  routine: refSchema.nullable(),
  scheduled_for: daySchema.nullable(),
  responsible: refSchema,
  progress: z.object({
    total: z.number().int(),
    counted: z.number().int(),
    pending: z.number().int(),
    excluded: z.number().int(),
  }),
  moved_count: z.number().int(),
  day_cancelled: z.boolean(),
  created_at: instantSchema,
  started_at: instantSchema.nullable(),
  submitted_at: instantSchema.nullable(),
  validated_at: instantSchema.nullable(),
  cancelled_at: instantSchema.nullable(),
  corrects: codeRefSchema.nullable(),
  corrected_by: codeRefSchema.nullable(),
  /** %, 2 places, from awaiting validation on (Stock-Count 06). */
  accuracy: z.string().regex(/^\d+(\.\d+)?$/).nullable(),
  /** The first finalization: the cut of the week (remodeling decision 204; Stock-Count 15, decision 119). */
  cut_at: instantSchema.nullable(),
  /** Once validated (decision 115). */
  completeness: z.enum(['complete', 'partial']).nullable(),
  missing_items: z.number().int().nullable(),
  /** "Estornada": the count stays completed and stops being a cut of CMV (Stock-Count 17). */
  reversed_at: instantSchema.nullable(),
})
