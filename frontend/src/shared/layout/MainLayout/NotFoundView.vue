<script setup lang="ts">
import { ArrowLeft, SearchX } from '@lucide/vue'
import { RouterLink } from 'vue-router'

import { BaseButton, BaseEmptyState } from '@/shared/components'

import { HOME_ROUTE_NAME } from './navigation'
</script>

<template>
  <!-- Unknown address inside the signed-in area, within the layout (NAV-01 D6) -->
  <BaseEmptyState
    as="h1"
    :icon="SearchX"
    title="Página não encontrada"
    description="O endereço acessado não existe ou foi alterado."
  >
    <template #actions>
      <RouterLink v-slot="{ navigate }" :to="{ name: HOME_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" :leading-icon="ArrowLeft" @click="navigate">Voltar ao Painel</BaseButton>
      </RouterLink>
    </template>
  </BaseEmptyState>
</template>
