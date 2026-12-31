<script setup lang="ts">
// The end of a group in the measure mode (Stock-Count 70 §6.4 and §6.5): what was counted, what is left and where to go.
import { ArrowRight, CircleCheck, CircleSlash, ListChecks, Send, TriangleAlert } from '@lucide/vue'
import { computed, nextTick, onMounted, useTemplateRef, watch } from 'vue'

import { BaseAlert, BaseButton, BaseIconTile } from '@/shared/components'

import type { ExecutionItem } from '../types'

const props = defineProps<{
  groupName: string
  counted: number
  /** Skipped, or pending again for another reason. */
  pending: number
  /** The items whose save did not go through. */
  attention: ExecutionItem[]
  /** Something is still on its way to the server. */
  saving: boolean
  canSend: boolean
  sending: boolean
  sendError: string | null
  /** The group cannot be measured any more, and why; null while it can. */
  closed: { title: string; text: string; lost: number } | null
  nextGroupName: string | null
}>()

const emit = defineEmits<{ measurePending: []; review: []; see: [itemId: string]; send: []; nextGroup: []; exit: [] }>()

const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`
const title = computed(() => {
  if (props.closed) return props.closed.title
  if (props.pending > 0) return `Você pulou ${plural(props.pending, 'insumo', 'insumos')}`
  return props.attention.length > 0 ? 'Falta salvar' : 'Grupo finalizado'
})
const done = computed(() => !props.closed && props.pending === 0 && props.attention.length === 0)
/** The one thing to do next is the strong button. */
const main = computed(() => {
  if (props.closed) return props.nextGroupName ? 'next' : 'exit'
  if (props.attention.length > 0) return 'see'
  if (props.pending > 0) return 'pending'
  return props.canSend ? 'send' : props.nextGroupName ? 'next' : 'exit'
})
const variant = (name: string) => (main.value === name ? 'primary' : 'secondary')

const heading = useTemplateRef<HTMLElement>('heading')
const focus = () => heading.value?.focus({ preventScroll: true })
onMounted(focus)
// Sent, or closed by someone else, with this screen open: it is said again
watch(title, () => void nextTick(focus))
</script>

<template>
  <div data-part="mode-finish" class="flex min-h-0 flex-1 flex-col overflow-y-auto landscape:flex-row">
    <div class="my-auto flex flex-col items-center gap-3 px-5 py-4 text-center landscape:flex-1">
      <BaseIconTile
        :icon="closed ? ListChecks : done ? CircleCheck : pending > 0 ? CircleSlash : TriangleAlert"
        :tone="closed ? 'neutral' : done ? 'success' : 'amber'"
      />
      <h2 ref="heading" tabindex="-1" class="text-2xl font-bold text-text outline-none">{{ title }}</h2>
      <p class="text-sm text-text-body">{{ closed ? closed.text : groupName }}</p>
      <p v-if="closed && closed.lost > 0" data-part="lost" role="alert" class="text-sm font-semibold text-danger-text">
        {{ closed.lost === 1 ? '1 medição não foi salva.' : `${closed.lost} medições não foram salvas.` }}
      </p>
      <dl v-if="!closed" data-part="mode-summary" class="flex w-full max-w-xs divide-x divide-border rounded-xl border border-border py-3">
        <div class="flex flex-1 flex-col-reverse"><dt class="text-xs text-text-muted">{{ counted === 1 ? 'contado' : 'contados' }}</dt><dd class="text-2xl font-bold text-text">{{ counted }}</dd></div>
        <div class="flex flex-1 flex-col-reverse"><dt class="text-xs text-text-muted">{{ pending === 1 ? 'pulado' : 'pulados' }}</dt><dd class="text-2xl font-bold text-text">{{ pending }}</dd></div>
      </dl>
      <div v-if="!closed && attention.length > 0" data-part="mode-attention-list" class="w-full max-w-md text-left">
        <p class="pb-1 text-sm font-semibold text-text">Estes insumos precisam de atenção:</p>
        <ul class="divide-y divide-border rounded-xl border border-border">
          <li v-for="entry in attention" :key="entry.id" class="flex items-center justify-between gap-2 py-0.5 pr-1 pl-4">
            <span class="min-w-0 truncate text-sm text-text-body">{{ entry.item.name }}</span>
            <BaseButton variant="ghost" :aria-label="`Ver ${entry.item.name}`" @click="emit('see', entry.id)">Ver</BaseButton>
          </li>
        </ul>
      </div>
      <BaseAlert v-if="sendError" tone="danger" live class="w-full max-w-md text-left">{{ sendError }}</BaseAlert>
    </div>

    <div class="flex shrink-0 flex-col gap-2 px-4 pt-2 pb-[max(1rem,env(safe-area-inset-bottom))] landscape:my-auto landscape:flex-1 landscape:pt-4">
      <BaseButton v-if="main === 'see'" block size="lg" @click="emit('see', attention[0]!.id)">Ver o primeiro</BaseButton>
      <BaseButton v-if="!closed && pending > 0" block size="lg" :variant="variant('pending')" @click="emit('measurePending')">Medir agora</BaseButton>
      <BaseButton v-if="!closed && done && canSend" block size="lg" :leading-icon="Send" :loading="sending || saving" @click="emit('send')">Enviar grupo</BaseButton>
      <BaseButton v-if="nextGroupName" block size="lg" :variant="variant('next')" :trailing-icon="ArrowRight" aria-describedby="mode-next-group" @click="emit('nextGroup')">
        Próximo grupo
      </BaseButton>
      <p v-if="nextGroupName" id="mode-next-group" class="-mt-1 truncate text-center text-xs text-text-muted">{{ nextGroupName }}</p>
      <BaseButton v-if="!closed && counted > 0" block size="lg" variant="secondary" @click="emit('review')">Revisar medições</BaseButton>
      <BaseButton block size="lg" :variant="main === 'exit' ? 'primary' : 'ghost'" @click="emit('exit')">Sair do modo medição</BaseButton>
    </div>
  </div>
</template>
