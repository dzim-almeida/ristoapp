<script setup lang="ts">
import { Monitor, Moon, SlidersHorizontal, Sun } from '@lucide/vue'

import { BaseBadge, BaseCard, BaseOptionCard, BaseOptionCardGroup, BaseSectionHeader } from '@/shared/components'

// Light only until the dark theme exists (decision 25): Dark and System are "Em breve"
</script>

<template>
  <BaseCard>
    <div class="flex flex-col gap-5">
      <BaseSectionHeader
        id="theme-title"
        title="Tema da interface"
        description="Escolha a aparência do RistoApp. O tema escuro e o automático chegam em breve."
        :icon="SlidersHorizontal"
      />
      <BaseOptionCardGroup model-value="light" legend="Tema da interface" :columns="3">
        <BaseOptionCard value="light" title="Light" description="Claro" :icon="Sun" />
        <BaseOptionCard value="dark" title="Dark" description="Escuro" :icon="Moon" disabled>
          <template #badge><BaseBadge>Em breve</BaseBadge></template>
        </BaseOptionCard>
        <BaseOptionCard value="system" title="System" description="Segue o tema do dispositivo" :icon="Monitor" disabled>
          <template #badge><BaseBadge>Em breve</BaseBadge></template>
        </BaseOptionCard>
      </BaseOptionCardGroup>
    </div>
  </BaseCard>
</template>
