<script setup lang="ts">
import { ArrowLeft, Download } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import {
  BaseAlert, BaseBadge, BaseButton, BaseCheckbox, BaseDialog, BaseField, BaseSelect, BaseTable, BaseTableFooter,
  type TableColumn,
} from '@/shared/components'

import RecipeImportUpload from '../components/RecipeImportUpload.vue'
import { useRecipeImport } from '../composables/useRecipeImport'
import { RECIPE_CATEGORIES_ROUTE_NAME, RECIPES_OVERVIEW_ROUTE_NAME } from '../route'

const fields = [
  { key: 'ingredient', label: 'Item insumo' },
  { key: 'unit', label: 'Unidade de medida' },
  { key: 'gross', label: 'Quantidade bruta' },
  { key: 'net', label: 'Quantidade líquida', optional: true },
  { key: 'factor', label: 'Fator de correção', optional: true },
]
const columns: TableColumn[] = [
  { key: 'select', label: 'Importar' },
  { key: 'name', label: 'Ficha técnica' },
  { key: 'category', label: 'Categoria' },
  { key: 'portions', label: 'Rendimento' },
  { key: 'items', label: 'Insumos' },
  { key: 'price', label: 'Preço de venda' },
  { key: 'status', label: 'Situação' },
]
const statuses = {
  valid: { label: 'Válida', tone: 'success' },
  duplicate: { label: 'Repetida', tone: 'amber' },
  invalid: { label: 'Corrigir', tone: 'danger' },
} as const

const {
  file, mapping, preview, selected, mappingChanged, reading, confirming, downloading, uploadError,
  error, busy, reviewedRows, valid, allSelected, choose, changeMapping, refresh, associate, toggle,
  toggleAll, downloadTemplate, confirm,
} = useRecipeImport()

const router = useRouter()
type IngredientReview = NonNullable<(typeof reviewedRows.value)[number]['ingredient_review']>[number]
const ingredientDialogOpen = ref(false)
const currentIngredient = ref<IngredientReview | null>(null)

function associateClosest(ingredient: IngredientReview): void {
  if (ingredient.options.length === 1) {
    void associate(ingredient.key, ingredient.options[0]!.id)
  } else if (ingredient.options.length > 1) {
    currentIngredient.value = ingredient
    ingredientDialogOpen.value = true
  }
}

function chooseSuggestion(id: string): void {
  if (!currentIngredient.value) return
  ingredientDialogOpen.value = false
  void associate(currentIngredient.value.key, id)
}

async function saveImport(): Promise<void> {
  const notice = await confirm()
  if (notice) {
    await router.replace({ name: RECIPES_OVERVIEW_ROUTE_NAME, state: { recipeImportNotice: notice } })
  }
}

const headerOptions = computed(() => (preview.value?.headers ?? [])
  .filter(Boolean)
  .map((header) => ({ label: header, value: encodeHeader(header) })))
const optionalOptions = computed(() => [{ label: 'Não importar', value: null }, ...headerOptions.value])
const page = ref(1)
const pageSize = 20
const orderedRows = computed(() => {
  const priority = (row: (typeof reviewedRows.value)[number]) => selected.value.has(row.id) && row.warnings.length > 0
  return [...reviewedRows.value.filter(priority), ...reviewedRows.value.filter((row) => !priority(row))]
})
const needsCategoryReview = computed(() => reviewedRows.value.some((row) => row.category_action))
const pageRows = computed(() => orderedRows.value.slice((page.value - 1) * pageSize, page.value * pageSize))
const rowsNoun = (total: number) => total === 1 ? 'ficha' : 'fichas'
watch(reviewedRows, () => { page.value = 1 })

function toggleValidSelection(): void {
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
      <RouterLink v-slot="{ navigate }" :to="{ name: RECIPES_OVERVIEW_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" :disabled="confirming" @click="navigate">Voltar para Fichas Técnicas</BaseButton>
      </RouterLink>
      <h1 id="import-title" class="mt-6 text-3xl font-bold tracking-tight text-text">Importar fichas técnicas</h1>
      <p class="mt-1 text-sm text-text-muted">
        Envie um CSV ou Excel no modelo de ficha técnica. Se o rendimento estiver em branco, o sistema usa 1 porção. Os dados financeiros são opcionais.
      </p>
    </header>

    <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>

    <section aria-labelledby="import-file-title" class="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-4 sm:p-6">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 id="import-file-title" class="text-sm font-bold text-text">Arquivo de fichas técnicas</h2>
          <p class="text-xs text-text-muted">Use um bloco por prato. As categorias e os insumos precisam estar ativos no sistema.</p>
        </div>
        <BaseButton variant="secondary" size="sm" :leading-icon="Download" :loading="downloading" @click="downloadTemplate">
          Baixar modelo Excel
        </BaseButton>
      </div>
      <RecipeImportUpload :file="file" :reading="reading" :disabled="busy" :error="uploadError" @choose="choose" />
    </section>

    <section v-if="preview" aria-labelledby="import-columns-title" class="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-4 sm:p-6">
      <div>
        <h2 id="import-columns-title" class="text-sm font-bold text-text">Colunas dos ingredientes</h2>
        <p class="text-xs text-text-muted">Confira as colunas reconhecidas e associe os campos que faltam.</p>
      </div>
      <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <BaseField
          v-for="field in fields"
          :key="field.key"
          :label="field.label"
          :required="!field.optional"
          :error="columnError(field.key)"
        >
          <BaseSelect
            :model-value="encodeHeader(mapping[field.key])"
            :options="field.optional ? optionalOptions : headerOptions"
            :placeholder="field.optional ? 'Não importar' : 'Selecione uma coluna'"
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
          <h2 id="import-review-title" class="text-sm font-bold text-text">Conferência das fichas</h2>
          <p class="text-xs text-text-muted">{{ valid.length }} válidas de {{ reviewedRows.length }} fichas. Selecione as que deseja cadastrar.</p>
        </div>
        <BaseButton variant="secondary" size="sm" :disabled="!valid.length || busy" @click="toggleValidSelection">
          {{ allSelected ? 'Desmarcar válidas' : 'Selecionar válidas' }}
        </BaseButton>
      </div>

      <div class="overflow-hidden rounded-2xl border border-border bg-surface">
        <BaseTable class="rounded-none! border-0!" :columns="columns" :rows="pageRows" :row-key="(row) => String(row.id)" caption="Prévia da importação de fichas técnicas">
          <template #cell-select="{ row }">
            <BaseCheckbox v-if="row.status === 'valid'" :model-value="selected.has(row.id)" :disabled="busy" @update:model-value="toggle(row.id, $event)">
              <span class="sr-only">Selecionar {{ row.name }}</span>
            </BaseCheckbox>
            <span v-else class="text-text-muted">—</span>
          </template>
          <template #cell-name="{ row }"><p class="font-semibold text-text">{{ row.name }}</p></template>
          <template #cell-items="{ row }">
            <details v-if="row.composition.length" class="min-w-40 text-xs">
              <summary class="cursor-pointer font-semibold focus-visible:outline-2 focus-visible:outline-primary">
                {{ row.items }} {{ row.items === 1 ? 'insumo' : 'insumos' }}
              </summary>
              <ul class="mt-2 space-y-2">
                <li v-for="line in row.composition" :key="line.name">
                  <span class="font-semibold">{{ line.name }}</span>
                  <p class="text-text-muted">Bruto {{ line.gross }} {{ line.unit }} · Líquido {{ line.net }} {{ line.unit }}</p>
                </li>
              </ul>
            </details>
            <span v-else-if="!row.ingredient_review?.length">—</span>
            <div v-for="ingredient in row.ingredient_review" :key="ingredient.key" class="mt-2 min-w-48 space-y-1">
              <p class="text-xs font-semibold">{{ ingredient.name }} ({{ ingredient.unit }})</p>
              <p v-if="ingredient.selected" class="text-xs text-text-muted">No estoque: {{ ingredient.selected.name }}</p>
              <BaseButton
                v-else-if="ingredient.options.length"
                variant="secondary"
                size="sm"
                :disabled="busy"
                @click="associateClosest(ingredient)"
              >
                Associar insumo
              </BaseButton>
              <p v-else class="text-xs text-text-muted">Nenhum insumo ativo com nome próximo e unidade compatível.</p>
            </div>
          </template>
          <template #cell-status="{ row }">
            <div class="min-w-36 space-y-1">
              <BaseBadge :tone="statuses[row.status].tone" dot>{{ statuses[row.status].label }}</BaseBadge>
              <p v-for="message in row.errors" :key="message" class="text-xs text-text-muted">{{ message }}</p>
              <RouterLink
                v-if="row.category_action === 'reactivate' && row.can_manage_category"
                :to="{ name: RECIPE_CATEGORIES_ROUTE_NAME }"
                target="_blank"
                rel="noopener"
                class="inline-block text-xs font-semibold text-primary underline"
              >
                Reativar categoria (nova aba)
              </RouterLink>
              <p v-for="warning in row.warnings" :key="warning" class="text-xs text-amber">{{ warning }}</p>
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
        <RouterLink v-slot="{ navigate }" :to="{ name: RECIPES_OVERVIEW_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" size="sm" :disabled="confirming" @click="navigate">Cancelar</BaseButton>
        </RouterLink>
        <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
          <p class="text-xs text-text-muted" aria-live="polite">{{ selected.size }} de {{ valid.length }} fichas válidas selecionadas</p>
          <BaseButton :disabled="!selected.size || busy" :loading="confirming" @click="saveImport">
            {{ selected.size === 0 ? 'Cadastrar fichas' : selected.size === 1 ? 'Cadastrar 1 ficha' : `Cadastrar ${selected.size} fichas` }}
          </BaseButton>
        </div>
      </footer>
    </section>
    <BaseAlert v-else-if="preview && !mappingChanged && !preview.missing.length" tone="warning" live>
      O arquivo não contém fichas para importar.
    </BaseAlert>
    <BaseDialog v-model:open="ingredientDialogOpen" title="Associar insumo" size="sm">
      <p class="mb-3 text-sm text-text-muted">
        Escolha o insumo do estoque correspondente a {{ currentIngredient?.name }}.
      </p>
      <ul class="space-y-2">
        <li v-for="option in currentIngredient?.options" :key="option.id">
          <BaseButton variant="secondary" size="sm" class="w-full" :disabled="busy" @click="chooseSuggestion(option.id)">
            {{ option.name }}
          </BaseButton>
        </li>
      </ul>
      <template #footer>
        <BaseButton variant="secondary" size="sm" @click="ingredientDialogOpen = false">Cancelar</BaseButton>
      </template>
    </BaseDialog>
  </section>
</template>
