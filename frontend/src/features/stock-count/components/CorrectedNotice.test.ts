import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { testRouter } from '../test-support/test-utils'
import CorrectedNotice from './CorrectedNotice.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function mountWith(component: object, props: Record<string, unknown>) {
  const router = testRouter()
  await router.push('/contagem')
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(component, props)) }, { attachTo: document.body, global: { plugins: [router] } })
  await flushPromises()
  return router
}

describe('CorrectedNotice', () => {
  it('names the correction and links to it', async () => {
    // Stock-Count 12 · case 15
    const router = await mountWith(CorrectedNotice, { correctedBy: { id: '6b7c8d9e-0f1a-4b2c-8d3e-4f5a6b7c8d9e', code: 'CT-0032' } })
    expect(wrapper!.text()).toContain('Esta contagem foi corrigida por CT-0032. O resultado original continua aqui, sem alteração.')
    await wrapper!.findAll('button').find((button) => button.text() === 'Ver CT-0032')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.params.executionId).toBe('6b7c8d9e-0f1a-4b2c-8d3e-4f5a6b7c8d9e')
  })
})
