import type { Meta, StoryObj } from '@storybook/vue3-vite'

import { BaseLink, BrandLogo } from '@/shared/components'
import AuthSplitLayout from '@/shared/layout/AuthSplitLayout.vue'

import AuthBrandPanel from '../components/AuthBrandPanel.vue'
import LoginForm from '../components/LoginForm.vue'

// Full page for the side-by-side comparison with the Figma (1280×1024). It mirrors
// LoginView with a fake submit, since useLogin needs the real API and store.
const meta = {
  title: 'Auth/LoginView',
  parameters: { layout: 'fullscreen' },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

export const Page: Story = {
  render: () => ({
    components: { AuthSplitLayout, AuthBrandPanel, LoginForm, BrandLogo, BaseLink },
    setup: () => ({ submit: async () => null }),
    template: `
      <AuthSplitLayout>
        <template #aside><AuthBrandPanel /></template>
        <div class="flex w-full max-w-md flex-col">
          <BrandLogo size="lg" class="mb-6" />
          <h1 class="text-[28px] leading-tight font-bold text-text">Bem-vindo de volta!</h1>
          <p class="mt-1 mb-8 text-base text-text-muted">Acesse sua conta para gerenciar seu restaurante.</p>
          <LoginForm :submit="submit" :is-pending="false" />
          <p class="mt-8 text-center text-xs text-text-muted">
            Precisa de suporte operacional prioritário?
            <BaseLink href="https://suporte.exemplo.com" variant="muted" size="sm">Fale com o suporte</BaseLink>
          </p>
        </div>
      </AuthSplitLayout>`,
  }),
}
