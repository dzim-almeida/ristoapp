import { AxiosError } from 'axios'
import { z, ZodError } from 'zod'

// --- Error body of the API (backend Spec CORE-01) ---------------------------------

const errorBodySchema = z.object({
  success: z.literal(false),
  error: z.object({
    code: z.string().min(1),
    message: z.string(),
    field: z.string().nullable(),
    details: z.array(z.object({ field: z.string().nullable(), message: z.string() })),
  }),
})

// --- Public type ---------------------------------------------------------------------

/** One entry of `details`, as the API sent it. */
export interface ApiErrorDetail {
  field: string | null
  message: string
}

// Explicit fields instead of constructor parameter properties: the project
// compiles with erasableSyntaxOnly.
export class ApiError extends Error {
  readonly status: number
  readonly code: string
  /** Errors per field: { email: 'Este e-mail já está cadastrado.' } */
  readonly fields: Record<string, string>
  /** Every detail, in order: some screens list them (Tech-spec 11 §10). */
  readonly details: ApiErrorDetail[]

  constructor(
    status: number,
    code: string,
    message: string,
    fields: Record<string, string> = {},
    details: ApiErrorDetail[] = [],
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.fields = fields
    this.details = details
  }
}

// --- Code reading (used by the interceptor) ------------------------------------------

export function readErrorCode(data: unknown): string | null {
  const parsed = errorBodySchema.safeParse(data)
  return parsed.success ? parsed.data.error.code : null
}

// --- Conversion ------------------------------------------------------------------------

/**
 * The only place that reads error bodies. safeParse everywhere: an unexpected
 * body (e.g. an HTML page from a proxy) must not throw inside error handling.
 */
export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error

  if (error instanceof ZodError) {
    if (import.meta.env.DEV) console.error('API response outside the contract:', error.issues)
    return new ApiError(0, 'INVALID_RESPONSE', 'O servidor respondeu em um formato inesperado.')
  }

  if (!(error instanceof AxiosError)) {
    return new ApiError(0, 'UNKNOWN', 'Ocorreu um erro inesperado.')
  }
  if (!error.response) {
    return new ApiError(
      0,
      'NETWORK_ERROR',
      'Não foi possível conectar ao servidor. Verifique sua conexão.',
    )
  }

  const { status, data } = error.response
  const parsed = errorBodySchema.safeParse(data)
  if (!parsed.success) {
    return new ApiError(status, 'UNKNOWN', 'Ocorreu um erro inesperado. Tente novamente.')
  }

  const { code, message, field, details } = parsed.data.error
  const fields: Record<string, string> = {}
  if (field) fields[field] = message
  for (const detail of details) {
    // First message of each field wins
    if (detail.field) fields[detail.field] ??= detail.message
  }
  return new ApiError(status, code, message, fields, details)
}
