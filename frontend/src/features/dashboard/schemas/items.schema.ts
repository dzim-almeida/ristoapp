// GET /dashboard/items: the items behind a group of the CMV
import { flowSchema, groupRefSchema, refSchema } from './common.schema'

export const itemRowSchema = flowSchema.extend({ item: refSchema, group: groupRefSchema })
