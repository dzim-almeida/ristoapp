<script setup lang="ts">
import { computed } from 'vue'

/** A sentence whose amounts ("R$ 12.047,06") and codes ("REC-014", "VD-2026-006") never break in two lines. */
const { text } = defineProps<{ text: string }>()

const WHOLE = /(R\$ [\d.]+(?:,\d+)?|[A-Z]{2,}(?:-\d+)+)/
// split with a group: the pieces found are the odd ones
const parts = computed(() => text.split(WHOLE))
</script>

<template>
  <span
    ><template v-for="(part, index) in parts" :key="index"
      ><span v-if="index % 2" class="whitespace-nowrap">{{ part }}</span
      ><template v-else>{{ part }}</template></template
    ></span
  >
</template>
