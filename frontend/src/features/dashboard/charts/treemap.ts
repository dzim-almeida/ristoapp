// Squarified treemap (Bruls, Huizing and van Wijk): blocks with the area of their value, as square as they can be.

export interface Block {
  x: number
  y: number
  width: number
  height: number
}

/** The worst proportion of a strip of blocks laid along `side`: 1 is a square. */
function worstRatio(areas: number[], side: number): number {
  const sum = areas.reduce((total, area) => total + area, 0)
  return Math.max(((side * side) / (sum * sum)) * Math.max(...areas), (sum * sum) / (side * side * Math.min(...areas)))
}

/**
 * One block per value, in the order received; null for a value that is not positive. The layout is made on a
 * rectangle one `gap` larger, and each block gives its gap back at the right and at the bottom.
 */
export function treemap(values: readonly number[], width: number, height: number, gap: number): (Block | null)[] {
  const blocks: (Block | null)[] = values.map(() => null)
  const total = values.reduce((sum, value) => sum + Math.max(value, 0), 0)
  if (total === 0) return blocks

  const free = { x: 0, y: 0, width: width + gap, height: height + gap }
  const scale = (free.width * free.height) / total
  const queue = values
    .map((value, index) => ({ index, area: value * scale }))
    .filter(({ area }) => area > 0)
    .sort((a, b) => b.area - a.area)

  while (queue.length > 0) {
    // The strip takes the shorter side, and grows while its blocks get closer to squares
    const side = Math.min(free.width, free.height)
    const strip = [queue.shift()!]
    const areas = [strip[0]!.area]
    while (queue.length > 0 && worstRatio([...areas, queue[0]!.area], side) <= worstRatio(areas, side)) {
      areas.push(queue[0]!.area)
      strip.push(queue.shift()!)
    }

    const depth = areas.reduce((sum, area) => sum + area, 0) / side
    const upright = free.width >= free.height
    let offset = 0
    for (const { index, area } of strip) {
      const length = area / depth
      blocks[index] = {
        x: upright ? free.x : free.x + offset,
        y: upright ? free.y + offset : free.y,
        width: Math.max((upright ? depth : length) - gap, 0),
        height: Math.max((upright ? length : depth) - gap, 0),
      }
      offset += length
    }
    if (upright) {
      free.x += depth
      free.width -= depth
    } else {
      free.y += depth
      free.height -= depth
    }
  }
  return blocks
}
