import { deviceHttp } from '@/shared/api/device'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'
import type { OperatorIdentity } from '@/shared/api/operators'

import { ITEM_SEARCH_SIZE, MY_MOVEMENTS_PAGE_SIZE } from '../constants'
import { lossItemOptionSchema, savedLossSchema } from '../schemas/declared-loss.schema'
import { myMovementSchema } from '../schemas/my-movement.schema'
import type { DeclareLossPayload, LossItemOption, MyMovement, Paginated, SavedLoss, UpdateLossPayload } from '../types'

const movementsEnvelope = paginatedEnvelope(myMovementSchema)
const itemsEnvelope = paginatedEnvelope(lossItemOptionSchema)
const savedLossEnvelope = successEnvelope(savedLossSchema)

const lossUrl = (lossId: string) => `/inventory/declared-losses/${encodeURIComponent(lossId)}`

/** The identity of a protected write of the device: who and the PIN (Operational 05). */
export type ProtectedIdentity = Required<OperatorIdentity>

/**
 * The movements and the declared losses of the shared device (Operational 10 §10), through the
 * device client: reading needs no PIN; declaring, correcting and cancelling a loss do.
 */
export const deviceMovementsService = {
  /** What the kitchen did in the last 12 hours, every cook or one (count decision 126). */
  async listKitchenMovements({ actorName, page }: { actorName: string | null; page: number }): Promise<Paginated<MyMovement>> {
    const { data } = await deviceHttp.get<unknown>('/inventory/kitchen-movements', {
      params: { page, page_size: MY_MOVEMENTS_PAGE_SIZE, ...(actorName ? { actor_name: actorName } : {}) },
    })
    const parsed = movementsEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  /** Raw items only, as the app (DECLARED_LOSS_RAW_ONLY). */
  async searchItems(term: string): Promise<LossItemOption[]> {
    const { data } = await deviceHttp.get<unknown>('/inventory/items', {
      params: { search: term, status: 'active', kind: 'raw', page_size: ITEM_SEARCH_SIZE },
    })
    return itemsEnvelope.parse(data).data
  },

  async declareLoss(payload: DeclareLossPayload, identity: ProtectedIdentity): Promise<SavedLoss> {
    const { data } = await deviceHttp.post<unknown>('/inventory/declared-losses', { ...payload, ...identity })
    return savedLossEnvelope.parse(data).data
  },

  /** Only its author, known by the PIN (count decision 106). */
  async updateLoss(lossId: string, payload: UpdateLossPayload, identity: ProtectedIdentity): Promise<SavedLoss> {
    const { data } = await deviceHttp.patch<unknown>(lossUrl(lossId), { ...payload, ...identity })
    return savedLossEnvelope.parse(data).data
  },

  /** A POST: the PIN goes in the body (Operational 09 D3). */
  async cancelLoss(lossId: string, identity: ProtectedIdentity): Promise<void> {
    await deviceHttp.post<unknown>(`${lossUrl(lossId)}/cancellation`, identity)
  },
}
