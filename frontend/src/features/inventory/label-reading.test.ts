import { AxiosError } from 'axios'
import { describe, expect, it } from 'vitest'

import { ApiError } from '@/shared/api/errors'

import { portionShort, refusalText, toLabelError, useMoment } from './label-reading'

describe('label reading texts (Inventory 32 §9 · cases 9 to 12)', () => {
  it('gives the title and the text of each code', () => {
    // Case 9
    expect(refusalText('QR_UNKNOWN')).toEqual({ title: 'QR Code desconhecido', text: 'Este QR Code não é de uma etiqueta do RistoApp.' })
    expect(refusalText('LOT_NOT_FOUND')).toEqual({ title: null, text: 'Lote não encontrado.' })
    expect(refusalText('PORTION_NOT_FOUND')).toEqual({ title: null, text: 'Lote não encontrado.' })
    expect(refusalText('LABEL_LOT_EXPIRED')).toEqual({ title: 'Lote vencido. Não pode ser usado.', text: 'Só o descarte é permitido.' })
    expect(refusalText('PORTION_REPLACED')).toEqual({ title: 'Etiqueta trocada.', text: 'Leia a etiqueta nova, colada por cima desta.' })
    expect(refusalText('PORTION_LABEL_PENDING')).toEqual({
      title: 'Etiqueta sem impressão confirmada.',
      text: 'Imprima e confirme a etiqueta para poder usar.',
    })
    expect(refusalText('LABEL_ALREADY_USED').text).toBe('Esta etiqueta já saiu do estoque.')
    expect(refusalText('LABEL_QUANTITY_REQUIRED').text).toBe('Informe uma quantidade maior que zero.')
    expect(refusalText('LABEL_QUANTITY_EXCEEDS_LOT').text).toBe('A quantidade é maior do que há no lote. Confira e digite de novo.')
    expect(refusalText('LABEL_RETURN_EXPIRED')).toEqual({
      title: 'Passaram 12 horas da leitura.',
      text: 'Só o administrador pode devolver, com senha, no detalhe do lote.',
    })
    expect(refusalText('LABEL_RETURN_COUNTED')).toEqual({
      title: 'Esta leitura é anterior a uma contagem validada.',
      text: 'Vale a contagem. Se a etiqueta apareceu, a próxima contagem corrige.',
    })
    expect(refusalText('LABEL_RETURN_EXCEEDS_USE', { remaining: '1.500', unit: 'kg' }).text).toBe(
      'Desta leitura você pode devolver até 1,5 kg.',
    )
    expect(refusalText('LABEL_LEFTOVER_INVALID', { labelQuantity: '0.500', unit: 'kg' }).text).toBe(
      'A sobra tem que ser menor que a etiqueta (0,5 kg).',
    )
    expect(refusalText('NETWORK_ERROR')).toEqual({ title: 'Sem conexão.', text: 'A leitura não foi gravada. Tente de novo.' })
    expect(refusalText('SOMETHING_ELSE', {}, 'Mensagem da API.')).toEqual({ title: null, text: 'Mensagem da API.' })
  })

  it('tells why a return is not allowed', () => {
    // Case 10
    const leftover = [{ kind: 'leftover' as const, quantity: '0.200', actor_name: 'Ana', justification: null, created_at: '2026-12-03T17:00:00Z' }]
    expect(refusalText('LABEL_RETURN_NOT_ALLOWED', { returns: leftover }).title).toBe('A sobra desta porção já foi etiquetada.')
    expect(refusalText('LABEL_RETURN_NOT_ALLOWED', { lotStatus: 'expired' })).toEqual({
      title: 'Lote vencido não volta ao estoque.',
      text: 'Só o descarte é permitido.',
    })
    expect(refusalText('LABEL_RETURN_NOT_ALLOWED')).toEqual({ title: null, text: 'Esta leitura não pode ser devolvida.' })
  })

  it('maps an error to the field or to the feedback', () => {
    // Case 11
    expect(toLabelError(new AxiosError('offline', 'ERR_NETWORK'))).toMatchObject({ field: null, title: 'Sem conexão.' })
    expect(toLabelError(new ApiError(422, 'LABEL_QUANTITY_INVALID', 'Inválida.', { quantity: 'Use uma quantidade inteira em g ou ml.' }))).toEqual({
      code: 'LABEL_QUANTITY_INVALID',
      field: 'quantity',
      title: null,
      text: 'Use uma quantidade inteira em g ou ml.',
    })
    expect(toLabelError(new ApiError(409, 'PORTION_REPLACED', 'Trocada.'))).toMatchObject({ field: null, title: 'Etiqueta trocada.' })
  })

  it('says when a reading happened and shortens the portion label', () => {
    // Case 12
    const now = new Date(2026, 11, 3, 18)
    expect(useMoment(new Date(2026, 11, 3, 14, 10).toISOString(), now)).toBe('hoje às 14:10')
    expect(useMoment(new Date(2026, 11, 2, 22, 10).toISOString(), now)).toBe('em 02/12 às 22:10')
    expect(portionShort('Porção 3 de 10')).toBe('Porção 3')
    expect(portionShort('Lote inteiro')).toBe('Lote inteiro')
  })
})
