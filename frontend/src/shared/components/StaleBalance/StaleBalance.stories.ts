import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseButton from '../BaseButton/BaseButton.vue'
import BaseStatCard from '../BaseStatCard/BaseStatCard.vue'
import BaseTooltipProvider from '../BaseTooltip/BaseTooltipProvider.vue'
import type { StaleBalanceState } from './stale-balance'
import StaleBalanceCaption from './StaleBalanceCaption.vue'
import StaleBalanceMarker from './StaleBalanceMarker.vue'
import StaleBalanceReminder from './StaleBalanceReminder.vue'
import { Package } from '@lucide/vue'

const LATE: StaleBalanceState = { postedUntil: '2026-11-09', daysBehind: 9, overdue: true }
const OK: StaleBalanceState = { postedUntil: '2026-11-17', daysBehind: 1, overdue: false }
const NEVER: StaleBalanceState = { postedUntil: null, daysBehind: null, overdue: false }

const meta = {
  title: 'Base/StaleBalance',
  parameters: { layout: 'padded' },
} satisfies Meta

export default meta
type Story = StoryObj

/** The marker beside "SALDO" in a table header: late, in time, never posted (frame 663:417). */
function marker(state: StaleBalanceState): Story {
  return {
    render: () => ({
      components: { BaseTooltipProvider, StaleBalanceMarker },
      setup: () => ({ state }),
      template: `
        <BaseTooltipProvider>
          <table class="text-sm"><thead><tr class="bg-surface-muted">
            <th scope="col" class="px-4 py-3 text-2xs font-semibold tracking-wider text-text-muted uppercase">
              <span class="inline-flex items-center gap-1.5"><StaleBalanceMarker :state="state" />Saldo</span>
            </th>
          </tr></thead></table>
        </BaseTooltipProvider>`,
    }),
  }
}

/** The caption under the balance card of the item detail. */
function caption(state: StaleBalanceState): Story {
  return {
    render: () => ({
      components: { BaseStatCard, StaleBalanceCaption },
      setup: () => ({ state, Package }),
      template: `
        <div class="flex w-80 flex-col gap-2">
          <BaseStatCard label="Saldo atual" value="19.000 g" :icon="Package" />
          <StaleBalanceCaption :state="state" />
        </div>`,
    }),
  }
}

/** The reminder of the stock overview, with the page's button. */
function reminder(state: StaleBalanceState): Story {
  return {
    render: () => ({
      components: { BaseButton, StaleBalanceReminder },
      setup: () => ({ state }),
      template: `
        <div class="max-w-[1000px]">
          <StaleBalanceReminder :state="state">
            <template #actions><BaseButton variant="secondary" size="sm">Lançar vendas</BaseButton></template>
          </StaleBalanceReminder>
        </div>`,
    }),
  }
}

export const MarkerLate = marker(LATE)
export const MarkerOk = marker(OK)
export const MarkerNever = marker(NEVER)
export const CaptionLate = caption(LATE)
export const CaptionOk = caption(OK)
export const CaptionNever = caption(NEVER)
export const ReminderLate = reminder(LATE)
export const ReminderNever = reminder(NEVER)
