<script setup lang="ts">
import { Warehouse } from '@lucide/vue'
import { RouterLink } from 'vue-router'

import { BaseAlert } from '@/shared/components'

import { CONTROL_UNIT_LABELS, INVENTORY_ITEM_ROUTE_NAME } from '../constants'
import type { ControlUnit } from '../types'

const { itemId, name, controlUnit, showLink } = defineProps<{
  /** The semi-prepared item of the sub-recipe. */
  itemId: string
  name: string
  controlUnit: ControlUnit
  /** Only who edits opens the stock: the cook has no Estoque (Inventory 34, count decision 137). */
  showLink: boolean
}>()
</script>

<template>
  <!-- In place of the stock card on the edition: the stock lives in the inventory (D1) -->
  <BaseAlert :icon="Warehouse" data-part="semi-prepared-link">
    <div class="flex flex-col gap-1">
      <p>
        Esta sub-receita é o insumo <strong class="font-semibold text-text">{{ name }}</strong> do estoque. Saldo, mínimo e
        máximo são geridos lá.
      </p>
      <p data-part="control-unit">Unidade de controle: {{ CONTROL_UNIT_LABELS[controlUnit] }}</p>
      <RouterLink
        v-if="showLink"
        :to="{ name: INVENTORY_ITEM_ROUTE_NAME, params: { itemId } }"
        class="self-start font-semibold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
      >
        Ver insumo no estoque
      </RouterLink>
    </div>
  </BaseAlert>
</template>
