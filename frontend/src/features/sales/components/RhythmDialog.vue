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
  <BaseDialog v-model:open="open" title="Frequência de lançamento" :icon="CalendarClock" icon-tone="neutral" size="md" :dismissible="!saving">
    <div class="flex flex-col gap-5">
      <p class="text-sm text-text-body">
        De quanto em quanto tempo você lança as vendas? O sistema avisa quando passar disso. Você pode lançar quando quiser.
      </p>
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
      <BaseOptionCardGroup
        :model-value="choice"
        legend="Frequência de lançamento"
        :columns="1"
        @update:model-value="choice = ($event ?? choice) as Rhythm"
      >
        <BaseOptionCard
          v-for="option in RHYTHM_OPTIONS"
          :key="option.value"
          :value="option.value"
          :title="option.label"
          :description="option.description"
        >
          <template #badge>
            <!-- Neutral: the frequency is a choice, not a risk (decision 257) -->
            <BaseBadge tone="neutral" shape="pill" size="sm" uppercase dot>
              Avisa depois de {{ option.warnAfterDays }} dias
            </BaseBadge>
          </template>
        </BaseOptionCard>
      </BaseOptionCardGroup>
    </div>

    <template #footer>
      <BaseButton variant="secondary" :disabled="saving" @click="open = false">Cancelar</BaseButton>
      <BaseButton :disabled="choice === rhythm" :loading="saving" @click="emit('save', choice)">Salvar</BaseButton>
    </template>
  </BaseDialog>
</template>
