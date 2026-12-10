<script setup lang="ts">
import { ArrowLeft, Download, Upload } from '@lucide/vue'
import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref } from 'vue'
import { RouterLink } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton } from '@/shared/components'

import { inventoryKeys } from '../constants'
import { importService, type ImportPreview } from '../import-service'
import { INVENTORY_OVERVIEW_ROUTE_NAME } from '../route'

const fields = [
  ['name', 'Nome'], ['sku', 'SKU (opcional)'], ['category', 'Categoria'], ['unit', 'Unidade'],
  ['min_stock', 'Estoque mínimo'], ['max_stock', 'Estoque máximo'], ['initial_stock', 'Saldo inicial'],
  ['initial_cost', 'Custo inicial total (obrigatório se houver saldo)'],
] as const
const required = new Set(['name', 'category', 'unit', 'min_stock', 'max_stock', 'initial_stock'])
const file = ref<File | null>(null)
const mapping = ref<Record<string, string>>({})
const preview = ref<ImportPreview | null>(null)
const selected = ref<number[]>([])
const busy = ref(false)
const error = ref('')
const success = ref('')
const queryClient = useQueryClient()
const valid = computed(() => preview.value?.rows.filter((row) => row.status === 'valid') ?? [])
const allSelected = computed(() => valid.value.length > 0 && selected.value.length === valid.value.length)

function chooseFile(event: Event): void {
  file.value = (event.target as HTMLInputElement).files?.[0] ?? null
  preview.value = null
  mapping.value = {}
  selected.value = []
  error.value = ''
  success.value = ''
}

async function downloadTemplate(): Promise<void> {
  try {
    const blob = await importService.template()
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'modelo-insumos.csv'
    link.click()
    URL.revokeObjectURL(url)
  } catch (cause) { error.value = toApiError(cause).message }
}

async function inspect(): Promise<void> {
  if (!file.value || busy.value) return
  busy.value = true
  error.value = ''
  success.value = ''
  try {
    preview.value = await importService.preview(file.value, mapping.value)
    mapping.value = { ...preview.value.mapping }
    selected.value = []
  } catch (cause) { error.value = toApiError(cause).message }
  finally { busy.value = false }
}

function changeMapping(field: string, event: Event): void {
  mapping.value = { ...mapping.value, [field]: (event.target as HTMLSelectElement).value }
  if (preview.value) preview.value = { ...preview.value, rows: [], missing: [] }
  selected.value = []
}

function toggle(line: number): void {
  selected.value = selected.value.includes(line) ? selected.value.filter((n) => n !== line) : [...selected.value, line]
}

function toggleAll(): void {
  selected.value = allSelected.value ? [] : valid.value.map((row) => row.line)
}

async function confirm(): Promise<void> {
  if (!file.value || !preview.value || !selected.value.length || busy.value) return
  busy.value = true
  error.value = ''
  try {
    const count = await importService.confirm(file.value, mapping.value, preview.value.file_hash, selected.value)
    success.value = `${count} insumo${count === 1 ? '' : 's'} cadastrado${count === 1 ? '' : 's'} com sucesso.`
    preview.value = null
    selected.value = []
    await queryClient.invalidateQueries({ queryKey: inventoryKeys.all, refetchType: 'none' })
  } catch (cause) {
    error.value = toApiError(cause).message
    preview.value = null // A changed item needs a fresh review before retrying.
    selected.value = []
  } finally { busy.value = false }
}
</script>

<template>
  <section class="flex flex-col gap-6" aria-labelledby="import-title">
    <header>
      <RouterLink :to="{ name: INVENTORY_OVERVIEW_ROUTE_NAME }" class="inline-flex min-h-11 items-center gap-2 text-sm text-primary hover:underline">
        <ArrowLeft class="size-4" aria-hidden="true" /> Voltar ao estoque
      </RouterLink>
      <h1 id="import-title" class="text-2xl font-bold text-text">Importar insumos</h1>
      <p class="mt-1 text-sm text-text-muted">Envie um CSV ou Excel (.xlsx), associe as colunas e confira cada insumo antes de cadastrar.</p>
    </header>

    <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
    <BaseAlert v-if="success" tone="success" live>{{ success }}</BaseAlert>

    <div class="space-y-5 rounded-2xl border border-border bg-surface p-5 shadow-field">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 class="font-semibold text-text">1. Escolha o arquivo</h2>
          <p class="text-sm text-text-muted">Até 5 MB e 5.000 linhas. Categorias devem existir e estar ativas.</p>
        </div>
        <BaseButton variant="secondary" :leading-icon="Download" @click="downloadTemplate">Baixar modelo CSV</BaseButton>
      </div>
      <label class="block text-sm font-medium text-text" for="ingredient-file">Arquivo CSV ou XLSX</label>
      <input id="ingredient-file" type="file" accept=".csv,.xlsx" class="block w-full rounded-xl border border-border p-3 text-sm text-text file:mr-4" @change="chooseFile" />
      <BaseButton :leading-icon="Upload" :disabled="!file || busy" @click="inspect">{{ busy ? 'Processando…' : 'Ler e conferir arquivo' }}</BaseButton>
    </div>

    <div v-if="preview" class="space-y-4 rounded-2xl border border-border bg-surface p-5 shadow-field">
      <h2 class="font-semibold text-text">2. Associe as colunas</h2>
      <p class="text-sm text-text-muted">Selecione a coluna correspondente a cada campo e atualize a prévia. Campos opcionais podem ficar vazios.</p>
      <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <label v-for="[field, label] in fields" :key="field" class="flex flex-col gap-1 text-sm font-medium text-text">
          {{ label }}
          <select :value="mapping[field] ?? ''" class="min-h-11 rounded-xl border border-border bg-surface px-3 text-text" @change="changeMapping(field, $event)">
            <option value="">{{ required.has(field) ? 'Selecione uma coluna' : 'Não importar' }}</option>
            <option v-for="header in preview.headers" :key="header" :value="header">{{ header }}</option>
          </select>
        </label>
      </div>
      <BaseButton variant="secondary" :disabled="busy" @click="inspect">Atualizar prévia</BaseButton>
      <BaseAlert v-if="preview.missing.length" tone="warning" live>Associe os campos obrigatórios para visualizar as linhas.</BaseAlert>
    </div>

    <div v-if="preview?.rows.length" class="overflow-hidden rounded-2xl border border-border bg-surface shadow-field">
      <div class="flex flex-wrap items-center justify-between gap-3 p-5">
        <div>
          <h2 class="font-semibold text-text">3. Revise e selecione</h2>
          <p class="text-sm text-text-muted">{{ valid.length }} válidas · {{ preview.rows.length - valid.length }} repetidas ou com erros. Repetidas não serão alteradas.</p>
        </div>
        <BaseButton variant="secondary" :disabled="!valid.length" @click="toggleAll">{{ allSelected ? 'Desmarcar válidas' : 'Selecionar válidas' }}</BaseButton>
      </div>
      <div class="overflow-x-auto">
        <table class="w-full min-w-[650px] text-left text-sm">
          <thead class="border-y border-border bg-surface-muted text-text-muted"><tr><th class="p-3">Importar</th><th class="p-3">Linha</th><th class="p-3">Nome</th><th class="p-3">Categoria</th><th class="p-3">Unidade</th><th class="p-3">Situação</th></tr></thead>
          <tbody>
            <tr v-for="row in preview.rows" :key="row.line" class="border-b border-border text-text">
              <td class="p-3"><input v-if="row.status === 'valid'" type="checkbox" :checked="selected.includes(row.line)" :aria-label="`Selecionar linha ${row.line}`" class="size-5" @change="toggle(row.line)" /></td>
              <td class="p-3">{{ row.line }}</td><td class="p-3">{{ row.values.name }}</td><td class="p-3">{{ row.values.category }}</td><td class="p-3">{{ row.values.unit }}</td>
              <td class="p-3"><span :class="row.status === 'valid' ? 'text-primary' : 'text-danger'">{{ row.status === 'valid' ? 'Válida' : row.status === 'duplicate' ? 'Repetida' : 'Corrigir' }}</span><p v-for="message in row.errors" :key="message" class="text-xs text-text-muted">{{ message }}</p></td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="p-5"><BaseButton :disabled="!selected.length || busy" @click="confirm">{{ busy ? 'Cadastrando…' : `Cadastrar ${selected.length} selecionados` }}</BaseButton></div>
    </div>
  </section>
</template>
