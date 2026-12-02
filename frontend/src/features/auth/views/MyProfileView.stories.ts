import type { Meta, StoryObj } from '@storybook/vue3-vite'

import { BaseTooltipProvider } from '@/shared/components'

import type { MyAccount, MySession, Role } from '../types'
import { provideAccountContext, STORY_ACCOUNT, STORY_SESSIONS } from './account-story-context'
import MyProfileView from './MyProfileView.vue'

interface Args {
  role?: Role
  account?: MyAccount
  sessions?: MySession[]
}

const meta = {
  title: 'Auth/Minha Conta/MyProfileView',
  parameters: {
    layout: 'padded',
    // Dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  args: { role: 'admin', account: STORY_ACCOUNT, sessions: STORY_SESSIONS },
  render: (args) => ({
    components: { MyProfileView, BaseTooltipProvider },
    setup() {
      provideAccountContext(args)
    },
    template: '<BaseTooltipProvider><div style="max-width: 960px"><MyProfileView /></div></BaseTooltipProvider>',
  }),
} satisfies Meta<Args>

export default meta
type Story = StoryObj<typeof meta>

export const Administrador: Story = {}

export const Estoquista: Story = { args: { role: 'stockist' } }
