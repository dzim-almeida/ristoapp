<script setup lang="ts">
import { computed, ref } from 'vue'

import { BaseAlert, BaseButton, BaseDialog } from '@/shared/components'

import type { SkippedRow } from '../types'

/** `inline`: only the button, for a point of the result (Sales 38). */
const { rows, inline = false } = defineProps<{ rows: SkippedRow[]; inline?: boolean }>()

const open = ref(false)

const title = computed(() => `${rows.length} ${rows.length === 1 ? 'linha não lida' : 'linhas não lidas'}`)

/** "1.200" typed as text may be 1200 or 1,2 (decision 230). */
function readings(text: string): string {
  const bare = text.replace('R$', '').replace(/\s/g, '')
  const decimal = bare.replace('.', ',').replace(/0+$/, '').replace(/,$/, '')
  return `${bare.replace(/\./g, '')} ou ${decimal}`
}

function reasonOf(row: SkippedRow): string {
  if (row.reason === 'MISSING_CODE') return 'Sem código'
  if (row.reason === 'MISSING_NAME') return 'Sem nome'
  // An API before Sales 30 does not send the text
  if (row.value === undefined) return 'Quantidade inválida'
  if (row.value === null) return 'Quantidade vazia'
  return row.ambiguous ? `“${row.value}” pode ser ${readings(row.value)}` : `Quantidade inválida: “${row.value}”`
}
</script>

<template>
  <template v-if="rows.length > 0">
    <BaseButton v-if="inline" variant="secondary" size="sm" class="w-full shrink-0 sm:w-auto" @click="open = true">Ver linhas</BaseButton>
    <BaseAlert v-else tone="warning" :title="title" data-part="skipped">
      <div class="flex flex-col items-start gap-3 sm:flex-row sm:items-center sm:justify-between">
        <p>Elas não entram no lançamento.</p>
        <BaseButton variant="secondary" size="sm" class="shrink-0" @click="open = true">Ver linhas</BaseButton>
      </div>
    </BaseAlert>
    <BaseDialog v-model:open="open" :title="title" size="md">
      <ul class="flex flex-col divide-y divide-divider text-sm">
        <li v-for="row in rows" :key="row.line" class="flex flex-wrap items-baseline justify-between gap-2 py-2">
          <span class="text-text-body">
            Linha {{ row.line }} · <span class="font-mono">{{ row.code || '—' }}</span> · {{ row.name || '—' }}
          </span>
          <span class="text-xs font-semibold text-amber">{{ reasonOf(row) }}</span>
        </li>
      </ul>
      <template #footer>
        <BaseButton variant="secondary" @click="open = false">Fechar</BaseButton>
      </template>
    </BaseDialog>
  </template>
</template>
