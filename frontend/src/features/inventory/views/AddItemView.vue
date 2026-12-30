<script setup lang="ts">
import { ArrowLeft, Save } from '@lucide/vue'
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseActionBar, BaseAlert, BaseButton, BaseCard, BaseConfirmDialog } from '@/shared/components'

import ItemDetailsSection from '../components/ItemDetailsSection.vue'
import ItemPackagesSection from '../components/ItemPackagesSection.vue'
import NewItemSuppliersSection from '../components/NewItemSuppliersSection.vue'
import ItemStockSection from '../components/ItemStockSection.vue'
import { useCreateItem } from '../composables/useCreateItem'
import { useNewItemSuppliers } from '../composables/useNewItemSuppliers'
import { useGroupOptions } from '../composables/useGroupOptions'
import { useItemForm, type ItemFieldErrors } from '../composables/useItemForm'
import { useSimilarItems } from '../composables/useSimilarItems'
import { ITEM_FORM_FIELD_ORDER } from '../constants'
import { GROUPS_ROUTE_NAME, INVENTORY_OVERVIEW_ROUTE_NAME } from '../route'
import { itemFormDefaults, itemFormSchema, sameQuantity, supplierPriceMessage } from '../schemas/item-form.schema'
import type { ItemFormValues } from '../types'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const { submit, isPending } = useCreateItem()
const newSuppliers = useNewItemSuppliers()
/** The unit changed and the typed prices were cleared (Inventory 59 §3). */
const unitChanged = ref(false)
const groupOptions = useGroupOptions()

const formElement = useTemplateRef<HTMLFormElement>('formElement')
const alert = ref<string | null>(null)
const serverErrors = ref<ItemFieldErrors>({})
/** Name of the item just saved: the "Insumo cadastrado" dialog is open while there is one. */
const savedName = ref<string | null>(null)

/** "?nome=": the item the recipe import didn't find (Tech-spec 29). Only a start: the person can change it. */
const givenName = typeof route.query.nome === 'string' ? route.query.nome.trim() : ''

const form = useItemForm({
  schema: itemFormSchema,
  defaultValues: { ...itemFormDefaults(), name: givenName },
  onSubmit: async (values) => {
    if (isPending.value || blocked.value) return
    alert.value = null
    serverErrors.value = {}
    // A price the API would refuse is caught here: the focus goes to its row (Inventory 59 §9.2)
    const badPrice = newSuppliers.rows.value.findIndex((row) => supplierPriceMessage(row.price) !== null)
    if (badPrice >= 0) {
      await focusField(`suppliers[${badPrice}].price`)
      return
    }
    const result = await submit(values, newSuppliers.rows.value)
    if (!result) return
    if ('item' in result) {
      savedName.value = result.item.name
      return
    }
    alert.value = result.feedback.alert
    serverErrors.value = result.feedback.fields
    // Without a field to focus, the live danger alert at the top scrolls itself into view (UI 19)
    if (result.feedback.focus) await focusField(result.feedback.focus)
  },
  onSubmitInvalid: () => void focusFirstError(),
})

const submissionAttempts = form.useStore((state) => state.submissionAttempts)
const submitted = computed(() => submissionAttempts.value > 0)
const name = form.useStore((state) => state.values.name)
const unit = form.useStore((state) => state.values.unit)

const { exact, similar } = useSimilarItems(name)

// The identical name or a company without a group blocks the save: no group, no item (Inventory 49 §8.3)
const noGroups = computed(() => groupOptions.isSuccess.value && (groupOptions.data.value ?? []).length === 0)
const blocked = computed(() => exact.value !== null || noGroups.value)

const isAdmin = computed(() => auth.hasRole('admin'))

// --- unit of measure (§9.2) ----------------------------------------------------------------
watch(unit, (current, previous) => {
  if (!current) return
  // The price is per display unit of the item: another unit means another price (D3)
  if (previous && current !== previous && newSuppliers.clearPrices()) unitChanged.value = true
  if (previous && sameQuantity(current, previous)) return // kg ↔ g: only the suffixes change
  const choice = form.getFieldValue('initialUnit')
  if (choice?.kind !== 'package') form.setFieldValue('initialUnit', { kind: 'unit', unit: current })
  form.getFieldValue('packages').forEach((row: ItemFormValues['packages'][number], index: number) => {
    if (row.factorUnit && !sameQuantity(row.factorUnit, current)) {
      form.setFieldValue(`packages[${index}].factorUnit`, current)
    }
  })
})

// --- errors and focus ----------------------------------------------------------------------
function clearServerError(field: string): void {
  if (!(field in serverErrors.value)) return
  const { [field]: _removed, ...rest } = serverErrors.value
  serverErrors.value = rest
}

async function focusField(field: string): Promise<void> {
  await nextTick()
  const container = formElement.value?.querySelector<HTMLElement>(`[data-field="${field}"]`)
  const target = container?.querySelector<HTMLElement>('input, textarea, button, [tabindex]:not([tabindex="-1"])')
  target?.focus()
}

/** In screen order; a package row comes in its own position inside "packages". */
async function focusFirstError(): Promise<void> {
  const meta = form.state.fieldMeta as Record<string, { errors?: unknown[] } | undefined>
  const failing = Object.keys(meta).filter((key) => (meta[key]?.errors?.length ?? 0) > 0)
  const ordered = ITEM_FORM_FIELD_ORDER.flatMap((top) =>
    top === 'packages'
      ? failing.filter((key) => key.startsWith('packages')).sort()
      : failing.filter((key) => key === top),
  )
  if (ordered[0]) await focusField(ordered[0])
}

function onSubmit(): void {
  void form.handleSubmit()
}

// --- after saving (§9.7) -------------------------------------------------------------------
async function registerAnother(): Promise<void> {
  savedName.value = null
  alert.value = null
  serverErrors.value = {}
  newSuppliers.clear()
  unitChanged.value = false
  form.reset(itemFormDefaults())
  window.scrollTo({ top: 0 })
  await focusField('name')
}

async function backToList(): Promise<void> {
  const nameSaved = savedName.value
  savedName.value = null
  await router.push({
    name: INVENTORY_OVERVIEW_ROUTE_NAME,
    state: { inventoryNotice: `${nameSaved} foi cadastrado.` },
  })
}

// "Não", Esc and closing go back to the list: only "Sim" stays on the form (D6)
const successOpen = computed({
  get: () => savedName.value !== null,
  set: (open) => {
    if (!open && savedName.value !== null) void backToList()
  },
})
</script>

<template>
  <section aria-labelledby="add-item-title" class="mx-auto flex max-w-5xl flex-col gap-6">
    <header class="flex flex-col gap-1">
      <div class="pb-3">
        <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
        <RouterLink v-slot="{ navigate }" :to="{ name: INVENTORY_OVERVIEW_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Estoque</BaseButton>
        </RouterLink>
      </div>
      <h1 id="add-item-title" class="text-2xl font-bold tracking-tight text-text">Criar Novo Insumo</h1>
      <p class="text-sm text-text-muted">Preencha as informações técnicas para o controle de estoque.</p>
    </header>

    <form ref="formElement" novalidate aria-labelledby="add-item-title" @submit.prevent="onSubmit">
      <BaseCard size="lg" as="div">
        <div class="flex flex-col gap-8">
          <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>
          <BaseAlert v-if="noGroups" tone="warning" data-part="no-groups" title="Cadastre um grupo para criar insumos.">
            <template v-if="isAdmin">
              <RouterLink v-slot="{ navigate }" :to="{ name: GROUPS_ROUTE_NAME }" custom>
                <BaseButton variant="secondary" size="sm" @click="navigate">Ir para Grupos</BaseButton>
              </RouterLink>
            </template>
            <template v-else>Peça a um administrador para cadastrar um grupo.</template>
          </BaseAlert>

          <ItemDetailsSection
            :form="form"
            :server-errors="serverErrors"
            :submitted="submitted"
            :exact="exact"
            :similar="similar"
            :can-manage-groups="isAdmin"
            @edited="clearServerError"
          />
          <hr class="border-divider" />
          <ItemStockSection :form="form" :server-errors="serverErrors" :submitted="submitted" @edited="clearServerError" />
          <hr class="border-divider" />
          <ItemPackagesSection :form="form" :server-errors="serverErrors" :submitted="submitted" @edited="clearServerError" />
          <hr class="border-divider" />
          <NewItemSuppliersSection
            :rows="newSuppliers.rows.value"
            :unit="unit"
            :errors="serverErrors"
            :at-limit="newSuppliers.atLimit.value"
            :unit-changed="unitChanged"
            @add="newSuppliers.add"
            @remove="newSuppliers.remove"
            @price="(id, value) => { newSuppliers.setPrice(id, value); unitChanged = false }"
            @edited="clearServerError"
          />

        </div>
      </BaseCard>

      <!-- Cancel loses only what was typed: no confirmation (Inventory 07 §2). The bar sticks to the window (UI 18) -->
      <BaseActionBar class="mt-6" label="Ações do insumo">
        <template #start>
          <RouterLink v-slot="{ navigate }" :to="{ name: INVENTORY_OVERVIEW_ROUTE_NAME }" custom>
            <BaseButton variant="secondary" size="sm" @click="navigate">Cancelar</BaseButton>
          </RouterLink>
        </template>
        <template #end>
          <BaseButton type="submit" size="sm" :leading-icon="Save" :loading="isPending" :disabled="blocked">Salvar Insumo</BaseButton>
        </template>
      </BaseActionBar>
    </form>

    <!-- Short labels, as the recipe one: the long "Sim, …" / "Não, …" pair did not fit one line of
         the 400 px dialog (manual test 2026-10-26) -->
    <BaseConfirmDialog
      v-model:open="successOpen"
      title="Insumo cadastrado"
      confirm-label="Cadastrar outro"
      cancel-label="Voltar para a lista"
      tone="neutral"
      @confirm="registerAnother"
    >
      <p>{{ savedName }} foi cadastrado. Deseja cadastrar outro?</p>
    </BaseConfirmDialog>
  </section>
</template>
