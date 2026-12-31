<script setup lang="ts">
// The measure mode of the phone (Stock-Count 70): one item at a time over the whole screen, with a number pad of its
// own. The screen that opens it owns the route, the submission and the save tracker.
import { RefreshCw, TriangleAlert, X } from '@lucide/vue'
import { useQuery } from '@tanstack/vue-query'
import { useEventListener } from '@vueuse/core'
import { computed, onBeforeUnmount, onMounted, ref, toRef, watch } from 'vue'

import { BaseButton, BaseEmptyState, BaseIconButton, BaseProgress, BaseSkeleton } from '@/shared/components'

import { ALL_ITEMS_GROUP, stockCountKeys } from '../constants'
import { useMeasureSession } from '../composables/useMeasureSession'
import type { SaveTracker } from '../composables/useSaveTracker'
import { stockCountService } from '../service'
import type { ExecutionItem } from '../types'
import { keypadKeyOf } from '../utils'
import CountLabelReadingDialog from './CountLabelReadingDialog.vue'
import MeasureModeFinish from './MeasureModeFinish.vue'
import MeasureModeItem from './MeasureModeItem.vue'
import SaveIndicator from './SaveIndicator.vue'

const props = defineProps<{
  executionId: string
  groupId: string
  groupName: string
  tracker: SaveTracker
  /** What changed when the group cannot be measured any more (sent, reassigned, closed count); null while it can. */
  closed: { title: string; text: string } | null
  canSend: boolean
  sending: boolean
  sendError: string | null
  nextGroupName: string | null
  /** A function, not an emit: the answer of a save may come after this screen is gone. */
  onSaved: (item: ExecutionItem) => void
}>()

const emit = defineEmits<{ exit: []; nextGroup: []; send: []; executionChanged: [] }>()

// Read when the mode opens and never kept: another person may have measured in the meantime
const list = useQuery({
  queryKey: computed(() => stockCountKeys.groupItems(props.executionId, props.groupId)),
  queryFn: () => stockCountService.listAllExecutionItems(props.executionId, props.groupId === ALL_ITEMS_GROUP ? null : props.groupId),
  staleTime: 0,
  gcTime: 0,
})
const session = useMeasureSession(
  toRef(() => props.executionId),
  computed(() => list.data.value ?? []),
  { onSaved: (item) => props.onSaved(item), onExecutionChanged: () => emit('executionChanged'), tracker: props.tracker },
)
const { item, index, finished, queue, pendingItems, countedCount, attention } = session

// The first pending item; with none left, the end of the group
watch(
  () => list.data.value !== undefined && !list.isPlaceholderData.value,
  (ready) => {
    if (ready && !item.value && !finished.value) session.measurePending()
  },
  { immediate: true },
)

const elsewhere = computed(() => attention.value.filter((entry) => entry.id !== item.value?.id))
/** Closed by someone else: what failed, and what was being typed. */
const lost = computed(() => elsewhere.value.length + (session.typing.value || elsewhere.value.length < attention.value.length ? 1 : 0))
const positionText = computed(() => (item.value ? `Insumo ${index.value + 1} de ${queue.value.length}` : `${countedCount.value} de ${queue.value.length} contados`))
const readingOpen = ref(false)

// --- the keyboard of a Bluetooth or USB device ------------------------------------------------------
useEventListener(window, 'keydown', (event: KeyboardEvent) => {
  if (!item.value || props.closed || event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) return
  if (document.querySelector('[role="dialog"], [role="alertdialog"]')) return
  if (event.key === 'Enter') {
    // On a button reached by Tab, Enter is that button
    if (event.repeat || (event.target instanceof HTMLElement && event.target.closest('button, a'))) return
    event.preventDefault()
    session.next()
    return
  }
  const key = keypadKeyOf(event.key)
  if (!key) return
  event.preventDefault()
  session.press(key)
})

// The page under the mode does not take taps, focus nor the screen reader, and does not scroll
const page = document.getElementById('app')
onMounted(() => {
  page?.setAttribute('inert', '')
  document.documentElement.style.overflow = 'hidden'
})
onBeforeUnmount(() => {
  page?.removeAttribute('inert')
  document.documentElement.style.overflow = ''
})

defineExpose({ commit: session.commit, measurePending: session.measurePending })
</script>

<template>
  <Teleport to="body">
    <section data-part="measure-mode" aria-labelledby="measure-mode-title" class="fixed inset-x-0 top-0 z-30 flex h-dvh flex-col bg-surface">
      <header class="shrink-0 border-b border-divider pt-[env(safe-area-inset-top)]">
        <div class="flex items-center gap-2 py-1 pr-4 pl-1.5">
          <BaseIconButton :icon="X" label="Sair do modo medição" :tooltip="false" @click="emit('exit')" />
          <div class="min-w-0 flex-1">
            <h1 id="measure-mode-title" class="truncate text-sm font-semibold text-text">{{ groupName }}</h1>
            <p v-if="list.data.value" data-part="mode-position" class="text-xs text-text-muted">{{ positionText }}</p>
          </div>
          <SaveIndicator class="shrink-0" :state="tracker.indicator.value" :saved-at="tracker.lastSavedAt.value" error-text="Não salvo" />
        </div>
        <BaseProgress :value="countedCount" :max="queue.length" size="sm" :label="`Progresso de ${groupName}`" />
      </header>

      <div
        v-if="item && !closed && elsewhere.length > 0"
        data-part="mode-attention"
        role="alert"
        class="flex shrink-0 items-center gap-2 border-b border-amber-border bg-amber-soft pr-1 pl-4 text-sm text-amber"
      >
        <TriangleAlert class="size-4 shrink-0" aria-hidden="true" />
        <span class="min-w-0 flex-1 truncate">{{ elsewhere.length === 1 ? `Atenção: ${elsewhere[0]!.item.name}` : `${elsewhere.length} insumos precisam de atenção` }}</span>
        <button
          type="button"
          class="min-h-11 shrink-0 rounded-lg px-3 font-semibold underline focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          @mousedown.prevent
          @click="session.visit(elsewhere[0]!.id)"
        >
          Ver
        </button>
      </div>

      <MeasureModeFinish
        v-if="closed || (finished && list.data.value)"
        :group-name="groupName"
        :counted="countedCount"
        :pending="pendingItems.length"
        :attention="attention"
        :saving="tracker.pending.value"
        :can-send="canSend"
        :sending="sending"
        :send-error="sendError"
        :closed="closed && { ...closed, lost }"
        :next-group-name="nextGroupName"
        @measure-pending="session.measurePending()"
        @review="session.review()"
        @see="session.visit($event)"
        @send="emit('send')"
        @next-group="emit('nextGroup')"
        @exit="emit('exit')"
      />
      <MeasureModeItem v-else-if="item" :execution-id="executionId" :item="item" :session="session" @read-labels="readingOpen = true" />
      <BaseEmptyState v-else-if="list.isError.value" title="Não foi possível carregar o grupo" description="Verifique sua conexão e tente novamente." :icon="TriangleAlert" class="px-4">
        <template #actions>
          <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="list.refetch()">Tentar novamente</BaseButton>
        </template>
      </BaseEmptyState>
      <div v-else class="flex flex-col gap-4 p-4" aria-busy="true">
        <BaseSkeleton width="w-2/3" height="h-8" />
        <BaseSkeleton width="w-full" height="h-24" />
      </div>

      <CountLabelReadingDialog v-model:open="readingOpen" :execution-id="executionId" keypad />
    </section>
  </Teleport>
</template>
