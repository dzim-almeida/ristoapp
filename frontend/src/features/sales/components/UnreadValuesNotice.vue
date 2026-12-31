<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton } from '@/shared/components'

import type { ImportResult } from '../types'

// The values of the file that are there and could not be read (Sales 32 §8.2; decision 230)
const SHOWN = 10

const { rows } = defineProps<{ rows: ImportResult['rows'] }>()

const unread = computed(() => rows.filter((row) => row.unread_value !== null))
const all = ref(false)
watch(
  () => rows,
  () => (all.value = false),
)
const title = computed(() => (unread.value.length === 1 ? '1 valor não foi lido' : `${unread.value.length} valores não foram lidos`))
const listed = computed(() => (all.value ? unread.value : unread.value.slice(0, SHOWN)))
</script>

<template>
  <BaseAlert v-if="unread.length > 0" tone="warning" live :title="title" data-part="unread-values">
    <ul class="list-disc pl-5">
      <li v-for="row in listed" :key="row.line">{{ row.name }}: “{{ row.unread_value }}”</li>
    </ul>
    <BaseButton v-if="!all && unread.length > SHOWN" variant="ghost" size="sm" class="mt-1 -ml-3" @click="all = true">
      Ver todos ({{ unread.length }})
    </BaseButton>
    <p class="mt-2 text-xs">Corrija no arquivo e envie de novo, ou confirme o faturamento sem {{ unread.length === 1 ? 'ele' : 'eles' }} na conferência.</p>
  </BaseAlert>
</template>
