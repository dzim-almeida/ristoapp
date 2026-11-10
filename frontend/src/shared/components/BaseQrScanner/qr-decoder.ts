// Adapter between the scanner and the QR library (UI-08 D1): the browser's own
// BarcodeDetector when it reads QR Codes, the `barcode-detector` ponyfill (ZXing in
// WebAssembly) otherwise, as on Safari. Swapping the library only changes this file.

/** What the scanner needs: the texts of the QR Codes in one video frame. */
export interface QrDecoder {
  detect(source: HTMLVideoElement): Promise<string[]>
}

interface DetectorLike {
  detect(source: HTMLVideoElement): Promise<Array<{ rawValue: string }>>
}

interface DetectorClass {
  new (options: { formats: string[] }): DetectorLike
  getSupportedFormats(): Promise<readonly string[]>
}

function fromDetector(detector: DetectorLike): QrDecoder {
  return {
    async detect(source) {
      const codes = await detector.detect(source)
      return codes.map((code) => code.rawValue)
    },
  }
}

async function nativeDetector(): Promise<DetectorLike | null> {
  const Native = (globalThis as { BarcodeDetector?: DetectorClass }).BarcodeDetector
  if (!Native) return null
  try {
    const formats = await Native.getSupportedFormats()
    return formats.includes('qr_code') ? new Native({ formats: ['qr_code'] }) : null
  } catch {
    return null
  }
}

let ponyfillReady: Promise<DetectorClass> | null = null

// Loaded on demand; the .wasm is served by the app itself, never by a CDN (decision 78)
function loadPonyfill(): Promise<DetectorClass> {
  ponyfillReady ??= Promise.all([
    import('barcode-detector/ponyfill'),
    import('zxing-wasm/reader/zxing_reader.wasm?url'),
  ]).then(([ponyfill, wasm]) => {
    ponyfill.setZXingModuleOverrides({
      locateFile: (path: string, prefix: string) => (path.endsWith('.wasm') ? wasm.default : prefix + path),
    })
    return ponyfill.BarcodeDetector as unknown as DetectorClass
  })
  return ponyfillReady
}

export async function createQrDecoder(): Promise<QrDecoder> {
  const native = await nativeDetector()
  if (native) return fromDetector(native)
  const Ponyfill = await loadPonyfill()
  return fromDetector(new Ponyfill({ formats: ['qr_code'] }))
}
