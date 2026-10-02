<script setup lang="ts">
import { TriangleAlert } from '@lucide/vue'
import {
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogOverlay,
  AlertDialogPortal,
  AlertDialogRoot,
  AlertDialogTitle,
} from 'reka-ui'

import BaseButton from '../BaseButton/BaseButton.vue'
import BaseIconTile from '../BaseIconTile/BaseIconTile.vue'

export type ConfirmDialogTone = 'danger' | 'neutral'

const {
  title,
  confirmLabel,
  cancelLabel = 'Cancelar',
  tone = 'danger',
  loading = false,
} = defineProps<{
  /** The question, verb first ("Desativar o acesso de Marcos Silva?"). */
  title: string
  /** Confirm button ("Desativar"). */
  confirmLabel: string
  cancelLabel?: string
  /** danger: warning icon; the confirm button is the red primary in both tones. */
  tone?: ConfirmDialogTone
  /** Spinner on confirm; both buttons are blocked and the dialog cannot close. */
  loading?: boolean
}>()

const open = defineModel<boolean>('open', { default: false })

const emit = defineEmits<{
  /** Does not close: whoever uses it closes after the action, or shows the error inside. */
  confirm: []
}>()

defineSlots<{
  /** The consequence, in one or two sentences. */
  default(): unknown
}>()

function keepOpenWhileLoading(event: Event): void {
  if (loading) event.preventDefault()
}

function onConfirm(): void {
  if (!loading) emit('confirm')
}
</script>

<template>
  <AlertDialogRoot v-model:open="open">
    <!-- Reka AlertDialog: role="alertdialog", no close on a click outside, initial focus on
         Cancel, so an accidental Enter never runs the destructive action (UI-04 R3) -->
    <AlertDialogPortal>
      <AlertDialogOverlay
        class="fixed inset-0 z-40 bg-overlay data-[state=closed]:animate-overlay-out data-[state=open]:animate-overlay-in motion-reduce:animate-none"
      />
      <AlertDialogContent
        :class="[
          'fixed inset-0 z-40 m-auto flex h-fit max-h-[calc(100dvh-2rem)] w-100 max-w-[calc(100vw-2rem)] flex-col overflow-hidden',
          'rounded-2xl border border-border bg-surface shadow-popover outline-none',
          'data-[state=closed]:animate-dialog-out data-[state=open]:animate-dialog-in motion-reduce:animate-none',
        ]"
        @escape-key-down="keepOpenWhileLoading"
      >
        <div class="flex min-h-0 flex-col gap-4 overflow-y-auto p-7">
          <div class="flex items-start gap-3.5">
            <BaseIconTile v-if="tone === 'danger'" :icon="TriangleAlert" tone="brand" />
            <AlertDialogTitle class="pt-1.5 text-lg font-bold text-text">{{ title }}</AlertDialogTitle>
          </div>
          <AlertDialogDescription as="div" class="text-sm text-text-body">
            <slot />
          </AlertDialogDescription>
        </div>

        <div class="flex shrink-0 flex-wrap justify-end gap-3 border-t border-divider bg-surface-muted px-7 py-4">
          <AlertDialogCancel as-child>
            <BaseButton variant="secondary" size="sm" :disabled="loading">{{ cancelLabel }}</BaseButton>
          </AlertDialogCancel>
          <BaseButton data-part="confirm" size="sm" :loading="loading" @click="onConfirm">
            {{ confirmLabel }}
          </BaseButton>
        </div>
      </AlertDialogContent>
    </AlertDialogPortal>
  </AlertDialogRoot>
</template>
