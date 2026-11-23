<script setup lang="ts">
import { FileSpreadsheet, Upload } from '@lucide/vue'
import { computed, ref, useTemplateRef } from 'vue'

import { BaseButton, BaseIconTile, BaseSpinner } from '@/shared/components'

import { IMPORT_EXTENSIONS, IMPORT_MAX_BYTES } from '../constants'
import type { ImportedFile } from '../types'
import { formatFileSize, uploadFileError } from '../utils'

const {
  file,
  productsCount,
  reading = false,
  error = null,
  errorList = [],
} = defineProps<{
  /** The file read, or null before the first one. */
  file: ImportedFile | null
  productsCount: number
  reading?: boolean
  /** Message of a refused upload (Sales 11 §6). */
  error?: string | null
  /** Headers read or repeated codes, under the message. */
  errorList?: string[]
}>()

// The page sends: a component never calls the service (frontend rule §2)
const emit = defineEmits<{ choose: [file: File] }>()

defineSlots<{
  /** Under the error: "Abrir lançamento" of FILE_ALREADY_POSTED. */
  'error-action'?(): unknown
}>()

const input = useTemplateRef<HTMLInputElement>('input')
const localError = ref<string | null>(null)
const dragging = ref(false)
const shownError = computed(() => localError.value ?? error)

function take(chosen: File | undefined): void {
  if (!chosen) return
  localError.value = uploadFileError(chosen, IMPORT_MAX_BYTES, IMPORT_EXTENSIONS)
  if (!localError.value) emit('choose', chosen)
}

function onChange(event: Event): void {
  const target = event.target as HTMLInputElement
  take(target.files?.[0])
  // The same file chosen again must fire change again
  target.value = ''
}

function onDrop(event: DragEvent): void {
  dragging.value = false
  take(event.dataTransfer?.files[0])
}

const format = computed(() => (file?.format === 'xlsx' ? 'Excel' : 'CSV'))
const products = computed(() => `${productsCount} ${productsCount === 1 ? 'produto lido' : 'produtos lidos'}`)
</script>

<template>
  <div class="flex flex-col gap-4">
    <input ref="input" type="file" accept=".csv,.xlsx" class="sr-only" tabindex="-1" aria-hidden="true" @change="onChange" />

    <div v-if="reading && !file" data-part="reading" class="flex items-center gap-3 rounded-xl border border-border bg-surface-muted p-4 text-sm text-text-body">
      <BaseSpinner label="Lendo o arquivo" />
      Lendo o arquivo...
    </div>
    <div v-else-if="file" data-part="file" class="flex flex-wrap items-center gap-3 rounded-xl border border-border bg-surface-muted p-4">
      <BaseIconTile :icon="FileSpreadsheet" tone="success" size="md" look="soft" />
      <div class="flex min-w-0 flex-1 flex-col gap-0.5">
        <p data-part="file-name" class="truncate text-sm font-bold text-text" :title="file.name">{{ file.name }}</p>
        <p data-part="file-meta" class="text-xs text-text-muted">{{ formatFileSize(file.size) }} · {{ format }} · {{ products }}</p>
      </div>
      <!-- A new file is read: the one read stays until the new one is accepted (§10) -->
      <span v-if="reading" data-part="replacing" role="status" class="flex items-center gap-2 text-xs text-text-muted">
        <BaseSpinner size="sm" label="Lendo o arquivo" />
        <span>Lendo o arquivo...</span>
      </span>
      <BaseButton variant="secondary" size="sm" :leading-icon="Upload" :disabled="reading" @click="input?.click()">Trocar arquivo</BaseButton>
    </div>
    <div
      v-else
      data-part="dropzone"
      :class="[
        'flex flex-col items-center gap-3 rounded-xl border border-dashed p-8 text-center transition-colors',
        dragging ? 'border-primary bg-primary-soft' : 'border-border-strong bg-surface-muted',
      ]"
      @dragover.prevent="dragging = true"
      @dragleave="dragging = false"
      @drop.prevent="onDrop"
    >
      <BaseIconTile :icon="Upload" tone="neutral" size="md" look="soft" />
      <p class="text-sm text-text-body">Arraste o arquivo aqui ou escolha no computador</p>
      <BaseButton variant="secondary" size="sm" @click="input?.click()">Escolher arquivo</BaseButton>
    </div>

    <div v-if="shownError" data-part="file-error" role="alert" class="flex flex-col gap-1 text-sm text-danger">
      <p>{{ shownError }}</p>
      <p v-if="!localError && errorList.length > 0" data-part="error-list" class="text-xs text-text-body">{{ errorList.join(', ') }}</p>
      <slot v-if="!localError" name="error-action" />
    </div>
    <p class="text-xs text-text-muted">Até 5 MB e 5.000 linhas, em CSV ou Excel (.xlsx).</p>
  </div>
</template>
