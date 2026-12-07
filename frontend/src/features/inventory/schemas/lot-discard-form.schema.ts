// The justification of a lot discard (count decision 163): trimmed, 10 to 500 characters, the
// same bounds the API applies (Inventory constants REVERSAL_REASON_MIN_LENGTH and
// MOVEMENT_REASON_MAX_LENGTH). The field message is the screen text, in Portuguese.
import { z } from 'zod'

export const LOT_DISCARD_JUSTIFICATION_MIN = 10
export const LOT_DISCARD_JUSTIFICATION_MAX = 500

/** Shown under the field, both for the local rule and for a 422 on the justification. */
export const LOT_DISCARD_JUSTIFICATION_MESSAGE = `Informe a justificativa com de ${LOT_DISCARD_JUSTIFICATION_MIN} a ${LOT_DISCARD_JUSTIFICATION_MAX} caracteres.`

export const lotDiscardJustificationSchema = z
  .string()
  .transform((value) => value.trim())
  .pipe(
    z
      .string()
      .min(LOT_DISCARD_JUSTIFICATION_MIN, LOT_DISCARD_JUSTIFICATION_MESSAGE)
      .max(LOT_DISCARD_JUSTIFICATION_MAX, LOT_DISCARD_JUSTIFICATION_MESSAGE),
  )
