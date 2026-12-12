<script setup lang="ts">
// The banner of the last complete count (Inventory 32 §11.2, I01), in place of the sales reminder:
// only past a week or with no complete count at all (D3).
import { Clock } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseAlert, BaseButton } from '@/shared/components'

import { useCountOverview } from '../composables/useCountOverview'
import { COUNT_OVERVIEW_ROUTE_NAME, COUNTED_AGO_WARNING_DAYS } from '../constants'
import { countedAgoTone, localDaysSince } from '../utils'

const { now } = defineProps<{ now?: Date }>()

const { lastCompleteCountAt } = useCountOverview()

const banner = computed<{ tone: 'warning' | 'danger'; title: string } | null>(() => {
  const at = lastCompleteCountAt.value
  if (at === undefined) return null
  if (at === null) return { tone: 'warning', title: 'Nenhuma contagem completa ainda' }
  const days = localDaysSince(at, now)
  if (days <= COUNTED_AGO_WARNING_DAYS) return null
  return { tone: countedAgoTone(days) === 'danger' ? 'danger' : 'warning', title: `Última contagem completa há ${days} dias` }
})
</script>

<template>
  <!-- The clock of I01 when the count is old; with no count at all, the tone's own icon -->
  <BaseAlert
    v-if="banner"
    data-part="last-count-banner"
    :data-tone="banner.tone"
    :tone="banner.tone"
    :title="banner.title"
    :icon="lastCompleteCountAt ? Clock : undefined"
  >
    O comprado só baixa na contagem: até a próxima, o saldo dele é o da última contagem mais as compras.
    <template #actions>
      <RouterLink v-slot="{ navigate }" :to="{ name: COUNT_OVERVIEW_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" @click="navigate">Ver contagens</BaseButton>
      </RouterLink>
    </template>
  </BaseAlert>
</template>
