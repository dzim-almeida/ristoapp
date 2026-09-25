import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { expect, userEvent, within } from 'storybook/test'

import type { LoginFeedback } from '../composables/useLogin'
import LoginForm from './LoginForm.vue'

/** A submit that answers with the given feedback, as useLogin would. */
function answering(feedback: LoginFeedback | null) {
  return async () => feedback
}

const meta = {
  title: 'Auth/LoginForm',
  component: LoginForm,
  args: { isPending: false, submit: answering(null) },
  decorators: [() => ({ template: '<div style="width: 448px"><story /></div>' })],
} satisfies Meta<typeof LoginForm>

export default meta
type Story = StoryObj<typeof meta>

export const Empty: Story = {}

export const FieldErrors: Story = {
  play: async ({ canvasElement }) => {
    await userEvent.click(within(canvasElement).getByRole('button', { name: /Entrar no sistema/ }))
    await expect(await within(canvasElement).findByText('Informe seu e-mail.')).toBeVisible()
  },
}

export const Sending: Story = { args: { isPending: true } }

async function submitFilled(canvasElement: HTMLElement) {
  const canvas = within(canvasElement)
  await userEvent.type(canvas.getByLabelText('E-mail'), 'operador@ristoapp.com')
  await userEvent.type(canvas.getByLabelText('Senha'), 'senha-de-exemplo')
  await userEvent.click(canvas.getByRole('button', { name: /Entrar no sistema/ }))
}

export const InvalidCredentials: Story = {
  args: {
    submit: answering({
      alert: 'E-mail ou senha incorretos.',
      fields: {},
      focus: 'password',
      clearPassword: true,
    }),
  },
  play: async ({ canvasElement }) => {
    await submitFilled(canvasElement)
    await expect(await within(canvasElement).findByRole('alert')).toBeVisible()
  },
}

export const AccountDisabled: Story = {
  args: {
    submit: answering({
      alert: 'Sua conta está desativada. Fale com o suporte.',
      fields: {},
      focus: null,
      clearPassword: true,
    }),
  },
  play: async ({ canvasElement }) => submitFilled(canvasElement),
}

export const NoConnection: Story = {
  args: {
    submit: answering({
      alert: 'Não foi possível conectar ao servidor. Verifique sua conexão.',
      fields: {},
      focus: null,
      clearPassword: false,
    }),
  },
  play: async ({ canvasElement }) => submitFilled(canvasElement),
}
