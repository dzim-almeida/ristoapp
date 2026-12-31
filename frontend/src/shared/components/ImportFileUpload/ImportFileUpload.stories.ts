import type { Meta, StoryObj } from '@storybook/vue3-vite'

import ImportFileUpload from './ImportFileUpload.vue'

const file = new File([new Uint8Array(86_000)], 'vendas-semana.xlsx')

const meta = {
  title: 'Base/ImportFileUpload',
  component: ImportFileUpload,
  args: { file: null, reading: false, disabled: false, error: '' },
  decorators: [() => ({ template: '<div style="max-width: 720px"><story /></div>' })],
} satisfies Meta<typeof ImportFileUpload>

export default meta
type Story = StoryObj<typeof meta>

export const Empty: Story = {}

export const Reading: Story = { args: { reading: true } }

export const Read: Story = { args: { file, contents: '169 produtos' } }

export const Replacing: Story = { args: { file, reading: true, readingText: 'Ligando os produtos…' } }

export const ErrorWithAction: Story = {
  args: {
    file,
    error: 'Não encontramos a coluna de quantidade.',
    errorList: ['codigo', 'nome', 'qtde_vendida'],
  },
  render: (args) => ({
    components: { ImportFileUpload },
    setup: () => ({ args }),
    template: `
      <ImportFileUpload v-bind="args">
        <template #error-action><a href="#" class="font-bold underline">Abrir lançamento</a></template>
      </ImportFileUpload>`,
  }),
}
