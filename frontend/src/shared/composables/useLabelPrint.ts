import { createApp, h, nextTick, readonly, ref, type Ref } from 'vue'

import '../assets/print.css'
import BaseLabel, { type BaseLabelProps } from '../components/BaseLabel/BaseLabel.vue'

export interface PrintableLabel extends BaseLabelProps {
  key: string
}

// The page size goes in only while labels print: any other print of the app keeps A4
const PAGE_RULE = '@page { size: 60mm 40mm; margin: 0; }'
const PRINTING_CLASS = 'is-printing-labels'

/**
 * Prints labels through the browser dialog, one 60 x 40 mm page each (UI-09 D2). It
 * cannot know whether the printer printed: the caller records the request before.
 */
export function useLabelPrint(): {
  print(labels: PrintableLabel[]): Promise<void>
  printing: Readonly<Ref<boolean>>
} {
  const printing = ref(false)

  async function print(labels: PrintableLabel[]): Promise<void> {
    if (labels.length === 0 || printing.value) return
    printing.value = true

    const root = document.createElement('div')
    root.className = 'label-print-root'
    root.setAttribute('aria-hidden', 'true')
    document.body.append(root)
    const app = createApp({
      render: () =>
        labels.map(({ key, ...label }) => h('div', { key, class: 'label-print-page' }, [h(BaseLabel, label)])),
    })
    app.mount(root)

    const page = document.createElement('style')
    page.dataset.labelPrint = ''
    page.textContent = PAGE_RULE
    document.head.append(page)

    await nextTick()
    await document.fonts?.ready

    await new Promise<void>((resolve) => {
      function cleanUp(): void {
        window.removeEventListener('afterprint', cleanUp)
        app.unmount()
        root.remove()
        page.remove()
        document.body.classList.remove(PRINTING_CLASS)
        printing.value = false
        resolve()
      }
      window.addEventListener('afterprint', cleanUp)
      document.body.classList.add(PRINTING_CLASS)
      window.print()
    })
  }

  return { print, printing: readonly(printing) }
}
