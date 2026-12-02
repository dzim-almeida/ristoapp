<script setup lang="ts">
import { CircleCheck, Printer, Tag } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseButton, BaseCard, BaseIconTile, BaseSectionHeader } from '@/shared/components'

import { formatPrintTest } from '../utils'

const props = defineProps<{
  /** ISO time of the last test print of this device, or null. */
  lastTest: string | null
  printing: boolean
  now?: Date
}>()

const emit = defineEmits<{ print: [] }>()

const badge = computed(() => (props.lastTest ? `Último teste: ${formatPrintTest(props.lastTest, props.now)}` : null))
</script>

<template>
  <BaseCard>
    <div class="flex flex-col gap-5">
      <BaseSectionHeader
        title="Impressão de etiquetas"
        description="As etiquetas (60 × 40 mm) saem pela janela de impressão do navegador. O teste vale só para este aparelho."
        :icon="Tag"
      />
      <div class="flex flex-col gap-3 rounded-xl border border-border bg-surface-muted px-4 py-3 sm:flex-row sm:items-center">
        <BaseIconTile :icon="Printer" look="soft" size="sm" />
        <div class="min-w-0 flex-1">
          <p class="text-sm font-semibold text-text">Impressão pelo navegador</p>
          <p class="text-xs text-text-muted">Na janela de impressão, escolha a impressora de etiquetas e o tamanho 60 × 40 mm.</p>
        </div>
        <BaseBadge v-if="badge" tone="success" data-part="last-test" class="self-start sm:self-auto">
          <CircleCheck class="size-3.5" aria-hidden="true" />
          {{ badge }}
        </BaseBadge>
        <BaseBadge v-else data-part="last-test" class="self-start sm:self-auto">Nenhum teste neste aparelho</BaseBadge>
      </div>
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
        <BaseButton :leading-icon="Printer" :loading="printing" class="w-full sm:w-auto" @click="emit('print')">
          Imprimir etiqueta de teste
        </BaseButton>
        <p class="text-xs text-text-muted">Falhas de impressão não alteram o estoque.</p>
      </div>
    </div>
  </BaseCard>
</template>
