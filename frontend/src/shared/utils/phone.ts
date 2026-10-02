// Brazilian phones: area code + 8 digits (landline) or 9 digits (mobile).
// Same rules as the backend (Spec 03 §8.2).

export function normalizePhone(value: string): string {
  let digits = value.replace(/\D/g, '')
  if ((digits.length === 12 || digits.length === 13) && digits.startsWith('55')) digits = digits.slice(2)
  return digits
}

/** Expects an already normalized value. */
export function isValidPhone(value: string): boolean {
  if (value.length !== 10 && value.length !== 11) return false
  const ddd = value.slice(0, 2)
  const number = value.slice(2)
  // Format check, not the official list: valid area codes have no zero
  if (ddd.includes('0')) return false
  return number.length === 9 ? number[0] === '9' : '2345'.includes(number[0])
}

/** Landline (85) 3412-5678 or mobile (11) 98765-4321: maska picks the one that fits. */
export const PHONE_MASK = { mask: ['(##) ####-####', '(##) #####-####'] }

/** "11987654321" → "(11) 98765-4321". A value outside the format comes back as it was. */
export function formatPhone(digits: string): string {
  const match = /^(\d{2})(\d{4,5})(\d{4})$/.exec(digits)
  return match ? `(${match[1]}) ${match[2]}-${match[3]}` : digits
}
