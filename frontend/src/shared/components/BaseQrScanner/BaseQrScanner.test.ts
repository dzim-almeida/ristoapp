import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import BaseQrScanner from './BaseQrScanner.vue'

const detect = vi.fn<(source: HTMLVideoElement) => Promise<string[]>>()
vi.mock('./qr-decoder', () => ({ createQrDecoder: async () => ({ detect }) }))

const SCANNING = 'Aponte a câmera para o QR Code da etiqueta. A leitura é contínua.'
const DENIED = 'A câmera foi bloqueada. Libere nas configurações do navegador ou use Digitar código.'
const UNAVAILABLE_ADMIN = 'Este aparelho não tem câmera disponível. Use Digitar código.'
const UNAVAILABLE_OPERATOR = 'Este aparelho não tem câmera disponível. Chame o administrador para ler a etiqueta.'

const stopTrack = vi.fn()
const getUserMedia = vi.fn()

function setEnvironment({ secure = true, camera = true } = {}) {
  Object.defineProperty(window, 'isSecureContext', { value: secure, configurable: true })
  Object.defineProperty(navigator, 'mediaDevices', {
    value: camera ? { getUserMedia } : undefined,
    configurable: true,
  })
}

async function mountScanner(props: { active: boolean; paused?: boolean; canTypeCode?: boolean }) {
  const wrapper = mount(BaseQrScanner, { props })
  await flushPromises()
  return wrapper
}

describe('BaseQrScanner', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    detect.mockReset().mockResolvedValue([])
    stopTrack.mockReset()
    getUserMedia.mockReset().mockResolvedValue({ getTracks: () => [{ stop: stopTrack }] })
    vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue(undefined)
    setEnvironment()
  })
  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('asks for the back camera and starts scanning when active', async () => {
    // case 1
    const wrapper = await mountScanner({ active: true })
    expect(getUserMedia).toHaveBeenCalledWith({ video: { facingMode: { ideal: 'environment' } }, audio: false })
    expect(wrapper.get('[role="region"]').attributes('aria-label')).toBe('Leitor de QR Code')
    expect(wrapper.get('[aria-live="polite"]').text()).toBe(SCANNING)
  })

  it('tells the camera is being allowed while the browser asks', async () => {
    getUserMedia.mockReturnValue(new Promise(() => {}))
    const wrapper = await mountScanner({ active: true })
    expect(wrapper.get('[aria-live="polite"]').text()).toBe('Permitindo o uso da câmera…')
  })

  it('shows the denied state when the permission is refused', async () => {
    // case 2
    getUserMedia.mockRejectedValue(new DOMException('denied', 'NotAllowedError'))
    const wrapper = await mountScanner({ active: true })
    expect(wrapper.get('[aria-live="polite"]').text()).toBe(DENIED)
  })

  it('shows the unavailable state when the browser has no media devices', async () => {
    // case 3
    setEnvironment({ camera: false })
    const wrapper = await mountScanner({ active: true })
    expect(wrapper.get('[aria-live="polite"]').text()).toBe(UNAVAILABLE_ADMIN)
  })

  it('shows the unavailable state when the device has no camera', async () => {
    getUserMedia.mockRejectedValue(new DOMException('none', 'NotFoundError'))
    const wrapper = await mountScanner({ active: true })
    expect(wrapper.get('[aria-live="polite"]').text()).toBe(UNAVAILABLE_ADMIN)
  })

  it('shows the insecure state, with the unavailable text, outside HTTPS', async () => {
    // case 4
    setEnvironment({ secure: false })
    const wrapper = await mountScanner({ active: true })
    expect(getUserMedia).not.toHaveBeenCalled()
    expect(wrapper.get('[data-state]').attributes('data-state')).toBe('insecure')
    expect(wrapper.get('[aria-live="polite"]').text()).toBe(UNAVAILABLE_ADMIN)
  })

  describe('when the camera is unavailable, by role', () => {
    it('tells the admin to type the code when canTypeCode is true (unavailable)', async () => {
      setEnvironment({ camera: false })
      const wrapper = await mountScanner({ active: true, canTypeCode: true })
      expect(wrapper.get('[data-state]').attributes('data-state')).toBe('unavailable')
      expect(wrapper.get('[aria-live="polite"]').text()).toBe(UNAVAILABLE_ADMIN)
    })

    it('tells the admin to type the code when canTypeCode is true (insecure)', async () => {
      setEnvironment({ secure: false })
      const wrapper = await mountScanner({ active: true, canTypeCode: true })
      expect(wrapper.get('[data-state]').attributes('data-state')).toBe('insecure')
      expect(wrapper.get('[aria-live="polite"]').text()).toBe(UNAVAILABLE_ADMIN)
    })

    it('tells the cook and the stockist to call the admin when canTypeCode is false (unavailable)', async () => {
      setEnvironment({ camera: false })
      const wrapper = await mountScanner({ active: true, canTypeCode: false })
      expect(wrapper.get('[data-state]').attributes('data-state')).toBe('unavailable')
      expect(wrapper.get('[aria-live="polite"]').text()).toBe(UNAVAILABLE_OPERATOR)
    })

    it('tells the cook and the stockist to call the admin when canTypeCode is false (insecure)', async () => {
      setEnvironment({ secure: false })
      const wrapper = await mountScanner({ active: true, canTypeCode: false })
      expect(wrapper.get('[data-state]').attributes('data-state')).toBe('insecure')
      expect(wrapper.get('[aria-live="polite"]').text()).toBe(UNAVAILABLE_OPERATOR)
    })
  })

  it('emits a QR once and not again within 2 s', async () => {
    // case 5
    detect.mockResolvedValue(['https://app.ristoapp.com.br/l/abc?p=1'])
    const wrapper = await mountScanner({ active: true })
    await vi.advanceTimersByTimeAsync(250)
    await vi.advanceTimersByTimeAsync(250)
    expect(wrapper.emitted('decode')).toEqual([['https://app.ristoapp.com.br/l/abc?p=1']])

    detect.mockResolvedValue(['https://app.ristoapp.com.br/l/abc?p=2'])
    await vi.advanceTimersByTimeAsync(250)
    expect(wrapper.emitted('decode')).toHaveLength(2)
  })

  it('emits the same QR again once it has been out of sight for 2 s', async () => {
    detect.mockResolvedValue(['qr-1'])
    const wrapper = await mountScanner({ active: true })
    await vi.advanceTimersByTimeAsync(250)
    detect.mockResolvedValue([])
    await vi.advanceTimersByTimeAsync(2100)
    detect.mockResolvedValue(['qr-1'])
    await vi.advanceTimersByTimeAsync(250)
    expect(wrapper.emitted('decode')).toEqual([['qr-1'], ['qr-1']])
  })

  it('does not read while paused', async () => {
    detect.mockResolvedValue(['qr-1'])
    const wrapper = await mountScanner({ active: true, paused: true })
    await vi.advanceTimersByTimeAsync(1000)
    expect(detect).not.toHaveBeenCalled()
    expect(wrapper.emitted('decode')).toBeUndefined()
  })

  it('stops the camera tracks when it turns inactive and when it unmounts', async () => {
    // case 6
    const wrapper = await mountScanner({ active: true })
    await wrapper.setProps({ active: false })
    expect(stopTrack).toHaveBeenCalledTimes(1)

    await wrapper.setProps({ active: true })
    await flushPromises()
    wrapper.unmount()
    expect(stopTrack).toHaveBeenCalledTimes(2)
  })

  it('stops a stream that arrives after it turned inactive', async () => {
    let resolve!: (stream: unknown) => void
    getUserMedia.mockReturnValue(new Promise((r) => (resolve = r)))
    const wrapper = await mountScanner({ active: true })
    await wrapper.setProps({ active: false })
    resolve({ getTracks: () => [{ stop: stopTrack }] })
    await flushPromises()
    expect(stopTrack).toHaveBeenCalledTimes(1)
  })
})
