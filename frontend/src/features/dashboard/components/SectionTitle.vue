<script setup lang="ts">
// The title of a section of the page, 14 px over its cards
defineProps<{ title: string; description: string }>()
</script>

<template>
  <header class="flex flex-col gap-0.5">
    <h2 class="font-heading text-xl leading-6.5 font-bold text-text">{{ title }}</h2>
    <p class="text-caption leading-4.5 text-text-muted">{{ description }}</p>
  </header>
</template>
