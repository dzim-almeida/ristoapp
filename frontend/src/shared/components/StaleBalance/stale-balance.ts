// The texts of the stale balance notice (UI 14 §6.1): when the sales were last posted, so the
// stock balance may be behind. Days are "YYYY-MM-DD" text, never Date (no time zone shift, D4).

export interface StaleBalanceState {
  /** YYYY-MM-DD: the period end of the last posting (GET /sales/status); null without one. */
  postedUntil: string | null
  /** today - postedUntil, never negative. */
  daysBehind: number | null
  overdue: boolean
}

export interface StaleBalanceText {
  tone: 'late' | 'ok'
  /** "Vendas lançadas até 09/11 · há 9 dias" */
  short: string
  title: string
  body: string
}

const NEVER = 'Nenhuma venda lançada ainda'

function relative(days: number): string {
  if (days <= 0) return 'hoje'
  if (days === 1) return 'ontem'
  return `há ${days} dias`
}

export function describeStaleBalance(state: StaleBalanceState): StaleBalanceText {
  if (state.postedUntil === null) {
    return { tone: 'late', short: NEVER, title: NEVER, body: 'O saldo do estoque não considera as vendas. Lance o primeiro período para começar.' }
  }
  const [year = '', month = '', day = ''] = state.postedUntil.split('-')
  const when = relative(state.daysBehind ?? 0)
  return {
    tone: state.overdue ? 'late' : 'ok',
    short: `Vendas lançadas até ${day}/${month} · ${when}`,
    title: `Última venda lançada ${when}`,
    body: `As vendas estão lançadas até ${day}/${month}/${year}. Até lá, o saldo do estoque pode estar desatualizado.`,
  }
}

/** The reminder shows only without a posting or when it is late (D2). */
export function needsReminder(state: StaleBalanceState): boolean {
  return state.postedUntil === null || state.overdue
}
