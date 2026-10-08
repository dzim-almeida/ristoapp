<script setup lang="ts">
import { ArrowLeft, ArrowLeftRight } from '@lucide/vue'
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseAlert, BaseButton, BaseCard, BaseEmptyState, BaseField, BaseSelect, BaseSkeleton } from '@/shared/components'

import ItemPackagesSection from '../components/ItemPackagesSection.vue'
import ItemStockSection from '../components/ItemStockSection.vue'
import { useBaseUnitChange } from '../composables/useBaseUnitChange'
import { useItem } from '../composables/useItem'
import { fieldMessage, useItemForm, type ItemFieldErrors } from '../composables/useItemForm'
import { BASE_UNIT_LABELS, ITEM_FORM_FIELD_ORDER, UNIT_OPTIONS, UNIT_TO_BASE } from '../constants'
import { INVENTORY_OVERVIEW_ROUTE_NAME, ITEM_DETAIL_ROUTE_NAME } from '../route'
import { baseUnitChangeSchema } from '../schemas/base-unit-change.schema'
import { itemFormDefaults, sameQuantity } from '../schemas/item-form.schema'
import type { ItemFormValues } from '../types'
import { formatQuantity } from '../utils'

const { itemId } = defineProps<{ itemId: string }>()

const router = useRouter()
const id = computed(() => itemId)
const { query, item, notFound, loadError } = useItem(id)
const { submit, isPending } = useBaseUnitChange()

const formElement = useTemplateRef<HTMLFormElement>('formElement')
const alert = ref<string | null>(null)
/** The API said the item can no longer change its base (§9.7). */
const blockedByApi = ref<string | null>(null)
const serverErrors = ref<ItemFieldErrors>({})

// Same texts as the API, so loading and saving explain it the same way
const blocked = computed(() => {
  if (blockedByApi.value) return blockedByApi.value
  const current = item.value
  if (!current) return null
  if (!current.is_newly_created) return 'Este insumo já tem movimentações. Ele só pode ser inativado.'
  if (!current.is_active) return 'Este insumo está inativo. Reative-o antes de continuar.'
  return null
})

const form = useItemForm({
  schema: baseUnitChangeSchema(() => item.value?.base_unit ?? null),
  defaultValues: itemFormDefaults(),
  onSubmit: async (values) => {
    if (isPending.value || blocked.value || !item.value) return
    alert.value = null
    serverErrors.value = {}
    const current = item.value
    const result = await submit(current.id, values)
    if (!result) return
    if ('item' in result) {
      await router.push({
        name: ITEM_DETAIL_ROUTE_NAME,
        params: { itemId: current.id },
        state: { inventoryNotice: `Unidade base de ${current.name} trocada para ${BASE_UNIT_LABELS[result.item.base_unit]}.` },
      })
      return
    }
    if ('blocked' in result) {
      blockedByApi.value = result.blocked
      window.scrollTo({ top: 0 })
      return
    }
    alert.value = result.feedback.alert
    serverErrors.value = result.feedback.fields
    if (result.feedback.focus) await focusField(result.feedback.focus)
  },
  onSubmitInvalid: () => void focusFirstError(),
})

const submissionAttempts = form.useStore((state) => state.submissionAttempts)
const submitted = computed(() => submissionAttempts.value > 0)
const unit = form.useStore((state) => state.values.unit)

/** Only the other quantities: the same one is an edition of the item (Inventory 04 §4.5). */
const otherUnits = computed(() =>
  item.value ? UNIT_OPTIONS.filter((option) => UNIT_TO_BASE[option.value].base !== item.value!.base_unit) : [],
)

// A new unit of another quantity: the initial stock and the package units follow it (as §9.2 of Inventory 07)
watch(unit, (current, previous) => {
  if (!current) return
  if (previous && sameQuantity(current, previous)) return
  const choice = form.getFieldValue('initialUnit')
  if (choice?.kind !== 'package') form.setFieldValue('initialUnit', { kind: 'unit', unit: current })
  form.getFieldValue('packages').forEach((row: ItemFormValues['packages'][number], index: number) => {
    if (row.factorUnit && !sameQuantity(row.factorUnit, current)) form.setFieldValue(`packages[${index}].factorUnit`, current)
  })
})

function clearServerError(field: string): void {
  if (!(field in serverErrors.value)) return
  const { [field]: _removed, ...rest } = serverErrors.value
  serverErrors.value = rest
}

async function focusField(field: string): Promise<void> {
  await nextTick()
  const container = formElement.value?.querySelector<HTMLElement>(`[data-field="${field}"]`)
  container?.querySelector<HTMLElement>('input, textarea, button, [tabindex]:not([tabindex="-1"])')?.focus()
}

async function focusFirstError(): Promise<void> {
  const meta = form.state.fieldMeta as Record<string, { errors?: unknown[] } | undefined>
  const failing = Object.keys(meta).filter((key) => (meta[key]?.errors?.length ?? 0) > 0)
  const ordered = ITEM_FORM_FIELD_ORDER.flatMap((top) =>
    top === 'packages' ? failing.filter((key) => key.startsWith('packages')).sort() : failing.filter((key) => key === top),
  )
  if (ordered[0]) await focusField(ordered[0])
}

function onSubmit(): void {
  void form.handleSubmit()
}
</script>

<template>
  <section aria-labelledby="base-unit-title" class="mx-auto flex max-w-5xl flex-col gap-6">
    <div>
      <RouterLink v-slot="{ navigate }" :to="{ name: ITEM_DETAIL_ROUTE_NAME, params: { itemId } }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para o insumo</BaseButton>
      </RouterLink>
    </div>

    <BaseEmptyState v-if="notFound" id="base-unit-title" title="Insumo não encontrado" description="Ele pode ter sido excluído." as="h1">
      <template #actions>
        <RouterLink v-slot="{ navigate }" :to="{ name: INVENTORY_OVERVIEW_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" @click="navigate">Voltar para Visão Geral</BaseButton>
        </RouterLink>
      </template>
    </BaseEmptyState>

    <BaseEmptyState v-else-if="loadError && !item" id="base-unit-title" title="Não foi possível carregar o insumo" :description="loadError" as="h1">
      <template #actions>
        <BaseButton variant="secondary" @click="query.refetch()">Tentar novamente</BaseButton>
      </template>
    </BaseEmptyState>

    <div v-else-if="!item" class="flex flex-col gap-4" aria-busy="true">
      <h1 id="base-unit-title" class="sr-only">Carregando insumo</h1>
      <BaseSkeleton width="w-64" height="h-8" />
      <BaseSkeleton width="w-full" height="h-40" />
    </div>

    <template v-else>
      <header class="flex flex-col gap-1">
        <h1 id="base-unit-title" class="text-2xl font-bold tracking-tight text-text">Trocar unidade base</h1>
        <p class="text-sm text-text-muted">{{ item.name }} · hoje em {{ BASE_UNIT_LABELS[item.base_unit] }}</p>
      </header>

      <div v-if="blocked" class="flex flex-col items-start gap-3">
        <BaseAlert tone="danger" live>{{ blocked }}</BaseAlert>
        <RouterLink v-slot="{ navigate }" :to="{ name: ITEM_DETAIL_ROUTE_NAME, params: { itemId } }" custom>
          <BaseButton variant="secondary" @click="navigate">Voltar para o insumo</BaseButton>
        </RouterLink>
      </div>

      <template v-else>
        <!-- The effect, before anything is typed (decision 12) -->
        <BaseAlert tone="neutral" :icon="ArrowLeftRight">
          O estoque inicial atual ({{ formatQuantity(item.stock, item.unit) }}) será estornado e substituído pelo que você
          informar aqui. As embalagens atuais saem: as já usadas ficam inativas e as outras são excluídas. Tudo fica
          registrado no histórico.
        </BaseAlert>

        <form ref="formElement" novalidate aria-labelledby="base-unit-title" @submit.prevent="onSubmit">
          <BaseCard size="lg" as="div">
            <div class="flex flex-col gap-8">
              <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

              <form.Field name="unit">
                <template #default="{ field }">
                  <div data-field="unit" class="md:w-1/2">
                    <BaseField
                      label="Nova unidade de medida"
                      :error="fieldMessage(field.state.meta, serverErrors.unit, submitted)"
                      required
                    >
                      <BaseSelect
                        :model-value="field.state.value"
                        :options="otherUnits"
                        placeholder="Escolha a unidade"
                        @update:model-value="
                          (value) => {
                            field.handleChange(value as ItemFormValues['unit'])
                            field.handleBlur()
                            clearServerError('unit')
                          }
                        "
                      />
                    </BaseField>
                  </div>
                </template>
              </form.Field>

              <ItemStockSection
                :form="form"
                :server-errors="serverErrors"
                :submitted="submitted"
                :show-valuation="false"
                @edited="clearServerError"
              />
              <hr class="border-divider" />
              <ItemPackagesSection :form="form" :server-errors="serverErrors" :submitted="submitted" @edited="clearServerError" />

              <footer class="flex flex-col-reverse gap-3 border-t border-divider pt-6 sm:flex-row sm:justify-between">
                <RouterLink v-slot="{ navigate }" :to="{ name: ITEM_DETAIL_ROUTE_NAME, params: { itemId } }" custom>
                  <BaseButton variant="secondary" @click="navigate">Cancelar</BaseButton>
                </RouterLink>
                <BaseButton type="submit" :leading-icon="ArrowLeftRight" :loading="isPending">Trocar unidade base</BaseButton>
              </footer>
            </div>
          </BaseCard>
        </form>
      </template>
    </template>
  </section>
</template>
