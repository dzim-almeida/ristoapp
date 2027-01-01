import { nextTick, onMounted, type Ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

/**
 * "Voltar para o Painel" shows the block the list belongs to (`data-list`), and not the top of a long page. By the block,
 * and not by a scroll position: another period, or a group that is no longer open, changes the height of everything over it.
 * For the same reason it waits for what is over the block to load (`ready`).
 */
export function useReturnToBlock(ready: Ref<boolean>): void {
  const route = useRoute()
  const router = useRouter()
  const { history } = router.options
  const { block } = history.state
  if (typeof block !== 'string') return
  // Once: a reload, or back from another page, keeps its own position
  history.replace(route.fullPath, { ...history.state, block: null })

  onMounted(() => {
    const stop = watch(
      ready,
      async (isReady) => {
        if (!isReady) return
        await nextTick()
        stop()
        // After the router puts a new page at its top
        requestAnimationFrame(() => {
          if (window.scrollY > 0) return
          const blocks = [...document.querySelectorAll<HTMLElement>('[data-list]')]
          blocks.find(({ dataset }) => dataset.list === block)?.scrollIntoView({ block: 'start' })
        })
      },
      { immediate: true },
    )
  })
}
