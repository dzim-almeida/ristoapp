import { ref } from 'vue'

import { useLabelPrint } from '@/shared/composables/useLabelPrint'

import { LAST_PRINT_TEST_KEY } from '../constants'

const DATE_TIME = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: '2-digit', hour: '2-digit', minute: '2-digit' })

/** The last test print of this device, or null (also read by the home page, Settings 04). */
export function readLastPrintTest(): string | null {
  try {
    return localStorage.getItem(LAST_PRINT_TEST_KEY)
  } catch {
    // No storage (private mode, blocked): the page goes on without the badge
    return null
  }
}

function write(value: string): void {
  try {
    localStorage.setItem(LAST_PRINT_TEST_KEY, value)
  } catch {
    // Same as above: the test still prints
  }
}

/**
 * The test print of this device (Settings 05 §4.2): a sample label with the restaurant,
 * "Etiqueta de teste", date and time. The time is recorded when the print window opens:
 * the app cannot know whether the printer printed (UI-09 D2).
 */
export function useLastPrintTest(restaurant: () => string, now: () => Date = () => new Date()) {
  const lastTest = ref<string | null>(readLastPrintTest())
  const { print, printing } = useLabelPrint()

  async function printTest(): Promise<void> {
    const when = now()
    lastTest.value = when.toISOString()
    write(lastTest.value)
    await print([
      {
        key: 'test',
        title: 'Etiqueta de teste',
        lotLine: restaurant(),
        producedLine: `Impressa em ${DATE_TIME.format(when)}`,
        expiryLine: 'TESTE DE IMPRESSÃO',
        qrValue: 'ristoapp-etiqueta-de-teste',
        footerLines: ['Falhas de impressão não alteram o estoque.'],
      },
    ])
  }

  return { lastTest, printTest, printing }
}
