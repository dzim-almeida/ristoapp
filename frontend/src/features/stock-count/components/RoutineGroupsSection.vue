<script setup lang="ts">
import { Layers, Plus, Trash2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseButton, BaseIconTile } from '@/shared/components'

import { NO_GROUP_MESSAGE } from '../schemas/routine-form.schema'
import type { RoutineFormGroup, RoutinePreview } from '../types'

const { groups, preview, error } = defineProps<{
  groups: RoutineFormGroup[]
  /** The unique items of the server (§9.3); null while it is not there yet. */
  preview: RoutinePreview | null
  /** The error of the block: the schema's or the server's. */
  error?: string
  disabled?: boolean
}>()

const emit = defineEmits<{ remove: [id: string]; add: [] }>()

const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`

const summary = computed(() => {
  if (!preview) return null
  return {
    groups: plural(preview.group_count, 'grupo', 'grupos'),
    unique: `${plural(preview.unique_item_count, 'insumo único', 'insumos únicos')}`,
    shared:
      preview.shared_item_count > 0
        ? `${plural(preview.shared_item_count, 'insumo aparece', 'insumos aparecem')} em mais de um grupo e ${preview.shared_item_count === 1 ? 'é contado' : 'são contados'} uma vez.`
        : null,
  }
})
</script>

<template>
  <section aria-labelledby="routine-groups-title" class="flex flex-col gap-4">
    <div class="flex items-start gap-3">
      <BaseIconTile :icon="Layers" size="sm" />
      <div>
        <h2 id="routine-groups-title" class="text-base font-semibold text-text">Grupos de insumos</h2>
        <p class="mt-0.5 text-sm text-text-muted">Os grupos que serão contados nesta rotina.</p>
      </div>
    </div>

    <ul v-if="groups.length > 0" class="flex flex-col gap-2">
      <li
        v-for="group in groups"
        :key="group.id"
        data-part="routine-group"
        :class="[
          'flex flex-wrap items-center gap-3 rounded-xl border px-4 py-3',
          group.isActive ? 'border-border' : 'border-danger-border bg-danger-soft/40',
        ]"
      >
        <div class="min-w-0 flex-1">
          <p class="font-medium text-text">{{ group.name }}</p>
          <p v-if="group.description" class="truncate text-xs text-text-muted">{{ group.description }}</p>
        </div>
        <BaseBadge v-if="!group.isActive" tone="neutral" shape="pill" size="sm">Inativo</BaseBadge>
        <BaseBadge v-else-if="group.itemCount !== null" tone="brand" shape="pill" size="sm">
          {{ plural(group.itemCount, 'insumo', 'insumos') }}
        </BaseBadge>
        <BaseButton
          variant="ghost"
          size="sm"
          :leading-icon="Trash2"
          :disabled="disabled"
          :aria-label="`Remover ${group.name}`"
          @click="emit('remove', group.id)"
        >
          Remover
        </BaseButton>
      </li>
    </ul>
    <div v-else data-part="empty" class="rounded-xl border border-dashed border-border px-4 py-6 text-center">
      <p class="font-medium text-text">Nenhum grupo na rotina</p>
      <p class="mt-1 text-sm text-text-muted">{{ NO_GROUP_MESSAGE }}</p>
    </div>

    <p v-if="error && groups.length > 0" class="text-sm text-danger-text" role="alert" data-part="groups-error">{{ error }}</p>

    <p v-if="summary && groups.length > 0" data-part="summary" class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 text-sm">
      <span><span class="font-semibold text-text">{{ summary.groups }}</span> · <span class="font-semibold text-primary">{{ summary.unique }}</span></span><template v-if="summary.shared"><span class="sr-only"> · </span><span class="text-text-muted">{{ summary.shared }}</span></template>
    </p>

    <BaseButton variant="dashed" :leading-icon="Plus" class="w-full" :disabled="disabled" @click="emit('add')">Adicionar grupo</BaseButton>
  </section>
</template>
