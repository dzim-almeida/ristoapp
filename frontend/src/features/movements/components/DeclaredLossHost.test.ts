import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { defineComponent, h } from 'vue'

import { isDeclaredLossAvailable, requestDeclaredLoss } from '@/shared/composables/useDeclaredLoss'

import { declaredLoss } from '../fixtures'
import { toLossDraft } from '../utils'
import DeclaredLossHost from './DeclaredLossHost.vue'

// The dialog itself has its own tests (DeclaredLossDialog.test.ts): here only what the host hands it
const DialogStub = defineComponent({
  name: 'DeclaredLossDialog',
  props: { open: Boolean, request: { type: Object, default: null } },
  emits: ['update:open', 'saved'],
  setup: () => () => h('div'),
})

let wrapper: VueWrapper | undefined

async function mountHost() {
  wrapper = mount(DeclaredLossHost, { global: { stubs: { DeclaredLossDialog: DialogStub } } })
  await flushPromises()
}

const dialog = () => wrapper!.findComponent(DialogStub)

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

describe('DeclaredLossHost (Transactions 20 · case 16)', () => {
  it('opens the dialog to declare and answers "saved" after the write', async () => {
    await mountHost()
    expect(isDeclaredLossAvailable()).toBe(true)

    const answer = requestDeclaredLoss({ mode: 'declare' })
    await flushPromises()
    expect(dialog().props()).toEqual({ open: true, request: { mode: 'declare' } })

    dialog().vm.$emit('saved', {}, 'declare')
    dialog().vm.$emit('update:open', false)
    await expect(answer).resolves.toEqual({ status: 'saved' })
  })

  it('opens the dialog to correct and answers "cancelled" when closed without a write', async () => {
    await mountHost()
    const loss = toLossDraft(declaredLoss())

    const answer = requestDeclaredLoss({ mode: 'edit', loss })
    await flushPromises()
    expect(dialog().props('request')).toEqual({ mode: 'edit', loss })
    dialog().vm.$emit('update:open', false)

    await expect(answer).resolves.toEqual({ status: 'cancelled' })
  })

  it('leaves the bridge when unmounted', async () => {
    await mountHost()
    wrapper!.unmount()
    wrapper = undefined
    expect(isDeclaredLossAvailable()).toBe(false)
  })
})
