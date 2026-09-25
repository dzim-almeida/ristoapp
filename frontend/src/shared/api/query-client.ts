import { QueryClient } from '@tanstack/vue-query'

import { toApiError } from './errors'

/** Only transient failures (network, 5xx) are worth retrying, at most twice. */
function shouldRetry(failureCount: number, error: unknown): boolean {
  const { status, code } = toApiError(error)
  const transient = code === 'NETWORK_ERROR' || status >= 500
  return transient && failureCount < 2
}

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: shouldRetry, staleTime: 30_000, refetchOnWindowFocus: true },
    // Never repeat a mutation automatically: it could write twice
    mutations: { retry: false },
  },
})
