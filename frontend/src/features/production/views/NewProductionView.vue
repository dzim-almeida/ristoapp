<script setup lang="ts">
import { ArrowLeft, Check, ClipboardList } from '@lucide/vue'
import { computed, ref } from 'vue'
import { RouterLink } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseCombobox, BaseField, BaseLink, type ComboboxOption } from '@/shared/components'

import OperatorCard from '../components/OperatorCard.vue'
import OperatorStep from '../components/OperatorStep.vue'
import OrderPreviewTable from '../components/OrderPreviewTable.vue'
import SelectedRecipeCard from '../components/SelectedRecipeCard.vue'
import { useOperators } from '../composables/useOperators'
import { useOpenOrders, type OpenFeedback } from '../composables/useOpenOrders'
import { useOrderPreview } from '../composables/useOrderPreview'
import { useOrderSelection } from '../composables/useOrderSelection'
import { useSubRecipeSearch } from '../composables/useSubRecipeSearch'
import { RECIPE_ROUTE_NAME, SELECTION_MAX } from '../constants'
import { PRODUCTION_OVERVIEW_ROUTE_NAME } from '../route'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName, device } = useProductionApi()
const auth = useAuthStore()

const selection = useOrderSelection()
const search = ref('')
// The combobox keeps its own text after a choice: a new key gives an empty field (§9.2)
const searchKey = ref(0)
const suggestions = useSubRecipeSearch(search, selection.chosenIds)
const preview = useOrderPreview(selection.payload)
const opening = useOpenOrders()
const feedback = ref<OpenFeedback | null>(null)
const loadError = ref<string | null>(null)
/** A recipe without shelf life chosen in the search: not added, the warning and its link (V5). */
const blocked = ref<{ id: string; name: string } | null>(null)

async function choose(option: ComboboxOption | null): Promise<void> {
  if (!option) return
  search.value = ''
  searchKey.value += 1
  loadError.value = null
  blocked.value = null
  const withoutShelfLife = suggestions.withoutShelfLife.value.get(String(option.value))
  if (withoutShelfLife) {
    blocked.value = { id: String(option.value), name: withoutShelfLife }
    return
  }
  try {
    await selection.add(String(option.value))
  } catch (error) {
    loadError.value = toApiError(error).message
  }
}

function setQuantity(index: number, quantity: string | null): void {
  feedback.value = null
  selection.setQuantity(index, quantity)
}

function remove(index: number): void {
  feedback.value = null
  selection.remove(index)
}

function clear(): void {
  feedback.value = null
  selection.clear()
}

/** Status of each card: the order of the same index in the preview (§9.3). */
const statuses = computed(() => preview.preview.value?.orders.map((order) => order.status) ?? [])

const count = computed(() => {
  const total = selection.lines.value.length
  return total === 1 ? '1 sub-receita selecionada' : `${total} sub-receitas selecionadas`
})

// The opening would be refused with items short of free stock (D3)
const short = computed(() => preview.preview.value?.can_open === false)
// On the device the opening carries the declared responsible, no PIN (decisions 47 and 50)
const responsibleId = ref<string | null>(null)
const operators = useOperators(ref(device))

const canConfirm = computed(
  () =>
    selection.valid.value &&
    preview.current.value &&
    !short.value &&
    !opening.isPending.value &&
    (!device || responsibleId.value !== null),
)

async function confirm(): Promise<void> {
  const lines = selection.payload.value
  if (!lines || !canConfirm.value) return
  feedback.value = null
  const result = await opening.open(lines, device && responsibleId.value ? { operator_id: responsibleId.value } : undefined)
  if (!result) return
  feedback.value = result
  selection.setErrors(result.lines)
  if (result.reloadPreview) void preview.refetch()
}

const previewError = computed(() => (preview.error.value ? toApiError(preview.error.value).message : null))
</script>

<template>
  <section aria-labelledby="new-production-title" class="flex flex-col gap-6">
    <div>
      <RouterLink v-slot="{ navigate }" :to="{ name: routeName(PRODUCTION_OVERVIEW_ROUTE_NAME) }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Produções</BaseButton>
      </RouterLink>
      <h1 id="new-production-title" class="mt-4 text-3xl font-bold tracking-tight text-text">Nova Produção</h1>
      <p class="mt-1 text-sm text-text-muted">
        Escolha as sub-receitas e o volume de cada uma. Os insumos ficam reservados até a produção ser concluída ou cancelada.
      </p>
    </div>

    <!-- "Buscar Ficha Técnica" (Figma 480:286) -->
    <section aria-labelledby="search-title" class="rounded-2xl border border-border/90 bg-surface p-6 shadow-field">
      <h2 id="search-title" class="text-base font-semibold text-text">Buscar Ficha Técnica</h2>
      <p class="text-xs text-text-muted">Selecione sub-receitas ativas para adicionar à produção</p>
      <!-- The label stays for screen readers only: the Figma has the field alone under the title -->
      <BaseField
        label="Buscar sub-receita"
        class="mt-4 [&>div:first-child>label]:sr-only"
        :hint="selection.full.value ? `Limite de ${SELECTION_MAX} sub-receitas por produção.` : undefined"
        :error="loadError ?? undefined"
      >
        <BaseCombobox
          :key="searchKey"
          :model-value="null"
          :options="suggestions.options.value"
          :search="search"
          :loading="suggestions.loading.value || selection.adding.value"
          :disabled="selection.full.value"
          placeholder="Buscar sub-receita por nome, categoria ou ingrediente..."
          hint="Digite ao menos 2 letras."
          empty-text="Nenhuma sub-receita ativa encontrada."
          @update:model-value="choose"
          @update:search="search = $event"
        />
      </BaseField>
      <BaseAlert v-if="blocked" data-part="recipe-without-shelf-life" class="mt-3 border-amber-border! bg-amber-soft! text-amber!" live>
        <p>
          <strong>{{ blocked.name }}</strong> está sem validade. Cadastre a validade na ficha técnica para abrir esta produção (admin ou
          estoquista).
        </p>
        <BaseLink :to="{ name: routeName(RECIPE_ROUTE_NAME), params: { recipeId: blocked.id } }" external size="sm" class="mt-1">Abrir ficha técnica</BaseLink>
      </BaseAlert>
    </section>

    <!-- "Pedidos": one card per recipe; the code only exists after the opening (decision 33) -->
    <section aria-labelledby="orders-title" class="rounded-2xl border border-border/90 bg-surface p-6 shadow-field">
      <header class="flex flex-wrap items-start justify-between gap-3 border-b border-divider pb-4">
        <div class="flex items-start gap-3">
          <span class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-primary text-white">
            <ClipboardList class="size-5" aria-hidden="true" />
          </span>
          <div>
            <h2 id="orders-title" class="text-base font-semibold text-text">Pedidos</h2>
            <p class="text-xs text-text-muted">Preparos selecionados para entrar em linha de produção</p>
          </div>
        </div>
        <!-- "1 receitas selecionadas" of the Figma, with the number in bold -->
        <p data-part="selected-count" class="text-xs text-text-body">
          <strong class="font-bold text-text">{{ selection.lines.value.length }}</strong>
          {{ selection.lines.value.length === 1 ? 'sub-receita selecionada' : 'sub-receitas selecionadas' }}
        </p>
      </header>
      <p v-if="selection.lines.value.length === 0" data-part="empty" class="py-8 text-center text-sm text-text-muted">
        Nenhuma sub-receita selecionada. Use a busca acima para começar.
      </p>
      <ul v-else class="mt-4 flex flex-col gap-3">
        <li v-for="(line, index) in selection.lines.value" :key="line.recipe.id">
          <SelectedRecipeCard
            :line="line"
            :status="statuses[index] ?? null"
            :disabled="opening.isPending.value"
            @update:quantity="setQuantity(index, $event)"
            @remove="remove(index)"
          />
        </li>
      </ul>
    </section>

    <!-- Between "Pedidos" and "Responsável" (decision 10); only with a selection -->
    <OrderPreviewTable
      v-if="selection.lines.value.length > 0"
      :preview="preview.preview.value"
      :loading="preview.loading.value"
      :error="previewError"
      @retry="preview.refetch"
    />

    <!-- The device (preview 01): who opens is chosen here, without PIN -->
    <section
      v-if="device"
      data-part="responsible"
      aria-labelledby="responsible-title"
      class="rounded-2xl border border-border/90 bg-surface p-6 shadow-field"
    >
      <h2 id="responsible-title" class="text-base font-semibold text-text">Responsável</h2>
      <p class="text-xs text-text-muted">Quem está abrindo estas ordens. Pode ser trocado ao concluir.</p>
      <div class="mt-4">
        <OperatorStep
          v-model="responsibleId"
          :operators="operators.operators.value"
          :load-error="operators.error.value"
          mode="declared"
          hint="Sem PIN na abertura. Quem concluir ou cancelar com PIN passa a ser o responsável."
          @retry="operators.reload"
        />
      </div>
    </section>
    <OperatorCard v-else :name="auth.user?.name ?? ''" :role="auth.role ?? ''" />

    <BaseAlert v-if="feedback?.alert" tone="danger" live>
      <p>{{ feedback.alert }}</p>
      <ul v-if="feedback.details.length > 0" data-part="shortages" class="mt-1 list-disc pl-5">
        <li v-for="detail in feedback.details" :key="detail">{{ detail }}</li>
      </ul>
    </BaseAlert>

    <footer class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div class="flex items-center gap-4">
        <RouterLink v-slot="{ navigate }" :to="{ name: routeName(PRODUCTION_OVERVIEW_ROUTE_NAME) }" custom>
          <BaseButton variant="secondary" @click="navigate">Cancelar</BaseButton>
        </RouterLink>
        <button
          v-if="selection.lines.value.length > 0"
          type="button"
          data-part="clear"
          class="text-sm text-text-body underline underline-offset-2 hover:text-text focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          @click="clear"
        >
          Limpar seleção
        </button>
      </div>
      <div class="flex flex-col items-stretch gap-2 sm:flex-row sm:items-center sm:gap-4">
        <p v-if="short" data-part="confirm-hint" class="text-xs text-danger-text">Há insumos sem saldo livre suficiente.</p>
        <p class="text-sm font-semibold text-text">{{ count }}</p>
        <BaseButton :leading-icon="Check" :loading="opening.isPending.value" :disabled="!canConfirm" @click="confirm">
          Confirmar Pedido de Produção
        </BaseButton>
      </div>
    </footer>
  </section>
</template>
