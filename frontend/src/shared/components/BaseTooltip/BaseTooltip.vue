<script setup lang="ts">
import { TooltipContent, TooltipPortal, TooltipRoot, TooltipTrigger } from 'reka-ui'
import { cloneVNode, useSlots } from 'vue'

export type TooltipSide = 'top' | 'right' | 'bottom' | 'left'

const props = withDefaults(
  defineProps<{
    text: string
    /** Preferred side; reka-ui flips it when it would collide with the viewport. */
    side?: TooltipSide
    /** Never shows (the expanded sidebar already shows the text). */
    disabled?: boolean
    /** The text repeats the trigger's name: no aria-describedby link (§10.2). */
    decorative?: boolean
  }>(),
  { side: 'bottom', disabled: false, decorative: false },
)

const slots = useSlots()

// reka-ui has no option to drop the aria-describedby it puts on the trigger. With
// as-child, the child's own props win the merge, so an explicit undefined removes
// it. The clone must be the slot vnode itself (not a wrapper component), otherwise
// the attribute falls through again.
function trigger() {
  const [node] = slots.default?.() ?? []
  return props.decorative && node ? cloneVNode(node, { 'aria-describedby': undefined }) : node
}
</script>

<template>
  <TooltipRoot :disabled="disabled">
    <TooltipTrigger as-child>
      <component :is="trigger()" />
    </TooltipTrigger>
    <TooltipPortal>
      <TooltipContent
        :side="side"
        :side-offset="8"
        :collision-padding="8"
        class="z-50 rounded-md bg-text px-2 py-1 text-xs font-medium text-surface shadow-popover origin-(--reka-tooltip-content-transform-origin) animate-popover-in data-[state=closed]:animate-popover-out motion-reduce:animate-none"
      >
        {{ text }}
      </TooltipContent>
    </TooltipPortal>
  </TooltipRoot>
</template>
