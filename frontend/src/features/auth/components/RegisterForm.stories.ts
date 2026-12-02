import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { expect, userEvent, within } from 'storybook/test'

import type { RegisterFeedback } from '../composables/useRegister'
import { authService } from '../service'
import type { CnpjLookupResult } from '../types'
import RegisterForm from './RegisterForm.vue'

/** The CNPJ lookup answers with the given result while the story is open (Auth 22). */
function lookupAnswering(result: CnpjLookupResult) {
  return () => {
    const original = authService.lookupCnpj
    authService.lookupCnpj = async () => result
    return () => {
      authService.lookupCnpj = original
    }
  }
}

const EMPTY_LOOKUP = { corporate_name: null, trade_name: null, address: null }

async function typeCnpj(canvasElement: HTMLElement) {
  await userEvent.type(within(canvasElement).getByLabelText('Número do CNPJ'), '11222333000181')
}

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
  await userEvent.type(canvas.getByLabelText('E-mail de contato'), 'helena@seurestaurante.com')
  await userEvent.type(canvas.getByLabelText('Telefone do responsável'), '11987654321')
  await userEvent.type(canvas.getByLabelText('Senha de acesso'), 'Mesa-Azul-42')
  await userEvent.type(canvas.getByLabelText('Número do CNPJ'), '12abc34501de35')
  await userEvent.type(canvas.getByLabelText('Razão social'), 'Bistrô e Trattoria Bella Ltda.')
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
      dropAddress: false,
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
      dropAddress: false,
    }),
  },
  play: async ({ canvasElement }) => {
    await fillAndSubmit(canvasElement)
    await expect(await within(canvasElement).findByRole('alert')).toBeVisible()
  },
}

/** CNPJ found: names filled in, green notice and the address (Figma 1473:1190). */
export const CnpjFound: Story = {
  beforeEach: lookupAnswering({
    status: 'found',
    corporate_name: 'La Piazza Restaurante Ltda.',
    trade_name: 'La Piazza',
    address: {
      zip_code: '63500000',
      street: 'Rua Floriano Peixoto',
      number: '120',
      complement: null,
      district: 'Centro',
      city: 'Iguatu',
      state: 'CE',
    },
  }),
  play: async ({ canvasElement }) => {
    await typeCnpj(canvasElement)
    await expect(await within(canvasElement).findByText(/Encontramos os dados deste CNPJ/)).toBeVisible()
  },
}

/** Lookup unavailable: yellow notice, the fields filled by hand (Figma 1473:1409). */
export const CnpjLookupUnavailable: Story = {
  beforeEach: lookupAnswering({ status: 'unavailable', ...EMPTY_LOOKUP }),
  play: async ({ canvasElement }) => {
    await typeCnpj(canvasElement)
    await expect(await within(canvasElement).findByText(/Não conseguimos consultar o CNPJ agora/)).toBeVisible()
  },
}

/** CNPJ not found: neutral notice. */
export const CnpjNotFound: Story = {
  beforeEach: lookupAnswering({ status: 'not_found', ...EMPTY_LOOKUP }),
  play: async ({ canvasElement }) => {
    await typeCnpj(canvasElement)
    await expect(await within(canvasElement).findByText(/Não encontramos este CNPJ/)).toBeVisible()
  },
}
