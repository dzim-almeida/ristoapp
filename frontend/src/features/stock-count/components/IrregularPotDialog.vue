<script setup lang="ts">
// "Pote com peso irregular" (Stock-Count 32 §1 item 2, §10.2; decision 153). No frame: built from the text of
// the spec (decision of the user, revision 5). The pot weighed more than 5% above its balance: the admin
// accepts the weight, with a reason and "Emitir nova etiqueta" (checked), or asks a recount. Nothing is
// written here: the decision goes with the validation (`irregular_pots`).
import { RefreshCw, Scale } from "@lucide/vue";
import { computed, ref, watch } from "vue";

import {
  BaseButton,
  BaseCheckbox,
  BaseDialog,
  BaseField,
  BaseSkeleton,
  BaseTextarea,
} from "@/shared/components";

import { REASON_MAX, REASON_MIN } from "../constants";
import { reviewReasonSchema } from "../schemas/review-actions.schema";
import type { Pending } from "../types";
import { quantityText } from "../utils";

const {
  pending,
  unit = null,
  weight = null,
} = defineProps<{
  pending: Pending;
  unit?: string | null;
  /** What the pot weighed, in the display unit (the label read in the count); null while it loads. */
  weight?: string | null;
}>();

const open = defineModel<boolean>("open", { default: false });
const emit = defineEmits<{
  accept: [reason: string, reissueLabel: boolean];
  recount: [];
}>();

const reason = ref("");
const reissue = ref(true);
const error = ref<string | null>(null);
watch(open, (isOpen) => {
  if (!isOpen) return;
  reason.value = "";
  reissue.value = true;
  error.value = null;
});

const subtitle = computed(
  () =>
    `${pending.item.name}${pending.label ? ` · ${pending.label.lot_code}` : ""}`,
);
/** The pending carries what the pot weighed above its balance, so the balance is the weight minus that. */
const balance = computed(() => {
  if (weight === null || pending.quantity === null) return null;
  const thousandths =
    Math.round(Number(weight) * 1000) -
    Math.round(Number(pending.quantity) * 1000);
  return (thousandths / 1000).toFixed(3);
});

function accept(): void {
  const parsed = reviewReasonSchema.safeParse(reason.value);
  if (!parsed.success) {
    error.value = parsed.error.issues[0]!.message;
    return;
  }
  emit("accept", parsed.data, reissue.value);
}
</script>

<template>
  <BaseDialog
    v-model:open="open"
    title="Pote com peso irregular"
    :description="subtitle"
    :icon="Scale"
  >
    <div class="flex flex-col gap-4">
      <p
        v-if="weight !== null && balance !== null"
        data-part="pot-weight"
        class="text-sm text-text-body"
      >
        O pote pesou {{ quantityText(weight, unit) }}, acima do saldo de
        {{ quantityText(balance, unit) }} em mais de 5%.
      </p>
      <BaseSkeleton v-else class="h-5 w-full" />
      <BaseField
        label="Motivo"
        :hint="`Mínimo de ${REASON_MIN} caracteres.`"
        :error="error ?? undefined"
      >
        <BaseTextarea
          v-model="reason"
          :maxlength="REASON_MAX"
          :invalid="!!error"
          @update:model-value="error = null"
        />
      </BaseField>
      <BaseCheckbox v-model="reissue">Emitir nova etiqueta</BaseCheckbox>
    </div>
    <template #footer>
      <BaseButton
        variant="secondary"
        :leading-icon="RefreshCw"
        @click="emit('recount')"
        >Pedir recontagem</BaseButton
      >
      <BaseButton @click="accept">Aceitar o peso</BaseButton>
    </template>
  </BaseDialog>
</template>
