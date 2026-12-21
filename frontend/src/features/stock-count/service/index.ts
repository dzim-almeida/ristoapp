// One function per endpoint of /stock-count; each answer is checked against its schema. One object
// per screen, composed here so callers keep using `stockCountService` (and `vi.spyOn` on it).
import { cookService } from './cook'
import { executionsService } from './executions'
import { groupsService } from './groups'
import { itemsService } from './items'
import { overviewService } from './overview'
import { reviewService } from './review'

export * from './requests'

export const stockCountService = {
  ...overviewService,
  ...groupsService,
  ...executionsService,
  ...itemsService,
  ...reviewService,
  ...cookService,
}
