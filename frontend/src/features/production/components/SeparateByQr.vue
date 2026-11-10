<script setup lang="ts">
import { Check, CircleX } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseButton, BaseQrScanner } from '@/shared/components'
import { parseLotQr } from '@/shared/utils/lot-qr'

import { useSeparate } from '../composables/useSeparate'
import { shortDateTime } from '../labels'
import { formatQuantity } from '../utils'

const { active } = defineProps<{ active: boolean }>()

const emit = defineEmits<{
  /** A QR without portion (the lot header): the code tab opens it. */
  openLot: [lotId: string]
  /** Portions separated in this dialog (the button "Concluir · N"). */
  count: [count: number]
}>()

interface Read {
  key: number
  ok: boolean
  title: string
  code: string | null
  detail: string
  lotId?: string
  portionId?: string
}

const { separate, undo } = useSeparate()
const reads = ref<Read[]>([])
const busy = ref(false)
let next = 0

function publish(): void {
  emit('count', reads.value.filter((read) => read.ok).length)
}

// Each read separates at once (V1, D1): the list is only what the API answered
async function onDecode(text: string): Promise<void> {
  const qr = parseLotQr(text)
  if (!qr) {
    reads.value.unshift({ key: next++, ok: false, title: 'QR Code desconhecido', code: null, detail: 'Este QR Code não é de uma etiqueta do RistoApp.' })
    return
  }
  if (qr.portionNumber === null) {
    emit('openLot', qr.lotId)
    return
  }
  busy.value = true
  const outcome = await separate({ lot_id: qr.lotId, portion_numbers: [qr.portionNumber] })
  busy.value = false
  if ('error' in outcome) {
    const quantity = qr.quantityLabel ? ` · ${qr.quantityLabel}` : ''
    reads.value.unshift({ key: next++, ok: false, title: `Porção ${qr.portionNumber}${quantity}`, code: null, detail: outcome.error.message })
    return
  }
  const lot = outcome.result.lot
  const portion = lot?.portions.find((candidate) => candidate.number === qr.portionNumber)
  reads.value.unshift({
    key: next++,
    ok: true,
    title: lot?.item.name ?? 'Porção separada',
    code: lot?.code ?? null,
    detail: lot && portion ? `${portion.label} · ${formatQuantity(portion.quantity, lot.item.unit)} · vence ${shortDateTime(lot.expires_at)}` : '',
    lotId: lot?.id,
    portionId: portion?.id,
  })
  publish()
}

async function onUndo(read: Read): Promise<void> {
  if (!read.lotId || !read.portionId) return
  busy.value = true
  const outcome = await undo(read.lotId, read.portionId)
  busy.value = false
  if ('error' in outcome) {
    read.detail = outcome.error.message
    return
  }
  reads.value = reads.value.filter((candidate) => candidate.key !== read.key)
  publish()
}

const okCount = computed(() => reads.value.filter((read) => read.ok).length)
</script>

<template>
  <div class="flex flex-col gap-4">
    <BaseQrScanner :active="active" :paused="busy" @decode="onDecode" />

    <section aria-labelledby="qr-reads-title" class="flex flex-col gap-2">
      <div class="flex flex-wrap items-baseline justify-between gap-2">
        <h3 id="qr-reads-title" class="text-xs font-semibold tracking-wider text-text-body uppercase">Lidos agora</h3>
        <p class="text-xs text-text-muted">Cada leitura já separa a porção; "Desfazer" devolve</p>
      </div>
      <ul v-if="reads.length > 0" aria-live="polite" class="divide-y divide-divider overflow-hidden rounded-xl border border-border">
        <li
          v-for="read in reads"
          :key="read.key"
          data-part="qr-read"
          :class="['flex items-center gap-3 px-4 py-3', !read.ok && 'bg-danger-soft']"
        >
          <span
            :class="['flex size-7 shrink-0 items-center justify-center rounded-full', read.ok ? 'bg-success-soft text-success' : 'bg-surface text-danger']"
            aria-hidden="true"
          >
            <Check v-if="read.ok" class="size-4" />
            <CircleX v-else class="size-4" />
          </span>
          <div class="min-w-0 flex-1">
            <p :class="['text-sm font-semibold', read.ok ? 'text-text' : 'text-danger-text']">
              {{ read.title }} <span v-if="read.code" class="font-mono text-xs text-primary">{{ read.code }}</span>
            </p>
            <p :class="['text-xs', read.ok ? 'text-text-muted' : 'text-danger-text']">{{ read.detail }}</p>
          </div>
          <BaseButton v-if="read.ok" variant="ghost" size="sm" class="text-primary!" :disabled="busy" @click="onUndo(read)">Desfazer</BaseButton>
        </li>
      </ul>
      <p v-else class="rounded-xl border border-dashed border-border px-4 py-6 text-center text-sm text-text-muted">Nenhuma etiqueta lida ainda.</p>
    </section>

    <p class="text-xs text-text-muted">
      Sem câmera? Use "Digitar código". Porção já separada, usada ou com etiqueta substituída é recusada com o motivo.
      <span class="sr-only">{{ okCount }} porções separadas.</span>
    </p>
  </div>
</template>
