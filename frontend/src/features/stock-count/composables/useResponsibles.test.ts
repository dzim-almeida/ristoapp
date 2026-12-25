import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, ref } from 'vue'

import { RESPONSIBLES } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { useResponsibles } from './useResponsibles'

afterEach(() => vi.restoreAllMocks())

describe('useResponsibles', () => {
  it('leaves the cook out by default, and brings him with withCooks, in one call to the API', async () => {
    // Stock-Count 54 · case 22
    const list = vi.spyOn(stockCountService, 'listResponsibles').mockResolvedValue(RESPONSIBLES)
    let plain!: ReturnType<typeof useResponsibles>
    let withCooks!: ReturnType<typeof useResponsibles>
    mount(
      defineComponent({
        setup() {
          const enabled = ref(true)
          plain = useResponsibles(enabled)
          withCooks = useResponsibles(enabled, { withCooks: true })
          return () => h('div')
        },
      }),
      { global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
    await flushPromises()

    expect(plain.data.value!.map((person) => person.role)).toEqual(['stockist', 'stockist', 'admin'])
    expect(withCooks.data.value!.map((person) => person.role)).toEqual(['stockist', 'stockist', 'admin', 'cook'])
    expect(list).toHaveBeenCalledTimes(1)
  })
})
