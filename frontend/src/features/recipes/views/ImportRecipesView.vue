<script setup lang="ts">
import { ArrowLeft, CircleCheck, CircleX, Download, FileText, Info, LoaderCircle, RefreshCw, TriangleAlert } from '@lucide/vue'
import { useEventListener } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { onBeforeRouteLeave, RouterLink } from 'vue-router'

import { BaseActionBar, BaseAlert, BaseButton, BaseConfirmDialog, BaseStatCard } from '@/shared/components'

import RecipeImportGuide from '../components/RecipeImportGuide.vue'
import RecipeImportMissingItems from '../components/RecipeImportMissingItems.vue'
import RecipeImportResult from '../components/RecipeImportResult.vue'
import RecipeImportTable from '../components/RecipeImportTable.vue'
import RecipeImportUnassigned from '../components/RecipeImportUnassigned.vue'
import RecipeImportUpload from '../components/RecipeImportUpload.vue'
import { useRecipeImport } from '../composables/useRecipeImport'
import { useRecipesApi } from '../composables/useRecipesApi'
import { RECIPES_OVERVIEW_ROUTE_NAME } from '../route'
import type { ImportStatus } from '../types'
import { dishesCount, joinNames, recipesByType, recipesCount } from '../utils'

const {
  file, preview, result, selected, notice, reading, confirming, downloading, stale, uploadFailure, confirmFailure,
  templateFailure, fileCount, busy, phase, recipes, importable, reset, choose, retry, recheck, toggle, undoDrag, toggleAll,
  confirm, downloadTemplate,
} = useRecipeImport()
const { isAdmin } = useRecipesApi()

const contents = computed(() => (preview.value ? recipesByType(preview.value.productions.length, preview.value.dishes.length) : ''))
const count = (status: ImportStatus) => recipes.value.filter((recipe) => recipe.status === status).length
const cards = computed(() => {
  const existing = count('existing')
  return [
    { label: 'Prontas', value: count('ready'), caption: 'Já marcadas para cadastrar', icon: CircleCheck, tone: 'success' as const },
    { label: 'Com aviso', value: count('warning'), caption: 'Entram, mas vale conferir', icon: TriangleAlert, tone: 'amber' as const },
    { label: 'Com erro', value: count('error'), caption: 'Não entram: corrija no Excel', icon: CircleX, tone: 'brand' as const },
    {
      label: existing === 1 ? 'Já cadastrada' : 'Já cadastradas',
      value: existing,
      caption: existing === 1 ? 'Será ignorada' : 'Serão ignoradas',
      icon: FileText,
      tone: 'neutral' as const,
    },
  ]
})

// --- selection and bar ---------------------------------------------------------------------------------

const marked = computed(() => recipes.value.filter((recipe) => selected.value.has(recipe.id)))
const markedProductions = computed(() => marked.value.filter((recipe) => 'shelf_lives' in recipe).length)
const markedByType = computed(() => recipesByType(markedProductions.value, marked.value.length - markedProductions.value))
const barStatus = computed(() => {
  if (confirming.value) return 'Não feche esta página.'
  if (importable.value.length === 0) return 'Corrija os erros no Excel e envie de novo.'
  if (marked.value.length === 0) return 'Nenhuma ficha marcada.'
  return `${recipesCount(marked.value.length)} ${marked.value.length === 1 ? 'marcada' : 'marcadas'}: ${markedByType.value}`
})
const confirmLabel = computed(() => {
  if (marked.value.length === 0) return 'Cadastrar fichas'
  return `${confirming.value ? 'Cadastrando' : 'Cadastrar'} ${recipesCount(marked.value.length)}`
})

const draggedTitle = computed(() => {
  const dragged = notice.value?.dragged ?? []
  const one = dragged.length === 1
  if (dragged.some((recipe) => 'shelf_lives' in recipe)) {
    return `${recipesCount(dragged.length)} ${one ? 'foi desmarcada' : 'foram desmarcadas'} junto`
  }
  return `${dishesCount(dragged.length)} ${one ? 'foi desmarcado' : 'foram desmarcados'} junto`
})
const draggedText = computed(() => {
  if (!notice.value) return ''
  const names = joinNames(notice.value.dragged.map((recipe) => recipe.name))
  return `${names} ${notice.value.dragged.length === 1 ? 'usa' : 'usam'} ${notice.value.production.name}, que ainda não existe no RistoApp.`
})

// --- confirmation --------------------------------------------------------------------------------------

const asking = ref(false)
const markedWarnings = computed(() => marked.value.filter((recipe) => recipe.status === 'warning').length)
const orphans = computed(() => preview.value?.unassigned.length ?? 0)
function save(): void {
  asking.value = false
  void confirm()
}
const withError = computed(() => recipes.value.filter((recipe) => recipe.status === 'error'))
const unmarked = computed(() => importable.value.filter((recipe) => !selected.value.has(recipe.id)))

// The result is another page for who reads it: from the top
watch(phase, (current) => {
  if (current === 'result') window.scrollTo?.({ top: 0 })
})

// Leaving while it saves would hide whether the recipes entered (§6.6)
onBeforeRouteLeave(() => !confirming.value)
useEventListener(window, 'beforeunload', (event: BeforeUnloadEvent) => {
  if (!confirming.value) return
  event.preventDefault()
  event.returnValue = ''
})
</script>

<template>
  <section aria-labelledby="import-title" class="flex min-w-0 flex-col gap-6">
    <header>
      <RouterLink v-slot="{ navigate }" :to="{ name: RECIPES_OVERVIEW_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" :disabled="confirming" @click="navigate">Voltar para Fichas Técnicas</BaseButton>
      </RouterLink>
      <h1 id="import-title" class="mt-6 text-3xl font-bold tracking-tight text-text">Importar fichas técnicas</h1>
      <p class="mt-1 text-sm text-text-muted">
        {{
          phase === 'result'
            ? 'Importação concluída.'
            : 'Cadastre pratos e produções de uma vez. Baixe o modelo, preencha no Excel e confira tudo aqui antes de cadastrar.'
        }}
      </p>
    </header>

    <RecipeImportResult v-if="phase === 'result' && result" :result="result" :with-error="withError" :unmarked="unmarked" @again="reset" />

    <template v-else>
      <RecipeImportGuide v-if="phase === 'upload'" :downloading="downloading" :error="templateFailure" @download="downloadTemplate" />

      <section aria-labelledby="import-file-title" class="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-4 sm:p-6">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div class="min-w-0">
            <h2 id="import-file-title" class="text-sm font-bold text-text">
              {{ phase === 'upload' ? '2. Envie o arquivo preenchido' : 'Arquivo de fichas técnicas' }}
            </h2>
            <p class="mt-1 text-xs text-text-muted">
              {{
                phase === 'upload'
                  ? 'Nada é cadastrado agora: primeiro você confere ficha por ficha.'
                  : 'Corrigiu a planilha? Troque o arquivo e a conferência é refeita.'
              }}
            </p>
          </div>
          <BaseButton v-if="phase === 'preview'" variant="secondary" size="sm" :leading-icon="Download" :loading="downloading" :disabled="confirming" @click="downloadTemplate">
            Baixar modelo Excel
          </BaseButton>
        </div>
        <BaseAlert v-if="phase === 'preview' && templateFailure" tone="danger" live>{{ templateFailure }}</BaseAlert>
        <RecipeImportUpload
          :file="file"
          :contents="contents"
          :reading="reading"
          :disabled="busy"
          :failure="uploadFailure"
          :downloading="downloading"
          @choose="choose"
          @retry="retry"
          @download="downloadTemplate"
        />
      </section>

      <BaseAlert v-if="phase === 'upload'" tone="neutral" :icon="Info">
        A importação só cadastra fichas novas. As que já existem são ignoradas, e insumos que faltam precisam ser cadastrados antes
        no Estoque.
      </BaseAlert>
    </template>

    <template v-if="phase === 'preview' && preview">
      <RecipeImportMissingItems v-if="preview.missing_items.length" :items="preview.missing_items" :reading="reading" :disabled="busy" @recheck="recheck" />
      <RecipeImportUnassigned v-if="preview.unassigned.length" :lines="preview.unassigned" />

      <ul class="grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-4" aria-label="Situação das fichas do arquivo">
        <li v-for="card in cards" :key="card.icon.name">
          <BaseStatCard :label="card.label" :value="card.value" :caption="card.caption" :icon="card.icon" :tone="card.tone" compact />
        </li>
      </ul>

      <RecipeImportTable
        :key="fileCount"
        :preview="preview"
        :selected="selected"
        :all-selected="importable.length > 0 && selected.size === importable.length"
        :disabled="busy"
        :is-admin="isAdmin"
        @toggle="toggle"
        @toggle-all="toggleAll"
      >
        <template #notice>
          <BaseAlert v-if="notice" tone="neutral" :icon="Info" :title="draggedTitle" live data-part="dragged">
            {{ draggedText }}
            <div class="mt-3"><BaseButton variant="secondary" size="sm" @click="undoDrag">Marcar de novo</BaseButton></div>
          </BaseAlert>
        </template>
      </RecipeImportTable>

      <BaseAlert v-if="confirmFailure" :tone="confirmFailure.tone" :title="confirmFailure.title" live data-part="confirm-failure">
        {{ confirmFailure.message }}
        <div v-if="confirmFailure.action === 'recheck'" class="mt-3">
          <BaseButton variant="secondary" size="sm" :leading-icon="RefreshCw" :loading="reading" @click="recheck">Conferir de novo</BaseButton>
        </div>
      </BaseAlert>

      <BaseActionBar label="Cadastro das fichas">
        <template #start>
          <RouterLink v-slot="{ navigate }" :to="{ name: RECIPES_OVERVIEW_ROUTE_NAME }" custom>
            <BaseButton variant="secondary" :disabled="confirming" @click="navigate">Cancelar</BaseButton>
          </RouterLink>
        </template>
        <template #status>{{ barStatus }}</template>
        <template #end>
          <!-- The icon gives the spinner a place beside the text, which stays readable while it saves -->
          <BaseButton
            :disabled="marked.length === 0 || stale || reading || confirming"
            :loading="confirming"
            :leading-icon="confirming ? LoaderCircle : undefined"
            @click="asking = true"
          >
            {{ confirmLabel }}
          </BaseButton>
        </template>
      </BaseActionBar>

      <BaseConfirmDialog
        v-model:open="asking"
        tone="neutral"
        :title="`Cadastrar ${recipesCount(marked.length)}?`"
        :confirm-label="`Cadastrar ${recipesCount(marked.length)}`"
        cancel-label="Voltar"
        @confirm="save"
      >
        <div class="flex flex-col gap-3">
          <p>
            {{ marked.length === 1 ? 'Vai entrar' : 'Vão entrar' }} {{ markedByType }}.
            <template v-if="markedWarnings">{{ recipesCount(markedWarnings) }} {{ markedWarnings === 1 ? 'tem' : 'têm' }} aviso.</template>
          </p>
          <p v-if="orphans">
            {{ orphans === 1 ? '1 linha da planilha não entra' : `${orphans} linhas da planilha não entram` }} em nenhuma ficha.
          </p>
          <p>Não há como desfazer a importação. Depois, cada ficha pode ser editada ou inativada.</p>
        </div>
      </BaseConfirmDialog>
    </template>
  </section>
</template>
