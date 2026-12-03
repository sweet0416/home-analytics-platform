<template>
  <aside class="sidebar">
    <RouterLink to="/" class="brand" aria-label="HAP 首页">
      <span class="brand-wordmark">HAP<span aria-hidden="true">.</span></span>
      <span class="brand-subtitle">Home Intelligence</span>
    </RouterLink>
    <nav ref="navList" aria-label="Primary navigation" class="nav-list">
      <RouterLink
        v-for="item in navItems"
        :key="item.path"
        :to="item.path"
        class="nav-item"
        :class="{ 'is-active': isActiveNavItem(item.path) }"
        :aria-label="item.planned ? item.label + '（预留）' : item.label"
        :aria-current="isActiveNavItem(item.path) ? 'page' : undefined"
      >
        <component :is="item.icon" class="nav-icon" aria-hidden="true" />
        <span>{{ item.label }}<small v-if="item.planned" class="nav-planned">预留</small></span>
      </RouterLink>
    </nav>
    <span class="nav-scroll-hint" aria-hidden="true">Swipe to explore →</span>
    <p class="sidebar-footnote">A private space for your home systems.</p>
  </aside>
</template>

<script setup lang="ts">
import {
  Box, Coin, DataAnalysis, DataBoard, Document, MagicStick,
  Monitor, Operation, Setting, TrendCharts,
} from '@element-plus/icons-vue';
import { nextTick, ref, watch } from 'vue';
import { useRoute } from 'vue-router';

const navItems = [
  { path: '/', label: 'Dashboard', icon: DataBoard },
  { path: '/lottery/dlt', label: 'Lottery', icon: DataAnalysis },
  { path: '/fund', label: 'Fund', icon: Coin },
  { path: '/stocks', label: 'Stocks', icon: TrendCharts, planned: true },
  { path: '/docker', label: 'Docker', icon: Box },
  { path: '/pve', label: 'PVE', icon: Monitor },
  { path: '/ai-lab', label: 'AI Lab', icon: MagicStick, planned: true },
  { path: '/automation', label: 'Automation', icon: Operation, planned: true },
  { path: '/reports', label: 'Reports', icon: Document },
  { path: '/settings', label: 'Settings', icon: Setting },
];

const route = useRoute();
const navList = ref<HTMLElement | null>(null);
const isActiveNavItem = (path: string): boolean =>
  route.name !== 'not-found' &&
  (route.path === path || (path !== '/' && route.path.startsWith(path + '/')));

watch(() => route.path, async () => {
  await nextTick();
  if (!window.matchMedia('(max-width: 640px)').matches) return;
  const current = navList.value?.querySelector<HTMLElement>('[aria-current="page"]');
  if (current && navList.value) {
    navList.value.scrollLeft = current.offsetLeft - navList.value.offsetLeft - 16;
  }
}, { immediate: true });
</script>

<style scoped>
.nav-planned {
  margin-inline-start: 0.45em;
  font-size: 0.75em;
  font-weight: normal;
}
</style>
