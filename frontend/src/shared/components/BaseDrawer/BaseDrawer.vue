<script setup lang="ts">
import { X } from '@lucide/vue'
import { DialogClose, DialogContent, DialogOverlay, DialogPortal, DialogRoot, DialogTitle } from 'reka-ui'

import BaseIconButton from '../BaseIconButton/BaseIconButton.vue'

export type DrawerSide = 'left' | 'right'
export type DrawerWidth = 'sm' | 'md'

withDefaults(
  defineProps<{
    /** Accessible name of the panel (required). */
    title: string
    /** Title only for screen readers. */
    hideTitle?: boolean
    side?: DrawerSide
    /** sm: 256 px; md: 320 px; never more than 85% of the screen. */
    width?: DrawerWidth
    closeLabel?: string
  }>(),
  { hideTitle: false, side: 'left', width: 'sm', closeLabel: 'Fechar' },
)

const open = defineModel<boolean>('open', { default: false })

const emit = defineEmits<{
  /** Before the focus goes back to the opener; preventDefault() lets the caller move it (§10.13). */
  closeAutoFocus: [event: Event]
}>()

const widths: Record<DrawerWidth, string> = { sm: 'w-64', md: 'w-80' }
</script>

<template>
  <!-- Reka Dialog: focus trap, scroll lock, Esc, click outside and focus return (§10.5).
       Its Drawer is still alpha (UI-03 R3) -->
  <DialogRoot v-model:open="open">
    <DialogPortal>
      <DialogOverlay
        class="fixed inset-0 z-40 bg-overlay data-[state=closed]:animate-overlay-out data-[state=open]:animate-overlay-in motion-reduce:animate-none"
      />
      <!-- No description: undefined silences reka-ui's warning about aria-describedby -->
      <DialogContent
        :aria-describedby="undefined"
        :class="[
          'fixed inset-y-0 z-40 flex h-dvh max-w-[85vw] flex-col overflow-y-auto bg-surface shadow-popover outline-none motion-reduce:animate-none',
          side === 'left'
            ? 'left-0 data-[state=closed]:animate-drawer-out data-[state=open]:animate-drawer-in'
            : 'right-0 data-[state=closed]:animate-drawer-right-out data-[state=open]:animate-drawer-right-in',
          widths[width],
        ]"
        @close-auto-focus="emit('closeAutoFocus', $event)"
      >
        <DialogTitle v-if="hideTitle" class="sr-only">{{ title }}</DialogTitle>
        <!-- The visible title sits on a 44 px line at the top, with room left for the
             close button, which is centered on the same line (UI-03 revision 5) -->
        <div
          v-else
          :class="['mt-4 flex h-11 shrink-0 items-center', side === 'left' ? 'pr-16 pl-6' : 'pr-6 pl-16']"
        >
          <DialogTitle class="truncate font-heading text-lg font-semibold text-text">{{ title }}</DialogTitle>
        </div>
        <slot />
        <!-- After the content: the initial focus goes to the first element of the
             content (e.g. the first menu item), not to "close" -->
        <DialogClose as-child>
          <BaseIconButton
            :icon="X"
            :label="closeLabel"
            hover-tone="brand"
            :class="['absolute top-4', side === 'left' ? 'right-3' : 'left-3']"
          />
        </DialogClose>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>
