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
import { computed, useSlots } from 'vue'

import BaseIconButton from '../BaseIconButton/BaseIconButton.vue'

/** bottom: only with variant="panel", for lists on a phone (UI 22). */
export type DrawerSide = 'left' | 'right' | 'bottom'
export type DrawerWidth = 'sm' | 'md' | 'lg' | 'xl'
export type DrawerVariant = 'nav' | 'panel'

const props = withDefaults(
  defineProps<{
    /** Accessible name of the panel (required). */
    title: string
    /** Title only for screen readers. */
    hideTitle?: boolean
    side?: DrawerSide
    /** Not used with side="bottom", which takes the whole width. sm: 256 px; md: 320 px; lg: 460 px (forms); xl: 500 px (long form options); never more than the screen. */
    width?: DrawerWidth
    /** nav: the sidebar menu (today's layout). panel: a form or detail panel (UI-06). */
    variant?: DrawerVariant
    /** panel only: text under the title, linked with aria-describedby. */
    description?: string
    closeLabel?: string
  }>(),
  { hideTitle: false, side: 'left', width: 'sm', variant: 'nav', closeLabel: 'Fechar' },
)

const open = defineModel<boolean>('open', { default: false })

const emit = defineEmits<{
  /** Before the focus goes back to the opener; preventDefault() lets the caller move it (§10.13). */
  closeAutoFocus: [event: Event]
}>()

defineSlots<{
  default?(): unknown
  /** panel only: buttons fixed at the bottom, outside the scrolling body. */
  footer?(): unknown
}>()

const slots = useSlots()

const widths: Record<DrawerWidth, string> = { sm: 'w-64', md: 'w-80', lg: 'w-115', xl: 'w-125' }
// The panel takes the whole screen below 640 px, with no strip of the page beside it
const panelWidths: Record<DrawerWidth, string> = { sm: 'sm:w-64', md: 'sm:w-80', lg: 'sm:w-115', xl: 'sm:w-125' }

// The panel itself takes the first focus: the close button, first in the DOM, would open its
// "Fechar" tooltip as the panel opens (UI-07 §6.2). Title and description are still announced
function focusPanel(event: Event): void {
  event.preventDefault()
  ;(event.currentTarget as HTMLElement | null)?.focus()
}

const isSheet = computed(() => props.variant === 'panel' && props.side === 'bottom')

const sideClasses = computed(() =>
  props.side === 'left'
    ? 'left-0 data-[state=closed]:animate-drawer-out data-[state=open]:animate-drawer-in'
    : 'right-0 data-[state=closed]:animate-drawer-right-out data-[state=open]:animate-drawer-right-in',
)

const panelClasses = computed(() =>
  isSheet.value
    ? 'inset-x-0 bottom-0 max-h-[85dvh] rounded-t-2xl data-[state=closed]:animate-drawer-bottom-out data-[state=open]:animate-drawer-bottom-in'
    : ['inset-y-0 h-dvh', sideClasses.value, panelWidths[props.width]],
)

// Without a description, undefined silences reka-ui's warning about aria-describedby; with
// one, reka-ui links it by itself
const describedBy = computed(() =>
  props.variant === 'panel' && props.description ? {} : { 'aria-describedby': undefined },
)
</script>

<template>
  <!-- Reka Dialog: focus trap, scroll lock, Esc, click outside and focus return (§10.5).
       Its Drawer is still alpha (UI-03 R3) -->
  <DialogRoot v-model:open="open">
    <DialogPortal>
      <DialogOverlay
        class="fixed inset-0 z-40 bg-overlay data-[state=closed]:animate-overlay-out data-[state=open]:animate-overlay-in motion-reduce:animate-none"
      />
      <DialogContent
        v-if="variant === 'panel'"
        v-bind="describedBy"
        tabindex="-1"
        :class="[
          'fixed z-40 flex w-full flex-col bg-surface shadow-popover outline-none motion-reduce:animate-none',
          panelClasses,
        ]"
        @open-auto-focus="focusPanel"
        @close-auto-focus="emit('closeAutoFocus', $event)"
      >
        <!-- Decorative: the panel closes with the X, Esc or a touch outside, never by dragging (UI 22 D4) -->
        <div
          v-if="isSheet"
          data-part="drawer-handle"
          aria-hidden="true"
          class="mx-auto mt-2.5 h-1 w-9 shrink-0 rounded-full bg-border-strong"
        />
        <!-- Fixed header: title and description at the left, the close button at the right -->
        <div :class="['flex shrink-0 items-start gap-4 border-b border-divider px-6', isSheet ? 'py-3' : 'py-5']">
          <div class="min-w-0 flex-1">
            <DialogTitle :class="hideTitle ? 'sr-only' : 'font-heading text-lg font-semibold text-text'">
              {{ title }}
            </DialogTitle>
            <DialogDescription v-if="description" class="mt-1 text-sm text-text-muted">{{ description }}</DialogDescription>
          </div>
          <DialogClose as-child>
            <BaseIconButton :icon="X" :label="closeLabel" hover-tone="brand" class="-mt-1 -mr-2 shrink-0" />
          </DialogClose>
        </div>
        <div
          data-part="drawer-body"
          :class="['flex-1 overflow-y-auto px-6 py-5', isSheet && !slots.footer && 'pb-[calc(1.25rem+env(safe-area-inset-bottom))]']"
        >
          <slot />
        </div>
        <div
          v-if="slots.footer"
          data-part="drawer-footer"
          :class="['shrink-0 border-t border-divider bg-surface px-6 py-4', isSheet && 'pb-[calc(1rem+env(safe-area-inset-bottom))]']"
        >
          <slot name="footer" />
        </div>
      </DialogContent>

      <DialogContent
        v-else
        :aria-describedby="undefined"
        :class="[
          'fixed inset-y-0 z-40 flex h-dvh max-w-[85vw] flex-col overflow-y-auto bg-surface shadow-popover outline-none motion-reduce:animate-none',
          sideClasses,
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
