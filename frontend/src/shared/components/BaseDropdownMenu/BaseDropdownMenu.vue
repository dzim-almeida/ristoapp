<script setup lang="ts">
import { DropdownMenuContent, DropdownMenuPortal, DropdownMenuRoot, DropdownMenuTrigger } from 'reka-ui'

export type DropdownMenuAlign = 'start' | 'center' | 'end'
export type DropdownMenuSide = 'bottom' | 'top'
export type DropdownMenuWidth = 'sm' | 'md' | 'trigger'

// reka-ui renders no root element: the page only gets the trigger from the slot and
// the teleported content, so positioning classes go on the trigger itself (§10.1)
defineOptions({ inheritAttrs: false })

withDefaults(
  defineProps<{
    /** end: the menu grows to the left and stays on screen (header). */
    align?: DropdownMenuAlign
    /** Preferred side; reka-ui flips it when it would collide with the viewport. */
    side?: DropdownMenuSide
    /** sm: 192 px; md: 256 px (fits name and role); trigger: the trigger's width (D6). */
    width?: DropdownMenuWidth
    /** Non-modal by default: a modal menu locks the page scroll and shifts the layout (R4). */
    modal?: boolean
  }>(),
  { align: 'end', side: 'bottom', width: 'md', modal: false },
)

const open = defineModel<boolean>('open', { default: false })

const widths: Record<DropdownMenuWidth, string> = {
  sm: 'w-48',
  md: 'w-64',
  trigger: 'w-(--reka-dropdown-menu-trigger-width)',
}
</script>

<template>
  <DropdownMenuRoot v-model:open="open" :modal="modal">
    <DropdownMenuTrigger as-child>
      <slot name="trigger" :open="open" />
    </DropdownMenuTrigger>
    <DropdownMenuPortal>
      <DropdownMenuContent
        :align="align"
        :side="side"
        :side-offset="8"
        :collision-padding="8"
        loop
        :class="[
          'z-50 overflow-y-auto rounded-xl border border-border bg-surface p-1.5 shadow-popover outline-none',
          'max-h-(--reka-dropdown-menu-content-available-height) origin-(--reka-dropdown-menu-content-transform-origin)',
          'data-[state=closed]:animate-popover-out data-[state=open]:animate-popover-in motion-reduce:animate-none',
          widths[width],
        ]"
      >
        <slot />
      </DropdownMenuContent>
    </DropdownMenuPortal>
  </DropdownMenuRoot>
</template>
