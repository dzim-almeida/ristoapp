<script setup lang="ts">
import { ref } from 'vue'

import { BaseButton, BaseDialog } from '@/shared/components'

import type { SkippedRow } from '../types'

const { rows } = defineProps<{ rows: SkippedRow[] }>()

const REASONS: Record<SkippedRow['reason'], string> = {
  INVALID_QUANTITY: 'Quantidade inválida',
  MISSING_CODE: 'Sem código',
  MISSING_NAME: 'Sem nome',
}

const open = ref(false)
</script>

<template>
  <div v-if="rows.length > 0" data-part="skipped" class="flex flex-wrap items-center gap-2 text-xs text-text-body">
    <span>{{ rows.length }} {{ rows.length === 1 ? 'linha ignorada' : 'linhas ignoradas' }}</span>
    <BaseButton variant="ghost" size="sm" @click="open = true">Ver linhas</BaseButton>
    <BaseDialog v-model:open="open" :title="`${rows.length} ${rows.length === 1 ? 'linha ignorada' : 'linhas ignoradas'}`" size="md">
      <ul class="flex flex-col divide-y divide-divider text-sm">
        <li v-for="row in rows" :key="row.line" class="flex flex-wrap items-baseline justify-between gap-2 py-2">
          <span class="text-text-body">
            Linha {{ row.line }} · <span class="font-mono">{{ row.code || '—' }}</span> · {{ row.name || '—' }}
          </span>
          <span class="text-xs font-semibold text-amber">{{ REASONS[row.reason] }}</span>
        </li>
      </ul>
      <template #footer>
        <BaseButton variant="secondary" @click="open = false">Fechar</BaseButton>
      </template>
    </BaseDialog>
  </div>
</template>
