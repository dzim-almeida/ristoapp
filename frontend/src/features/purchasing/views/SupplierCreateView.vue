<script setup lang="ts">
import { ArrowLeft } from '@lucide/vue'
import { ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseButton, BaseConfirmDialog } from '@/shared/components'

import SupplierCreateForm from '../components/SupplierCreateForm.vue'
import { useCreateSupplier } from '../composables/useCreateSupplier'
import { useLeaveGuard } from '../composables/useLeaveGuard'
import { SUPPLIERS_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'

const router = useRouter()
const dirty = ref(false)
const guard = useLeaveGuard(() => dirty.value)
const { submit, isPending } = useCreateSupplier(() => guard.allowNextLeave())

// Cancel and "Voltar" go through the guard: with typed data the confirmation opens
function backToList(): void {
  void router.push({ name: SUPPLIERS_ROUTE_NAME })
}

const confirmOpen = guard.confirmOpen
function onOpenChange(open: boolean): void {
  if (!open) guard.stay()
}
</script>

<template>
  <section aria-labelledby="supplier-create-title" class="mx-auto flex max-w-4xl flex-col gap-6">
    <header class="flex flex-col gap-1 border-b border-border/80 pb-5">
      <div class="pb-3">
        <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
        <RouterLink v-slot="{ navigate }" :to="{ name: SUPPLIERS_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Fornecedores</BaseButton>
        </RouterLink>
      </div>
      <h1 id="supplier-create-title" class="text-2xl font-bold tracking-tight text-text">Cadastrar fornecedor</h1>
      <p class="text-sm text-text-muted">
        Informe os dados do fornecedor e os vendedores. Os insumos e os preços são vinculados depois de salvar.
      </p>
    </header>

    <SupplierCreateForm :is-pending="isPending" :submit="submit" @cancel="backToList" @dirty-change="dirty = $event" />

    <BaseConfirmDialog
      :open="confirmOpen"
      title="Descartar o cadastro?"
      confirm-label="Descartar"
      cancel-label="Continuar editando"
      tone="neutral"
      @update:open="onOpenChange"
      @confirm="guard.leave"
    >
      <p>Você preencheu dados deste fornecedor. Se sair agora, eles serão perdidos.</p>
    </BaseConfirmDialog>
  </section>
</template>
