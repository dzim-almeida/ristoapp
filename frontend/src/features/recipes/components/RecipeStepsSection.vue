<script setup lang="ts">
import { ArrowDown, ArrowUp, ListOrdered, Plus, SlidersHorizontal, X } from '@lucide/vue'
import { nextTick, ref, useTemplateRef } from 'vue'

import { BaseAlert, BaseButton, BaseIconButton, BaseSectionHeader, BaseTextarea } from '@/shared/components'

import { RECIPE_LIMITS } from '../schemas/recipe-form.schema'
import PrepTimeInput from './PrepTimeInput.vue'

const { readonly = false, error, prepTimeError } = defineProps<{
  /** The cook reads only. */
  readonly?: boolean
  /** Message of the steps (API). */
  error?: string
  prepTimeError?: string
}>()

const steps = defineModel<string[]>('steps', { required: true })
const prepTime = defineModel<{ hours: string; minutes: string }>('prepTime', { required: true })
const emit = defineEmits<{ prepTimeBlur: [] }>()

const organizing = ref(false)
const list = useTemplateRef<HTMLElement>('list')

const FIRST_PLACEHOLDER =
  'Ex: Em uma panela de fundo grosso, aqueça o azeite e refogue a cebola até ficar translúcida. Adicione o arroz e sele os grãos...'
const placeholder = (index: number) => (index === 0 ? FIRST_PLACEHOLDER : `Descreva o passo ${index + 1}...`)

function setStep(index: number, text: string): void {
  steps.value = steps.value.map((step, position) => (position === index ? text : step))
}

async function add(): Promise<void> {
  steps.value = [...steps.value, '']
  await nextTick()
  list.value?.querySelector<HTMLTextAreaElement>(`[name="steps[${steps.value.length - 1}]"]`)?.focus()
}

function remove(index: number): void {
  const next = steps.value.filter((_, position) => position !== index)
  // There is always a step to write in (D6)
  steps.value = next.length > 0 ? next : ['']
}

function move(index: number, offset: -1 | 1): void {
  const target = index + offset
  if (target < 0 || target >= steps.value.length) return
  const next = [...steps.value]
  ;[next[index], next[target]] = [next[target]!, next[index]!]
  steps.value = next
}
</script>

<template>
  <section class="flex flex-col gap-5" aria-labelledby="recipe-steps-title" data-field="steps">
    <!-- Phone: the title takes its own line and the preparation time wraps under it, so the title is not squeezed
         into a narrow column (audit ISSUE-006). From 640 px the time stays on the right, as the Figma -->
    <BaseSectionHeader
      id="recipe-steps-title"
      class="flex-wrap [&>div:nth-child(2)]:basis-full sm:[&>div:nth-child(2)]:basis-0"
      title="Modo de Preparo (opcional)"
      description="Instruções detalhadas para a execução padronizada da receita."
      :icon="ListOrdered"
    >
      <template #aside>
        <div class="flex flex-col items-end gap-1" data-field="prepTime">
          <PrepTimeInput v-model="prepTime" :readonly="readonly" :invalid="Boolean(prepTimeError)" @blur="emit('prepTimeBlur')" />
          <p v-if="prepTimeError" data-part="error" class="text-xs text-danger">{{ prepTimeError }}</p>
        </div>
      </template>
    </BaseSectionHeader>

    <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>

    <ol ref="list" class="flex flex-col gap-3">
      <li
        v-for="(step, index) in steps"
        :key="index"
        data-part="step"
        class="flex flex-col gap-2 rounded-lg border border-border bg-surface p-4"
      >
        <div class="flex items-center justify-between gap-2">
          <p class="text-xs font-bold tracking-wide text-primary uppercase">Passo {{ index + 1 }}</p>
          <div v-if="!readonly" class="flex items-center gap-1">
            <template v-if="organizing">
              <BaseIconButton :icon="ArrowUp" :label="`Mover passo ${index + 1} para cima`" :disabled="index === 0" @click="move(index, -1)" />
              <BaseIconButton
                :icon="ArrowDown"
                :label="`Mover passo ${index + 1} para baixo`"
                :disabled="index === steps.length - 1"
                @click="move(index, 1)"
              />
            </template>
            <BaseIconButton v-else :icon="X" :label="`Remover passo ${index + 1}`" @click="remove(index)" />
          </div>
        </div>
        <BaseTextarea
          :model-value="step"
          :name="`steps[${index}]`"
          :aria-label="`Passo ${index + 1}`"
          :placeholder="placeholder(index)"
          :maxlength="RECIPE_LIMITS.stepMax"
          :readonly="readonly || organizing"
          @update:model-value="(value) => setStep(index, value ?? '')"
        />
      </li>
    </ol>

    <div v-if="!readonly" class="flex flex-col gap-3 sm:flex-row">
      <!-- Buttons, not dragging: keyboard and screen readers, no new dependency (D5) -->
      <BaseButton
        variant="secondary"
        :leading-icon="Plus"
        class="flex-1 border-dashed uppercase"
        :disabled="organizing || steps.length >= RECIPE_LIMITS.stepsMax"
        @click="add"
      >
        Adicionar próximo passo
      </BaseButton>
      <BaseButton
        variant="secondary"
        :leading-icon="SlidersHorizontal"
        class="uppercase"
        :aria-pressed="organizing"
        :disabled="steps.length < 2 && !organizing"
        @click="organizing = !organizing"
      >
        {{ organizing ? 'Concluir' : 'Organizar passos' }}
      </BaseButton>
    </div>
  </section>
</template>
