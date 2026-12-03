<script setup lang="ts">
// "O que fiz" of a line of Minhas movimentações (B11; Inventory 34 §11.3).
import { CircleCheck, ScanLine, Tag, Trash2, TriangleAlert, Undo2 } from '@lucide/vue'
import type { Component } from 'vue'

import { BaseBadge } from '@/shared/components'

import { MY_MOVEMENT_KINDS } from '../constants'
import type { MyMovementKind } from '../types'

const { kind } = defineProps<{ kind: MyMovementKind }>()

const ICONS: Record<MyMovementKind, Component> = {
  label_use: ScanLine,
  label_return: Undo2,
  label_leftover: Tag,
  production: CircleCheck,
  declared_loss: TriangleAlert,
  discard: Trash2,
}
</script>

<template>
  <BaseBadge data-part="my-movement-badge" :data-kind="kind" :tone="MY_MOVEMENT_KINDS[kind].tone" :icon="ICONS[kind]">
    {{ MY_MOVEMENT_KINDS[kind].label }}
  </BaseBadge>
</template>
