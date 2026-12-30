<script setup lang="ts">
import { computed, ref, useTemplateRef } from 'vue'

import { BaseAlert, BaseButton } from '@/shared/components'

import { IMPORT_LIST_LIMIT } from '../constants'
import type { ImportIssue } from '../types'
import { focusLine, sheetLines } from '../utils'

/** Lines of the file that belong to no recipe: a wrong name would drop an ingredient unseen (Tech-spec 26 D4). */
const { lines } = defineProps<{ lines: ImportIssue[] }>()

const all = ref(false)
const list = useTemplateRef<HTMLElement>('list')
function showAll(): void {
  all.value = true
  void focusLine(list.value, IMPORT_LIST_LIMIT)
}
const shown = computed(() => (all.value ? lines : lines.slice(0, IMPORT_LIST_LIMIT)))
</script>

<template>
  <BaseAlert
    tone="warning"
    live
    data-part="unassigned"
    :title="lines.length === 1 ? '1 linha da planilha não entra em nenhuma ficha' : `${lines.length} linhas da planilha não entram em nenhuma ficha`"
  >
    <p>Confira o nome da ficha nessas linhas. Se era um ingrediente, a ficha entra sem ele.</p>
    <ul ref="list" class="mt-3 -ml-7.5 divide-y divide-divider rounded-xl border border-amber-border bg-surface text-text-body">
      <li v-for="(issue, index) in shown" :key="index" tabindex="-1" class="px-4 py-2.5 outline-none">
        <span class="font-semibold text-text">{{ sheetLines(issue.sheet, issue.lines) }}</span> · {{ issue.message }}
      </li>
    </ul>
    <BaseButton v-if="!all && lines.length > shown.length" variant="ghost" size="sm" class="mt-2" @click="showAll">
      Ver todas ({{ lines.length }})
    </BaseButton>
  </BaseAlert>
</template>
