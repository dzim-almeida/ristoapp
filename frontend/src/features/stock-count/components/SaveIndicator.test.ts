import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import SaveIndicator from './SaveIndicator.vue'

describe('SaveIndicator', () => {
  it('shows saving, saved at and error', () => {
    // Stock-Count 10 · case 21
    expect(mount(SaveIndicator, { props: { state: 'saving' } }).text()).toBe('Salvando…')
    expect(mount(SaveIndicator, { props: { state: 'saved', savedAt: '2026-11-24T10:48:00Z' } }).text()).toBe('Salvo às 07:48')
    expect(mount(SaveIndicator, { props: { state: 'error' } }).text()).toBe('Erro ao salvar')
    expect(mount(SaveIndicator, { props: { state: null } }).text()).toBe('')
  })
})
