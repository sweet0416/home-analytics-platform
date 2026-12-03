import { onScopeDispose } from 'vue';

/** Keep at most one backfill refresh in flight while its page is mounted. */
export function useBackfillPolling(refresh: () => Promise<boolean>, onError: () => void) {
  let disposed = false;
  let active = false;
  let timer: number | undefined;

  async function tick() {
    try {
      active = await refresh();
    } catch {
      if (!disposed) onError();
      active = false;
    }
    if (!disposed && active) timer = window.setTimeout(tick, 3000);
  }

  onScopeDispose(() => {
    disposed = true;
    window.clearTimeout(timer);
  });

  return () => {
    if (active || disposed) return;
    active = true;
    void tick();
  };
}
