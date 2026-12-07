<script setup lang="ts">
// A used label (A06) and its return, and the return of a completed order's reading (A13;
// Inventory 32 §11.11).
import { CircleCheck, Tag, Undo2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseButton } from '@/shared/components'

import { canLabelLeftoverUse, canReturnUse, dayAndTime, portionShort, refusalText, useMoment } from '../label-reading'
import type { LabelInfo, LabelUse, LotRef } from '../types'
import { formatQuantity } from '../utils'

const props = withDefaults(
  defineProps<{
    /** The question (A06): the label and its reading. */
    info?: LabelInfo | null
    use: LabelUse
    /** Set after a return that moved a completed order's reading (A13). */
    correctedLot?: LotRef | null
    disabled?: boolean
    /** The shared device (Operational 10 §11.4): "Incluir a devolução", and the leftover of the reading. */
    device?: boolean
  }>(),
  { info: null, correctedLot: null, disabled: false, device: false },
)

const emit = defineEmits<{ giveBack: [use: LabelUse]; back: []; correct: []; leftover: [use: LabelUse] }>()

const refusal = computed(() =>
  canReturnUse(props.use)
    ? null
    : refusalText('LABEL_RETURN_NOT_ALLOWED', {
        returns: props.use.returns,
        lotStatus: props.info?.lot_status,
        device: props.device,
      }),
)
const itemName = computed(() => props.info?.item.name ?? props.use.lot.item_name)
</script>

<template>
  <!-- A13: the reading went back, and it was in a completed order -->
  <div v-if="correctedLot" data-part="returned-panel" class="flex flex-col gap-4">
    <p class="flex items-center gap-2 font-semibold text-text">
      <CircleCheck class="size-5 text-success" aria-hidden="true" />
      {{ portionShort(use.portion_label) }} devolvida ao estoque
    </p>
    <p class="text-sm text-text-body">
      Ela estava na {{ use.reference?.code }} ({{ correctedLot.item_name }}), já concluída. O custo e a validade impressa do lote novo não
      mudam; a produção fica marcada como "origem corrigida".
    </p>
    <BaseAlert tone="warning">Leia agora a etiqueta que foi usada de verdade, para ligar à correção.</BaseAlert>
    <div class="flex flex-wrap justify-end gap-3">
      <BaseButton variant="secondary" @click="emit('back')">Agora não</BaseButton>
      <BaseButton @click="emit('correct')">Ler a etiqueta certa</BaseButton>
    </div>
  </div>

  <div v-else data-part="return-panel" class="flex flex-col gap-4">
    <template v-if="refusal">
      <BaseAlert tone="danger" :title="refusal.title ?? undefined">{{ refusal.text }}</BaseAlert>
      <BaseButton variant="ghost" class="self-start" @click="emit('back')">Voltar à leitura</BaseButton>
    </template>
    <template v-else>
      <div class="flex items-start gap-3">
        <span class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-amber-soft text-amber">
          <Undo2 class="size-5" aria-hidden="true" />
        </span>
        <div class="flex flex-col gap-1">
          <p class="font-semibold text-text">
            {{ use.portion_label }} de {{ itemName }}. Lida por {{ use.actor_name }} {{ useMoment(use.used_at) }}. Devolver ao estoque?
          </p>
          <p class="text-sm text-text-body">
            Lote {{ use.lot.code }} · {{ formatQuantity(use.quantity, use.unit) }} · vence {{ dayAndTime(use.lot.expires_at) }}. Ficam
            registrados os dois nomes: quem leu e quem devolve.
          </p>
        </div>
      </div>
      <div class="flex flex-wrap justify-end gap-3">
        <BaseButton variant="secondary" :disabled="disabled" @click="emit('back')">Não devolver</BaseButton>
        <BaseButton v-if="device && canLabelLeftoverUse(use)" variant="secondary" :leading-icon="Tag" :disabled="disabled" @click="emit('leftover', use)">
          Etiquetar sobra
        </BaseButton>
        <BaseButton :leading-icon="Undo2" :disabled="disabled" @click="emit('giveBack', use)">
          {{ device ? 'Incluir a devolução' : 'Devolver ao estoque' }}
        </BaseButton>
      </div>
    </template>
  </div>
</template>
