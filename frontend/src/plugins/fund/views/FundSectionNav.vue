<template>
  <nav ref="bar" class="fund-section-nav" aria-label="基金分区导航">
    <div ref="strip" class="section-links">
      <button
        v-for="section in sections"
        :key="section.id"
        type="button"
        :aria-controls="section.id"
        :aria-current="current === section.id ? 'location' : undefined"
        @click="jump(section.id)"
      >
        {{ section.label }}
      </button>
    </div>
    <button type="button" class="to-top" title="回到基金总览" aria-label="回到基金总览" @click="toTop">
      <Top aria-hidden="true" />
    </button>
  </nav>
</template>

<script setup lang="ts">
import { Top } from '@element-plus/icons-vue';
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { useRoute } from 'vue-router';

const sections = [
  { id: 'fund-watchlist', label: '观察池' },
  { id: 'fund-nav', label: '净值' },
  { id: 'fund-trades', label: '交易' },
  { id: 'fund-positions', label: '持仓' },
  { id: 'fund-allocation', label: '配置' },
  { id: 'fund-performance', label: '走势' },
  { id: 'fund-risk', label: '风险' },
  { id: 'fund-daily', label: '日报' },
];

const route = useRoute();
const bar = ref<HTMLElement | null>(null);
const strip = ref<HTMLElement | null>(null);
const current = ref(sections[0].id);
let frame = 0;
let layoutFrame = 0;
let observer: ResizeObserver | undefined;
let pendingAnchor = '';

function jump(id: string): void {
  // Local jumps leave the router, loaded charts and unsaved forms untouched.
  document.getElementById(id)?.scrollIntoView({ block: 'start' });
}

function toTop(): void {
  window.scrollTo({ top: 0 });
  strip.value?.scrollTo({ left: 0 });
}

function revealCurrent(): void {
  const row = strip.value;
  const item = row?.querySelector<HTMLElement>('[aria-current="location"]');
  if (!row || !item || row.scrollWidth <= row.clientWidth) return;
  const left = item.offsetLeft;
  const right = left + item.offsetWidth;
  if (left < row.scrollLeft || right > row.scrollLeft + row.clientWidth) {
    row.scrollLeft = (left + right - row.clientWidth) / 2;
  }
}

function updateCurrent(): void {
  frame = 0;
  if (!bar.value) return;
  const threshold = bar.value.getBoundingClientRect().bottom + 20;
  const atBottom = window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 1;
  let next = sections[0].id;
  for (const { id } of sections) {
    const panel = document.getElementById(id);
    if (!panel) continue;
    if (!atBottom && panel.getBoundingClientRect().top > threshold) break;
    next = id;
  }
  current.value = next;
}

function scheduleUpdate(): void {
  if (!frame) frame = requestAnimationFrame(updateCurrent);
}

function alignHash(): void {
  const id = route.hash.slice(1);
  pendingAnchor = sections.some((section) => section.id === id) ? id : '';
  scheduleLayout();
}

function scheduleLayout(): void {
  if (layoutFrame) return;
  layoutFrame = requestAnimationFrame(() => {
    layoutFrame = 0;
    // Data arriving above a deep link can shift it by thousands of pixels.
    if (pendingAnchor) jump(pendingAnchor);
    scheduleUpdate();
    revealCurrent();
  });
}

const userEvents = ['pointerdown', 'touchstart', 'wheel', 'keydown'] as const;
function releaseAnchor(): void {
  pendingAnchor = '';
}

watch(current, revealCurrent, { flush: 'post' });
watch(() => route.hash, alignHash, { flush: 'post' });
onMounted(() => {
  alignHash();
  window.addEventListener('scroll', scheduleUpdate, { passive: true });
  for (const event of userEvents) window.addEventListener(event, releaseAnchor, { passive: true });
  observer = new ResizeObserver(scheduleLayout);
  // Re-evaluate when asynchronous data changes the height above an anchor.
  if (bar.value?.parentElement) observer.observe(bar.value.parentElement);
  if (strip.value) observer.observe(strip.value);
});
onBeforeUnmount(() => {
  window.removeEventListener('scroll', scheduleUpdate);
  for (const event of userEvents) window.removeEventListener(event, releaseAnchor);
  observer?.disconnect();
  cancelAnimationFrame(frame);
  cancelAnimationFrame(layoutFrame);
});
</script>

<style scoped>
.fund-section-nav {
  position: sticky;
  top: var(--topbar-height);
  z-index: 3;
  display: flex;
  align-items: center;
  height: var(--fund-nav-height);
  margin-top: 14px;
  border-bottom: 1px solid var(--color-border-soft);
  background: var(--color-bg);
}

.section-links {
  display: flex;
  position: relative;
  flex: 1;
  height: 100%;
  gap: clamp(12px, 1.8vw, 32px);
  overflow-x: auto;
  scrollbar-width: none;
  overscroll-behavior-inline: contain;
}

.fund-section-nav button {
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 44px;
  padding: 0 4px;
  border: 0;
  background: transparent;
  color: var(--color-text-soft);
  font-size: 14px;
  font-weight: 550;
  white-space: nowrap;
  cursor: pointer;
  outline-offset: -3px;
}

.fund-section-nav button:hover {
  color: var(--color-text);
}

.fund-section-nav [aria-current] {
  color: var(--color-accent);
  font-weight: 650;
  box-shadow: inset 0 -2px var(--color-accent);
}

.fund-section-nav .to-top {
  height: 100%;
  color: var(--color-muted);
  margin-left: 8px;
}

.to-top svg {
  width: 18px;
  height: 18px;
}

@media (max-width: 720px) {
  .section-links {
    gap: 8px;
  }

  .fund-section-nav .to-top {
    border-left: 1px solid var(--color-border-soft);
  }
}

@media print {
  .fund-section-nav {
    display: none;
  }
}
</style>
