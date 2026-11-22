<script setup lang="ts">
import { CalendarClock } from '@lucide/vue'
import { ref, watch } from 'vue'

import { BaseAlert, BaseBadge, BaseButton, BaseDialog, BaseOptionCard, BaseOptionCardGroup } from '@/shared/components'

import { RHYTHM_OPTIONS } from '../constants'
import type { Rhythm } from '../types'

const {
  rhythm,
  saving = false,
  error = null,
} = defineProps<{
  /** The saved rhythm: the chosen one when the dialog opens. */
  rhythm: Rhythm
  saving?: boolean
  /** Message of a failed save: the dialog stays open (Sales 10 §10). */
  error?: string | null
}>()

const open = defineModel<boolean>('open', { required: true })
// The page saves through its composable and closes on success (frontend rule §2)
const emit = defineEmits<{ save: [rhythm: Rhythm] }>()

const choice = ref<Rhythm>(rhythm)
watch(open, (isOpen) => {
  if (isOpen) choice.value = rhythm
})
</script>

<template>
  <BaseDialog v-model:open="open" title="Ritmo de lançamento" :icon="CalendarClock" icon-tone="brand" size="md" :dismissible="!saving">
    <div class="flex flex-col gap-5">
      <p class="text-sm text-text-body">
        Com que frequência você lança as vendas? O sistema só avisa quando passar do ritmo. Você pode lançar quando quiser.
      </p>
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
      <BaseOptionCardGroup
        :model-value="choice"
        legend="Ritmo de lançamento"
        :columns="1"
        @update:model-value="choice = ($event ?? choice) as Rhythm"
      >
        <BaseOptionCard
          v-for="option in RHYTHM_OPTIONS"
          :key="option.value"
          :value="option.value"
          :title="option.label"
          :description="option.description"
          :tone="option.cardTone"
        >
          <template #badge>
            <!-- The risk color on every option, so they compare at a glance (user review 2026-11-20) -->
            <BaseBadge :tone="option.badgeTone" shape="pill" size="sm" uppercase dot>
              Avisa depois de {{ option.warnAfterDays }} dias
            </BaseBadge>
          </template>
        </BaseOptionCard>
      </BaseOptionCardGroup>
    </div>

    <template #footer>
      <BaseButton variant="secondary" :disabled="saving" @click="open = false">Cancelar</BaseButton>
      <BaseButton :disabled="choice === rhythm" :loading="saving" @click="emit('save', choice)">Salvar ritmo</BaseButton>
    </template>
  </BaseDialog>
</template>
