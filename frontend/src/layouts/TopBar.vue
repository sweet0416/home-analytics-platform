<template>
  <header class="topbar">
    <div class="topbar-context">
      <button class="icon-button nav-open" type="button" aria-label="打开导航" @click="emit('menu')">
        <Expand aria-hidden="true" />
      </button>
      <button class="icon-button nav-fold" type="button" :aria-label="compact ? '展开侧栏' : '收起侧栏'"
        :title="compact ? '展开侧栏' : '收起侧栏'" :aria-expanded="!compact" @click="emit('toggle')">
        <Expand v-if="compact" aria-hidden="true" /><Fold v-else aria-hidden="true" />
      </button>
      <RouterLink class="breadcrumb" to="/">家庭数据中心</RouterLink>
      <ArrowRight class="breadcrumb" aria-hidden="true" />
      <span class="topbar-title">{{ pageTitle }}</span>
    </div>
    <div class="topbar-actions">
      <span class="topbar-status" :class="{ online: system.health?.status === 'ok' }" :title="healthHint" role="status">
        <i aria-hidden="true" />{{ statusText }}
      </span>
      <span class="topbar-divider" aria-hidden="true" />
      <button class="exit-button" type="button" :disabled="loggingOut" aria-label="退出登录" @click="logout">
        <SwitchButton aria-hidden="true" />{{ loggingOut ? '退出中' : '退出' }}
      </button>
    </div>
  </header>
</template>

<script setup lang="ts">
import { ArrowRight, Expand, Fold, SwitchButton } from '@element-plus/icons-vue';
import { isSection, sections } from './navigation';
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { isAxiosError } from 'axios';
import { ElMessage } from 'element-plus';
import { useRoute } from 'vue-router';

import { postApiData, setCsrfToken } from '@/api/client';
import { useSystemStore } from '@/stores/system';

const system = useSystemStore();
const route = useRoute();
const loggingOut = ref(false);
defineProps<{ compact: boolean }>();
const emit = defineEmits<{ toggle: []; menu: [] }>();
const healthHint = computed(() => system.healthCheckedAt
  ? '最近核验 ' + new Date(system.healthCheckedAt).toLocaleTimeString('zh-CN', { hour12: false })
  : '尚未完成健康检查');
const statusText = computed(() => system.loading ? '检查中' : system.health?.status === 'ok' ? '服务在线' :
  system.health?.status || system.error ? '服务异常' : '检查中');
const pageTitle = computed(() => route.name === 'not-found' ? '找不到页面' :
  sections.flatMap(group => group.items).find(item => isSection(item.path, route.path))?.label ?? 'HAP');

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

let healthTimer: number | undefined;
function checkWhenVisible() {
  if (!document.hidden) void system.fetchHealth();
}
onMounted(() => {
  checkWhenVisible();
  healthTimer = window.setInterval(checkWhenVisible, 60_000);
  document.addEventListener('visibilitychange', checkWhenVisible);
  window.addEventListener('online', checkWhenVisible);
  window.addEventListener('offline', checkWhenVisible);
});
onBeforeUnmount(() => {
  window.clearInterval(healthTimer);
  document.removeEventListener('visibilitychange', checkWhenVisible);
  window.removeEventListener('online', checkWhenVisible);
  window.removeEventListener('offline', checkWhenVisible);
});
</script>
