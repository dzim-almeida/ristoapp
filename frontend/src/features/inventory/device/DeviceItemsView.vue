<script setup lang="ts">
// "Insumos" of the shared device (Operational 13 §10.1): name, unit and category, with no stock. A
// raw item declares its loss from its row (with the PIN at the end); a semi-prepared item goes to its
// lots, where its loss is by lot (decision 162). Nothing here writes except that loss.
import { Package, Tag, TriangleAlert } from '@lucide/vue'
import { useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { BaseAlert, BaseButton, BaseField, BaseInput, BasePagination, BaseSelect } from '@/shared/components'

import { DEVICE_LOTS_ROUTE_NAME, ITEM_PAGE_SIZE } from './constants'
import type { DeviceLossItem } from '../schemas/device-loss.schema'
import type { ItemCook } from '../schemas/item-cook.schema'
import DeviceLossDialog from './DeviceLossDialog.vue'
import { deviceInventoryService } from './service'

const router = useRouter()
const queryClient = useQueryClient()

const search = ref('')
const categoryId = ref<string | null>(null)
const page = ref(1)
const notice = ref<string | null>(null)
const lossItem = ref<DeviceLossItem | null>(null)
const lossOpen = ref(false)

// A new search or category starts at the first page
watch([search, categoryId], () => (page.value = 1))

const items = useQuery({
  queryKey: computed(() => ['device', 'inventory', 'items', search.value.trim(), categoryId.value, page.value]),
  queryFn: () => deviceInventoryService.listItems({ search: search.value.trim(), categoryId: categoryId.value, page: page.value }),
})

const categories = useQuery({
  queryKey: ['device', 'inventory', 'categories'],
  queryFn: () => deviceInventoryService.categoryOptions(),
})

const categoryOptions = computed(() => [
  { value: null, label: 'Todas as categorias' },
  ...(categories.data.value ?? []).map((category) => ({ value: category.id, label: category.name })),
])

const rows = computed<ItemCook[]>(() => items.data.value?.data ?? [])
const total = computed(() => items.data.value?.meta.total_items ?? 0)

function declare(item: ItemCook): void {
  notice.value = null
  lossItem.value = { id: item.id, name: item.name, unit: item.unit }
  lossOpen.value = true
}

function seeLots(item: ItemCook): void {
  void router.push({ name: DEVICE_LOTS_ROUTE_NAME, query: { busca: item.name } })
}

function saved(): void {
  notice.value = 'Perda registrada.'
  void queryClient.invalidateQueries({ queryKey: ['device', 'inventory', 'items'] })
}
</script>

<template>
  <section aria-labelledby="device-items-title" class="flex flex-col gap-4">
    <header class="flex flex-col gap-1">
      <h1 id="device-items-title" class="flex items-center gap-2 text-2xl font-bold tracking-tight text-text">
        <Package class="size-6 text-primary" aria-hidden="true" />
        Insumos
      </h1>
      <p class="text-sm text-text-muted">Os insumos da cozinha. Registre a perda pela linha do insumo.</p>
    </header>

    <BaseAlert v-if="notice" floating data-part="items-notice" tone="success" live>{{ notice }}</BaseAlert>

    <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
      <BaseField label="Buscar insumo">
        <BaseInput v-model="search" name="search" type="search" placeholder="Nome do insumo" />
      </BaseField>
      <BaseSelect v-model="categoryId" label="Categoria" :options="categoryOptions" />
    </div>

    <BaseAlert v-if="items.isError.value" tone="danger">Não foi possível carregar os insumos.</BaseAlert>
    <p v-else-if="items.isPending.value" class="text-sm text-text-muted">Carregando os insumos…</p>
    <ul v-else-if="rows.length > 0" data-part="items-list" class="flex flex-col divide-y divide-divider rounded-xl border border-border">
      <li
        v-for="item in rows"
        :key="item.id"
        data-part="item-row"
        :data-kind="item.kind"
        class="flex flex-wrap items-center gap-3 px-4 py-3"
      >
        <div class="min-w-0 flex-1">
          <p class="truncate text-sm font-semibold text-text">{{ item.name }}</p>
          <p class="text-xs text-text-muted">{{ [item.unit, item.group.name, item.category?.name].filter(Boolean).join(' · ') }}</p>
        </div>
        <BaseButton v-if="item.kind === 'raw'" variant="secondary" size="sm" :leading-icon="TriangleAlert" @click="declare(item)">
          Registrar perda
        </BaseButton>
        <BaseButton v-else variant="secondary" size="sm" :leading-icon="Tag" @click="seeLots(item)">Ver lotes</BaseButton>
      </li>
    </ul>
    <p v-else data-part="items-empty" class="rounded-xl border border-dashed border-border px-4 py-6 text-center text-sm text-text-muted">
      Nenhum insumo encontrado.
    </p>

    <BasePagination v-if="total > ITEM_PAGE_SIZE" v-model:page="page" :page-size="ITEM_PAGE_SIZE" :total="total" label="Paginação dos insumos" />

    <DeviceLossDialog v-model:open="lossOpen" :item="lossItem" @saved="saved" />
  </section>
</template>
