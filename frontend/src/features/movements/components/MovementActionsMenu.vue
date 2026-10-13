<script setup lang="ts">
import { EllipsisVertical, Eye } from '@lucide/vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import type { Movement } from '../types'

const { movement } = defineProps<{ movement: Movement }>()

// The menu only asks: the page opens the panel (frontend rule §2)
const emit = defineEmits<{ details: [movement: Movement] }>()
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações para ${movement.code}`" />
    </template>

    <BaseDropdownMenuItem :icon="Eye" @select="emit('details', movement)">Ver detalhes</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
