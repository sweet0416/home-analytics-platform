<template>
  <header class="topbar">
    <div class="topbar-context">
      <span class="topbar-title">{{ pageTitle }}</span>
      <span class="topbar-subtitle">Private home intelligence</span>
    </div>
    <div class="topbar-actions">
      <span class="topbar-status" role="status" aria-live="polite">
        <span class="status-dot" :class="{ online: system.health?.status === 'ok' }" aria-hidden="true" />
        <span>{{ statusText }}</span>
      </span>
      <span class="topbar-divider" aria-hidden="true" />
      <el-button text size="small" class="topbar-logout" :loading="loggingOut" @click="logout">退出</el-button>
    </div>
  </header>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { isAxiosError } from 'axios';
import { ElMessage } from 'element-plus';
import { useRoute } from 'vue-router';

import { postApiData, setCsrfToken } from '@/api/client';
import { useSystemStore } from '@/stores/system';

const system = useSystemStore();
const route = useRoute();
const loggingOut = ref(false);
const statusText = computed(() => system.health?.status === 'ok' ? 'System online' : system.health?.status || system.error ? 'System unavailable' : 'Checking system');
const pageTitle = computed(() => {
  if (route.name === 'not-found') return '找不到这个页面';
  if (route.path === '/') return 'Overview';
  if (route.path.startsWith('/fund')) return 'Fund';
  if (route.path.startsWith('/lottery')) return 'Lottery';
  const titles: Record<string, string> = {
    '/reports': 'Reports', '/settings': 'Settings', '/docker': 'Docker',
    '/pve': 'PVE', '/pve-legacy': 'PVE', '/stocks': 'Stocks', '/ai-lab': 'AI Lab', '/automation': 'Automation',
  };
  return titles[route.path] ?? 'HAP';
});

async function logout(): Promise<void> {
  if (loggingOut.value) return;
  loggingOut.value = true;
  try {
    await postApiData<{ logged_out: boolean }, Record<string, never>>('/auth/logout', {});
  } catch (error) {
    if (!isAxiosError(error) || error.response?.status !== 401) {
      loggingOut.value = false;
      ElMessage.error('退出失败，请重试。');
      return;
    }
  }
  setCsrfToken('');
  window.location.replace('/login');
}

onMounted(() => {
  void system.fetchHealth();
});
</script>
