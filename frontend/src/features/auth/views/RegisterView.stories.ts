import { ArrowRight } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'

import { BaseLink } from '@/shared/components'
import PublicLayout from '@/shared/layout/PublicLayout.vue'

import RegisterForm from '../components/RegisterForm.vue'

// Full page for the side-by-side comparison with the Figma (1280×1171). It mirrors
// RegisterView with a fake submit, since useRegister needs the real API and store.
const meta = {
  title: 'Auth/RegisterView',
  parameters: { layout: 'fullscreen' },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

export const Page: Story = {
  render: () => ({
    components: { PublicLayout, RegisterForm, BaseLink, ArrowRight },
    setup: () => ({ submit: async () => null }),
    template: `
      <PublicLayout>
        <template #header-actions>
          <p class="flex items-center gap-2 text-caption">
            <span class="hidden text-text-muted sm:inline">Já gerencia um restaurante?</span>
            <BaseLink :to="{ name: 'login' }" size="sm" class="inline-flex items-center gap-1">
              Fazer login <ArrowRight class="size-3" aria-hidden="true" />
            </BaseLink>
          </p>
        </template>
        <h1 id="register-title" class="text-[28px] leading-tight font-bold text-text">Comece sua jornada digital</h1>
        <p class="mt-1 mb-6 text-base text-text-muted">Configure sua conta administrativa e ative o ambiente do seu restaurante.</p>
        <RegisterForm :submit="submit" :is-pending="false" />
      </PublicLayout>`,
  }),
}
