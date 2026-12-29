<script setup lang="ts">
import { Ban, CircleCheck, Hourglass, Undo2, UserRound } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseButton } from '@/shared/components'

import type { Execution } from '../types'
import { formatDate, instantTime, isCardResponsible } from '../utils'

const { execution, isResponsible, isAdmin, userId, measure = false } = defineProps<{
  execution: Execution
  /** The user is the responsible of the count (who starts it). */
  isResponsible: boolean
  isAdmin: boolean
  userId?: string
  /** The measurement screen: the open count says nothing here, the card has its own notices (Stock-Count 56 §8.8). */
  measure?: boolean
}>()

const emit = defineEmits<{ assume: [] }>()

const banner = computed(() => {
  switch (execution.status) {
    case 'awaiting_validation':
      return {
        tone: 'neutral' as const,
        icon: Hourglass,
        text: 'Contagem finalizada. Aguardando a conferência e a validação do administrador. As medições não podem mais ser alteradas.',
      }
    case 'completed':
      // F15: a reversed count is still completed, but its write-off was undone
      if (execution.reversed_at) {
        return {
          tone: 'danger' as const,
          icon: Undo2,
          text: 'Contagem estornada. O estoque voltou ao que era antes da validação. As medições não podem mais ser alteradas.',
        }
      }
      return { tone: 'success' as const, icon: CircleCheck, text: 'Contagem concluída. As medições não podem mais ser alteradas.' }
    case 'cancelled': {
      const at = execution.cancelled_at
      const when = at ? ` em ${formatDate(at).slice(0, 5)} às ${instantTime(at)}` : ''
      const reason = execution.cancel_reason ? ` Motivo: "${execution.cancel_reason}"` : ''
      return {
        tone: 'danger' as const,
        icon: Ban,
        text: `Contagem cancelada por ${execution.cancelled_by_name ?? 'alguém'}${when}.${reason} As medições ficam guardadas.`,
      }
    }
    default:
      // With cards, whoever measures is the responsible of each card, not of the count (Stock-Count 56 §8.4)
      if (execution.groups.length > 0 && execution.status === 'in_progress') {
        if (measure || isAdmin || execution.groups.some((card) => isCardResponsible(card, userId))) return null
        return {
          tone: 'warning' as const,
          icon: UserRound,
          text: 'Nenhum cartão desta contagem está com você. Você acompanha o progresso; só o responsável de cada cartão mede.',
        }
      }
      if (isResponsible || (measure && execution.groups.length > 0)) return null
      return {
        tone: 'warning' as const,
        icon: UserRound,
        text: isAdmin
          ? `Você não é o responsável por esta contagem (${execution.responsible.name}). Assuma a contagem para medir.`
          : `Você não é o responsável por esta contagem (${execution.responsible.name}). Peça ao administrador para atribuí-la a você.`,
        assume: isAdmin,
      }
  }
})
</script>

<template>
  <BaseAlert v-if="banner" data-part="status-banner" :tone="banner.tone" :icon="banner.icon" live>
    {{ banner.text }}
    <template v-if="'assume' in banner && banner.assume" #actions>
      <BaseButton variant="secondary" size="sm" @click="emit('assume')">Assumir contagem</BaseButton>
    </template>
  </BaseAlert>
</template>
