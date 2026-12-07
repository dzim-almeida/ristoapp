export type { CycleRef, Closing, Context } from './schemas/context.schema'
export type { SectionName } from './constants'

/** The state a section shows: the wrapper of each section reads it (Dashboard 07 §7.2). */
export type SectionState = 'pending' | 'error' | 'ready' | 'empty'
