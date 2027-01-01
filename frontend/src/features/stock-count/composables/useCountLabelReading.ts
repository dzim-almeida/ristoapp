// The reading of "Ler etiquetas" (Stock-Count 19 §10.1): one reading for the whole count; each
// label goes to its own item, which becomes counted. Nothing leaves the stock here.
import { computed, ref } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import { type CountLabelBody, stockCountService } from '../service'
import type { CountLabel, Unit } from '../types'

export interface ReadingRow {
  key: string
  status: 'ok' | 'used' | 'refused'
  /** The item, or what was read when the API refused it. */
  title: string
  itemId: string | null
  label: CountLabel | null
  message: string | null
  /** The weight of the pot as it was typed, with its unit. */
  weight: string | null
}

export interface ReadingNotice {
  tone: 'neutral' | 'danger'
  title: string
  text?: string
}

/** A whole-lot pot: the API asks its weight (LABEL_WEIGHT_REQUIRED). */
export interface WeightRequest {
  body: CountLabelBody
  /** Null until the API says which item it is of (or when it does not). */
  itemName: string | null
  /** The typed code, or the code of the lot once known. */
  code: string | null
}

const NOT_FOUND = 'Etiqueta não encontrada.'
const REFUSED: Record<string, ReadingNotice> = {
  PORTION_REPLACED: { tone: 'danger', title: 'Etiqueta trocada.', text: 'Leia a etiqueta nova, colada por cima desta.' },
  LABEL_WEIGHT_NOT_ALLOWED: { tone: 'danger', title: 'Esta etiqueta não é pesada.' },
  LOT_NOT_FOUND: { tone: 'danger', title: NOT_FOUND },
  PORTION_NOT_FOUND: { tone: 'danger', title: NOT_FOUND },
}
const TRY_AGAIN = 'Não foi possível ler a etiqueta. Tente novamente.'
const CARD_NOT_YOURS_MESSAGE = 'Este insumo é do grupo de outra pessoa. Só o responsável do grupo lê as etiquetas dele.'
/** No answer of the API (network, unexpected body): the person just tries again. */
const NO_API_CODE = new Set(['NETWORK_ERROR', 'UNKNOWN', 'INVALID_RESPONSE'])
const REMOVE_FAILED = 'Não foi possível remover a etiqueta. Tente novamente.'

/** "2,5 kg": the answer of the API brings the number without its unit. */
function weightOf({ weight, weight_unit: unit }: CountLabelBody): string | null {
  if (weight === undefined || !unit) return null
  return `${formatDecimal(weight, { maxPlaces: 3 })} ${UNIT_LABELS[unit]}`
}

/** What the person read: the typed code, or the portion of the QR. */
function titleOf(body: CountLabelBody): string {
  return 'code' in body ? body.code : `Porção ${body.portion_number}`
}

export function useCountLabelReading(executionId: string, options: { onChanged?: () => void } = {}) {
  const rows = ref<ReadingRow[]>([])
  const notice = ref<ReadingNotice | null>(null)
  const weightRequest = ref<WeightRequest | null>(null)
  const busy = ref(false)
  let refusedKey = 0

  const readRows = computed(() => rows.value.filter((row) => row.status !== 'refused'))
  const readCount = computed(() => readRows.value.length)
  const itemCount = computed(() => new Set(readRows.value.map((row) => row.itemId)).size)
  /** The labels of an item read in this session ("{n} etiquetas lidas agora"). */
  const labelsOf = (itemId: string) => readRows.value.filter((row) => row.itemId === itemId).length

  async function read(body: CountLabelBody): Promise<boolean> {
    busy.value = true
    notice.value = null
    try {
      const { label, item } = await stockCountService.readCountLabel(executionId, body)
      const row: ReadingRow = {
        key: label.portion_id,
        status: label.already_used ? 'used' : 'ok',
        title: item.name,
        itemId: item.id,
        label,
        message: null,
        weight: weightOf(body),
      }
      const index = rows.value.findIndex((entry) => entry.key === label.portion_id)
      if (index >= 0) {
        // Reading again updates the reading (and the weight): no new row
        rows.value = rows.value.map((entry, position) => (position === index ? row : entry))
        if (body.weight === undefined) notice.value = { tone: 'neutral', title: 'Etiqueta já lida nesta contagem.' }
      } else {
        rows.value = [row, ...rows.value]
      }
      options.onChanged?.()
      return true
    } catch (thrown) {
      // The service rethrows the raw AxiosError: only toApiError reads the code (F3, 2026-12-04)
      const error = toApiError(thrown)
      if (NO_API_CODE.has(error.code)) {
        notice.value = { tone: 'danger', title: TRY_AGAIN }
      } else if (error.code === 'LABEL_WEIGHT_REQUIRED') {
        askWeight(body)
      } else if (error.code === 'LABEL_ITEM_NOT_IN_COUNT' || error.code === 'CARD_NOT_YOURS') {
        refusedKey += 1
        // A card of someone else: the reading of its labels is only for its responsible (Stock-Count 56 §8.8)
        const message = error.code === 'CARD_NOT_YOURS' ? CARD_NOT_YOURS_MESSAGE : error.message
        const row: ReadingRow = { key: `refused-${refusedKey}`, status: 'refused', title: titleOf(body), itemId: null, label: null, message, weight: null }
        rows.value = [row, ...rows.value]
      } else {
        notice.value = REFUSED[error.code] ?? { tone: 'danger', title: error.message }
      }
      return false
    } finally {
      busy.value = false
    }
  }

  /** The panel opens at once; the name of the item comes right after, so the right pot is weighed. */
  function askWeight(body: CountLabelBody): void {
    weightRequest.value = { body, itemName: null, code: 'code' in body ? body.code : null }
    const asked = weightRequest.value
    stockCountService.getLabelOwner(body).then(
      ({ itemName, lotCode }) => {
        if (weightRequest.value === asked) weightRequest.value = { ...asked, itemName, code: lotCode }
      },
      () => {}, // Without the name the pot can still be weighed
    )
  }

  async function saveWeight(weight: string, unit: Unit): Promise<void> {
    const request = weightRequest.value
    if (!request) return
    weightRequest.value = null
    await read({ ...request.body, weight, weight_unit: unit })
  }

  function skipWeight(): void {
    weightRequest.value = null
  }

  async function remove(row: ReadingRow): Promise<void> {
    if (!row.itemId || !row.label) return
    busy.value = true
    notice.value = null
    try {
      await stockCountService.removeItemLabel(executionId, row.itemId, row.label.portion_id)
      rows.value = rows.value.filter((entry) => entry.key !== row.key)
      options.onChanged?.()
    } catch (error) {
      if (toApiError(error).code === 'LABEL_NOT_READ') {
        rows.value = rows.value.filter((entry) => entry.key !== row.key)
        notice.value = { tone: 'danger', title: 'Esta etiqueta não foi lida nesta contagem.' }
        options.onChanged?.()
      } else {
        notice.value = { tone: 'danger', title: REMOVE_FAILED }
      }
    } finally {
      busy.value = false
    }
  }

  function reset(): void {
    rows.value = []
    notice.value = null
    weightRequest.value = null
  }

  return { rows, notice, weightRequest, busy, readCount, itemCount, labelsOf, read, saveWeight, skipWeight, remove, reset }
}
