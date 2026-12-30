<script setup lang="ts">
import { Download, FileSpreadsheet, RefreshCw, Upload } from '@lucide/vue'
import { computed, ref, useTemplateRef } from 'vue'

import { BaseAlert, BaseButton, BaseIconTile, BaseSpinner } from '@/shared/components'

import type { ImportFailure } from '../composables/useRecipeImport'

const { file, contents = '', reading, disabled, failure, downloading = false } = defineProps<{
  file: File | null
  /** "4 produções e 8 pratos", once the file was read. */
  contents?: string
  reading: boolean
  disabled: boolean
  failure: ImportFailure | null
  downloading?: boolean
}>()

const emit = defineEmits<{ choose: [file: File]; retry: []; download: [] }>()
const input = useTemplateRef<HTMLInputElement>('input')
const dragging = ref(false)
const sizeFormatter = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 })
const metadata = computed(() => {
  if (!file) return ''
  const size = file.size < 1024 * 1024
    ? `${Math.max(1, Math.round(file.size / 1024))} KB`
    : `${sizeFormatter.format(file.size / (1024 * 1024))} MB`
  return [size, 'Excel', contents].filter(Boolean).join(' · ')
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
    <input ref="input" type="file" accept=".xlsx" class="sr-only" tabindex="-1" aria-hidden="true" :disabled="disabled" @change="onChange" />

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
        <BaseButton variant="secondary" size="sm" :leading-icon="Upload" :disabled="disabled" class="max-sm:w-full" @click="input?.click()">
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
        Lendo o arquivo e conferindo as fichas…
      </div>
    </div>

    <BaseAlert v-if="failure" :tone="failure.tone" :title="failure.title" live>
      {{ failure.message }}
      <div v-if="failure.action === 'template'" class="mt-3">
        <BaseButton variant="secondary" size="sm" :leading-icon="Download" :loading="downloading" @click="emit('download')">
          Baixar modelo Excel
        </BaseButton>
      </div>
      <div v-else-if="failure.action === 'retry'" class="mt-3">
        <BaseButton variant="secondary" size="sm" :leading-icon="RefreshCw" :disabled="disabled" @click="emit('retry')">
          Tentar de novo
        </BaseButton>
      </div>
    </BaseAlert>
    <p v-if="!contents" class="text-xs text-text-muted">Até 5 MB e 200 fichas, só no modelo do RistoApp em Excel (.xlsx).</p>
  </div>
</template>
