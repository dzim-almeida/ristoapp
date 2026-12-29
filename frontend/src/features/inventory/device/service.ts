import { deviceHttp } from '@/shared/api/device'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'
import type { OperatorIdentity } from '@/shared/api/operators'

import { categoryOptionSchema, itemCookSchema } from '../schemas/item-cook.schema'
import { labelBatchSchema, printLabelsSchema } from '../schemas/label-batch.schema'
import { labelInfoSchema, lotByCodeSchema } from '../schemas/label.schema'
import type { LabelBatch, LabelBatchPayload, LabelInfo, LotByCode, PrintLabels } from '../types'
import { ITEM_PAGE_SIZE } from './constants'

const labelInfoEnvelope = successEnvelope(labelInfoSchema)
const lotByCodeEnvelope = successEnvelope(lotByCodeSchema)
const labelBatchEnvelope = successEnvelope(labelBatchSchema)
const printLabelsEnvelope = successEnvelope(printLabelsSchema)
const itemsEnvelope = paginatedEnvelope(itemCookSchema)
const categoryOptionsEnvelope = successEnvelope(categoryOptionSchema.array())

const lotUrl = (lotId: string) => `/inventory/lots/${encodeURIComponent(lotId)}`

/**
 * The inventory and the label reading of the shared device (Operational 10 §10 and Operational 13 §7),
 * through the device client. Reading the items needs no PIN; the batch, the discard and the loss do.
 */
export const deviceInventoryService = {
  // --- Insumos (Operational 13 §7) ---------------------------------------------------------------

  /** Raw and semi-prepared items, by name and category; no stock figure comes back. */
  async listItems({ search, categoryId, page }: { search: string; categoryId: string | null; page: number }) {
    const { data } = await deviceHttp.get<unknown>('/inventory/items', {
      params: {
        page,
        page_size: ITEM_PAGE_SIZE,
        ...(search ? { search } : {}),
        ...(categoryId ? { category_id: categoryId } : {}),
      },
    })
    const parsed = itemsEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async categoryOptions() {
    const { data } = await deviceHttp.get<unknown>('/inventory/categories/options')
    return categoryOptionsEnvelope.parse(data).data
  },

  /** Written to the ledger now as a Perda (Inventory 39); the PIN goes in the body (Operational 09 D3). */
  async declareLoss(
    body: { item_id: string; quantity: string; unit: string; cause: string; justification: string },
    identity: Required<OperatorIdentity>,
  ): Promise<void> {
    await deviceHttp.post<unknown>('/inventory/declared-losses', { ...body, operator_id: identity.operator_id, pin: identity.pin })
  },

  // --- Ler etiqueta (Operational 10 §10): the reading routes of Operational 09, the batch with the
  // PIN at the end, the discard with the PIN and the print of a leftover with the declared cook ---
  /** What the label is now; never writes (count decision 141). */
  async getLabel(lotId: string, portionNumber: number): Promise<LabelInfo> {
    const { data } = await deviceHttp.get<unknown>('/inventory/labels', { params: { lot_id: lotId, portion_number: portionNumber } })
    return labelInfoEnvelope.parse(data).data
  },

  /** The lot and its portions, for "Digitar código" (A04). */
  async getLotByCode(code: string): Promise<LotByCode> {
    const { data } = await deviceHttp.get<unknown>('/inventory/lots/by-code', { params: { code } })
    return lotByCodeEnvelope.parse(data).data
  },

  /** The whole list at once, all or nothing (revision 6 of the agreement). */
  async labelBatch(payload: LabelBatchPayload): Promise<LabelBatch> {
    const { data } = await deviceHttp.post<unknown>('/labels/batch', payload)
    return labelBatchEnvelope.parse(data).data
  },

  /** "Descartar lote" of an expired lot, with who confirms with the PIN (D8). */
  async discardLot(lotId: string, identity: OperatorIdentity): Promise<void> {
    await deviceHttp.post<unknown>(`${lotUrl(lotId)}/discard`, identity)
  },

  async lotLabels(lotId: string): Promise<PrintLabels> {
    const { data } = await deviceHttp.get<unknown>(`${lotUrl(lotId)}/labels`)
    return printLabelsEnvelope.parse(data).data
  },

  /** Records the print of the leftover labels in the name of the cook of the PIN (A12). */
  async recordLabelPrint(lotId: string, payload: { portion_ids: string[]; operator_id: string }): Promise<PrintLabels> {
    const { data } = await deviceHttp.post<unknown>(`${lotUrl(lotId)}/label-prints`, payload)
    return printLabelsEnvelope.parse(data).data
  },
}
