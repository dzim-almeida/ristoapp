<script setup lang="ts">
import { LogOut, Monitor, Moon, Sun } from '@lucide/vue'

import {
  BaseAvatar,
  BaseBadge,
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseDropdownMenuRadioGroup,
  BaseDropdownMenuRadioItem,
  BaseDropdownMenuSeparator,
  BaseIconButton,
} from '@/shared/components'

import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { LOGOUT_ROUTE_NAME } from './navigation'
import { useCurrentUser } from './useCurrentUser'

const { name, displayName, secondary, accessRole } = useCurrentUser()
const router = useRouter()

// "Minha conta" pages come from the route meta, as the sidebar items; roles filter them
const accountItems = computed(() =>
  router
    .getRoutes()
    .flatMap((record) =>
      record.meta.accountMenu && typeof record.name === 'string' ? [{ record, menu: record.meta.accountMenu, name: record.name }] : [],
    )
    .filter(({ record }) => !record.meta.roles || (accessRole.value !== null && (record.meta.roles as string[]).includes(accessRole.value)))
    .sort((a, b) => a.menu.order - b.menu.order)
    .map(({ record, menu, name: routeName }) => ({ name: routeName, label: record.meta.title ?? routeName, icon: menu.icon })),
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
      <div class="min-w-0">
        <p class="truncate text-sm font-semibold text-text" :title="displayName">{{ displayName }}</p>
        <p class="truncate text-xs text-text-muted" :title="secondary">{{ secondary }}</p>
      </div>
    </div>
    <BaseDropdownMenuSeparator />

    <template v-if="accountItems.length > 0">
      <BaseDropdownMenuItem v-for="item in accountItems" :key="item.name" :to="{ name: item.name }" :icon="item.icon">
        {{ item.label }}
      </BaseDropdownMenuItem>
      <BaseDropdownMenuSeparator />
    </template>

    <!-- Fixed on "Claro" until the theme switch exists -->
    <BaseDropdownMenuRadioGroup model-value="light" label="Tema" disabled>
      <template #aside><BaseBadge>Em breve</BaseBadge></template>
      <BaseDropdownMenuRadioItem value="light" :icon="Sun">Claro</BaseDropdownMenuRadioItem>
      <BaseDropdownMenuRadioItem value="dark" :icon="Moon">Escuro</BaseDropdownMenuRadioItem>
      <BaseDropdownMenuRadioItem value="system" :icon="Monitor">Sistema</BaseDropdownMenuRadioItem>
    </BaseDropdownMenuRadioGroup>
    <BaseDropdownMenuSeparator />

    <!-- The route ends the session; the menu does not call the API (§10.12) -->
    <BaseDropdownMenuItem :to="{ name: LOGOUT_ROUTE_NAME }" :icon="LogOut">Sair</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
