// Values shared by the recipe responses (Tech-spec 05 §4).
import { z } from 'zod'

/** Fixed-point decimal text, as the API sends it (api-contract §3). Never parsed into Number. */
export const decimalTextSchema = z.string().regex(/^-?\d+(\.\d+)?$/)

export const unitSchema = z.enum(['kg', 'g', 'l', 'ml', 'un'])
export const recipeTypeSchema = z.enum(['final_dish', 'sub_recipe'])
/** Financial health of a final dish (Tech-spec 02, decision 18). */
export const healthSchema = z.enum(['healthy', 'attention', 'critical'])
