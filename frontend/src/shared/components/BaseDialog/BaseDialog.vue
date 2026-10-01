<script setup lang="ts">
import { X } from '@lucide/vue'
import {
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogOverlay,
  DialogPortal,
  DialogRoot,
  DialogTitle,
} from 'reka-ui'
import { watch, type Component } from 'vue'

import BaseIconButton from '../BaseIconButton/BaseIconButton.vue'
import BaseIconTile, { type IconTileTone } from '../BaseIconTile/BaseIconTile.vue'

export type DialogSize = 'sm' | 'md' | 'lg'

const {
  title,
  description,
  icon,
  iconTone = 'brand',
  size = 'md',
  dismissible = true,
  closeLabel = 'Fechar',
} = defineProps<{
  /** Visible title and accessible name (required). */
  title: string
  /** Short text under the title, linked with aria-describedby. */
  description?: string
  /** Icon in a tile at the left of the title. */
  icon?: Component
  iconTone?: IconTileTone
  /** sm: 400 px; md: 512 px; lg: 640 px; never wider than the screen minus 32 px. */
  size?: DialogSize
  /** false: no Esc, no click outside, no close button; only an action of the footer closes it. */
  dismissible?: boolean
  closeLabel?: string
}>()

const open = defineModel<boolean>('open', { default: false })

const emit = defineEmits<{
  /** After closing, by any means (e.g. to drop a secret shown in the body). */
  close: []
  /** Before the initial focus; preventDefault() lets the caller focus another element. */
  openAutoFocus: [event: Event]
}>()

defineSlots<{
  default(): unknown
  /** Actions, aligned to the right on the muted strip (UI-04 D1). */
  footer?(): unknown
}>()

watch(open, (isOpen, wasOpen) => {
  if (wasOpen && !isOpen) emit('close')
})

const widths: Record<DialogSize, string> = { sm: 'w-100', md: 'w-128', lg: 'w-160' }

function keepOpen(event: Event): void {
  if (!dismissible) event.preventDefault()
}
</script>

<template>
  <DialogRoot v-model:open="open">
    <!-- Reka Dialog: focus trap, scroll lock, Esc, click outside and focus return (UI-04 R1) -->
    <DialogPortal>
      <DialogOverlay
        class="fixed inset-0 z-40 bg-overlay data-[state=closed]:animate-overlay-out data-[state=open]:animate-overlay-in motion-reduce:animate-none"
      />
      <!-- Centered by margins, not by translate: the open animation also uses transform.
           Measures of the Figma dialog (225:765): 16 px radius, 28 px padding, 20 px gaps -->
      <DialogContent
        v-bind="description ? {} : { 'aria-describedby': undefined }"
        :class="[
          'fixed inset-0 z-40 m-auto flex h-fit max-h-[calc(100dvh-2rem)] max-w-[calc(100vw-2rem)] flex-col overflow-hidden',
          'rounded-2xl border border-border bg-surface shadow-popover outline-none',
          'data-[state=closed]:animate-dialog-out data-[state=open]:animate-dialog-in motion-reduce:animate-none',
          widths[size],
        ]"
        @escape-key-down="keepOpen"
        @pointer-down-outside="keepOpen"
        @interact-outside="keepOpen"
        @open-auto-focus="emit('openAutoFocus', $event)"
      >
        <div class="flex min-h-0 flex-col gap-5 overflow-y-auto p-7">
          <div :class="['flex items-center gap-3.5', dismissible && 'pr-10']">
            <BaseIconTile v-if="icon" :icon="icon" :tone="iconTone" />
            <DialogTitle class="text-xl font-bold tracking-tight text-text">{{ title }}</DialogTitle>
          </div>
          <DialogDescription v-if="description" class="text-sm text-text-body">{{ description }}</DialogDescription>
          <slot />
        </div>

        <div v-if="$slots.footer" class="flex shrink-0 justify-end gap-3 border-t border-divider bg-surface-muted px-7 py-4">
          <slot name="footer" />
        </div>

        <!-- After the content: the initial focus goes to the first element of the body (UI-04 D6) -->
        <DialogClose v-if="dismissible" as-child>
          <BaseIconButton :icon="X" :label="closeLabel" hover-tone="brand" class="absolute top-5 right-5" />
        </DialogClose>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>
