<script setup lang="ts">
// Wrapper of each section of the dashboard (Dashboard 07 §7.2): label, note, and the four states
import { computed, useId } from 'vue'

import { BaseSectionHeader, BaseSkeleton } from '@/shared/components'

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
    <BaseSectionHeader :id="headingId" :title="label" as="h2">
      <template #aside>
        <p v-if="note" class="text-sm text-text-muted">{{ note }}</p>
      </template>
    </BaseSectionHeader>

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
