<script setup lang="ts">
import { Info } from '@lucide/vue'
import { useRouter } from 'vue-router'

import { BaseAlert, BaseButton } from '@/shared/components'

import { EXECUTION_ROUTE_NAME } from '../constants'
import type { Execution } from '../types'

defineProps<{ correctedBy: NonNullable<Execution['corrected_by']> }>()
const router = useRouter()
</script>

<template>
  <BaseAlert data-part="corrected-notice" tone="neutral" :icon="Info">
    Esta contagem foi corrigida por {{ correctedBy.code }}. O resultado original continua aqui, sem alteração.
    <template #actions>
      <BaseButton variant="secondary" size="sm" @click="router.push({ name: EXECUTION_ROUTE_NAME, params: { executionId: correctedBy.id } })">
        Ver {{ correctedBy.code }}
      </BaseButton>
    </template>
  </BaseAlert>
</template>
