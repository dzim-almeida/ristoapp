<script setup lang="ts">
import { computed, onUnmounted, ref, watch } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'
import { registerStockAdjustmentHost } from '@/shared/composables/useStockAdjustment'

import type { MovementPreset } from '../types'
import MovementDrawer from './MovementDrawer.vue'

/**
 * The host of the stock adjustment panel (Stock-Count 14 §6.3): another screen asks for it through
 * the bridge of `shared/` and the same "Nova Movimentação" of this feature opens over it, filled as
 * the URL shortcut of Transactions 19. Mounted once by `App.vue`.
 */
const auth = useAuthStore()
// The rule of the button of the movements screen (decision 32): admin and stockist
const canMove = computed(() => auth.hasRole('admin', 'stockist'))

const host = registerStockAdjustmentHost()
onUnmounted(host.unregister)

const open = ref(false)
const preset = ref<MovementPreset | null>(null)
let created = false

watch(
  () => host.pending.value,
  (request) => {
    if (!request) return
    if (!canMove.value) return host.settle({ status: 'cancelled' })
    created = false
    preset.value = { kind: 'adjustment', ...request }
    open.value = true
  },
  { immediate: true },
)

// The panel closes after the write or without it: the screen that asked hears which
watch(open, (isOpen) => {
  if (isOpen || !preset.value) return
  preset.value = null
  host.settle({ status: created ? 'created' : 'cancelled' })
})
</script>

<template>
  <BaseTooltipProvider>
    <MovementDrawer v-if="canMove" v-model:open="open" :preset="preset" @created="created = true" />
  </BaseTooltipProvider>
</template>
