<script setup lang="ts">
import { LogOut, Settings } from '@lucide/vue'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import {
  BaseAvatar,
  BaseBadge,
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseDropdownMenuSeparator,
  BaseIconButton,
} from '@/shared/components'

import { LOGOUT_ROUTE_NAME, SETTINGS_ROUTE_NAME } from './navigation'
import { useCurrentUser } from './useCurrentUser'

const { name, displayName, email, role, accessRole } = useCurrentUser()
const router = useRouter()

/** Position of "Configurações" among the account pages: after Meu Perfil and Senha (decision 43). */
const SETTINGS_ORDER = 30

// The account pages come from the route meta, as the sidebar items; roles filter them.
// "Configurações" is always there, for every role (NAV-03 §6)
const accountItems = computed(() =>
  [
    ...router
      .getRoutes()
      .flatMap((record) =>
        record.meta.accountMenu && typeof record.name === 'string' ? [{ record, menu: record.meta.accountMenu, name: record.name }] : [],
      )
      .filter(({ record }) => !record.meta.roles || (accessRole.value !== null && (record.meta.roles as string[]).includes(accessRole.value)))
      .map(({ record, menu, name: routeName }) => ({ name: routeName, label: record.meta.title ?? routeName, icon: menu.icon, order: menu.order })),
    { name: SETTINGS_ROUTE_NAME, label: 'Configurações', icon: Settings, order: SETTINGS_ORDER },
  ].sort((a, b) => a.order - b.order),
)
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <!-- No tooltip: the menu that opens already shows the name -->
      <BaseIconButton shape="circle" :label="`Menu do usuário: ${displayName}`" :tooltip="false">
        <BaseAvatar size="sm" tone="brand" ring />
      </BaseIconButton>
    </template>

    <div class="flex items-center gap-3 px-3 py-2.5">
      <!-- Informative header, not focusable -->
      <BaseAvatar size="md" :name="name" />
      <div class="flex min-w-0 flex-col items-start gap-0.5">
        <p class="max-w-full truncate text-sm font-semibold text-text" :title="displayName">{{ displayName }}</p>
        <p v-if="name" class="max-w-full truncate text-xs text-text-muted" :title="email">{{ email }}</p>
        <BaseBadge v-if="role" tone="brand" data-part="role">{{ role }}</BaseBadge>
      </div>
    </div>
    <BaseDropdownMenuSeparator />

    <BaseDropdownMenuItem v-for="item in accountItems" :key="item.name" :to="{ name: item.name }" :icon="item.icon">
      {{ item.label }}
    </BaseDropdownMenuItem>
    <BaseDropdownMenuSeparator />

    <!-- The route ends the session; the menu does not call the API (§10.12) -->
    <BaseDropdownMenuItem :to="{ name: LOGOUT_ROUTE_NAME }" :icon="LogOut">Sair</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
