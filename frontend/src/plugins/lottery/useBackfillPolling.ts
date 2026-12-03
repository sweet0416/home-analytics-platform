import { onScopeDispose, ref } from 'vue';

/** Keep at most one backfill refresh in flight while its page is mounted. */
export function useBackfillPolling(refresh: () => Promise<boolean>, onError: () => void) {
  let disposed = false;
  const polling = ref(false);
  let timer: number | undefined;

  async function tick() {
    try {
      const keepPolling = await refresh();
      if (disposed) return;
      polling.value = keepPolling;
    } catch {
      if (!disposed) onError();
      polling.value = false;
    }
    if (!disposed && polling.value) timer = window.setTimeout(tick, 3000);
  }

  onScopeDispose(() => {
    disposed = true;
    polling.value = false;
    window.clearTimeout(timer);
  });

  function start() {
    if (polling.value || disposed) return;
    polling.value = true;
    void tick();
  }

  return { start, polling };
}
