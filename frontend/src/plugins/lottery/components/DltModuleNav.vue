<template>
  <nav
    class="dlt-module-nav"
    :class="{ expanded }"
    aria-label="大乐透功能导航"
    @keydown.esc="closeDirectory"
  >
    <button
      ref="toggle"
      type="button"
      class="directory-toggle"
      aria-controls="dlt-navigation"
      :aria-expanded="expanded"
      @click="expanded = !expanded"
    >
      <Grid aria-hidden="true" />
      {{ expanded ? '收起导航' : '全部功能' }}
      <ArrowDown aria-hidden="true" />
    </button>
    <div
      id="dlt-navigation"
      ref="links"
      class="directory"
      :class="{ 'more-before': moreBefore, 'more-after': moreAfter }"
      @scroll.passive="checkEdges"
    >
      <div v-for="group in groups" :key="group.title" class="directory-group">
        <strong v-if="expanded">{{ group.title }}</strong>
        <RouterLink
          v-for="item in group.links"
          :key="item.path"
          :to="item.path"
          class="dlt-module-nav-link"
          @click="expanded = false"
        >
          {{ item.label }}
        </RouterLink>
      </div>
    </div>
  </nav>
</template>

<script setup lang="ts">
import { ArrowDown, Grid } from '@element-plus/icons-vue';
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { useRoute } from 'vue-router';

const groups = [
  {
    title: '开奖数据',
    links: [
      { label: '概览', path: '/lottery/dlt' },
      { label: '历史开奖', path: '/lottery/dlt/draws' },
      { label: '数据健康', path: '/lottery/dlt/data-health' },
    ],
  },
  {
    title: '号码分析',
    links: [
      { label: '统计分析', path: '/lottery/dlt/statistics' },
      { label: '遗漏统计', path: '/lottery/dlt/omissions' },
      { label: '热力图', path: '/lottery/dlt/heatmap' },
      { label: '历史同期', path: '/lottery/dlt/same-period' },
      { label: '共现网络', path: '/lottery/dlt/co-occurrence' },
      { label: '衰减分析', path: '/lottery/dlt/decay' },
    ],
  },
  {
    title: '选号工具',
    links: [
      { label: '选号推荐', path: '/lottery/dlt/recommendations' },
      { label: '随机票样本', path: '/lottery/dlt/random-ticket' },
      { label: '模拟选号', path: '/lottery/dlt/simulation' },
      { label: '组合覆盖', path: '/lottery/dlt/coverage' },
      { label: '定胆胆拖', path: '/lottery/dlt/dantuo' },
    ],
  },
  {
    title: '回测检验',
    links: [
      { label: '组合回测', path: '/lottery/dlt/backtest' },
      { label: '历史回放', path: '/lottery/dlt/replay' },
      { label: '敏感度', path: '/lottery/dlt/sensitivity' },
      { label: '随机体检', path: '/lottery/dlt/randomness' },
    ],
  },
];

const route = useRoute();
const links = ref<HTMLElement | null>(null);
const toggle = ref<HTMLButtonElement | null>(null);
const expanded = ref(false);
const moreBefore = ref(false);
const moreAfter = ref(false);

function checkEdges(): void {
  const strip = links.value;
  if (!strip) return;
  moreBefore.value = strip.scrollLeft > 1;
  moreAfter.value = strip.scrollLeft + strip.clientWidth < strip.scrollWidth - 1;
}

function closeDirectory(): void {
  if (!expanded.value) return;
  expanded.value = false;
  toggle.value?.focus();
}

function revealCurrent(): void {
  const strip = links.value;
  const active = strip?.querySelector<HTMLElement>('[aria-current="page"]');
  if (!strip || !active) return;
  if (expanded.value) {
    strip.scrollTop = 0;
    return;
  }
  const tab = active.getBoundingClientRect();
  const bounds = strip.getBoundingClientRect();
  if (tab.left < bounds.left + 18 || tab.right > bounds.right - 18) {
    strip.scrollLeft += tab.left - bounds.left + (tab.width - strip.clientWidth) / 2;
  }
  checkEdges();
}

watch([expanded, () => route.path], revealCurrent, { flush: 'post' });
let observer: ResizeObserver | undefined;
onMounted(() => {
  revealCurrent();
  if (links.value) {
    observer = new ResizeObserver(revealCurrent);
    observer.observe(links.value);
  }
});
onBeforeUnmount(() => observer?.disconnect());
</script>

<style scoped>
.dlt-module-nav {
  position: sticky;
  top: var(--topbar-height);
  z-index: 3;
  display: flex;
  align-items: center;
  min-width: 0;
  max-width: 100%;
  margin-bottom: 16px;
  border-bottom: 1px solid var(--color-border-soft);
  background: var(--color-bg);
}

.directory-toggle,
.dlt-module-nav-link {
  display: inline-flex;
  align-items: center;
  flex: none;
  gap: 7px;
  white-space: nowrap;
  font-size: 14px;
  font-weight: 550;
  cursor: pointer;
  color: var(--color-text-soft);
  outline-offset: -3px;
}

.directory-toggle {
  height: 44px;
  border: 0;
  padding: 0 12px 0 4px;
  background: none;
}

.directory-toggle svg { width: 15px; }
.directory-toggle svg:last-child { width: 11px; }
.expanded .directory-toggle svg:last-child { transform: rotate(180deg); }

.directory,
.directory-group {
  display: flex;
  align-items: center;
  min-width: 0;
}

.directory {
  overflow-x: auto;
  overscroll-behavior-inline: contain;
  scrollbar-width: none;
  scroll-padding-inline: 18px;
}

.dlt-module-nav:not(.expanded) .directory {
  mask-image: linear-gradient(90deg, transparent, #000 var(--fade-start, 0px), #000 calc(100% - var(--fade-end, 0px)), transparent);
}
.more-before { --fade-start: 18px; }
.more-after { --fade-end: 18px; }

.directory-group {
  flex: none;
}

.directory-group::before {
  content: '';
  height: 14px;
  width: 1px;
  background: var(--color-border-soft);
}

.directory-group + .directory-group::before { margin-inline: 5px; }

.dlt-module-nav-link {
  min-height: 44px;
  padding-inline: 12px;
  position: relative;
}

.dlt-module-nav-link.router-link-exact-active,
.directory-toggle:hover,
.dlt-module-nav-link:hover {
  color: var(--color-primary);
}

.router-link-exact-active::after {
  position: absolute;
  content: '';
  inset: auto 10px 0;
  height: 2px;
  background: currentColor;
}

.expanded {
  flex-wrap: wrap;
  align-content: start;
}

.expanded .directory {
  flex: 1 0 100%;
  display: grid;
  max-height: min(50dvh, 400px);
  overflow: auto;
  scrollbar-width: thin;
  padding-bottom: 10px;
  overscroll-behavior: contain;
}

.expanded .directory-group {
  position: relative;
  display: grid;
  padding-inline-start: 78px;
  grid-template-columns: repeat(auto-fill, minmax(102px, 1fr));
  grid-auto-rows: minmax(42px, auto);
  border-top: 1px solid var(--color-border-soft);
}

.expanded .directory-group strong {
  position: absolute;
  left: 4px;
  top: 11px;
  color: var(--color-muted);
  font-size: 13px;
  font-weight: 500;
}

.expanded .directory-group::before,
.expanded .router-link-exact-active::after { display: none; }

.expanded .dlt-module-nav-link {
  min-height: 38px;
  border-radius: 7px;
}

.expanded .dlt-module-nav-link:hover,
.expanded .router-link-exact-active {
  background: var(--color-card-hover);
}

@media (max-width: 840px) {
  .expanded .directory-group {
    grid-template-columns: repeat(auto-fill, minmax(90px, 1fr));
    padding: 5px 0 5px 70px;
  }
  .expanded .directory-group strong { top: 17px; }
  .expanded .dlt-module-nav-link { min-height: 44px; padding-inline: 8px; }
}

@media (max-width: 640px) {
  .dlt-module-nav-link { padding-inline: 9px; }
  .directory-toggle { padding-inline-end: 9px; gap: 5px; }
  .directory-toggle svg:first-child { display: none; }
}

@media (max-height: 500px) {
  .dlt-module-nav { position: static; }
}

@media print {
  .dlt-module-nav { display: none; }
}
</style>
