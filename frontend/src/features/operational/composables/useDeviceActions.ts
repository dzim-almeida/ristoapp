import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, ref, shallowRef } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { operationalKeys } from '../constants'
import { operationalService } from '../service'
import type { Device, DeviceAction, PairingCode } from '../types'

interface Confirmation {
  title: string
  body: string
  confirmLabel: string
  tone: 'neutral' | 'danger'
}

/** The code on screen and the device it pairs. */
export interface ShownCode {
  deviceId: string
  deviceName: string
  code: PairingCode
}

/**
 * Registration, new code and revocation of the devices (Operational 06 §6). The pairing code is
 * single use: it lives only in `shown`, never in the vue-query cache nor in the mutation data.
 */
export function useDeviceActions() {
  const queryClient = useQueryClient()

  const createOpen = ref(false)
  const createError = ref<string | null>(null)
  const nameError = ref<string | null>(null)
  const pending = shallowRef<{ action: DeviceAction; device: Device } | null>(null)
  const dialogError = ref<string | null>(null)
  const shown = shallowRef<ShownCode | null>(null)

  // gcTime 0 and reset(): the code is not even the mutation data (as useMemberActions)
  const mutation = useMutation({ mutationFn: (run: () => Promise<void>) => run(), gcTime: 0 })
  const busy = computed(() => mutation.isPending.value)

  async function reload(): Promise<void> {
    await queryClient.invalidateQueries({ queryKey: operationalKeys.all })
  }

  async function run(work: () => Promise<void>): Promise<void> {
    try {
      await mutation.mutateAsync(work)
    } finally {
      mutation.reset()
    }
  }

  function openCreate(): void {
    createError.value = null
    nameError.value = null
    createOpen.value = true
  }

  async function create(name: string): Promise<void> {
    createError.value = null
    nameError.value = null
    try {
      await run(async () => {
        const { device, pairingCode } = await operationalService.createDevice(name)
        shown.value = { deviceId: device.id, deviceName: device.name, code: pairingCode }
      })
      createOpen.value = false
      await reload()
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'DEVICE_NAME_TAKEN' || apiError.fields.name) {
        nameError.value = apiError.fields.name ?? apiError.message
      } else {
        createError.value = apiError.message
      }
    }
  }

  const confirmation = computed<Confirmation | null>(() => {
    if (!pending.value) return null
    const { action, device } = pending.value
    if (action === 'revoke') {
      return {
        title: `Revogar "${device.name}"?`,
        body: 'O aparelho perde o acesso na próxima requisição. As ações já gravadas por ele ficam no histórico.',
        confirmLabel: 'Revogar',
        tone: 'danger',
      }
    }
    if (device.status === 'active') {
      return {
        title: `Gerar novo código para "${device.name}"?`,
        body: 'O aparelho atual para de funcionar na hora e precisa ser pareado de novo com o código novo.',
        confirmLabel: 'Gerar novo código',
        tone: 'danger',
      }
    }
    return {
      title: `Gerar novo código para "${device.name}"?`,
      body:
        device.status === 'revoked'
          ? 'O dispositivo volta a aguardar pareamento. Use o código no aparelho que vai usá-lo.'
          : 'O código anterior deixa de valer.',
      confirmLabel: 'Gerar novo código',
      tone: 'neutral',
    }
  })

  function request(action: DeviceAction, device: Device): void {
    dialogError.value = null
    pending.value = { action, device }
  }

  function cancel(): void {
    pending.value = null
    dialogError.value = null
  }

  async function issueCode(deviceId: string, deviceName: string): Promise<void> {
    await run(async () => {
      const code = await operationalService.issuePairingCode(deviceId)
      shown.value = { deviceId, deviceName, code }
    })
  }

  async function confirm(): Promise<void> {
    const current = pending.value
    if (!current) return
    dialogError.value = null
    try {
      if (current.action === 'revoke') {
        await run(async () => {
          await operationalService.revokeDevice(current.device.id)
        })
      } else {
        await issueCode(current.device.id, current.device.name)
      }
      pending.value = null
    } catch (error) {
      const apiError = toApiError(error)
      // Gone or already revoked in another tab: the list shows the current state
      if (apiError.status === 404 || apiError.code === 'DEVICE_ALREADY_REVOKED') pending.value = null
      else dialogError.value = apiError.message
    } finally {
      await reload()
    }
  }

  /** "Gerar outro código" after the countdown ends: the device is already pending. */
  async function regenerate(): Promise<void> {
    const current = shown.value
    if (!current) return
    try {
      await issueCode(current.deviceId, current.deviceName)
    } finally {
      await reload()
    }
  }

  function closeCode(): void {
    shown.value = null
  }

  return {
    busy,
    createOpen,
    createError,
    nameError,
    openCreate,
    create,
    confirmation,
    dialogError,
    request,
    cancel,
    confirm,
    shown,
    regenerate,
    closeCode,
  }
}
