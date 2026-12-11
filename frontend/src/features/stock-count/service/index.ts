// One function per endpoint of /stock-count; each answer is checked against its schema. One object
// per screen, composed here so callers keep using `stockCountService` (and `vi.spyOn` on it).
import { groupsService } from './groups'
import { itemsService } from './items'
import { overviewService } from './overview'
import { reviewService } from './review'
import { routinesService } from './routines'

export * from './requests'

export const stockCountService = {
  ...overviewService,
  ...groupsService,
  ...routinesService,
  ...itemsService,
  ...reviewService,
}
