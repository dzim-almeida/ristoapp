<script setup lang="ts">
import ThemeOptions from '../components/ThemeOptions.vue'
import { usePreferences } from '../composables/usePreferences'

// Aparência (Settings 05 §4.1): the saved preference is read, but only Light exists (decision 25)
usePreferences()
</script>

<template>
  <ThemeOptions />
</template>
