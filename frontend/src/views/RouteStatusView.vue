<template>
  <section class="route-status" aria-labelledby="route-status-heading">
    <h1 id="route-status-heading">{{ unavailable ? '暂时无法验证登录状态' : '找不到这个页面' }}</h1>
    <p>{{ unavailable ? '请检查 HAP 服务或网络连接，然后重试。' : '这个地址可能已变更，你可以从首页重新进入。' }}</p>
    <el-button v-if="unavailable" type="primary" :loading="busy" @click="retry">重新连接</el-button>
    <RouterLink v-else to="/">返回首页</RouterLink>
  </section>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { returnPath } from '@/router/returnPath';

const route = useRoute();
const router = useRouter();
const unavailable = computed(() => route.name === 'session-unavailable');
const busy = ref(false);
async function retry() {
  if (busy.value) return;
  busy.value = true;
  try {
    await router.replace(returnPath(route.query.redirect));
  } finally {
    busy.value = false;
  }
}
</script>

<style scoped>
.route-status { max-width: 36rem; margin: 10vh auto; padding: 1.5rem; }
.route-status p { color: var(--hap-text-secondary); }
.route-status a { color: var(--hap-cyan); }
</style>
