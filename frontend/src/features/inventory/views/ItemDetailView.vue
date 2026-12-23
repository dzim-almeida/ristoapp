<script setup lang="ts">
import { ArrowLeft, Info, Save, TrendingUp } from '@lucide/vue'
import { computed, nextTick, onScopeDispose, ref, useTemplateRef, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import {
  BaseActionBar,
  BaseAlert,
  BaseBadge,
  BaseButton,
  BaseCard,
  BaseConfirmDialog,
  BaseEmptyState,
  BaseSectionHeader,
  BaseSkeleton,
} from '@/shared/components'

import CostAdjustmentDialog from '../components/CostAdjustmentDialog.vue'
import ItemActionsButton from '../components/ItemActionsButton.vue'
import ItemDetailsSection from '../components/ItemDetailsSection.vue'
import ItemHistoryList from '../components/ItemHistoryList.vue'
import ItemLotsSection from '../components/ItemLotsSection.vue'
import ItemPackagesList from '../components/ItemPackagesList.vue'
import ItemSuppliersCard from '../components/ItemSuppliersCard.vue'
import ItemSummaryCards from '../components/ItemSummaryCards.vue'
import PackageFormDialog from '../components/PackageFormDialog.vue'
import StockLevelBadge from '../components/StockLevelBadge.vue'
import StockRangeFields from '../components/StockRangeFields.vue'
import { useCategoryOptions } from '../composables/useCategoryOptions'
import { useGroupOptions } from '../composables/useGroupOptions'
import { categoryLabel } from '../utils'
import { useCookItem } from '../composables/useCookItem'
import { useCostAdjustment } from '../composables/useCostAdjustment'
import { useItem } from '../composables/useItem'
import { useItemForm, type ItemFieldErrors } from '../composables/useItemForm'
import { useItemHistory } from '../composables/useItemHistory'
import { useItemLifecycle, type LifecycleOutcome } from '../composables/useItemLifecycle'
import { useRecipeByItem } from '../composables/useRecipeByItem'
import { usePackageActions, type PackageOutcome } from '../composables/usePackageActions'
import { useSimilarItems } from '../composables/useSimilarItems'
import { useUpdateItem } from '../composables/useUpdateItem'
import {
  ITEM_FORM_FIELD_ORDER,
  LOTS_ROUTE_NAME,
  NOTICE_MS,
  UNIT_CHANGE_HINT,
  UNIT_LABELS,
  UNIT_OPTIONS,
} from '../constants'
import { INVENTORY_OVERVIEW_ROUTE_NAME, ITEM_DETAIL_ROUTE_NAME } from '../route'
import { itemEditSchemaFor, itemEditValues, toUpdateItemPayload } from '../schemas/item-edit.schema'
import { itemFormDefaults, readInventoryNotice, sameQuantity } from '../schemas/item-form.schema'
import type { HistoryContext, Item, ItemPackage, Unit } from '../types'
import { convertDisplayQuantity, normalizeName } from '../utils'

const { itemId } = defineProps<{ itemId: string }>()

const router = useRouter()
const auth = useAuthStore()
// The API also answers 403 and null values: the role here is a convenience (decision 16)
const canEdit = computed(() => auth.hasRole('admin', 'stockist'))
const isAdmin = computed(() => auth.hasRole('admin'))
const showCosts = computed(() => !auth.hasRole('cook'))

const id = computed(() => itemId)
// The cook's detail asks only the name, unit, group, category and kind (Inventory 41 §9, decision 122)
const cookMode = computed(() => !canEdit.value)
const { query, item, notFound, loadError } = useItem(id, computed(() => !cookMode.value))
const cookQuery = useCookItem(id, cookMode)
const categoryOptions = useCategoryOptions(computed(() => !cookMode.value))
const groupOptions = useGroupOptions()

// --- change of unit (Inventory 64 §7.3 and §7.4) -------------------------------------------
/** The item that took the place of this one: this page only reads then, for good. */
const replacedBy = computed(() => item.value?.replaced_by ?? null)
const canWrite = computed(() => canEdit.value && !replacedBy.value)
const lostPackages = computed(() => new Intl.ListFormat('pt-BR', { type: 'conjunction' }).format(item.value?.previous_packages ?? []))

// --- semi-prepared item (Inventory 13 §6.3) ------------------------------------------------
const isSemiPrepared = computed(() => item.value?.kind === 'semi_prepared')
const { recipe } = useRecipeByItem(
  id,
  computed(() => item.value?.kind),
)
// The route of the recipes feature, by name: features do not import each other (§5)
const recipeLink = computed(() =>
  recipe.value ? { name: 'ficha-tecnica', params: { recipeId: recipe.value.recipe.id } } : null,
)

// --- notice (§9.1) -------------------------------------------------------------------------
const notice = ref<{ message: string; tone: 'success' | 'danger' } | null>(null)
let noticeTimer: ReturnType<typeof setTimeout> | undefined

function say(message: string, tone: 'success' | 'danger' = 'success'): void {
  clearTimeout(noticeTimer)
  notice.value = { message, tone }
  noticeTimer = setTimeout(() => (notice.value = null), NOTICE_MS)
}
onScopeDispose(() => clearTimeout(noticeTimer))

// Brought by the change of unit: read once and removed (as Inventory 07 §9.8)
const brought = readInventoryNotice(history.state)
if (brought) {
  say(brought)
  history.replaceState({ ...history.state, inventoryNotice: undefined }, '')
}

const historyPage = ref(1)

// --- edition (§9.3, §10.1) -----------------------------------------------------------------
const formElement = useTemplateRef<HTMLFormElement>('formElement')
const { save, isPending } = useUpdateItem()
const alert = ref<string | null>(null)
const serverErrors = ref<ItemFieldErrors>({})

const form = useItemForm({
  schema: itemEditSchemaFor(() => item.value),
  defaultValues: itemFormDefaults(),
  onSubmit: async (values) => {
    const current = item.value
    if (!current || !dirty.value || isPending.value || exact.value) return
    alert.value = null
    serverErrors.value = {}
    const result = await save(current, values)
    if (!result || 'gone' in result) return
    if ('item' in result) {
      startFrom(result.item)
      say('Alterações salvas.')
      return
    }
    alert.value = result.feedback.alert
    serverErrors.value = result.feedback.fields
    if (result.feedback.focus) await focusField(result.feedback.focus)
  },
  onSubmitInvalid: () => void focusFirstError(),
})

const values = form.useStore((state) => state.values)
const submissionAttempts = form.useStore((state) => state.submissionAttempts)
const submitted = computed(() => submissionAttempts.value > 0)

/** The unit shown before the last change: kg ↔ g converts the range on screen (D8). */
let shownUnit: Unit | null = null

function startFrom(saved: Item): void {
  form.reset(itemEditValues(saved))
  shownUnit = saved.unit
  serverErrors.value = {}
  alert.value = null
}

// The form starts from the item when it arrives; later answers of other actions (packages,
// rule) do not wipe what is being typed. Once replaced nothing is typed any more, and the name
// is another: the form starts again (Inventory 64)
let loadedFor: { id: string; replaced: boolean } | null = null
watch(
  item,
  (current) => {
    if (!current) return
    const replaced = Boolean(current.replaced_by)
    if (loadedFor?.id === current.id && loadedFor.replaced === replaced) return
    // The link between the two items keeps this page open: what was said is about the other one
    if (loadedFor && loadedFor.id !== current.id) {
      notice.value = null
      historyPage.value = 1
    }
    loadedFor = { id: current.id, replaced }
    startFrom(current)
  },
  { immediate: true },
)

const dirty = computed(() => (item.value ? Object.keys(toUpdateItemPayload(item.value, values.value)).length > 0 : false))

function onEdited(field: string): void {
  if (field in serverErrors.value) {
    const { [field]: _removed, ...rest } = serverErrors.value
    serverErrors.value = rest
  }
  if (field !== 'unit') return
  const next = form.getFieldValue('unit')
  if (shownUnit && next && next !== shownUnit) {
    for (const name of ['minStock', 'maxStock'] as const) {
      const value = form.getFieldValue(name)
      if (value !== null) form.setFieldValue(name, convertDisplayQuantity(value, shownUnit, next))
    }
  }
  shownUnit = next
}

function discard(): void {
  if (item.value) startFrom(item.value)
}

// Similar names only after the name changes, never the item itself (§9.3)
const name = computed(() => values.value.name)
const nameChanged = computed(() => Boolean(item.value) && normalizeName(name.value) !== normalizeName(item.value!.name))
const { exact, similar } = useSimilarItems(name, { excludeItemId: id, enabled: nameChanged })

const sameQuantityUnits = computed<Unit[]>(() =>
  item.value ? UNIT_OPTIONS.map((option) => option.value).filter((unit) => sameQuantity(unit, item.value!.unit)) : [],
)
const unitHint = computed(() => (isAdmin.value && canWrite.value && !isSemiPrepared.value && item.value?.is_active ? UNIT_CHANGE_HINT : undefined))

async function focusField(field: string): Promise<void> {
  await nextTick()
  const container = formElement.value?.querySelector<HTMLElement>(`[data-field="${field}"]`)
  container?.querySelector<HTMLElement>('input, textarea, button, [tabindex]:not([tabindex="-1"])')?.focus()
}

async function focusFirstError(): Promise<void> {
  const meta = form.state.fieldMeta as Record<string, { errors?: unknown[] } | undefined>
  const first = ITEM_FORM_FIELD_ORDER.find((field) => (meta[field]?.errors?.length ?? 0) > 0)
  if (first) await focusField(first)
}

function onSubmit(): void {
  void form.handleSubmit()
}

// --- item actions (§9.4, §10.3, §10.4) -----------------------------------------------------
const lifecycle = useItemLifecycle()

async function handleOutcome(outcome: LifecycleOutcome): Promise<void> {
  if (!outcome || 'gone' in outcome) return
  if ('deleted' in outcome) {
    await router.push({ name: INVENTORY_OVERVIEW_ROUTE_NAME, state: { inventoryNotice: `${outcome.deleted} foi excluído.` } })
    return
  }
  say(outcome.notice, outcome.tone)
}

async function onAction(action: 'adjust-cost' | 'deactivate' | 'reactivate' | 'delete'): Promise<void> {
  const current = item.value
  if (!current) return
  if (action === 'adjust-cost') {
    costDialogOpen.value = true
    return
  }
  if (action === 'reactivate') await handleOutcome(await lifecycle.reactivate(current))
  else lifecycle.request(action, current)
}

const lifecycleOpen = computed({
  get: () => lifecycle.confirmOpen.value,
  set: (open) => {
    if (!open) lifecycle.cancel()
  },
})

async function confirmLifecycle(): Promise<void> {
  await handleOutcome(await lifecycle.confirm())
}

// --- average cost adjustment (Inventory 61) ------------------------------------------------
const costAdjustment = useCostAdjustment()
const costDialogOpen = ref(false)

function onCostAdjusted(outcome: { notice: string; tone: 'success' | 'danger' } | null): void {
  if (outcome) say(outcome.notice, outcome.tone)
}

// --- packages (§9.5) -----------------------------------------------------------------------
const packages = usePackageActions()
const packageDialogOpen = ref(false)
const editingPackage = ref<ItemPackage | null>(null)

function openPackage(current: ItemPackage | null): void {
  editingPackage.value = current
  packageDialogOpen.value = true
}

function onPackageOutcome(outcome: PackageOutcome): void {
  if (outcome) say(outcome.notice, outcome.tone)
}

async function togglePackage(current: ItemPackage): Promise<void> {
  if (item.value) onPackageOutcome(await packages.setStatus(item.value, current, !current.is_active))
}

const deleteOpen = computed({
  get: () => packages.deleteOpen.value,
  set: (open) => {
    if (!open) packages.cancelDelete()
  },
})

async function confirmPackageDelete(): Promise<void> {
  onPackageOutcome(await packages.confirmDelete())
}

// --- history (§9.6) ------------------------------------------------------------------------
const historyQuery = useItemHistory(id, historyPage, computed(() => !cookMode.value))
const historyError = computed(() => (historyQuery.error.value ? toApiError(historyQuery.error.value).message : null))

const historyContext = computed<HistoryContext>(() => ({
  baseUnit: item.value?.base_unit ?? 'g',
  categoryName: (categoryId) =>
    categoryOptions.data.value?.find((option) => option.id === categoryId)?.name ??
    (item.value?.category?.id === categoryId ? item.value.category.name : null),
  groupName: (groupId) =>
    groupOptions.data.value?.find((option) => option.id === groupId)?.name ??
    (item.value?.group.id === groupId ? item.value.group.name : null),
}))

const supportLine = computed(() => {
  const current = item.value
  if (!current) return ''
  // Group · category (when there is one) · SKU (Inventory 49 §8.4)
  const parts = [current.group.name, current.category ? categoryLabel(current.category) : null, current.sku ? `SKU ${current.sku}` : null]
  return parts.filter(Boolean).join(' · ')
})
</script>

<template>
  <!-- The cook's detail: name, unit, category and kind only (Inventory 41 §10.2) -->
  <section v-if="cookMode" aria-labelledby="item-detail-title" class="mx-auto flex max-w-5xl flex-col gap-6">
    <BaseAlert v-if="cookQuery.isError.value" tone="danger" live>Não foi possível carregar o insumo.</BaseAlert>
    <p v-else-if="!cookQuery.data.value" class="text-sm text-text-muted">Carregando o insumo…</p>
    <template v-else>
      <header class="flex flex-col gap-1">
        <h1 id="item-detail-title" class="text-2xl font-semibold text-text">{{ cookQuery.data.value.name }}</h1>
        <p class="text-sm text-text-muted">
          {{ [cookQuery.data.value.unit, cookQuery.data.value.group.name, cookQuery.data.value.category?.name].filter(Boolean).join(' · ') }} ·
          {{ cookQuery.data.value.kind === 'semi_prepared' ? 'Produzido' : 'Comprado' }}
        </p>
      </header>
      <RouterLink
        v-if="cookQuery.data.value.kind === 'semi_prepared'"
        :to="{ name: LOTS_ROUTE_NAME }"
        class="self-start text-sm font-semibold text-primary hover:underline"
      >
        Ver lotes
      </RouterLink>
    </template>
  </section>
  <section v-else aria-labelledby="item-detail-title" class="mx-auto flex max-w-5xl flex-col gap-6">
    <div>
      <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
      <RouterLink v-slot="{ navigate }" :to="{ name: INVENTORY_OVERVIEW_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Estoque</BaseButton>
      </RouterLink>
    </div>

    <BaseEmptyState
      v-if="notFound"
      id="item-detail-title"
      title="Insumo não encontrado"
      description="Ele pode ter sido excluído."
      as="h1"
    >
      <template #actions>
        <RouterLink v-slot="{ navigate }" :to="{ name: INVENTORY_OVERVIEW_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" @click="navigate">Voltar para Estoque</BaseButton>
        </RouterLink>
      </template>
    </BaseEmptyState>

    <BaseEmptyState
      v-else-if="loadError && !item"
      id="item-detail-title"
      title="Não foi possível carregar o insumo"
      :description="loadError"
      as="h1"
    >
      <template #actions>
        <BaseButton variant="secondary" @click="query.refetch()">Tentar novamente</BaseButton>
      </template>
    </BaseEmptyState>

    <div v-else-if="!item" class="flex flex-col gap-4" aria-busy="true">
      <h1 id="item-detail-title" class="sr-only">Carregando insumo</h1>
      <BaseSkeleton width="w-64" height="h-8" />
      <BaseSkeleton width="w-40" height="h-4" />
      <div class="grid grid-cols-1 gap-4 md:grid-cols-4">
        <BaseSkeleton v-for="index in 4" :key="index" width="w-full" height="h-20" />
      </div>
    </div>

    <template v-else>
      <header class="flex flex-wrap items-start justify-between gap-4">
        <div class="min-w-0">
          <div class="mt-1 flex flex-wrap items-center gap-3">
            <h1 id="item-detail-title" class="text-2xl font-bold tracking-tight break-words text-text">{{ item.name }}</h1>
            <!-- The level is a status, as "Inativo": by the name, not among the numbers -->
            <StockLevelBadge :level="item.stock_level" />
            <BaseBadge v-if="item.is_resale" tone="info" size="sm" data-part="resale">Revenda</BaseBadge>
            <BaseBadge v-if="!item.is_active" size="sm" uppercase>Inativo</BaseBadge>
          </div>
          <p data-part="support-line" class="mt-1 text-sm text-text-muted">{{ supportLine }}</p>
          <p v-if="item.replaces" data-part="replaces" class="mt-1 text-sm text-text-muted">
            Substituiu
            <RouterLink
              :to="{ name: ITEM_DETAIL_ROUTE_NAME, params: { itemId: item.replaces.id } }"
              class="font-semibold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            >{{ item.replaces.name }}</RouterLink>
          </p>
        </div>
        <ItemActionsButton v-if="canWrite && !isSemiPrepared" :item="item" :can-change-unit="isAdmin" :disabled="lifecycle.busy.value" @request="onAction" />
      </header>

      <BaseAlert v-if="notice" :floating="notice.tone === 'success'" :tone="notice.tone" live>{{ notice.message }}</BaseAlert>

      <BaseAlert v-if="replacedBy" data-part="replaced-by" tone="warning">
        Este insumo foi substituído por {{ replacedBy.name }} ({{ UNIT_LABELS[replacedBy.unit] }}) e fica só para consulta.
        <template #actions>
          <RouterLink v-slot="{ navigate }" :to="{ name: ITEM_DETAIL_ROUTE_NAME, params: { itemId: replacedBy.id } }" custom>
            <BaseButton variant="secondary" size="sm" @click="navigate">Abrir {{ replacedBy.name }}</BaseButton>
          </RouterLink>
        </template>
      </BaseAlert>
      <!-- It stays until an active package exists, also after leaving and coming back (Inventory 64 D4) -->
      <BaseAlert v-if="lostPackages && canWrite" data-part="lost-packages" tone="warning">
        Os fardos não passaram para a unidade nova: {{ lostPackages }}. Cadastre os que ainda usa.
        <template #actions>
          <BaseButton variant="secondary" size="sm" @click="openPackage(null)">Cadastrar fardo</BaseButton>
        </template>
      </BaseAlert>

      <ItemSummaryCards :item="item" :show-costs="showCosts" :recipe="recipe" />
      <!-- The raw item only goes down in a count (Inventory 32, I02) -->
      <BaseAlert v-if="item.kind === 'raw' && !replacedBy" data-part="raw-balance-note" :icon="Info">
        O saldo do comprado é o da última contagem mais as entradas depois dela. O consumo do dia a dia só aparece na próxima
        contagem.
      </BaseAlert>
      <!-- Inventory 20: the lots of a semi-prepared item, every role -->
      <ItemLotsSection v-if="isSemiPrepared" :item="item" />

      <form ref="formElement" novalidate aria-labelledby="item-detail-title" @submit.prevent="onSubmit">
        <BaseCard size="lg" as="div">
          <div class="flex flex-col gap-8">
            <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

            <ItemDetailsSection
              :form="form"
              :server-errors="serverErrors"
              :submitted="submitted"
              :exact="exact"
              :similar="similar"
              :can-manage-groups="isAdmin"
              :units="sameQuantityUnits"
              :readonly="!canWrite"
              :current-category="item.category"
              :unit-hint="unitHint"
              :name-locked="isSemiPrepared"
              :resale-allowed="!isSemiPrepared"
              :recipe-link="recipeLink"
              @edited="onEdited"
            />
            <hr class="border-divider" />

            <section class="flex flex-col gap-5" aria-labelledby="item-stock-title">
              <BaseSectionHeader
                id="item-stock-title"
                title="Limites de estoque"
                description="Mínimo e máximo usados no nível de estoque."
                :icon="TrendingUp"
              />
              <BaseAlert v-if="item.stock_level === 'pending_limits' && canWrite" tone="warning">
                Defina o mínimo e o máximo para que o sistema calcule o nível de estoque deste insumo.
              </BaseAlert>
              <StockRangeFields :form="form" :server-errors="serverErrors" :submitted="submitted" :readonly="!canWrite" @edited="onEdited" />
            </section>
          </div>
        </BaseCard>

        <!-- The bar sticks to the window while the page is taller (UI 18) -->
        <BaseActionBar v-if="canWrite" class="mt-6" label="Ações do insumo">
          <template #end>
            <BaseButton variant="secondary" size="sm" :disabled="!dirty || isPending" @click="discard">Descartar alterações</BaseButton>
            <BaseButton type="submit" size="sm" :leading-icon="Save" :loading="isPending" :disabled="!dirty || exact !== null">
              Salvar alterações
            </BaseButton>
          </template>
        </BaseActionBar>
      </form>

      <BaseCard v-if="isSemiPrepared" size="lg" as="div">
        <p data-part="no-packages" class="text-sm text-text-muted">
          Insumos produzidos não têm fardos: a quantidade é controlada na unidade da ficha técnica.
        </p>
        <p data-part="no-suppliers" class="mt-2 text-sm text-text-muted">Insumos produzidos não têm fornecedor.</p>
      </BaseCard>
      <!-- The packages and the suppliers of a replaced item are the ones of the new item -->
      <BaseCard v-else-if="!replacedBy" size="lg" as="div">
        <ItemPackagesList
          :item="item"
          :can-edit="canWrite"
          :disabled="packages.busy.value"
          @add="openPackage(null)"
          @edit="openPackage"
          @toggle="togglePackage"
          @remove="(current) => packages.requestDelete(item!, current)"
        />
      </BaseCard>

      <!-- Inventory 56: independent of the form's "Salvar alterações" (D3) -->
      <ItemSuppliersCard v-if="!isSemiPrepared && !replacedBy" :item="item" @notice="say" />

      <BaseCard size="lg" as="div">
        <ItemHistoryList
          v-model:page="historyPage"
          :entries="historyQuery.data.value?.data ?? []"
          :meta="historyQuery.data.value?.meta ?? null"
          :context="historyContext"
          :loading="historyQuery.isPending.value"
          :error="historyError"
          @retry="historyQuery.refetch()"
        />
      </BaseCard>

      <CostAdjustmentDialog
        v-if="canWrite && !isSemiPrepared"
        v-model:open="costDialogOpen"
        :item="item"
        :submit="(body) => costAdjustment.submit(item!, body)"
        :busy="costAdjustment.busy.value"
        @done="onCostAdjusted"
      />

      <PackageFormDialog
        v-if="canWrite"
        v-model:open="packageDialogOpen"
        :item="item"
        :current="editingPackage"
        @saved="(message) => say(message)"
        @ended="onPackageOutcome"
      />

      <BaseConfirmDialog
        v-model:open="lifecycleOpen"
        :title="lifecycle.confirmation.value?.title ?? ''"
        :confirm-label="lifecycle.confirmation.value?.confirmLabel ?? ''"
        :tone="lifecycle.confirmation.value?.tone"
        :loading="lifecycle.busy.value"
        @confirm="confirmLifecycle"
      >
        <p>{{ lifecycle.confirmation.value?.body }}</p>
        <BaseAlert v-if="lifecycle.dialogError.value" tone="danger" live class="mt-4">{{ lifecycle.dialogError.value }}</BaseAlert>
      </BaseConfirmDialog>

      <BaseConfirmDialog
        v-model:open="deleteOpen"
        :title="packages.confirmation.value?.title ?? ''"
        :confirm-label="packages.confirmation.value?.confirmLabel ?? ''"
        :tone="packages.confirmation.value?.tone"
        :loading="packages.busy.value"
        @confirm="confirmPackageDelete"
      >
        <p>{{ packages.confirmation.value?.body }}</p>
        <BaseAlert v-if="packages.deleteError.value" tone="danger" live class="mt-4">{{ packages.deleteError.value }}</BaseAlert>
      </BaseConfirmDialog>
    </template>
  </section>
</template>
