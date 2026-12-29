<script setup lang="ts">
import { CameraOff, LoaderCircle } from '@lucide/vue'
import { computed, onBeforeUnmount, ref, useTemplateRef, watch } from 'vue'

import { createQrDecoder, type QrDecoder } from './qr-decoder'

const props = withDefaults(
  defineProps<{
    /** Turns the camera on and off. */
    active: boolean
    /** Keeps the camera on without reading (a dialog over it, a request in flight). */
    paused?: boolean
    /** Whether this role types the label code (the admin does): picks the no-camera message. */
    canTypeCode?: boolean
  }>(),
  { paused: false, canTypeCode: true },
)

const emit = defineEmits<{ decode: [text: string] }>()

export type QrScannerState = 'idle' | 'requesting' | 'scanning' | 'denied' | 'unavailable' | 'insecure'

const SCAN_INTERVAL_MS = 200
/** The same QR is read again only after this long out of sight (D2). */
const REPEAT_AFTER_MS = 2000

const MESSAGES: Record<Exclude<QrScannerState, 'unavailable' | 'insecure'>, string> = {
  idle: '',
  requesting: 'Permitindo o uso da câmera…',
  scanning: 'Aponte a câmera para o QR Code da etiqueta. A leitura é contínua.',
  denied: 'A câmera foi bloqueada. Libere nas configurações do navegador ou use Digitar código.',
}

/** Without a camera (or outside HTTPS): the admin types the code; the other roles call the admin. */
const NO_CAMERA_MESSAGES = {
  admin: 'Este aparelho não tem câmera disponível. Use Digitar código.',
  operator: 'Este aparelho não tem câmera disponível. Chame o administrador para ler a etiqueta.',
} as const

const state = ref<QrScannerState>('idle')
const message = computed(() => {
  const current = state.value
  if (current === 'unavailable' || current === 'insecure') {
    return props.canTypeCode ? NO_CAMERA_MESSAGES.admin : NO_CAMERA_MESSAGES.operator
  }
  return MESSAGES[current]
})
const blocked = computed(() => ['denied', 'unavailable', 'insecure'].includes(state.value))

const video = useTemplateRef<HTMLVideoElement>('video')
let stream: MediaStream | null = null
let decoder: QrDecoder | null = null
let timer: ReturnType<typeof setTimeout> | undefined
// Each start gets a number: a camera that answers after a stop is closed at once
let run = 0
let lastText: string | null = null
let lastSeenAt = 0

function stopTracks(target: MediaStream | null): void {
  target?.getTracks().forEach((track) => track.stop())
}

function stop(): void {
  run += 1
  clearTimeout(timer)
  timer = undefined
  stopTracks(stream)
  stream = null
  if (video.value) video.value.srcObject = null
  state.value = 'idle'
}

function handle(texts: string[]): void {
  const now = Date.now()
  for (const text of texts) {
    const repeated = text === lastText && now - lastSeenAt < REPEAT_AFTER_MS
    lastText = text
    lastSeenAt = now
    if (!repeated) emit('decode', text)
  }
}

function schedule(current: number): void {
  timer = setTimeout(async () => {
    if (current !== run) return
    if (!props.paused && decoder && video.value) {
      try {
        handle(await decoder.detect(video.value))
      } catch {
        // A frame that could not be read (video not ready yet) is skipped
      }
    }
    if (current === run) schedule(current)
  }, SCAN_INTERVAL_MS)
}

async function start(): Promise<void> {
  const current = ++run
  if (!window.isSecureContext) {
    state.value = 'insecure'
    return
  }
  if (!navigator.mediaDevices?.getUserMedia) {
    state.value = 'unavailable'
    return
  }
  state.value = 'requesting'
  let opened: MediaStream
  try {
    opened = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: 'environment' } },
      audio: false,
    })
  } catch (error) {
    if (current !== run) return
    const name = error instanceof DOMException ? error.name : ''
    state.value = name === 'NotAllowedError' || name === 'SecurityError' ? 'denied' : 'unavailable'
    return
  }
  if (current !== run) {
    stopTracks(opened)
    return
  }
  stream = opened
  try {
    decoder ??= await createQrDecoder()
  } catch {
    if (current !== run) return
    stop()
    state.value = 'unavailable'
    return
  }
  if (current !== run) return
  if (video.value) {
    video.value.srcObject = opened
    await video.value.play().catch(() => undefined)
  }
  if (current !== run) return
  state.value = 'scanning'
  schedule(current)
}

watch(
  () => props.active,
  (active) => {
    if (active) void start()
    else stop()
  },
  { immediate: true },
)

onBeforeUnmount(stop)
</script>

<template>
  <div
    role="region"
    aria-label="Leitor de QR Code"
    :data-state="state"
    class="relative flex h-56 w-full flex-col items-center justify-center overflow-hidden rounded-xl bg-text"
  >
    <video
      ref="video"
      muted
      playsinline
      aria-hidden="true"
      :class="['absolute inset-0 size-full object-cover', state !== 'scanning' && 'invisible']"
    />

    <div
      v-if="!blocked"
      aria-hidden="true"
      class="relative size-32 rounded-2xl border-2 border-white/90 shadow-[0_0_0_9999px_var(--rs-overlay)]"
    >
      <LoaderCircle v-if="state === 'requesting'" class="absolute inset-0 m-auto size-6 animate-spin text-white/80 motion-reduce:animate-none" />
    </div>
    <CameraOff v-else class="relative size-8 text-white/70" aria-hidden="true" />

    <p
      aria-live="polite"
      :class="[
        'px-4 text-center text-white/85',
        blocked ? 'relative mt-3 max-w-sm text-sm' : 'absolute inset-x-0 bottom-3 text-xs',
      ]"
    >{{ message }}</p>
  </div>
</template>
