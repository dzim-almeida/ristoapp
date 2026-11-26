<script setup lang="ts">
import { CircleAlert } from '@lucide/vue'
import { useRouter } from 'vue-router'

import { BaseAlert, BaseButton } from '@/shared/components'

import { MOVEMENTS_ROUTE_NAME } from '../constants'

const { total, decided } = defineProps<{ total: number; decided: number }>()
const emit = defineEmits<{ review: [] }>()

const router = useRouter()
const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`
</script>

<template>
  <BaseAlert
    v-if="total > 0"
    data-part="moved-notice"
    :tone="decided < total ? 'danger' : 'success'"
    :icon="CircleAlert"
    :title="`${plural(total, 'item teve', 'itens tiveram')} movimento durante a contagem`"
  >
    {{ decided < total ? `Revise cada um: aceite ou peça recontagem. Falta decidir ${total - decided} de ${total}.` : 'Todos os itens movimentados foram revisados.' }}
    <template #actions>
      <BaseButton v-if="router.hasRoute(MOVEMENTS_ROUTE_NAME)" variant="secondary" size="sm" @click="router.push({ name: MOVEMENTS_ROUTE_NAME })">
        Ver movimentações
      </BaseButton>
      <BaseButton size="sm" @click="emit('review')">Revisar itens</BaseButton>
    </template>
  </BaseAlert>
</template>
