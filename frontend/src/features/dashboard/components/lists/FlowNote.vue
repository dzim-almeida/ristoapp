<script setup lang="ts">
// Under the name of a group or an item: what its columns do not say, and a count to check
import { computed } from 'vue'

import type { Flow, GroupRef } from '../../types'
import { COUNTED_TOO_MUCH, flowNote, isNegative } from '../../utils'

const { flow, kind } = defineProps<{ flow: Flow; kind: GroupRef['kind'] }>()
const note = computed(() => flowNote(flow, kind))
/** In the preparations a negative CMV is normal. */
const warned = computed(() => kind !== 'preparations' && isNegative(flow.cmv))
</script>

<template>
  <span v-if="note" class="mt-0.5 block text-xs leading-4 text-text-muted">{{ note }}</span>
  <span v-if="warned" class="mt-0.5 block text-xs leading-4 font-semibold text-amber">{{ COUNTED_TOO_MUCH }}</span>
</template>
