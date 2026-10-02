<script setup lang="ts">
import { TooltipProvider } from 'reka-ui'
</script>

<template>
  <!-- One provider for the whole layout: after the first tooltip, the next ones
       (collapsed sidebar items) show without waiting (UI-03 §10.4) -->
  <TooltipProvider :delay-duration="300" :skip-delay-duration="300">
    <slot />
  </TooltipProvider>
</template>
