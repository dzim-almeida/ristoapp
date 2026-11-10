// Reads the link printed in the lot label's QR Code (production decision 79):
// `{any origin}/l/{lot_id}?p={portion}&q={quantity}`. The quantity is display only:
// the server never trusts it (decision 65).

export interface LotQr {
  lotId: string // UUID from the path
  portionNumber: number | null // "p"
  quantityLabel: string | null // "q": display only
}

const LOT_PATH = /^\/l\/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\/?$/i

/** Null when the text is not an RistoApp lot link. */
export function parseLotQr(text: string): LotQr | null {
  let url: URL
  try {
    url = new URL(text.trim())
  } catch {
    return null
  }
  const match = LOT_PATH.exec(url.pathname)
  if (!match) return null

  const portion = url.searchParams.get('p')
  const portionNumber = portion && /^[1-9]\d*$/.test(portion) ? Number(portion) : null
  return {
    lotId: match[1]!.toLowerCase(),
    portionNumber,
    quantityLabel: url.searchParams.get('q') || null,
  }
}
