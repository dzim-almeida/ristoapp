<script setup lang="ts">
// Wrapper of each section of the dashboard (Dashboard 07 §7.2): label, note, and the four states
import { computed, useId } from 'vue'

import { BaseSkeleton } from '@/shared/components'

import type { SectionState } from '../types'

import SectionError from './SectionError.vue'

const props = defineProps<{
  label: string
  note?: string
  state: SectionState
  errorTitle: string
  retrying?: boolean
}>()
defineEmits<{ retry: [] }>()

const headingId = useId()
const busy = computed(() => (props.state === 'pending' ? 'true' : undefined))
</script>

<template>
  <section :aria-labelledby="headingId" :aria-busy="busy" class="flex flex-col gap-3">
    <div class="flex items-baseline justify-between gap-3">
      <h2 :id="headingId" class="text-[11px] font-bold tracking-wider text-text-muted uppercase">{{ label }}</h2>
      <p v-if="note" class="text-[11px] font-semibold text-text-muted">{{ note }}</p>
    </div>

    <SectionError v-if="state === 'error'" :error-title="errorTitle" :loading="retrying" @retry="$emit('retry')" />
    <template v-else-if="state === 'pending'">
      <slot name="skeleton">
        <BaseSkeleton shape="block" height="h-40" />
      </slot>
    </template>
    <slot v-else-if="state === 'empty'" name="empty" />
    <slot v-else />
  </section>
</template>
