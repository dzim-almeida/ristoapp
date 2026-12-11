<script setup lang="ts">
import { ArrowLeft, Download } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import {
  BaseAlert, BaseBadge, BaseButton, BaseCheckbox, BaseField, BaseSelect, BaseTable, BaseTableFooter,
  type TableColumn,
} from '@/shared/components'

import CategoryFormDialog from '../components/CategoryFormDialog.vue'
import ImportItemsUpload from '../components/ImportItemsUpload.vue'
import { hasPendingLimits, useItemImport } from '../composables/useItemImport'
import { CATEGORIES_ROUTE_NAME, INVENTORY_OVERVIEW_ROUTE_NAME } from '../route'
import { formatCategoryName } from '../utils'

const fields = [
  { key: 'name', label: 'Nome' },
  { key: 'sku', label: 'SKU (opcional)', optional: true },
  { key: 'category', label: 'Categoria' },
  { key: 'unit', label: 'Unidade' },
  { key: 'min_stock', label: 'Estoque mínimo', optional: true },
  { key: 'max_stock', label: 'Estoque máximo', optional: true },
  { key: 'initial_stock', label: 'Saldo inicial' },
  { key: 'initial_cost', label: 'Custo inicial total', optional: true },
  { key: 'correction_factor', label: 'Fator de Correção', optional: true },
]
const columns: TableColumn[] = [
  { key: 'select', label: 'Importar' },
  { key: 'line', label: 'Linha' },
  { key: 'name', label: 'Nome' },
  { key: 'category', label: 'Categoria' },
  { key: 'unit', label: 'Unidade' },
  { key: 'correctionFactor', label: 'Fator de Correção' },
  { key: 'stock', label: 'Estoque' },
  { key: 'status', label: 'Situação' },
]
const statuses = {
  valid: { label: 'Válida', tone: 'success' },
  duplicate: { label: 'Repetida', tone: 'amber' },
  invalid: { label: 'Corrigir', tone: 'danger' },
} as const

const {
  file, mapping, preview, selected, mappingChanged, reading, confirming, downloading, uploadError,
  error, busy, reviewedRows, valid, allSelected, choose, changeMapping, refresh, toggle,
  toggleAll, downloadTemplate, confirm,
} = useItemImport()

const router = useRouter()
const categoryDialogOpen = ref(false)
const suggestedCategory = ref('')

function proposeCategory(name: string): void {
  suggestedCategory.value = name
  categoryDialogOpen.value = true
}

async function saveImport(): Promise<void> {
  const notice = await confirm()
  if (notice) {
    await router.replace({ name: INVENTORY_OVERVIEW_ROUTE_NAME, state: { inventoryNotice: notice } })
  }
}

const headerOptions = computed(() => (preview.value?.headers ?? [])
  .filter(Boolean)
  .map((header) => ({ label: header, value: encodeHeader(header) })))
const optionalOptions = computed(() => [{ label: 'Não importar', value: null }, ...headerOptions.value])
const limitOptions = computed(() => [{ label: 'Preencher depois', value: null }, ...headerOptions.value])
const isLimit = (field: string) => field === 'min_stock' || field === 'max_stock'
const page = ref(1)
const pageSize = 20
const prioritizePending = ref(false)
const selectedPending = computed(() => new Set(
  valid.value.filter((row) => selected.value.has(row.line) && hasPendingLimits(row.values)).map((row) => row.line),
))
const orderedRows = computed(() => {
  if (!prioritizePending.value || !selectedPending.value.size) return reviewedRows.value
  return [
    ...reviewedRows.value.filter((row) => selectedPending.value.has(row.line)),
    ...reviewedRows.value.filter((row) => !selectedPending.value.has(row.line)),
  ]
})
const needsCategoryReview = computed(() => reviewedRows.value.some((row) => row.category_action))
const pageRows = computed(() => orderedRows.value.slice((page.value - 1) * pageSize, page.value * pageSize))
const rowsNoun = (total: number) => total === 1 ? 'linha' : 'linhas'
watch(reviewedRows, () => {
  page.value = 1
  prioritizePending.value = false
})

function toggleValidSelection(): void {
  prioritizePending.value = !allSelected.value
  toggleAll()
  page.value = 1
}

// Spreadsheet headers are user input and can match a sentinel used by BaseSelect.
function encodeHeader(header: string | undefined): string | null {
  return header ? `column:${header}` : null
}

function chooseColumn(field: string, value: string | null): void {
  changeMapping(field, value?.slice('column:'.length) ?? null)
}

function columnError(field: string): string | undefined {
  return !mappingChanged.value && preview.value?.missing.includes(field) ? 'Selecione uma coluna.' : undefined
}
</script>

<template>
  <section aria-labelledby="import-title" class="flex min-w-0 flex-col gap-6">
    <header>
      <RouterLink v-slot="{ navigate }" :to="{ name: INVENTORY_OVERVIEW_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" :disabled="confirming" @click="navigate">Voltar para Estoque</BaseButton>
      </RouterLink>
      <h1 id="import-title" class="mt-6 text-3xl font-bold tracking-tight text-text">Importar insumos</h1>
      <p class="mt-1 text-sm text-text-muted">
        Envie sua planilha, associe as colunas e confira os insumos antes de cadastrar.
      </p>
    </header>

    <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>

    <section aria-labelledby="import-file-title" class="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-4 sm:p-6">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 id="import-file-title" class="text-sm font-bold text-text">Arquivo de insumos</h2>
          <p class="text-xs text-text-muted">Use a primeira linha para os cabeçalhos. As categorias devem estar ativas no Estoque.</p>
        </div>
        <BaseButton variant="secondary" size="sm" :leading-icon="Download" :loading="downloading" @click="downloadTemplate">
          Baixar modelo CSV
        </BaseButton>
      </div>
      <ImportItemsUpload :file="file" :reading="reading" :disabled="busy" :error="uploadError" @choose="choose" />
    </section>

    <section v-if="preview" aria-labelledby="import-columns-title" class="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-4 sm:p-6">
      <div>
        <h2 id="import-columns-title" class="text-sm font-bold text-text">Colunas da planilha</h2>
        <p class="text-xs text-text-muted">Confira as colunas reconhecidas e associe os campos que faltam.</p>
      </div>
      <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <BaseField
          v-for="field in fields"
          :key="field.key"
          :label="field.label"
          :required="!field.optional"
          :error="columnError(field.key)"
          :hint="field.key === 'initial_cost' ? 'Obrigatório quando houver saldo inicial.' : undefined"
        >
          <BaseSelect
            :model-value="encodeHeader(mapping[field.key])"
            :options="isLimit(field.key) ? limitOptions : field.optional ? optionalOptions : headerOptions"
            :placeholder="isLimit(field.key) ? 'Preencher depois' : field.optional ? 'Não importar' : 'Selecione uma coluna'"
            :disabled="busy"
            :invalid="Boolean(columnError(field.key))"
            @update:model-value="chooseColumn(field.key, $event)"
          />
        </BaseField>
      </div>
      <BaseAlert v-if="mappingChanged" tone="warning" live>Atualize a prévia para conferir as linhas antes de cadastrar.</BaseAlert>
      <BaseButton v-if="mappingChanged || preview.missing.length || needsCategoryReview" variant="secondary" size="sm" class="self-start" :disabled="busy" @click="refresh">
        Atualizar prévia
      </BaseButton>
    </section>

    <section v-if="reviewedRows.length" aria-labelledby="import-review-title" class="flex min-w-0 flex-col gap-4">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 id="import-review-title" class="text-sm font-bold text-text">Conferência dos insumos</h2>
          <p class="text-xs text-text-muted">{{ valid.length }} válidas de {{ reviewedRows.length }} linhas. Selecione as que deseja cadastrar.</p>
        </div>
        <BaseButton variant="secondary" size="sm" :disabled="!valid.length || busy" @click="toggleValidSelection">
          {{ allSelected ? 'Desmarcar válidas' : 'Selecionar válidas' }}
        </BaseButton>
      </div>

      <BaseAlert v-if="valid.some((row) => hasPendingLimits(row.values))" tone="warning" live>
        <template v-if="selectedPending.size">
          {{ selectedPending.size === 1 ? '1 insumo selecionado está' : `${selectedPending.size} insumos selecionados estão` }} sem mínimo ou máximo.
          Você pode preencher os limites depois.
        </template>
        <template v-else>
          Alguns insumos estão sem mínimo ou máximo. Você pode importá-los e preencher os limites depois.
        </template>
      </BaseAlert>

      <div class="overflow-hidden rounded-2xl border border-border bg-surface">
        <BaseTable class="rounded-none! border-0!" :columns="columns" :rows="pageRows" :row-key="(row) => String(row.line)" caption="Prévia da importação de insumos">
          <template #cell-select="{ row }">
            <BaseCheckbox v-if="row.status === 'valid'" :model-value="selected.has(row.line)" :disabled="busy" @update:model-value="toggle(row.line, $event)">
              <span class="sr-only">Selecionar linha {{ row.line }}</span>
            </BaseCheckbox>
            <span v-else class="text-text-muted">—</span>
          </template>
          <template #cell-name="{ row }">
            <p class="font-semibold text-text">{{ row.values.name || '—' }}</p>
            <p v-if="row.values.sku" class="text-xs text-text-muted">SKU {{ row.values.sku }}</p>
          </template>
          <template #cell-category="{ row }">
            <p>{{ formatCategoryName(row.values.category ?? '') || '—' }}</p>
            <p v-if="row.original_category" class="text-xs text-text-muted">Na planilha: {{ row.original_category }}</p>
          </template>
          <template #cell-unit="{ row }">{{ row.values.unit || '—' }}</template>
          <template #cell-correctionFactor="{ row }">{{ row.values.correction_factor || '—' }}</template>
          <template #cell-stock="{ row }">
            <div
              class="min-w-28 rounded-md text-xs"
              :class="{ 'bg-amber-soft px-2 py-1': selectedPending.has(row.line) }"
            >
              <p>Mín. {{ row.values.min_stock || '—' }} · Máx. {{ row.values.max_stock || '—' }}</p>
              <p>Saldo inicial {{ row.values.initial_stock || '—' }}</p>
              <p v-if="row.values.initial_cost">Custo total {{ row.values.initial_cost }}</p>
            </div>
          </template>
          <template #cell-status="{ row }">
            <div class="min-w-36 space-y-1">
              <BaseBadge :tone="statuses[row.status].tone" dot>{{ statuses[row.status].label }}</BaseBadge>
              <BaseBadge v-if="row.status === 'valid' && hasPendingLimits(row.values)" tone="amber" class="ml-1" :class="{ 'ring-2 ring-amber': selectedPending.has(row.line) }">
                Limites pendentes
              </BaseBadge>
              <p v-for="message in row.errors" :key="message" class="text-xs text-text-muted">{{ message }}</p>
              <BaseButton
                v-if="row.category_action === 'create' && row.can_manage_category"
                variant="secondary"
                size="sm"
                :disabled="busy"
                @click="proposeCategory(row.values.category ?? '')"
              >
                Criar categoria
              </BaseButton>
              <RouterLink
                v-else-if="row.category_action === 'reactivate' && row.can_manage_category"
                :to="{ name: CATEGORIES_ROUTE_NAME }"
                target="_blank"
                rel="noopener"
                class="inline-block text-xs font-semibold text-primary underline"
              >
                Reativar categoria (nova aba)
              </RouterLink>
            </div>
          </template>
        </BaseTable>
        <BaseTableFooter
          v-model:page="page"
          :page-size="pageSize"
          :count="pageRows.length"
          :total="reviewedRows.length"
          :noun="rowsNoun"
          label="Paginação da prévia"
        />
      </div>

      <footer class="flex flex-col-reverse gap-3 border-t border-divider pt-4 sm:flex-row sm:items-center sm:justify-between">
        <RouterLink v-slot="{ navigate }" :to="{ name: INVENTORY_OVERVIEW_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" size="sm" :disabled="confirming" @click="navigate">Cancelar</BaseButton>
        </RouterLink>
        <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
          <p class="text-xs text-text-muted" aria-live="polite">{{ selected.size }} de {{ valid.length }} linhas válidas selecionadas</p>
          <BaseButton :disabled="!selected.size || busy" :loading="confirming" @click="saveImport">
            {{ selected.size === 0 ? 'Cadastrar insumos' : selected.size === 1 ? 'Cadastrar 1 insumo' : `Cadastrar ${selected.size} insumos` }}
          </BaseButton>
        </div>
      </footer>
    </section>
    <BaseAlert v-else-if="preview && !mappingChanged && !preview.missing.length" tone="warning" live>
      O arquivo não contém linhas para importar.
    </BaseAlert>
    <CategoryFormDialog v-model:open="categoryDialogOpen" :suggested-name="suggestedCategory" @saved="refresh" />
  </section>
</template>
