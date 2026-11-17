<script setup lang="ts">
import { Ban } from '@lucide/vue'

import DeviceScreen from '../components/DeviceScreen.vue'
</script>

<template>
  <!-- No action on purpose: only the admin brings the device back, with a new code (decision 54) -->
  <DeviceScreen title="Dispositivo desativado" :icon="Ban" tone="neutral">
    <p class="text-center text-sm text-text-body">
      Este aparelho não pode mais ser usado no Modo Operacional. Peça ao administrador para gerar um novo código para
      este aparelho.
    </p>
  </DeviceScreen>
</template>
