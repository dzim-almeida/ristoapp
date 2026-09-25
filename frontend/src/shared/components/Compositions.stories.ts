import { ArrowRight, Mail, Phone, ShieldCheck, Store, User, UtensilsCrossed } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import * as components from './index'

// Screens assembled only with the base components and fictional data, to
// compare with the Figma side by side (UI-01 §11). Real screens: Specs 10 and 11.
const meta = {
  title: 'Composições',
  parameters: { layout: 'fullscreen' },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

export const FormularioDeLogin: Story = {
  name: 'Formulário de login',
  render: () => ({
    components,
    setup: () => ({ email: ref(''), password: ref(''), remember: ref(false), Mail, ArrowRight }),
    template: `
      <div class="flex min-h-screen items-center justify-center bg-background p-6">
        <div class="flex w-full max-w-[448px] flex-col gap-6">
          <BrandLogo size="lg" />
          <div>
            <h1 class="text-[28px] font-bold text-text">Bem-vindo de volta!</h1>
            <p class="text-sm text-text-muted">Acesse sua conta para gerenciar seu restaurante.</p>
          </div>
          <BaseCard as="form" @submit.prevent>
            <template #header>
              <div class="flex items-start justify-between gap-3">
                <div>
                  <h2 class="text-base font-bold text-text">Login Administrativo</h2>
                  <p class="text-sm text-text-muted">Informe suas credenciais para continuar.</p>
                </div>
                <BaseBadge>Acesso Seguro</BaseBadge>
              </div>
            </template>
            <div class="flex flex-col gap-5">
              <BaseField label="E-mail">
                <BaseInput v-model="email" type="email" :leading-icon="Mail" placeholder="nome@exemplo.com" autocomplete="email" />
              </BaseField>
              <BaseField label="Senha">
                <template #action><BaseLink to="/esqueci-senha" size="sm">Esqueci minha senha</BaseLink></template>
                <BasePasswordInput v-model="password" placeholder="••••••••" autocomplete="current-password" />
              </BaseField>
              <BaseCheckbox v-model="remember">Lembrar de mim neste dispositivo</BaseCheckbox>
              <BaseButton type="submit" size="lg" block :trailing-icon="ArrowRight">Entrar no sistema</BaseButton>
            </div>
            <template #footer>
              <p class="text-center text-sm text-text-body">
                Ainda não tem uma conta? <BaseLink to="/cadastro">Cadastre seu restaurante</BaseLink>
              </p>
            </template>
          </BaseCard>
          <p class="text-center text-caption text-text-muted">
            Precisa de suporte operacional prioritário?
            <BaseLink href="https://suporte.exemplo.com" variant="muted" size="sm">Fale com o suporte</BaseLink>
          </p>
        </div>
      </div>`,
  }),
}

export const SecaoDeCadastro: Story = {
  name: 'Seção de cadastro',
  render: () => ({
    components,
    setup: () => ({
      name: ref(''),
      email: ref(''),
      phone: ref(''),
      tradeName: ref(''),
      cnpj: ref(''),
      accepted: ref(false),
      User,
      Mail,
      Phone,
      Store,
      UtensilsCrossed,
      ShieldCheck,
      ArrowRight,
    }),
    template: `
      <div class="flex min-h-screen justify-center bg-background p-6">
        <BaseCard as="form" size="lg" class="w-full max-w-[672px]" @submit.prevent>
          <div class="flex flex-col gap-6">
            <BaseSectionHeader title="Dados do responsável" description="Credenciais para login do administrador principal" :icon="User" />
            <BaseField label="Nome completo">
              <BaseInput v-model="name" :leading-icon="User" placeholder="Ex: Carlos André Silveira" autocomplete="name" />
            </BaseField>
            <div class="grid gap-5 sm:grid-cols-2">
              <BaseField label="E-mail de contato">
                <BaseInput v-model="email" type="email" :leading-icon="Mail" placeholder="carlos@seurestaurante.com" autocomplete="email" />
              </BaseField>
              <BaseField label="Telefone do responsável">
                <BaseInput v-model="phone" type="tel" inputmode="tel" :leading-icon="Phone" mask="(##) #####-####" placeholder="(11) 98765-4321" autocomplete="tel-national" />
              </BaseField>
            </div>
            <BaseSectionHeader title="Dados da empresa" description="Identificação jurídica e comercial da operação" :icon="Store">
              <template #aside><BaseBadge shape="pill">Fiscal</BaseBadge></template>
            </BaseSectionHeader>
            <div class="grid gap-5 sm:grid-cols-[3fr_2fr]">
              <BaseField label="Nome fantasia do restaurante">
                <BaseInput v-model="tradeName" :leading-icon="UtensilsCrossed" placeholder="Ex: Bistrô & Trattoria Bella" />
              </BaseField>
              <BaseField label="Número do CNPJ">
                <BaseInput v-model="cnpj" monospace placeholder="00.000.000/0001-00" />
              </BaseField>
            </div>
            <BaseAlert title="Ambiente de exemplo" :icon="ShieldCheck">
              <template #badge><BaseBadge uppercase>Exemplo</BaseBadge></template>
              Texto fictício: o texto definitivo deste quadro está em revisão (UI-01 §10.12).
            </BaseAlert>
            <BaseCheckbox v-model="accepted">
              Eu aceito expressamente os <BaseLink href="#termos" variant="inline">Termos de uso</BaseLink>
              e a <BaseLink href="#privacidade" variant="inline">Política de privacidade</BaseLink> do RistoApp.
            </BaseCheckbox>
            <BaseButton type="submit" size="lg" block :trailing-icon="ArrowRight">Concluir cadastro</BaseButton>
          </div>
        </BaseCard>
      </div>`,
  }),
}
