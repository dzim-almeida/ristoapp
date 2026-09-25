// CNPJ, numeric and alphanumeric (IN RFB 2.229/2024). Same algorithm as the
// backend (Spec 03 §8.1), so both sides agree on what is valid.
const FORMAT = /^[0-9A-Z]{12}[0-9]{2}$/
const W1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
const W2 = [6, ...W1]

export function normalizeCnpj(value: string): string {
  return value.replace(/[.\-/\s]/g, '').toUpperCase()
}

function dv(base: string, weights: number[]): string {
  // ASCII code minus 48: '0' -> 0, 'A' -> 17 (same result as before for digits)
  const sum = [...base].reduce((acc, char, i) => acc + (char.charCodeAt(0) - 48) * weights[i], 0)
  const remainder = sum % 11
  return remainder < 2 ? '0' : String(11 - remainder)
}

/** Expects an already normalized value. */
export function isValidCnpj(value: string): boolean {
  if (!FORMAT.test(value) || new Set(value).size === 1) return false
  const first = dv(value.slice(0, 12), W1)
  const second = dv(value.slice(0, 12) + first, W2)
  return value.slice(12) === first + second
}
