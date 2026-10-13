<script setup lang="ts">
import { Search, X } from "@lucide/vue";
import {
  ComboboxAnchor,
  ComboboxContent,
  ComboboxInput,
  ComboboxItem,
  ComboboxPortal,
  ComboboxRoot,
  ComboboxViewport,
} from "reka-ui";
import { computed, inject, ref, useTemplateRef } from "vue";

import { FIELD_CONTEXT } from "../BaseField/field-context";
import { menuItemClasses } from "../BaseDropdownMenu/menu-styles";
import BaseSpinner from "../BaseSpinner/BaseSpinner.vue";

export interface ComboboxOption {
  value: string;
  label: string;
  /** Second line in the list ("Carnes · Saldo 45,5 kg"). */
  description?: string;
}

const {
  modelValue,
  options,
  search,
  loading = false,
  placeholder,
  emptyText = "Nenhum resultado.",
  hint,
  invalid = false,
  disabled = false,
} = defineProps<{
  modelValue: ComboboxOption | null;
  options: ComboboxOption[];
  /** What the user typed; the screen searches with it (this component never calls the API, D2). */
  search: string;
  loading?: boolean;
  placeholder?: string;
  /** Text of the empty list ("Nenhum insumo encontrado."). */
  emptyText?: string;
  /** Text before the first search ("Digite ao menos 2 letras."). */
  hint?: string;
  invalid?: boolean;
  disabled?: boolean;
}>();

const emit = defineEmits<{
  "update:modelValue": [option: ComboboxOption | null];
  "update:search": [term: string];
}>();

const field = inject(FIELD_CONTEXT, null);
const isInvalid = computed(() => invalid || Boolean(field?.invalid.value));
const open = ref(false);
const anchor = useTemplateRef<InstanceType<typeof ComboboxAnchor>>("anchor");

const hasTerm = computed(() => search.trim().length > 0);

function onSelect(option: unknown): void {
  emit(
    "update:modelValue",
    (option as ComboboxOption | null | undefined) ?? null,
  );
}

const displayValue = (option: unknown): string =>
  (option as ComboboxOption | null)?.label ?? "";

function onType(term: string): void {
  // reka-ui writes the chosen label into the field after a selection: that is not typing
  if (modelValue && term === modelValue.label) return;
  emit("update:search", term);
  // Typing over a chosen option starts a new search: the old choice no longer holds
  if (modelValue) emit("update:modelValue", null);
}

function clear(): void {
  emit("update:modelValue", null);
  emit("update:search", "");
  anchor.value?.$el.querySelector("input")?.focus();
}
</script>

<template>
  <div>
    <!-- reka-ui's root has no element of its own: this one takes the positioning classes -->
    <!-- ignore-filter: the screen filters through the API and hands the options over (D2) -->
    <ComboboxRoot
      v-model:open="open"
      :model-value="modelValue"
      by="value"
      ignore-filter
      :reset-search-term-on-blur="false"
      :disabled="disabled"
      class="relative"
      @update:model-value="onSelect"
    >
      <!-- Same frame as BaseInput (UI-01 §10.4) -->
      <ComboboxAnchor ref="anchor" class="relative">
        <Search
          :class="[
            'pointer-events-none absolute top-1/2 left-3.5 size-4.5 -translate-y-1/2',
            isInvalid ? 'text-danger' : 'text-placeholder',
          ]"
          aria-hidden="true"
        />
        <ComboboxInput
          :id="field?.inputId"
          :display-value="displayValue"
          :placeholder="placeholder"
          :disabled="disabled"
          :aria-invalid="isInvalid || undefined"
          :aria-describedby="field?.describedBy.value"
          :aria-required="field?.required.value || undefined"
          :class="[
            'h-11 w-full rounded-xl border bg-surface-muted pl-10 text-base text-text shadow-field outline-none transition-colors',
            'placeholder:text-placeholder focus-visible:bg-surface focus-visible:ring-4',
            'disabled:cursor-not-allowed disabled:bg-surface-subtle disabled:text-text-muted',
            modelValue ? 'pr-12' : 'pr-3.5',
            isInvalid
              ? 'border-danger focus-visible:ring-danger-ring'
              : 'border-border hover:border-border-strong focus-visible:border-focus-border focus-visible:ring-focus-ring disabled:hover:border-border',
          ]"
          @update:model-value="onType"
        />
        <div
          v-if="modelValue && !disabled"
          class="absolute inset-y-0 right-0 flex items-center pr-0.5"
        >
          <!-- 36 px in the 44 px field, like the X of BaseInput -->
          <button
            type="button"
            aria-label="Limpar seleção"
            class="mr-1 flex size-9 items-center justify-center rounded-lg text-text-muted transition-colors hover:bg-surface-subtle hover:text-text focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none motion-reduce:transition-none"
            @click="clear"
          >
            <X class="size-4" aria-hidden="true" />
          </button>
        </div>
      </ComboboxAnchor>

      <ComboboxPortal>
        <ComboboxContent
          position="popper"
          :side-offset="8"
          :collision-padding="8"
          :class="[
            'z-50 w-(--reka-combobox-trigger-width) rounded-xl border border-border bg-surface p-1.5 shadow-popover outline-none',
            'origin-(--reka-combobox-content-transform-origin) data-[state=closed]:animate-popover-out data-[state=open]:animate-popover-in motion-reduce:animate-none',
          ]"
        >
          <!-- Up to six items tall, then it scrolls -->
          <ComboboxViewport class="max-h-72 overflow-y-auto">
            <div
              v-if="loading"
              role="status"
              class="flex items-center gap-2 px-3 py-3 text-sm text-text-muted"
            >
              <BaseSpinner size="sm" label="Buscando" />
              <span>Buscando...</span>
            </div>
            <p v-else-if="!hasTerm" class="px-3 py-3 text-sm text-text-muted">
              {{ hint }}
            </p>
            <p
              v-else-if="options.length === 0"
              class="px-3 py-3 text-sm text-text-muted"
            >
              {{ emptyText }}
            </p>
            <template v-else>
              <ComboboxItem
                v-for="option in options"
                :key="option.value"
                :value="option"
                as-child
              >
                <div :class="[menuItemClasses, 'py-2']">
                  <div class="flex min-w-0 flex-1 flex-col">
                    <span class="truncate">{{ option.label }}</span>
                    <span
                      v-if="option.description"
                      data-part="description"
                      class="truncate text-xs text-text-muted"
                    >
                      {{ option.description }}
                    </span>
                  </div>
                </div>
              </ComboboxItem>
            </template>
          </ComboboxViewport>
        </ComboboxContent>
      </ComboboxPortal>
    </ComboboxRoot>
  </div>
</template>
