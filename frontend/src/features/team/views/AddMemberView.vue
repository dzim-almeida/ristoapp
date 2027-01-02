<script setup lang="ts">
import { ArrowLeft } from '@lucide/vue'
import { onBeforeRouteLeave, RouterLink, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseButton } from '@/shared/components'

import AddMemberForm from '../components/AddMemberForm.vue'
import TemporaryPasswordDialog from '../components/TemporaryPasswordDialog.vue'
import { useAddMember } from '../composables/useAddMember'
import { PASSWORD_SAFE_EXITS } from '../constants'

const router = useRouter()
const auth = useAuthStore()
const { submit, finish, discard, issued, isPending } = useAddMember()

// With the password on screen, "Back" and shortcuts do not leave the page; a dropped
// session or a lost role always do, and take the password with them (Team 05 D6)
onBeforeRouteLeave((to) => {
  if (!issued.value) return true
  if (PASSWORD_SAFE_EXITS.includes(String(to.name))) {
    discard()
    return true
  }
  return false
})

function backToTeam(): void {
  void router.push({ name: 'equipe' })
}
</script>

<template>
  <!-- Measures of the Figma page (225:538): 896 px wide, 24 px between header and card -->
  <section aria-labelledby="add-member-title" class="mx-auto flex max-w-4xl flex-col gap-6">
    <header class="flex flex-col gap-1 border-b border-border/80 pb-5">
      <div class="pb-3">
        <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
        <RouterLink v-slot="{ navigate }" :to="{ name: 'equipe' }" custom>
          <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Equipe</BaseButton>
        </RouterLink>
      </div>
      <h1 id="add-member-title" class="text-2xl font-bold tracking-tight text-text">Cadastrar Novo Membro</h1>
      <p class="text-sm text-text-muted">Associe um colaborador para conceder acessos na unidade atual.</p>
    </header>

    <!-- Cancel loses only what was typed: no confirmation (Team 05 §7.3) -->
    <AddMemberForm
      :is-pending="isPending"
      :current-user-is-owner="auth.company?.is_owner ?? false"
      :submit="submit"
      @cancel="backToTeam"
    />

    <TemporaryPasswordDialog
      :open="issued !== null"
      variant="created"
      :name="issued?.member.name ?? ''"
      :email="issued?.member.email ?? ''"
      :password="issued?.temporary_password ?? ''"
      @finish="finish"
    />
  </section>
</template>
