import { describe, expect, it } from 'vitest'

import indexHtml from '../../../../index.html?raw'

describe('index.html', () => {
  it('links the three browser icons and no template icon', () => {
    // UI-03 case 34
    expect(indexHtml).toContain('<link rel="icon" href="/favicon.ico" sizes="32x32" />')
    expect(indexHtml).toContain('<link rel="icon" href="/favicon.svg" type="image/svg+xml" />')
    expect(indexHtml).toContain('<link rel="apple-touch-icon" href="/apple-touch-icon.png" />')
    expect(indexHtml).not.toContain('vite.svg')
  })
})
