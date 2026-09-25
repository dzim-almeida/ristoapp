import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { expect, userEvent, within } from 'storybook/test'

import type { RegisterFeedback } from '../composables/useRegister'
import RegisterForm from './RegisterForm.vue'

/** A submit that answers with the given feedback, as useRegister would. */
function answering(feedback: RegisterFeedback | null) {
  return async () => feedback
}

const meta = {
  title: 'Auth/RegisterForm',
  component: RegisterForm,
  args: { isPending: false, submit: answering(null) },
  decorators: [() => ({ template: '<div style="width: 672px"><story /></div>' })],
} satisfies Meta<typeof RegisterForm>

export default meta
type Story = StoryObj<typeof meta>

export const Empty: Story = {}

export const FieldErrors: Story = {
  play: async ({ canvasElement }) => {
    await userEvent.click(within(canvasElement).getByRole('button', { name: /Concluir cadastro/ }))
    await expect(await within(canvasElement).findByText('Informe o CNPJ.')).toBeVisible()
  },
}

export const Sending: Story = { args: { isPending: true } }

async function fillAndSubmit(canvasElement: HTMLElement) {
  const canvas = within(canvasElement)
  await userEvent.type(canvas.getByLabelText('Nome completo'), 'Carlos André Silveira')
  await userEvent.type(canvas.getByLabelText('E-mail de contato'), 'carlos@seurestaurante.com')
  await userEvent.type(canvas.getByLabelText('Telefone do responsável'), '11987654321')
  await userEvent.type(canvas.getByLabelText('Senha de acesso'), 'Mesa-Azul-42')
  await userEvent.type(canvas.getByLabelText('Nome fantasia do restaurante'), 'Bistrô & Trattoria Bella')
  await userEvent.type(canvas.getByLabelText('Número do CNPJ'), '12abc34501de35')
  await userEvent.click(canvas.getByRole('checkbox'))
  await userEvent.click(canvas.getByRole('button', { name: /Concluir cadastro/ }))
}

export const EmailAlreadyRegistered: Story = {
  args: {
    submit: answering({
      alert: null,
      fields: { email: 'Este e-mail já está cadastrado.' },
      focus: 'email',
      code: 'EMAIL_ALREADY_REGISTERED',
    }),
  },
  play: async ({ canvasElement }) => {
    await fillAndSubmit(canvasElement)
    await expect(await within(canvasElement).findByText('Fazer login')).toBeVisible()
  },
}

export const NoConnection: Story = {
  args: {
    submit: answering({
      alert: 'Não foi possível conectar ao servidor. Verifique sua conexão.',
      fields: {},
      focus: null,
      code: 'NETWORK_ERROR',
    }),
  },
  play: async ({ canvasElement }) => {
    await fillAndSubmit(canvasElement)
    await expect(await within(canvasElement).findByRole('alert')).toBeVisible()
  },
}
