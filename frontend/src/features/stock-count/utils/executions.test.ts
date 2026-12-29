// Tests of utils/executions.ts.
import { describe, expect, it } from 'vitest'

import { EXECUTION_ROUTE_NAME, RESULT_ROUTE_NAME, REVIEW_ROUTE_NAME } from '@/features/stock-count/constants'

import { EXECUTIONS, NOW, execution, oldRoutineExecution } from '@/features/stock-count/test-support/fixtures'
import {
  accuracyBand,
  executionDate,
  executionDestination,
  executionKindChip,
  executionNotes,
  executionOriginNote,
  executionStage,
  executionTitle,
} from './executions'

describe('execution texts', () => {
  it('titles a count by its display name', () => {
    // Stock-Count 54 · case 18
    expect(EXECUTIONS.map(executionTitle)).toEqual([
      'Câmara fria — sexta',
      'Bebidas do bar',
      'Descartáveis e embalagens',
      'CT-0028',
      'Carnes e proteínas',
      'Corretiva de Vodka',
    ])
    expect(executionTitle(oldRoutineExecution())).toBe('CT-0040')
  })

  it('has no origin note for a named count', () => {
    // Stock-Count 54 · case 19
    expect(executionOriginNote(execution())).toBeNull()
    expect(executionOriginNote(execution({ origin: 'correction' }))).toBeNull()
  })

  it('names the origin of a count without a name', () => {
    // Stock-Count 54 · case 20
    expect(executionOriginNote(oldRoutineExecution())).toBe('Rotina Semanal')
    expect(executionOriginNote(oldRoutineExecution({ origin: 'ad_hoc', routine: null }))).toBe('Contagem avulsa')
    expect(executionOriginNote(oldRoutineExecution({ origin: 'correction', routine: null }))).toBe('Contagem corretiva')
  })

  it('lists the notes in the order of the frame', () => {
    // Stock-Count 07 · case 07
    expect(
      executionNotes(
        execution({
          modality: 'open',
          moved_count: 2,
          corrects: { id: '07182930-a4b5-4c6d-8e7f-8091a2b3c4d5', code: 'CT-0025' },
          corrected_by: { id: 'f4a5b6c7-d8e9-4f0a-9b2c-3d4e5f607182', code: 'CT-0032' },
        }),
      ),
    ).toEqual(['Contagem aberta', '2 itens movimentados', 'Corrige CT-0025', 'Corrigida por CT-0032'])
    expect(executionNotes(EXECUTIONS[2]!)).toEqual(['Contagem aberta', '1 item movimentado'])
    expect(executionNotes(EXECUTIONS[0]!)).toEqual([])
  })

  it('writes the stage and the date', () => {
    expect(EXECUTIONS.map(executionStage)).toEqual(['Iniciada', 'Criada', 'Enviada', 'Concluída', 'Dia cancelado', 'Concluída'])
    expect(executionStage(execution({ status: 'cancelled' }))).toBe('Cancelada')
    expect(executionDate(EXECUTIONS[0]!, NOW)).toBe('Hoje · 07:32')
    expect(executionDate(EXECUTIONS[3]!, NOW)).toBe('Ter 17/11')
    // The cancelled day is the day of the occurrence
    expect(executionDate(EXECUTIONS[4]!, NOW)).toBe('Qua 11/11')
  })

  it('opens the screen of each status and role', () => {
    // Stock-Count 07 · case 08
    const params = (id: string) => ({ executionId: id })
    const draft = EXECUTIONS[1]!
    const awaiting = EXECUTIONS[2]!
    const completed = EXECUTIONS[3]!

    expect(executionDestination(EXECUTIONS[0]!, 'admin')).toEqual({ name: EXECUTION_ROUTE_NAME, params: params(EXECUTIONS[0]!.id) })
    expect(executionDestination(draft, 'stockist')).toEqual({ name: EXECUTION_ROUTE_NAME, params: params(draft.id) })
    expect(executionDestination(execution({ status: 'cancelled' }), 'admin')?.name).toBe(EXECUTION_ROUTE_NAME)
    expect(executionDestination(awaiting, 'admin')).toEqual({ name: REVIEW_ROUTE_NAME, params: params(awaiting.id) })
    expect(executionDestination(awaiting, 'stockist')).toEqual({ name: RESULT_ROUTE_NAME, params: params(awaiting.id) })
    expect(executionDestination(completed, 'stockist')).toEqual({ name: RESULT_ROUTE_NAME, params: params(completed.id) })
    expect(executionDestination(EXECUTIONS[4]!, 'admin')).toBeNull()
  })
})

describe('accuracyBand', () => {
  it('reads the band of the accuracy (Stock-Count 14 · case 5)', () => {
    expect(['100', '98', '98.0'].map(accuracyBand)).toEqual(['good', 'good', 'good'])
    expect(['97.9', '95'].map(accuracyBand)).toEqual(['attention', 'attention'])
    expect(['94.9', '90'].map(accuracyBand)).toEqual(['low', 'low'])
    expect(['89.9', '0'].map(accuracyBand)).toEqual(['critical', 'critical'])
    expect(accuracyBand(null)).toBeNull()
  })
})

describe('executionKindChip (Stock-Count 32 §10.1)', () => {
  it('names the closing, the partial that does not close, and the late count with its closing', () => {
    // Stock-Count 32 §16 · case 01 (chips of the list)
    expect(executionKindChip(execution({ kind: 'closing' }))).toEqual({ label: 'Fecha o ciclo', tone: 'success' })
    expect(executionKindChip(execution({ kind: 'regular' }))).toEqual({ label: 'Parcial · não fecha', tone: 'neutral' })
    expect(executionKindChip(execution({ kind: 'late', closing: { id: '6f7a8b9c-0d1e-4f2a-8b3c-4d5e6f708192', code: 'CT-0036' } }))).toEqual({
      label: 'Tardia de CT-0036',
      tone: 'neutral',
    })
  })
})
