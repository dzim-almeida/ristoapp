<script setup lang="ts">
import { Info } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseAlert, BaseButton } from '@/shared/components'

import { useRouteTarget } from '../composables/useRouteTarget'
import type { Cmv, SelectedPeriod } from '../types'
import { periodAlerts } from '../utils'

const { selected, sales } = defineProps<{
  selected: SelectedPeriod
  /** undefined while they load. */
  sales: Cmv['sales'] | undefined
}>()

const target = useRouteTarget()
const alerts = computed(() =>
  periodAlerts(selected, sales).map(({ action, ...alert }) => {
    if (!action) return { ...alert, action: null }
    const { label, name, ...location } = action
    const to = target(name, location)
    return { ...alert, action: to && { label, to } }
  }),
)
</script>

<template>
  <BaseAlert v-for="{ key, tone, title, lines, action } in alerts" :key="key" data-part="alert" :tone="tone" :icon="tone === 'neutral' ? Info : undefined" :title="title">
    <p v-for="line in lines" :key="line">{{ line }}</p>
    <template v-if="action" #actions>
      <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
      <RouterLink v-slot="{ navigate }" :to="action.to" custom>
        <BaseButton variant="secondary" @click="navigate">{{ action.label }}</BaseButton>
      </RouterLink>
    </template>
  </BaseAlert>
</template>
