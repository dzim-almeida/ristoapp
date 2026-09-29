/**
 * First letter of the first and of the last word, uppercased ("Maria da Silva" → "MS").
 * Accents are kept ("Ágata Luz" → "ÁL"). Empty for a missing or blank name.
 */
export function getInitials(name: string | null | undefined): string {
  const words = (name ?? '').trim().split(/\s+/).filter(Boolean)
  if (words.length === 0) return ''

  const first = words[0]!
  const last = words.length > 1 ? words[words.length - 1]! : ''
  // Array.from keeps a letter built from two UTF-16 units whole
  return (Array.from(first)[0]! + (Array.from(last)[0] ?? '')).toUpperCase()
}
