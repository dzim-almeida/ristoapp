<script setup lang="ts">
import { CircleAlert, CircleCheck, Info, TriangleAlert } from '@lucide/vue'
import { useEventListener, useResizeObserver } from '@vueuse/core'
import { computed, onMounted, onScopeDispose, onUpdated, ref, shallowRef, useTemplateRef, type Component } from 'vue'

import BaseIconTile from '../BaseIconTile/BaseIconTile.vue'

export type AlertTone = 'neutral' | 'info' | 'danger' | 'success' | 'warning'

const props = withDefaults(
  defineProps<{
    tone?: AlertTone
    title?: string
    /** Defaults per tone: neutral has none, info Info, danger CircleAlert, success CircleCheck. */
    icon?: Component
    /** Announces the content when it appears (form errors). */
    live?: boolean
    /** A live danger alert scrolls into view when it appears or its text changes (UI 19); false turns it off. */
    scroll?: boolean
    /** A completion notice: a card at the bottom center of the window that clears itself after `duration` (UI 20). */
    floating?: boolean
    /** Milliseconds a floating alert stays on screen. */
    duration?: number
  }>(),
  { tone: 'neutral', live: false, scroll: true, floating: false, duration: 6000 },
)

defineSlots<{
  default(): unknown
  /** Badge next to the title ("ISOLADO"). */
  badge?(): unknown
  /** An action at the right of the text ("Lançar vendas", UI 14); below it on a phone. */
  actions?(): unknown
}>()

const defaultIcons: Record<AlertTone, Component | undefined> = {
  neutral: undefined,
  info: Info,
  danger: CircleAlert,
  success: CircleCheck,
  warning: TriangleAlert,
}

const tones: Record<AlertTone, string> = {
  neutral: 'rounded-2xl border-border bg-surface-muted text-text-body',
  // A notice to read, not a problem: the count series (CMV, all-items routine), same colors as the info badge
  info: 'rounded-xl border-info-border bg-info-soft text-info',
  danger: 'rounded-xl border-danger-border bg-danger-soft text-danger-text',
  success: 'rounded-xl border-success-border bg-success-soft text-success-text',
  // Attention without an error: the balance without lot (production review R14)
  warning: 'rounded-xl border-amber-border bg-amber-soft text-amber',
}

const icon = computed(() => props.icon ?? defaultIcons[props.tone])
// danger interrupts (alert); the others are polite (status)
const role = computed(() => (props.live ? (props.tone === 'danger' ? 'alert' : 'status') : undefined))

// --- scroll to the error (UI 19) ---------------------------------------------------------------------
// The page does not move by itself when an error appears: with the form scrolled down the notice stayed out of sight.
// The sticky header is 64 px high; the alert stops under it (`scroll-mt-20`). The focus is not moved
const root = useTemplateRef<HTMLElement>('root')
const HEADER_PX = 64
let shownText: string | null = null

function reveal(): void {
  const el = root.value
  if (!el || props.floating || !props.scroll || !props.live || props.tone !== 'danger') return
  const text = el.textContent ?? ''
  if (text === shownText) return
  shownText = text
  // A dialog is fixed over the page: the page behind must not move
  if (el.closest('[role="dialog"], [role="alertdialog"]')) return
  const { top, bottom } = el.getBoundingClientRect()
  if (top >= HEADER_PX && bottom <= window.innerHeight) return
  const calm = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false
  el.scrollIntoView?.({ block: 'start', behavior: calm ? 'auto' : 'smooth' })
}

// --- floating notice (UI 20) ---------------------------------------------------------------------------
// The owner keeps its own state; the card hides itself and comes back when the text changes
const visible = ref(true)
let hideTimer: ReturnType<typeof setTimeout> | undefined
let seenText: string | null = null

function armTimer(): void {
  clearTimeout(hideTimer)
  if (!props.floating) return
  visible.value = true
  hideTimer = setTimeout(() => (visible.value = false), props.duration)
}
function followText(): void {
  // Hidden with v-show, so the text still changes under it; the update caused by hiding keeps the same text
  if (!root.value) return
  const text = root.value.textContent ?? ''
  if (text === seenText) return
  const first = seenText === null
  seenText = text
  if (!first) armTimer()
}
onScopeDispose(() => clearTimeout(hideTimer))

// The action bar of the page (UI 18) is taller with its buttons in two rows, and the footer pushes it up at
// the end of the page: a notice over it would cover the buttons
const REST_PX = 96 // bottom-24, enough for a bar of one row
const GAP_PX = 10
const actionBar = shallowRef<HTMLElement | null>(null)
const bottom = ref<string>()

function clearBar(): void {
  if (!props.floating || !visible.value || !root.value) return
  actionBar.value = document.querySelector<HTMLElement>('[data-action-bar]')
  const bar = actionBar.value?.getBoundingClientRect()
  const line = window.innerHeight - REST_PX
  const covered = bar && bar.bottom > line - root.value.offsetHeight && bar.top < line + GAP_PX - 2
  bottom.value = covered ? `${Math.round(window.innerHeight - bar.top) + GAP_PX}px` : undefined
}
const floatingWindow = () => (props.floating ? window : null)
useEventListener(floatingWindow, 'scroll', clearBar, { passive: true })
useEventListener(floatingWindow, 'resize', clearBar, { passive: true })
useResizeObserver(actionBar, clearBar)

onMounted(() => {
  armTimer()
  followText()
  clearBar()
  reveal()
})
onUpdated(() => {
  followText()
  clearBar()
  reveal()
})
</script>

<template>
  <div
    v-show="visible"
    ref="root"
    :role="role"
    :style="{ bottom }"
    :class="[
      'flex items-start gap-3 border p-4 text-sm scroll-mt-20',
      $slots.actions && 'flex-wrap sm:flex-nowrap',
      // Above the action bar of the page (UI 18); `bottom` moves it when the bar reaches this place
      floating && 'fixed inset-x-4 bottom-24 z-50 mx-auto max-w-md shadow-popover',
      tones[tone],
    ]"
  >
    <BaseIconTile v-if="icon && tone === 'neutral'" :icon="icon" tone="neutral" size="sm" />
    <component :is="icon" v-else-if="icon" class="mt-0.5 size-4.5 shrink-0" aria-hidden="true" />

    <!-- Next to the tile, one line sits at its middle; more lines grow down from its top (UI 10) -->
    <div data-part="body" :class="['min-w-0 flex-1', icon && tone === 'neutral' && 'flex min-h-8 flex-col justify-center']">
      <!-- Not an h2–h4: the panel does not open a page section -->
      <div v-if="title || $slots.badge" class="mb-1 flex flex-wrap items-center gap-2">
        <p v-if="title" data-part="title" class="font-heading font-bold text-text">{{ title }}</p>
        <slot name="badge" />
      </div>
      <div><slot /></div>
    </div>
    <div v-if="$slots.actions" data-part="actions" class="ml-auto flex shrink-0 items-center self-center sm:pl-3">
      <slot name="actions" />
    </div>
  </div>
</template>
