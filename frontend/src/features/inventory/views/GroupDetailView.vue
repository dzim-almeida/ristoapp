<script setup lang="ts">
import { ArrowLeft, Calculator, CircleSlash, Lock, Pencil, Plus } from '@lucide/vue'
import { computed, ref, shallowRef, toRef } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseBadge, BaseButton, BaseConfirmDialog, BaseDialog, BaseEmptyState, BaseTableFooter } from '@/shared/components'

import CategoryFilters from '../components/CategoryFilters.vue'
import CategoryFormDialog from '../components/CategoryFormDialog.vue'
import CmvBadge from '../components/CmvBadge.vue'
import GroupCategoriesTable from '../components/GroupCategoriesTable.vue'
import GroupFormDialog from '../components/GroupFormDialog.vue'
import LinkCategoryDialog from '../components/LinkCategoryDialog.vue'
import { isGroupId, useGroup } from '../composables/useGroup'
import { useGroupCmv } from '../composables/useGroupCmv'
import { useGroupCategoryActions } from '../composables/useGroupCategoryActions'
import { CATEGORY_GONE_NOTICE } from '../constants'
import { GROUPS_ROUTE_NAME } from '../route'
import { GROUP_CATEGORY_LIMIT } from '../schemas/group.schema'
import type { CategoryStatusFilter, GroupCategory, GroupCategoryAction } from '../types'
import { categoriesNoun, categoryNotice, groupNotice, normalizeName } from '../utils'

const { groupId } = defineProps<{ groupId: string }>()

// Proposed texts, no frame (Inventory 51 §8.3)
const CMV_HELP_ON = 'Os insumos deste grupo entram na contagem completa, no fechamento e no CMV.'
const CMV_HELP_OFF =
  'Os insumos deste grupo continuam no estoque, mas ficam fora da contagem completa, do fechamento e do CMV.'
const CMV_TAKE_OUT_BODY =
  'Os insumos deste grupo saem da contagem completa, do fechamento e do CMV a partir de agora. Eles continuam no estoque e as baixas continuam normais. Ciclos já fechados não mudam.'

// "Voltar para Grupos" is always there (D6): back to the list with its search and page when the
// user came from it, to the clean list otherwise
const router = useRouter()
const backToGroups = ((): string | { name: string } => {
  const back: unknown = history.state?.back
  if (typeof back === 'string' && router.resolve(back).name === GROUPS_ROUTE_NAME) return back
  return { name: GROUPS_ROUTE_NAME }
})()

const auth = useAuthStore()
// The API answers 403 to the others: the role here only hides the controls (decision 15)
const isAdmin = computed(() => auth.hasRole('admin'))

const query = useGroup(toRef(() => groupId))
const group = computed(() => query.data.value)
const actions = useGroupCategoryActions(group)
const cmv = useGroupCmv()

const groupGone = ref(false)
const notFound = computed(
  () =>
    !isGroupId(groupId) ||
    groupGone.value ||
    actions.groupGone.value ||
    (query.error.value !== null && toApiError(query.error.value).code === 'GROUP_NOT_FOUND'),
)
const loadError = computed(() => {
  if (notFound.value || !query.error.value) return null
  return toApiError(query.error.value).message
})

const isSystem = computed(() => group.value?.is_system ?? false)
// The write controls: the admin, outside the system group (decision 10)
const canWrite = computed(() => isAdmin.value && !isSystem.value)
const categoryCount = computed(() => group.value?.category_count ?? 0)
const atLimit = computed(() => categoryCount.value >= GROUP_CATEGORY_LIMIT)

// --- filters on screen only (D8): the group brings every category (up to 15) ---------------------
const searchText = ref('')
const status = ref<CategoryStatusFilter>(null)
const hasFilters = computed(() => searchText.value.trim() !== '' || status.value !== null)

const visibleCategories = computed<GroupCategory[]>(() => {
  const term = normalizeName(searchText.value)
  return (group.value?.categories ?? []).filter(
    (category) =>
      (!term || normalizeName(category.name).includes(term)) &&
      (status.value === null || category.is_active === (status.value === 'active')),
  )
})

function clearFilters(): void {
  searchText.value = ''
  status.value = null
}

// --- CMV option (Inventory 51 §8.3): the admin, in any group, the system one included ---------------
const takeOutOpen = ref(false)

async function setCmv(value: boolean): Promise<void> {
  const current = group.value
  if (!current || cmv.busy.value) return
  const outcome = await cmv.set(current, value)
  takeOutOpen.value = false
  if (!outcome.ok && outcome.gone) groupGone.value = true
  actions.announce(outcome.notice, outcome.ok ? 'success' : 'danger')
}

// --- dialogs -------------------------------------------------------------------------------------
const renameGroupOpen = ref(false)
const linkOpen = ref(false)
const renameCategoryOpen = ref(false)
const renamingCategory = shallowRef<GroupCategory | null>(null)

function onRequest(action: GroupCategoryAction, category: GroupCategory): void {
  if (action.kind === 'rename') {
    renamingCategory.value = category
    renameCategoryOpen.value = true
    return
  }
  actions.request(action, category)
}

function onCategoryRenamed(renamed: { name: string }): void {
  actions.announce(categoryNotice('renamed', renamed.name))
}

function onCategoryGone(): void {
  actions.announce(CATEGORY_GONE_NOTICE)
  void query.refetch()
}

function onLinked(name: string, mode: 'created' | 'linked'): void {
  actions.announce(categoryNotice(mode === 'created' ? 'created' : 'linked', name))
}

const confirmOpen = computed({
  get: () => actions.confirmOpen.value,
  set: (value) => {
    if (!value) actions.cancel()
  },
})

const explanationOpen = computed({
  get: () => actions.explanation.value !== null,
  set: (value) => {
    if (!value) actions.closeExplanation()
  },
})

function viewItems(): void {
  const target = actions.explanation.value?.action.to
  actions.closeExplanation()
  if (target) void router.push(target)
}
</script>

<template>
  <section :aria-labelledby="notFound || loadError ? undefined : 'group-page-title'" class="flex flex-col gap-6">
    <!-- Not found: in place of the content -->
    <BaseEmptyState v-if="notFound" title="Grupo não encontrado" description="Este grupo não existe mais ou foi excluído." as="h1">
      <template #actions>
        <RouterLink v-slot="{ navigate }" :to="{ name: GROUPS_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" @click="navigate">Voltar para Grupos</BaseButton>
        </RouterLink>
      </template>
    </BaseEmptyState>

    <BaseEmptyState v-else-if="loadError" title="Não foi possível carregar o grupo" :description="loadError" as="h1">
      <template #actions>
        <BaseButton variant="secondary" @click="query.refetch()">Tentar novamente</BaseButton>
      </template>
    </BaseEmptyState>

    <template v-else>
      <header class="flex flex-wrap items-start justify-between gap-4">
        <div class="min-w-0 flex-1 basis-80">
          <div class="pb-3">
            <RouterLink v-slot="{ navigate }" :to="backToGroups" custom>
              <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Grupos</BaseButton>
            </RouterLink>
          </div>
          <template v-if="group">
            <h1 id="group-page-title" class="mt-1 flex flex-wrap items-center gap-3 text-2xl font-bold tracking-tight text-text">
              {{ group.name }}
              <BaseBadge v-if="group.is_system" :icon="Lock">Sistema</BaseBadge>
              <CmvBadge :counts-in-cmv="group.counts_in_cmv" />
            </h1>
            <p class="mt-1 max-w-[560px] text-sm text-text-muted">
              Categorias vinculadas a este grupo. Ao cadastrar um insumo do grupo, a categoria é opcional e só pode ser uma destas.
            </p>
            <p data-part="cmv-help" class="mt-1 max-w-[560px] text-sm text-text-muted">
              {{ group.counts_in_cmv ? CMV_HELP_ON : CMV_HELP_OFF }}
            </p>
          </template>
          <template v-else>
            <h1 id="group-page-title" class="sr-only">Grupo</h1>
            <div class="mt-2 h-8 w-56 animate-pulse rounded-lg bg-surface-subtle motion-reduce:animate-none" aria-hidden="true" />
          </template>
        </div>
        <div v-if="group && isAdmin" data-part="header-actions" class="flex flex-wrap items-center gap-3">
          <BaseBadge size="md" :tone="atLimit && canWrite ? 'amber' : 'neutral'">
            {{ categoryCount }} de {{ GROUP_CATEGORY_LIMIT }} categorias
          </BaseBadge>
          <BaseButton
            v-if="group.counts_in_cmv"
            variant="secondary"
            :leading-icon="CircleSlash"
            :loading="cmv.busy.value"
            class="w-full sm:w-auto"
            @click="takeOutOpen = true"
          >
            Tirar do CMV
          </BaseButton>
          <BaseButton
            v-else
            variant="secondary"
            :leading-icon="Calculator"
            :loading="cmv.busy.value"
            class="w-full sm:w-auto"
            @click="setCmv(true)"
          >
            Incluir no CMV
          </BaseButton>
          <template v-if="canWrite">
            <BaseButton variant="secondary" :leading-icon="Pencil" class="w-full sm:w-auto" @click="renameGroupOpen = true">
              Renomear Grupo
            </BaseButton>
            <BaseButton :leading-icon="Plus" :disabled="atLimit" class="w-full sm:w-auto" @click="linkOpen = true">
              Adicionar Categoria
            </BaseButton>
          </template>
        </div>
      </header>

      <BaseAlert v-if="group && canWrite && atLimit" tone="warning" title="Limite de categorias atingido">
        Desvincule uma categoria sem insumos deste grupo para poder adicionar outra.
      </BaseAlert>
      <BaseAlert v-if="group && isSystem" tone="info" title="Categorias gerenciadas pelas fichas">
        As categorias deste grupo vêm das fichas técnicas de produção e são vinculadas automaticamente. Para mudar a categoria de um insumo
        produzido, edite a ficha técnica.
      </BaseAlert>

      <!-- Floats over the bottom of the screen, as the group list -->
      <div v-if="actions.notice.value" class="pointer-events-none fixed inset-x-4 bottom-4 z-50 mx-auto max-w-md">
        <BaseAlert class="pointer-events-auto shadow-popover" :tone="actions.noticeTone.value" live>{{ actions.notice.value }}</BaseAlert>
      </div>

      <div class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
        <h2 class="sr-only">Categorias do grupo</h2>
        <CategoryFilters
          v-model:search-text="searchText"
          :status="status"
          class="border-b border-divider bg-surface-muted/40 p-5"
          @update:status="status = $event"
        />
        <GroupCategoriesTable
          :categories="visibleCategories"
          :can-write="isAdmin"
          :is-system="isSystem"
          :loading="query.isPending.value"
          :actions-disabled="actions.busy.value"
          :has-filters="hasFilters"
          @request="onRequest"
          @clear-filters="clearFilters"
          @create="linkOpen = true"
        />
        <BaseTableFooter
          v-if="group && visibleCategories.length > 0"
          :page="1"
          :page-size="Math.max(visibleCategories.length, 1)"
          :count="visibleCategories.length"
          :total="visibleCategories.length"
          :noun="categoriesNoun"
        />
      </div>

      <template v-if="group">
        <GroupFormDialog
          v-model:open="renameGroupOpen"
          :group="group"
          @saved="(saved) => actions.announce(groupNotice('renamed', saved.name))"
          @gone="groupGone = true"
        />
        <LinkCategoryDialog
          v-model:open="linkOpen"
          :group-id="group.id"
          :linked-ids="group.categories.map((category) => category.id)"
          @saved="onLinked"
          @group-gone="groupGone = true"
        />
        <CategoryFormDialog
          v-model:open="renameCategoryOpen"
          :category="renamingCategory"
          @saved="onCategoryRenamed"
          @gone="onCategoryGone"
        />

        <BaseConfirmDialog
          v-model:open="takeOutOpen"
          :title="`Tirar ${group.name} do CMV?`"
          confirm-label="Tirar do CMV"
          tone="danger"
          :loading="cmv.busy.value"
          @confirm="setCmv(false)"
        >
          <p>{{ CMV_TAKE_OUT_BODY }}</p>
        </BaseConfirmDialog>

        <BaseConfirmDialog
          v-model:open="confirmOpen"
          :title="actions.confirmation.value?.title ?? ''"
          :confirm-label="actions.confirmation.value?.confirmLabel ?? ''"
          :tone="actions.confirmation.value?.tone"
          :loading="actions.busy.value"
          @confirm="actions.confirm"
        >
          <p>{{ actions.confirmation.value?.body }}</p>
          <BaseAlert v-if="actions.dialogError.value" tone="danger" live class="mt-4">{{ actions.dialogError.value }}</BaseAlert>
        </BaseConfirmDialog>

        <BaseDialog v-model:open="explanationOpen" :title="actions.explanation.value?.title ?? ''" size="sm">
          <p class="text-sm text-text-body">{{ actions.explanation.value?.body }}</p>
          <template #footer>
            <BaseButton variant="secondary" size="sm" @click="viewItems">{{ actions.explanation.value?.action.label }}</BaseButton>
            <BaseButton size="sm" @click="explanationOpen = false">Entendi</BaseButton>
          </template>
        </BaseDialog>
      </template>
    </template>
  </section>
</template>
