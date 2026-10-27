// Values shared by the recipe responses (Tech-spec 05 §4, Tech-spec 06 §7.1).
import { z } from 'zod'

/** Fixed-point decimal text, as the API sends it (api-contract §3). Never parsed into Number. */
export const decimalTextSchema = z.string().regex(/^-?\d+(\.\d+)?$/)

export const unitSchema = z.enum(['kg', 'g', 'l', 'ml', 'un'])
export const recipeTypeSchema = z.enum(['final_dish', 'sub_recipe'])
/** Financial health of a final dish: Lucrativo, Equilibrado, Alerta CMV (decision 18). */
export const healthSchema = z.enum(['profitable', 'balanced', 'alert'])
