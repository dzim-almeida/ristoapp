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

import { LOGOUT_ROUTE_NAME } from './navigation'
import { useCurrentUser } from './useCurrentUser'

const { name, displayName, secondary } = useCurrentUser()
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
