<script setup lang="ts">
import { ArrowLeft } from '@lucide/vue'
import { computed, nextTick, ref, useTemplateRef } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseActionBar, BaseAlert, BaseButton, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import UnitChangeForm from '../components/UnitChangeForm.vue'
import UnitChangeReview from '../components/UnitChangeReview.vue'
import { useItem } from '../composables/useItem'
import { useUnitChange, type UnitChangeProblem } from '../composables/useUnitChange'
import { UNIT_LABELS } from '../constants'
import { INVENTORY_OVERVIEW_ROUTE_NAME, ITEM_DETAIL_ROUTE_NAME } from '../route'

const { itemId } = defineProps<{ itemId: string }>()

const router = useRouter()
const { query, item, notFound, loadError } = useItem(computed(() => itemId))
const change = useUnitChange(item)
const { values, corrections, hasStock, typedError, preview, problem, isPreviewing, isConfirming } = change

/** The two screens share the page: a reload goes back to the first one (§5). */
const reviewing = ref(false)
const password = ref('')
const passwordError = ref<string>()
/** What a confirmation answered, above either screen. */
const alert = ref<UnitChangeProblem | null>(null)
const review = useTemplateRef<InstanceType<typeof UnitChangeReview>>('review')
const title = useTemplateRef<HTMLElement>('title')

const canReview = computed(() => !isPreviewing.value && Boolean(preview.value?.review_token))
/** The item is the older one: nothing to do here but going to the one that took its place. */
const replacement = computed(() => {
  const current = item.value?.replaced_by
  if (current) return { itemId: current.id, message: `Este insumo foi substituído por ${current.name} (${UNIT_LABELS[current.unit]}) e fica só para consulta.` }
  const said = alert.value?.itemId ? alert.value : problem.value?.itemId ? problem.value : null
  return said ? { itemId: said.itemId!, message: said.message } : null
})

async function show(screen: 'fields' | 'review'): Promise<void> {
  reviewing.value = screen === 'review'
  await nextTick()
  window.scrollTo({ top: 0 })
  title.value?.focus({ preventScroll: true })
}

function goToReview(): void {
  if (!canReview.value) return
  alert.value = null
  void show('review')
}

function goBack(): void {
  alert.value = null
  passwordError.value = undefined
  void show('fields')
}

function onPassword(typed: string): void {
  password.value = typed
  passwordError.value = undefined
}

async function confirm(): Promise<void> {
  const name = item.value?.name
  alert.value = null
  passwordError.value = undefined
  const outcome = await change.confirm(password.value)
  switch (outcome.kind) {
    case 'done':
      password.value = ''
      await router.push({
        name: ITEM_DETAIL_ROUTE_NAME,
        params: { itemId: outcome.item.id },
        state: { inventoryNotice: `Unidade de ${name} trocada para ${UNIT_LABELS[outcome.item.unit]}.` },
      })
      return
    case 'password':
      password.value = ''
      passwordError.value = outcome.message
      await review.value?.focusPassword()
      return
    case 'zero':
      alert.value = { message: outcome.message }
      await review.value?.focusRecipe()
      return
    case 'review':
      alert.value = { message: outcome.message }
      return
    case 'fields':
      if (outcome.message) alert.value = { message: outcome.message }
      await show('fields')
      return
    case 'failed':
      alert.value = outcome.problem
  }
}
</script>

<template>
  <section aria-labelledby="unit-change-title" class="mx-auto flex max-w-5xl flex-col gap-6">
    <div>
      <RouterLink v-slot="{ navigate }" :to="{ name: ITEM_DETAIL_ROUTE_NAME, params: { itemId } }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para o insumo</BaseButton>
      </RouterLink>
    </div>

    <BaseEmptyState v-if="notFound" id="unit-change-title" title="Insumo não encontrado" description="Ele pode ter sido excluído." as="h1">
      <template #actions>
        <RouterLink v-slot="{ navigate }" :to="{ name: INVENTORY_OVERVIEW_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" @click="navigate">Voltar para Estoque</BaseButton>
        </RouterLink>
      </template>
    </BaseEmptyState>

    <BaseEmptyState v-else-if="loadError && !item" id="unit-change-title" title="Não foi possível carregar o insumo" :description="loadError" as="h1">
      <template #actions>
        <BaseButton variant="secondary" @click="query.refetch()">Tentar novamente</BaseButton>
      </template>
    </BaseEmptyState>

    <div v-else-if="!item" class="flex flex-col gap-4" aria-busy="true">
      <h1 id="unit-change-title" class="sr-only">Carregando insumo</h1>
      <BaseSkeleton width="w-64" height="h-8" />
      <BaseSkeleton width="w-full" height="h-40" />
    </div>

    <template v-else>
      <header class="flex flex-col gap-1">
        <h1 id="unit-change-title" ref="title" tabindex="-1" class="text-2xl font-bold tracking-tight text-text focus:outline-none">
          {{ reviewing && preview && !replacement ? 'Confira antes de trocar' : 'Trocar unidade de medida' }}
        </h1>
        <p class="text-sm text-text-muted">{{ item.name }} · hoje em {{ UNIT_LABELS[item.unit] }}</p>
      </header>

      <BaseAlert v-if="replacement" data-part="replaced" tone="danger" live>
        {{ replacement.message }}
        <template #actions>
          <RouterLink v-slot="{ navigate }" :to="{ name: ITEM_DETAIL_ROUTE_NAME, params: { itemId: replacement.itemId } }" custom>
            <BaseButton variant="secondary" size="sm" @click="navigate">Abrir insumo novo</BaseButton>
          </RouterLink>
        </template>
      </BaseAlert>

      <template v-else>
        <BaseAlert v-if="alert" data-part="alert" tone="danger" live>{{ alert.message }}</BaseAlert>

        <UnitChangeReview
          v-if="reviewing && preview"
          ref="review"
          v-model:corrections="corrections"
          :password="password"
          :preview="preview"
          :password-error="passwordError"
          :busy="isConfirming || isPreviewing"
          @update:password="onPassword"
          @back="goBack"
          @confirm="confirm"
        />
        <!-- Enter in the quantity goes forward, as the button -->
        <form v-else class="flex flex-col gap-6" novalidate aria-labelledby="unit-change-title" @submit.prevent="goToReview">
          <UnitChangeForm
            v-model="values"
            :item="item"
            :has-stock="hasStock"
            :typed-error="typedError"
            :preview="preview"
            :problem="problem"
            :loading="isPreviewing"
            @retry="change.retryPreview"
          />
          <BaseActionBar label="Ações da troca">
            <template #start>
              <RouterLink v-slot="{ navigate }" :to="{ name: ITEM_DETAIL_ROUTE_NAME, params: { itemId } }" custom>
                <BaseButton variant="secondary" @click="navigate">Cancelar</BaseButton>
              </RouterLink>
            </template>
            <template #end>
              <BaseButton type="submit" :disabled="!canReview">
                {{ preview && preview.recipes.length === 0 ? 'Conferir troca' : 'Conferir fichas' }}
              </BaseButton>
            </template>
          </BaseActionBar>
        </form>
      </template>
    </template>
  </section>
</template>
