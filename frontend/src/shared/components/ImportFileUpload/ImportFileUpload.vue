<script setup lang="ts">
import { FileSpreadsheet, Upload } from '@lucide/vue'
import { computed, ref, useTemplateRef } from 'vue'

import BaseAlert from '../BaseAlert/BaseAlert.vue'
import BaseButton from '../BaseButton/BaseButton.vue'
import BaseIconTile from '../BaseIconTile/BaseIconTile.vue'
import BaseSpinner from '../BaseSpinner/BaseSpinner.vue'

const { file, reading, disabled, error, maxRows = '5.000', contents, errorList, readingText = 'Lendo o arquivo…' } = defineProps<{
  file: File | null
  reading: boolean
  disabled: boolean
  error: string
  maxRows?: string
  /** What was read, after the size and the format: "169 produtos". Hides the limit line. */
  contents?: string
  /** Lines under the error: the headers read, the repeated codes. */
  errorList?: string[]
  /** What it is doing. */
  readingText?: string
}>()

defineSlots<{
  /** Under the error: "Abrir lançamento". */
  'error-action'?(): unknown
}>()

const emit = defineEmits<{ choose: [file: File] }>()
const input = useTemplateRef<HTMLInputElement>('input')
const dragging = ref(false)
const sizeFormatter = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 })
const metadata = computed(() => {
  if (!file) return ''
  const size = file.size < 1024 * 1024
    ? `${Math.max(1, Math.round(file.size / 1024))} KB`
    : `${sizeFormatter.format(file.size / (1024 * 1024))} MB`
  const parts = [size, file.name.toLowerCase().endsWith('.xlsx') ? 'Excel' : 'CSV']
  if (contents) parts.push(contents)
  return parts.join(' · ')
})

function take(chosen: File | undefined): void {
  if (!disabled && chosen) emit('choose', chosen)
}

function onChange(event: Event): void {
  const target = event.target as HTMLInputElement
  take(target.files?.[0])
  target.value = ''
}

function onDrop(event: DragEvent): void {
  dragging.value = false
  take(event.dataTransfer?.files[0])
}
</script>

<template>
  <div class="flex flex-col gap-4">
    <input ref="input" type="file" accept=".csv,.xlsx" class="sr-only" tabindex="-1" aria-hidden="true" :disabled="disabled" @change="onChange" />

    <div
      data-part="dropzone"
      :class="dragging && !disabled ? 'border-primary bg-primary-soft' : file || reading ? 'border-border bg-surface-muted' : 'border-dashed border-border-strong bg-surface-muted'"
      class="rounded-xl border transition-colors motion-reduce:transition-none"
      @dragover.prevent="dragging = true"
      @dragleave="dragging = false"
      @drop.prevent="onDrop"
    >
      <div v-if="file" class="flex flex-wrap items-center gap-3 p-4">
        <BaseIconTile :icon="FileSpreadsheet" tone="success" size="md" look="soft" />
        <div class="min-w-0 flex-1">
          <p class="truncate text-sm font-bold text-text" :title="file.name">{{ file.name }}</p>
          <p class="text-xs text-text-muted">{{ metadata }}</p>
        </div>
        <BaseButton class="w-full sm:w-auto" variant="secondary" size="sm" :leading-icon="Upload" :disabled="disabled" @click="input?.click()">
          Trocar arquivo
        </BaseButton>
      </div>
      <div v-else-if="!reading" class="flex flex-col items-center gap-3 p-8 text-center">
        <BaseIconTile :icon="Upload" tone="neutral" size="md" look="soft" />
        <p class="text-sm text-text-body">Arraste o arquivo aqui ou escolha no computador</p>
        <BaseButton variant="secondary" size="sm" :disabled="disabled" @click="input?.click()">Escolher arquivo</BaseButton>
      </div>

      <div v-if="reading" role="status" class="flex items-center gap-3 p-4 text-sm text-text-body">
        <BaseSpinner aria-hidden="true" />
        {{ readingText }}
      </div>
    </div>

    <BaseAlert v-if="error" tone="danger" live>
      {{ error }}
      <p v-if="errorList?.length" class="mt-1 text-xs break-words">{{ errorList.join(', ') }}</p>
      <div v-if="$slots['error-action']" class="mt-2"><slot name="error-action" /></div>
    </BaseAlert>
    <p v-if="!contents" class="text-xs text-text-muted">Até 5 MB e {{ maxRows }} linhas, em CSV ou Excel (.xlsx).</p>
  </div>
</template>
