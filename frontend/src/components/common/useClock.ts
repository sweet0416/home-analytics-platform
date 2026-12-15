import { computed, onBeforeUnmount, onMounted, ref } from 'vue';

// Use the viewer's clock. Data timestamps keep their own source timezone.
export function useClock() {
  const now = ref(new Date());
  const time = computed(() => now.value.toLocaleTimeString('zh-CN', {
    hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
  }));
  const day = computed(() => now.value.toLocaleDateString('zh-CN', {
    month: 'long', day: 'numeric',
  }) + '　' + now.value.toLocaleDateString('zh-CN', { weekday: 'long' }));
  let timer: number;
  function tick() {
    window.clearTimeout(timer);
    now.value = new Date();
    timer = window.setTimeout(tick, 60000 - Date.now() % 60000 + 50);
  }
  onMounted(() => {
    tick();
    document.addEventListener('visibilitychange', tick);
  });
  onBeforeUnmount(() => {
    window.clearTimeout(timer);
    document.removeEventListener('visibilitychange', tick);
  });
  return { time, day, now };
}
