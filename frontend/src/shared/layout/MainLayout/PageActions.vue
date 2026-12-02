<script setup lang="ts">
import { computed, inject } from 'vue'

import { PAGE_ACTIONS_TARGET } from './navigation'

// Actions of a page (e.g. "Adicionar Membro"): next to the title the layout draws, or in place
// when no layout gives a place for them (NAV-03 revision 2)
const target = inject(PAGE_ACTIONS_TARGET, null)
const selector = computed(() => target?.value ?? null)
</script>

<template>
  <Teleport defer :to="selector ?? 'body'" :disabled="!selector">
    <slot />
  </Teleport>
</template>
