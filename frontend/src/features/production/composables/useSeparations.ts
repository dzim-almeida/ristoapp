// The separation page (Production 09 §9.2): the groups by item with their URL filters and the cards.
import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, ref, watch, type Ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { LOT_SEARCH_MAX, SEARCH_DEBOUNCE_MS, separationKeys } from '../constants'
import type { SeparationsFilters, SeparationStatus } from '../types'
import { useProductionApi } from './useProductionApi'

const STATUS_FROM_URL: Record<string, SeparationStatus> = {
  valido: 'valid',
  'vence-em-breve': 'expiring',
  vencido: 'expired',
  'sem-lote': 'unlotted',
}
const STATUS_TO_URL = Object.fromEntries(Object.entries(STATUS_FROM_URL).map(([url, status]) => [status, url])) as Record<
  SeparationStatus,
  string
>

const first = (value: unknown) => (Array.isArray(value) ? value[0] : value)

/** route.query → filters; each field falls back to its default alone. */
export function readSeparationsQuery(query: Record<string, unknown>): SeparationsFilters {
  const search = first(query.busca)
  const status = first(query.situacao)
  const page = Number(first(query.pagina))
  return {
    search: typeof search === 'string' ? search.trim().slice(0, LOT_SEARCH_MAX) : '',
    status: typeof status === 'string' ? (STATUS_FROM_URL[status] ?? null) : null,
    page: Number.isInteger(page) && page >= 1 ? page : 1,
  }
}

export function toSeparationsQuery(filters: SeparationsFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.status) query.situacao = STATUS_TO_URL[filters.status]
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}

export function useSeparationsFilters() {
  const route = useRoute()
  const router = useRouter()
  const filters = computed(() => readSeparationsQuery(route.query))
  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  const write = (next: SeparationsFilters) => router.replace({ query: toSeparationsQuery(next) })

  async function applySearch(): Promise<void> {
    const search = searchText.value.trim().slice(0, LOT_SEARCH_MAX)
    if (search !== filters.value.search) await write({ ...filters.value, search, page: 1 })
  }
  watch(debouncedSearch, () => void applySearch())
  watch(
    () => filters.value.search,
    (search) => {
      if (search !== searchText.value.trim()) searchText.value = search
    },
  )

  return {
    filters,
    searchText,
    hasActiveFilters: computed(() => Boolean(filters.value.search || filters.value.status)),
    applySearch,
    setStatus: (status: SeparationStatus | null) => write({ ...filters.value, status, page: 1 }),
    setPage: (page: number) => write({ ...filters.value, page }),
    clear: async () => {
      searchText.value = ''
      await write({ search: '', status: null, page: 1 })
    },
  }
}

export function useSeparations(filters: Ref<SeparationsFilters>) {
  const { api, key } = useProductionApi()
  return useQuery({
    queryKey: computed(() => key(separationKeys.list(filters.value))),
    queryFn: () => api.listSeparations(filters.value),
    placeholderData: keepPreviousData,
  })
}

export function useSeparationsSummary() {
  const { api, key } = useProductionApi()
  return useQuery({ queryKey: key(separationKeys.summary), queryFn: () => api.getSeparationsSummary() })
}
