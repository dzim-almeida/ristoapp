<script setup lang="ts">
import { CircleAlert } from '@lucide/vue'
import { computed } from 'vue'

import BaseAlert from '../BaseAlert/BaseAlert.vue'
import { describeStaleBalance, needsReminder, type StaleBalanceState } from './stale-balance'

const { state } = defineProps<{ state: StaleBalanceState }>()

defineSlots<{
  /** The "Lançar vendas" button: the page knows the route (shared never imports features). */
  actions?(): unknown
}>()

// In time there is no reminder: the component decides, not each page (D2). The circle icon of
// the frame (663:417), not the triangle of the warning tone
const text = computed(() => describeStaleBalance(state))
</script>

<template>
  <BaseAlert v-if="needsReminder(state)" tone="warning" :title="text.title" :icon="CircleAlert" data-part="stale-reminder">
    {{ text.body }}
    <template v-if="$slots.actions" #actions><slot name="actions" /></template>
  </BaseAlert>
</template>
