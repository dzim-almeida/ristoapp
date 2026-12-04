import { deviceHttp } from '@/shared/api/device'
import { successEnvelope } from '@/shared/api/envelope'
import type { OperatorIdentity } from '@/shared/api/operators'

import { labelBatchSchema, printLabelsSchema } from '../schemas/label-batch.schema'
import { labelInfoSchema, lotByCodeSchema } from '../schemas/label.schema'
import type { LabelBatch, LabelBatchPayload, LabelInfo, LotByCode, PrintLabels } from '../types'

const labelInfoEnvelope = successEnvelope(labelInfoSchema)
const lotByCodeEnvelope = successEnvelope(lotByCodeSchema)
const labelBatchEnvelope = successEnvelope(labelBatchSchema)
const printLabelsEnvelope = successEnvelope(printLabelsSchema)

const lotUrl = (lotId: string) => `/inventory/lots/${encodeURIComponent(lotId)}`

/**
 * The label reading of the shared device (Operational 10 §10), through the device client: the
 * reading routes of Operational 09, the batch with the PIN at the end, the discard with the PIN and
 * the print of a leftover with the declared cook.
 */
export const deviceInventoryService = {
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
