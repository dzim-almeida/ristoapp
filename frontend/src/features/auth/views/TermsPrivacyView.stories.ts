import type { Meta, StoryObj } from '@storybook/vue3-vite'

import { BaseTooltipProvider } from '@/shared/components'

import type { MyAccount, MySession, Role } from '../types'
import { provideAccountContext, STORY_ACCOUNT, STORY_SESSIONS } from './account-story-context'
import TermsPrivacyView from './TermsPrivacyView.vue'

interface Args {
  role?: Role
  account?: MyAccount
  sessions?: MySession[]
}

const meta = {
  title: 'Auth/Minha Conta/TermsPrivacyView',
  parameters: {
    layout: 'padded',
    // Dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  args: { role: 'admin', account: STORY_ACCOUNT, sessions: STORY_SESSIONS },
  render: (args) => ({
    components: { TermsPrivacyView, BaseTooltipProvider },
    setup() {
      provideAccountContext(args)
    },
    template: '<BaseTooltipProvider><div style="max-width: 960px"><TermsPrivacyView /></div></BaseTooltipProvider>',
  }),
} satisfies Meta<Args>

export default meta
type Story = StoryObj<typeof meta>

export const Administrador: Story = {}

/** No acceptance on record: dashes and the notice. */
export const SemAceite: Story = { args: { account: { ...STORY_ACCOUNT, terms: { version: null, accepted_at: null } } } }
