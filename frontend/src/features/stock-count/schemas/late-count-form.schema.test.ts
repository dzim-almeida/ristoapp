import { describe, expect, it } from 'vitest'

import { lateCountFormSchema, toLateCountBody } from './late-count-form.schema'

describe('late count form (Stock-Count 32 §10.4)', () => {
  it('sends the responsible, the modality and the start, and leaves the responsible out when there is none', () => {
    const values = lateCountFormSchema.parse({ name: ' Tardia ', responsibleId: '5b1c2d3e-4f5a-4b6c-8d7e-9f0a1b2c3d4e', modality: 'open', start: true })
    expect(toLateCountBody(values)).toEqual({ name: 'Tardia', responsible_id: '5b1c2d3e-4f5a-4b6c-8d7e-9f0a1b2c3d4e', modality: 'open', start: true })
    expect(toLateCountBody(lateCountFormSchema.parse({ name: 'Tardia', responsibleId: null, modality: 'blind', start: false }))).toEqual({ name: 'Tardia', modality: 'blind', start: false })
  })
})
