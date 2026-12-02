<script setup lang="ts">
import { ArrowLeft } from '@lucide/vue'
import { computed, provide } from 'vue'
import { RouterLink, RouterView, useRoute, type RouteRecordNormalized, type RouteRecordRaw } from 'vue-router'

import { BaseRouteTabs, type RouteTab } from '@/shared/components'
import { PAGE_ACTIONS_TARGET, SETTINGS_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'
import { useCurrentUser } from '@/shared/layout/MainLayout/useCurrentUser'

import { SETTINGS_GROUPS } from '../constants'

// Parent route of Configurações (NAV-03 §4): on a page of a group, the way back, the group,
// the title, the description, the actions of the page and the tabs of the group
const route = useRoute()
const { accessRole } = useCurrentUser()

const ACTIONS_ID = 'settings-page-actions'

/** The page of a group: the deepest record that declares the group (its own meta). */
const pageIndex = computed(() => {
  for (let index = route.matched.length - 1; index >= 0; index -= 1) {
    if (route.matched[index]!.meta.settingsGroup) return index
  }
  return -1
})
const page = computed<RouteRecordNormalized | undefined>(() => route.matched[pageIndex.value])

/** Only on the page itself: a page below it (e.g. "Novo Membro") has a header of its own. */
const showHeader = computed(
  () => page.value !== undefined && !route.matched.slice(pageIndex.value + 1).some((record) => record.meta.title),
)

const group = computed(() => (page.value?.meta.settingsGroup ? SETTINGS_GROUPS[page.value.meta.settingsGroup] : null))

provide(
  PAGE_ACTIONS_TARGET,
  computed(() => (showHeader.value ? `#${ACTIONS_ID}` : null)),
)

function allowed(record: RouteRecordRaw): boolean {
  const roles = record.meta?.roles
  return !roles || (accessRole.value !== null && (roles as string[]).includes(accessRole.value))
}

/** The route a page opens: its own name, or the one of its empty child (as the team). */
function landingName(record: RouteRecordRaw): string | undefined {
  if (typeof record.name === 'string') return record.name
  const index = record.children?.find((child) => child.path === '')
  return typeof index?.name === 'string' ? index.name : undefined
}

const tabs = computed<RouteTab[]>(() => {
  if (!page.value || page.value.meta.settingsTabs === false) return []
  const parent = route.matched[pageIndex.value - 1]
  const groupKey = page.value.meta.settingsGroup
  return (parent?.children ?? [])
    .filter((child) => child.meta?.settingsGroup === groupKey && allowed(child))
    .sort((a, b) => (a.meta?.settingsOrder ?? 0) - (b.meta?.settingsOrder ?? 0))
    .flatMap((child): RouteTab[] => {
      const name = landingName(child)
      if (!name || !child.meta?.title) return []
      return [{ label: child.meta.title, to: { name }, active: `${parent!.path}/${child.path}` === page.value!.path }]
    })
})
</script>

<template>
  <div class="flex flex-col gap-5">
    <template v-if="showHeader && group && page">
      <RouterLink
        :to="{ name: SETTINGS_ROUTE_NAME }"
        data-part="back"
        class="flex items-center gap-1.5 self-start rounded-md text-caption font-medium text-text-body transition-colors outline-none hover:text-text focus-visible:ring-4 focus-visible:ring-focus-ring"
      >
        <ArrowLeft class="size-4" aria-hidden="true" />
        Configurações
      </RouterLink>

      <header class="flex flex-wrap items-start justify-between gap-4">
        <div class="flex min-w-0 flex-col gap-1">
          <p data-part="group" class="text-2xs font-semibold tracking-wider text-text-muted uppercase">{{ group.label }}</p>
          <h1 class="text-2xl font-bold tracking-tight text-text">{{ page.meta.title }}</h1>
          <p v-if="page.meta.description" class="text-sm text-text-body">{{ page.meta.description }}</p>
        </div>
        <!-- The page fills it with PageActions (NAV-03 revision 2) -->
        <div :id="ACTIONS_ID" data-part="actions" class="flex w-full flex-wrap gap-3 empty:hidden sm:w-auto" />
      </header>

      <BaseRouteTabs :tabs="tabs" :label="`Páginas de ${group.label}`" />
    </template>

    <RouterView />
  </div>
</template>
