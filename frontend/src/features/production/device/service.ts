import { deviceHttp } from '@/shared/api/device'

import { createProductionService, type ProductionService } from '../service'

/**
 * The production of the shared device (Production 19): the same calls as the app, through the
 * device client (the routes of Operational 03 to 05). The cooks of the selection moved to
 * `shared/api/operators.ts` (Operational 10 D2).
 */
export const deviceProductionService: ProductionService = createProductionService(deviceHttp)
