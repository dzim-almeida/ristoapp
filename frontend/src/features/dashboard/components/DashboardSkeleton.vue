<script setup lang="ts">
// Skeleton of the whole page, at the first load only (Dashboard 07 §7.4, frame S4)
import { BaseSkeleton } from '@/shared/components'
</script>

<template>
  <div class="flex flex-col gap-6" aria-busy="true" aria-label="Carregando o painel">
    <div class="flex flex-col gap-3">
      <BaseSkeleton shape="line" width="w-80" height="h-8" />
      <BaseSkeleton shape="line" width="w-96" />
    </div>
    <BaseSkeleton shape="block" height="h-12" />
    <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <BaseSkeleton v-for="card in 4" :key="card" shape="block" height="h-32" />
    </div>
    <BaseSkeleton shape="block" height="h-72" />
    <BaseSkeleton shape="block" height="h-64" />
    <BaseSkeleton shape="block" height="h-64" />
  </div>
</template>
