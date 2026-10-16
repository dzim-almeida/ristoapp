<script setup lang="ts">
import { EllipsisVertical, Eye, RefreshCcw } from '@lucide/vue'
import { computed } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import type { Movement } from '../types'

const { movement } = defineProps<{ movement: Movement }>()

// The menu only asks: the page opens the panel or the dialog (frontend rule §2)
const emit = defineEmits<{ details: [movement: Movement]; reverse: [movement: Movement] }>()

// Only admins reverse, and only a reversible line (decisions 8 and 11; the API checks again)
const auth = useAuthStore()
const canReverse = computed(() => auth.hasRole('admin') && movement.is_reversible)
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações para ${movement.code}`" />
    </template>

    <BaseDropdownMenuItem :icon="Eye" @select="emit('details', movement)">Ver detalhes</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="canReverse" :icon="RefreshCcw" @select="emit('reverse', movement)">Estornar</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
