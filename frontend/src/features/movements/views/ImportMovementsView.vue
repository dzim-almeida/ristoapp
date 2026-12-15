<script setup lang="ts">
import { ArrowLeft, Download } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useQueryClient } from '@tanstack/vue-query'
import { RouterLink, useRouter } from 'vue-router'

import ImportItemsUpload from '@/features/inventory/components/ImportItemsUpload.vue'
import { http } from '@/shared/api/client'
import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseBadge, BaseButton, BaseCheckbox, BaseField, BaseSelect, BaseTable, BaseTableFooter } from '@/shared/components'

const router = useRouter()
const queryClient = useQueryClient()
const fields = [
  { key: 'type', label: 'Tipo', required: true },
  { key: 'item', label: 'Insumo', required: true },
  { key: 'unit', label: 'Unidade', required: true },
  { key: 'quantity', label: 'Quantidade', required: true },
  { key: 'cost', label: 'Custo total' },
  { key: 'reason', label: 'Motivo' },
  { key: 'notes', label: 'Observações' },
]
const columns = [
  { key: 'select', label: 'Importar' }, { key: 'line', label: 'Linha' },
  { key: 'movement', label: 'Movimentação' }, { key: 'status', label: 'Situação' },
]
interface ImportRow {
  line: number
  status: 'valid' | 'invalid' | 'duplicate'
  values: Record<string, string>
  errors: string[]
}
interface Preview {
  purchase_report?: boolean
  headers: string[]
  mapping: Record<string, string>
  missing: string[]
  rows: ImportRow[]
  file_hash: string
}

const prefix = '/inventory/movements/import'
const file = ref<File | null>(null)
const preview = ref<Preview | null>(null)
const mapping = ref<Record<string, string>>({})
const selected = ref(new Set<number>())
const busy = ref(false)
const reading = ref(false)
const error = ref('')
const page = ref(1)
const size = 20
const dirty = computed(() => Object.keys(mapping.value).some((key) => mapping.value[key] !== preview.value?.mapping[key]))
const valid = computed(() => preview.value?.rows.filter((row) => row.status === 'valid') ?? [])
const pageRows = computed(() => preview.value?.rows.slice((page.value - 1) * size, page.value * size) ?? [])
const noun = (count: number) => count === 1 ? 'linha' : 'linhas'

const confirming = ref(false)
const downloading = ref(false)
const headers = computed(() => (preview.value?.headers ?? []).filter(Boolean).map((header) => ({
  label: header, value: 'column:' + header,
})))
function isRequired(field: (typeof fields)[number]): boolean {
  return preview.value?.purchase_report ? ['item', 'quantity', 'cost'].includes(field.key) : Boolean(field.required)
}

const optionalHeaders = computed(() => [{ label: 'Não importar', value: null }, ...headers.value])
const allSelected = computed(() => valid.value.length > 0 && selected.value.size === valid.value.length)

function toggleValidSelection(): void {
  selected.value = new Set(allSelected.value ? [] : valid.value.map((row) => row.line))
}

function columnError(key: string): string | undefined {
  return !dirty.value && preview.value?.missing.includes(key) ? 'Selecione uma coluna.' : undefined
}

function form(): FormData {
  const data = new FormData()
  if (file.value) data.append('file', file.value)
  data.append('mapping', JSON.stringify(mapping.value))
  return data
}
const options = { headers: { 'Content-Type': undefined }, timeout: 120000 }
async function refresh(): Promise<void> {
  if (!file.value || busy.value) return
  busy.value = reading.value = true
  error.value = ''
  const data = form()
  preview.value = null
  selected.value = new Set()
  page.value = 1
  try {
    const response = await http.post<{ data: Preview }>(prefix + '/preview', data, options)
    preview.value = response.data.data
    mapping.value = { ...preview.value.mapping }
  } catch (cause) {
    error.value = toApiError(cause).message
  } finally {
    busy.value = reading.value = false
  }
}

function choose(chosen: File): void {
  if (busy.value) return
  if (!/\.(csv|xlsx)$/i.test(chosen.name) || chosen.size > 5 * 1024 * 1024) {
    error.value = 'Escolha um CSV ou Excel (.xlsx) de até 5 MB.'
    return
  }
  file.value = chosen
  mapping.value = {}
  void refresh()
}
function changeColumn(field: string, value: string | null): void {
  mapping.value = { ...mapping.value, [field]: value?.slice(7) ?? '' }
  selected.value = new Set()
}
function toggle(line: number, checked: boolean): void {
  if (checked) selected.value.add(line)
  else selected.value.delete(line)
}
async function download(): Promise<void> {
  if (downloading.value) return
  downloading.value = true
  error.value = ''
  try {
    const { data } = await http.get<Blob>(prefix + '/template', { responseType: 'blob' })
    const url = URL.createObjectURL(data)
    const link = document.createElement('a')
    link.href = url
    link.download = 'modelo-movimentacoes.csv'
    link.click()
    URL.revokeObjectURL(url)
  } catch (cause) {
    error.value = toApiError(cause).message
  } finally {
    downloading.value = false
  }
}

async function confirm(): Promise<void> {
  if (!preview.value || dirty.value || !selected.value.size || busy.value) return
  busy.value = confirming.value = true
  error.value = ''
  const data = form()
  data.append('file_hash', preview.value.file_hash)
  data.append('lines', JSON.stringify([...selected.value]))
  try {
    const response = await http.post<{ data: { created: number } }>(prefix + '/confirm', data, options)
    const count = response.data.data.created
    void queryClient.invalidateQueries({ queryKey: ['inventory'] })
    await router.replace({
      name: 'movimentacoes',
      state: { movementImportNotice: count === 1 ? '1 movimentação importada.' : `${count} movimentações importadas.` },
    })
  } catch (cause) {
    preview.value = null
    selected.value = new Set()
    error.value = toApiError(cause).message
  } finally {
    busy.value = confirming.value = false
  }
}
</script>

<template>
  <section aria-labelledby="import-title" class="flex min-w-0 flex-col gap-6">
    <header>
      <RouterLink v-slot="{ navigate }" :to="{ name: 'movimentacoes' }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" :disabled="confirming" @click="navigate">
          Voltar para Movimentações
        </BaseButton>
      </RouterLink>
      <h1 id="import-title" class="mt-6 text-3xl font-bold tracking-tight text-text">Importar movimentações</h1>
      <p class="mt-1 text-sm text-text-muted">Envie sua planilha, associe as colunas e confira as movimentações antes de cadastrar.</p>
    </header>
    <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>

    <section aria-labelledby="import-file-title" class="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-4 sm:p-6">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 id="import-file-title" class="text-sm font-bold text-text">Arquivo de movimentações</h2>
          <p class="text-xs text-text-muted">Aceita o modelo de movimentações e relatórios de compras do CMV. No Excel, o sistema lê a primeira aba.</p>
        </div>
        <BaseButton variant="secondary" size="sm" :leading-icon="Download" :loading="downloading" @click="download">Baixar modelo CSV</BaseButton>
      </div>
      <ImportItemsUpload :file="file" :reading="reading" :disabled="busy" error="" max-rows="500" @choose="choose" />
    </section>

    <section v-if="preview" aria-labelledby="import-columns-title" class="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-4 sm:p-6">
      <div>
        <h2 id="import-columns-title" class="text-sm font-bold text-text">Colunas da planilha</h2>
        <p class="text-xs text-text-muted">Confira as colunas reconhecidas e associe os campos que faltam.</p>
      </div>
      <BaseAlert v-if="preview.purchase_report" tone="neutral">
        Relatório de compras identificado. Sem coluna de tipo, as linhas entram como Entrada. Sem coluna de unidade, vale a unidade cadastrada no estoque. Confira na prévia antes de cadastrar.
      </BaseAlert>
      <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <BaseField
          v-for="field in fields" :key="field.key" :label="field.label" :required="isRequired(field)"
          :error="columnError(field.key)"
          :hint="field.key === 'cost' ? 'Obrigatório para Entrada.' : field.key === 'reason' ? 'Obrigatório para Saída e Perda.' : undefined"
        >
          <BaseSelect
            :model-value="mapping[field.key] ? 'column:' + mapping[field.key] : null"
            :options="isRequired(field) ? headers : optionalHeaders"
            :placeholder="isRequired(field) ? 'Selecione uma coluna' : 'Não importar'"
            :invalid="Boolean(columnError(field.key))"
            :disabled="busy"
            @update:model-value="changeColumn(field.key, $event)"
          />
        </BaseField>
      </div>
      <BaseAlert v-if="dirty" tone="warning" live>Atualize a prévia para conferir as linhas antes de cadastrar.</BaseAlert>
      <BaseButton v-if="dirty || preview.missing.length" variant="secondary" size="sm" class="self-start" :disabled="busy" @click="refresh">Atualizar prévia</BaseButton>
    </section>
    <BaseButton v-else-if="file && !busy && error" variant="secondary" size="sm" class="self-start" @click="refresh">Atualizar prévia</BaseButton>

    <section v-if="preview && !dirty && preview.rows.length" aria-labelledby="import-review-title" class="flex min-w-0 flex-col gap-4">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 id="import-review-title" class="text-sm font-bold text-text">Conferência das movimentações</h2>
          <p class="text-xs text-text-muted">{{ valid.length }} válidas de {{ preview.rows.length }} linhas. Selecione as que deseja cadastrar.</p>
        </div>
        <BaseButton variant="secondary" size="sm" :disabled="busy || !valid.length" @click="toggleValidSelection">
          {{ allSelected ? 'Desmarcar válidas' : 'Selecionar válidas' }}
        </BaseButton>
      </div>
      <div class="overflow-hidden rounded-2xl border border-border bg-surface">
        <BaseTable class="rounded-none! border-0!" :columns="columns" :rows="pageRows" :row-key="(row) => String(row.line)" caption="Prévia da importação de movimentações">
          <template #cell-select="{ row }">
            <BaseCheckbox v-if="row.status === 'valid'" :model-value="selected.has(row.line)" :disabled="busy" @update:model-value="toggle(row.line, $event)">
              <span class="sr-only">Importar linha {{ row.line }}</span>
            </BaseCheckbox>
          </template>
          <template #cell-movement="{ row }">
            <p>{{ row.values.type }} · {{ row.values.item }}</p>
            <p class="text-xs text-text-muted">{{ row.values.quantity }} {{ row.values.unit }}{{ row.values.cost ? ' · R$ ' + row.values.cost : '' }}</p>
            <p v-if="row.values.reason" class="text-xs text-text-muted">{{ row.values.reason }}</p>
          </template>
          <template #cell-status="{ row }">
            <BaseBadge :tone="row.status === 'valid' ? 'success' : row.status === 'duplicate' ? 'amber' : 'danger'">
              {{ row.status === 'valid' ? 'Válida' : row.status === 'duplicate' ? 'Já importada' : 'Corrigir' }}
            </BaseBadge>
            <p v-for="message in row.errors" :key="message" class="text-xs text-text-muted">{{ message }}</p>
          </template>
        </BaseTable>
        <BaseTableFooter v-model:page="page" :page-size="size" :count="pageRows.length" :total="preview.rows.length" :noun="noun" label="Paginação da prévia" />
      </div>
      <footer class="flex flex-col-reverse gap-3 border-t border-divider pt-4 sm:flex-row sm:items-center sm:justify-between">
        <RouterLink v-slot="{ navigate }" :to="{ name: 'movimentacoes' }" custom>
          <BaseButton variant="secondary" size="sm" :disabled="confirming" @click="navigate">Cancelar</BaseButton>
        </RouterLink>
        <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
          <p class="text-xs text-text-muted" aria-live="polite">{{ selected.size }} de {{ valid.length }} linhas válidas selecionadas</p>
          <BaseButton :disabled="busy || !selected.size" :loading="confirming" @click="confirm">
            {{ selected.size === 0 ? 'Cadastrar movimentações' : selected.size === 1 ? 'Cadastrar 1 movimentação' : `Cadastrar ${selected.size} movimentações` }}
          </BaseButton>
        </div>
      </footer>
    </section>
    <BaseAlert v-else-if="preview && !dirty && !preview.missing.length" tone="warning" live>O arquivo não contém linhas para importar.</BaseAlert>
  </section>
</template>
