<template>
  <div class="home-overview">
    <header class="home-banner">
      <img src="@/assets/brand/lake.webp" alt="" fetchpriority="high" />
      <div class="today">
        <time :datetime="time">{{ time }}</time>
        <div><h1>{{ greeting }}<span>。</span></h1>{{ day }}</div>
      </div>
      <dl class="home-services" aria-label="平台服务">
        <div v-for="service in services" :key="service.label">
          <dt>{{ service.label }}</dt>
          <dd :class="service.tone"><i aria-hidden="true" />{{ service.text }}</dd>
        </div>
        <div><dt>后端版本</dt><dd>{{ system.health?.version ? 'v' + system.health.version : '—' }}</dd></div>
      </dl>
    </header>

    <div class="overview-heading">
      <h2>运行概况</h2>
      <button type="button" class="refresh-home" :disabled="refreshing" @click="refresh">
        <Refresh :class="{ 'is-loading': refreshing }" aria-hidden="true" />
        {{ refreshing ? '刷新中' : '刷新' }}
      </button>
    </div>
    <el-alert v-if="infraAlerts.length" type="warning" :closable="false" show-icon title="主机监控提醒"
      :description="infraAlertDescription" />
    <div class="home-data">
      <section class="host-status panel" aria-label="主机监控">
        <RouterLink v-for="host in hosts" :key="host.path" :to="host.path" class="host-link">
          <component :is="host.icon" class="host-icon" aria-hidden="true" />
          <div class="host-info">
            <h3>{{ host.label }}</h3>
            <p>{{ host.detail }}</p>
            <div v-if="host.runningPercent != null" class="running-track" aria-hidden="true">
              <div :style="{ width: host.runningPercent + '%' }" />
            </div>
          </div>
          <span :class="['home-state', host.tone]"><i aria-hidden="true" />{{ host.text }}</span>
          <ArrowRight class="next" aria-hidden="true" />
        </RouterLink>
      </section>

      <section class="home-draw panel">
        <RouterLink to="/lottery/dlt/draws" class="draw-link">
          <div class="draw-head">
            <h3>大乐透</h3>
            <span v-if="latest">第 {{ latest.issue_no }} 期</span>
            <time v-if="latest" :datetime="latest.draw_date">{{ latest.draw_date }}</time>
            <ArrowRight class="next" aria-hidden="true" />
          </div>
          <div v-if="latest" class="latest-balls">
            <div aria-label="前区" role="group">
              <LotteryBall v-for="ball in latest.front_numbers" :key="ball" area="front" :value="ball" />
            </div>
            <div aria-label="后区" role="group">
              <LotteryBall v-for="ball in latest.back_numbers" :key="ball" area="back" :value="ball" />
            </div>
          </div>
          <p v-else class="draw-blank">{{ refreshing ? '正在读取开奖数据…' : draws ? '暂无开奖记录' : '未能读取开奖数据' }}</p>
        </RouterLink>
        <RouterLink class="sync-link" to="/lottery/dlt/data-health">
          <span>{{ draws ? '已收录 ' + draws.pagination.total.toLocaleString('zh-CN') + ' 期' : '数据健康' }}</span>
          <span :class="['home-state', sync.tone]"><i aria-hidden="true" />{{ sync.text }}</span>
          <ArrowRight class="next" aria-hidden="true" />
        </RouterLink>
      </section>
    </div>

    <h2 class="module-heading">常用入口</h2>
    <nav class="home-links" aria-label="常用入口">
      <RouterLink v-for="link in links" :key="link.path" :to="link.path" class="shortcut">
        <component :is="link.icon" class="shortcut-icon" aria-hidden="true" />
        <div><strong>{{ link.title }}</strong><small>{{ link.hint }}</small></div>
        <TopRight class="next" aria-hidden="true" />
      </RouterLink>
    </nav>
  </div>
</template>

<script setup lang="ts">
import { ArrowRight, Box, Coin, DataAnalysis, Document, Monitor, Refresh, Setting, TopRight } from '@element-plus/icons-vue';
import { computed, onMounted, ref } from 'vue';
import { fetchInfrastructureHealth, type InfrastructureHealth } from '@/api/system';
import { useClock } from '@/components/common/useClock';
import { fetchDraws, fetchSyncStatus, type DrawPage, type LotterySyncStatus } from '@/plugins/lottery/api';
import LotteryBall from '@/plugins/lottery/components/LotteryBall.vue';
import { useSystemStore } from '@/stores/system';
import './dashboard.css';

const system = useSystemStore();
const { day, now, time } = useClock();
const greeting = computed(() => {
  const hour = now.value.getHours();
  return hour < 5 || hour >= 18 ? '晚上好' : hour < 11 ? '早上好' : hour < 14 ? '中午好' : '下午好';
});
const links = [
  { path: '/fund', title: '基金分析', hint: '持仓与收益', icon: Coin },
  { path: '/lottery/dlt', title: '大乐透', hint: '开奖与统计', icon: DataAnalysis },
  { path: '/reports', title: '基金日报', hint: '快照与变化', icon: Document },
  { path: '/settings', title: '系统设置', hint: '备份与通知', icon: Setting },
];

const draws = ref<DrawPage | null>(null);
const drawSync = ref<LotterySyncStatus | null>(null);
const refreshing = ref(false);
const infrastructureHealth = ref<InfrastructureHealth | null>(null);
const infrastructureLoading = ref(true);
const latest = computed(() => draws.value?.items[0]);
const infraAlerts = computed(() => infrastructureHealth.value?.alerts ?? []);
const infraAlertDescription = computed(() =>
  (infrastructureHealth.value?.docker?.problematic ? 'Docker 统计包含已停止的容器。' : '') + infraAlerts.value.join('；'),
);

const services = computed(() => [
  { label: 'API 服务', status: system.health?.status },
  { label: '数据库', status: system.health?.database },
].map(({ label, status }) => {
  if (status === 'ok') return { label, text: '正常', tone: 'ok' };
  if (system.error || status) return { label, text: '异常', tone: 'warning' };
  return { label, text: system.loading ? '检查中' : '未知', tone: '' };
}));

const hosts = computed(() => {
  const data = infrastructureHealth.value;
  const docker = data?.docker;
  const pve = data?.pve;
  function health(info: typeof docker | typeof pve) {
    if (infrastructureLoading.value) return { text: '检查中', tone: '' };
    if (!info) return { text: '读取失败', tone: 'warning' };
    if (!info.configured) return { text: '未配置', tone: '' };
    if (!info.reachable) return { text: '不可用', tone: 'warning' };
    if ('problematic' in info) {
      if (info.problematic) return { text: info.problematic + ' 个待检查', tone: 'warning' };
      if (info.running < info.containers) return { text: '部分未运行', tone: 'warning' };
      return { text: '运行正常', tone: 'ok' };
    }
    return { text: '已连接', tone: 'ok' };
  }
  return [{
    icon: Box, label: 'Docker', path: '/docker', ...health(docker),
    runningPercent: docker?.configured && docker.reachable && docker.containers > 0
      ? Math.min(100, Math.max(0, 100 * docker.running / docker.containers)) : null,
    detail: docker?.configured && docker.reachable
      ? '运行中 ' + docker.running + ' / ' + docker.containers + ' 个容器' : '容器、镜像与数据卷',
  }, {
    icon: Monitor, label: 'Proxmox VE', path: '/pve', ...health(pve),
    runningPercent: null,
    detail: pve?.configured && pve.reachable && pve.pve_version ? 'PVE ' + pve.pve_version : '节点、虚拟机与存储',
  }];
});
const sync = computed(() => {
  const data = drawSync.value;
  if (!data) return refreshing.value ? { text: '检查中', tone: '' } : { text: '未获取同步状态', tone: 'warning' };
  if (data.running) return { text: '同步中', tone: '' };
  const status = data.latest_run?.status;
  if (!status) return { text: '暂无同步记录', tone: '' };
  const labels: Record<string, string> = {
    running: '同步中', success: '同步成功', partial_success: '部分成功', failed: '同步失败',
  };
  return { text: labels[status] ?? status,
    tone: status === 'success' ? 'ok' : ['partial_success', 'failed'].includes(status) ? 'warning' : '' };
});

async function refresh(): Promise<void> {
  if (refreshing.value) return;
  refreshing.value = true;
  infrastructureLoading.value = true;
  try {
    await Promise.all([
      system.fetchHealth(),
      fetchDraws(1, 1).then(value => { draws.value = value; }, () => { draws.value = null; }),
      fetchSyncStatus().then(value => { drawSync.value = value; }, () => { drawSync.value = null; }),
      fetchInfrastructureHealth().then(value => {
        infrastructureHealth.value = value;
      }, () => {
        infrastructureHealth.value = null;
      }).finally(() => { infrastructureLoading.value = false; }),
    ]);
  } finally {
    refreshing.value = false;
  }
}

onMounted(refresh);
</script>
