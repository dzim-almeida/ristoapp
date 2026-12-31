<script setup lang="ts">
import { RouterLink, type RouteLocationRaw } from 'vue-router'

import type { ItemKind } from '../types'

const { name, kind, active, missingCost = false, to = null, newTab = false } = defineProps<{
  name: string
  kind: ItemKind
  active: boolean
  missingCost?: boolean
  /** Its recipe or its stock item; null for who may not open it, or while it is unknown. */
  to?: RouteLocationRaw | null
  /** In the form: the same tab would ask to discard what is typed (Tech-spec 37 D2). */
  newTab?: boolean
}>()
</script>

<template>
  <div data-part="composition-name" class="flex min-w-40 flex-col gap-0.5">
    <RouterLink
      v-if="to"
      :to="to"
      :target="newTab ? '_blank' : undefined"
      :rel="newTab ? 'noopener' : undefined"
      class="w-fit rounded text-sm font-medium text-text hover:text-primary hover:underline focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      {{ name }}<span v-if="newTab" class="sr-only"> (abre em nova aba)</span>
    </RouterLink>
    <span v-else class="text-sm font-medium text-text">{{ name }}</span>
    <!-- The detail line of the Figma ("(Shimeji/Paris)") carries the kind and the warnings (D7) -->
    <p v-if="kind === 'semi_prepared' || !active || missingCost" data-part="line-detail" class="flex flex-wrap gap-x-2 text-2xs">
      <span v-if="kind === 'semi_prepared'" class="text-text-muted">Preparo</span>
      <span v-if="!active" class="font-semibold text-danger">Insumo inativo</span>
      <span v-if="missingCost" class="font-semibold text-amber">Sem custo registrado</span>
    </p>
  </div>
</template>
