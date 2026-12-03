<template>
  <div class="home-overview">
    <header class="home-intro">
      <div>
        <h1 class="page-title">Home overview</h1>
        <p class="page-subtitle">Your systems and data, in one private place.</p>
      </div>
    </header>

    <section class="home-highlight" aria-label="System overview">
      <div class="home-highlight-copy">
        <h2>Everything in view.</h2>
        <p>Track the services and records you already use. Open a module for the full picture.</p>
      </div>
      <div class="home-highlight-readouts">
        <div><span>API</span><strong>{{ system.health?.status === 'ok' ? 'Healthy' : system.health?.status || system.error ? 'Unavailable' : 'Checking' }}</strong></div>
        <div><span>Database</span><strong>{{ system.health?.database === 'ok' ? 'Healthy' : system.health?.database || system.error ? 'Unavailable' : 'Checking' }}</strong></div>
        <div><span>Backend</span><strong>v{{ system.health?.version ?? '—' }}</strong></div>
      </div>
    </section>

    <el-alert v-if="infraAlerts.length" type="warning" :closable="false" show-icon title="Infrastructure monitor" :description="infraAlertDescription" />

    <div class="home-section-heading">
      <h2>At a glance</h2>
      <el-button plain size="small" :loading="refreshing" @click="refresh">Refresh</el-button>
    </div>
    <section class="home-metrics" aria-label="Current metrics">
      <RouterLink to="/lottery/dlt/draws" class="home-metric">
        <span class="home-metric-label">Latest draw</span>
        <strong>{{ latestIssue }}</strong>
        <span>{{ drawDetail }}</span>
      </RouterLink>
      <RouterLink to="/lottery/dlt/data-health" class="home-metric">
        <span class="home-metric-label">Draw sync</span>
        <strong>{{ syncStatus }}</strong>
        <span>Latest lottery update</span>
      </RouterLink>
      <RouterLink to="/docker" class="home-metric">
        <span class="home-metric-label">Docker host</span>
        <strong>{{ dockerSummary }}</strong>
        <span>All host containers, including stopped</span>
      </RouterLink>
      <RouterLink to="/pve" class="home-metric">
        <span class="home-metric-label">PVE</span>
        <strong>{{ pveSummary }}</strong>
        <span>Configured infrastructure</span>
      </RouterLink>
    </section>

    <div class="home-section-heading">
      <h2>Explore your system</h2>
      <span>Choose a workspace</span>
    </div>
    <nav class="home-modules" aria-label="Product modules">
      <RouterLink to="/fund" class="home-module home-module--fund">
        <span class="home-module-icon"><Coin aria-hidden="true" /></span>
        <strong>Fund</strong><span>Holdings, NAV and performance</span><ArrowRight aria-hidden="true" class="home-module-arrow" />
      </RouterLink>
      <RouterLink to="/lottery/dlt" class="home-module home-module--lottery">
        <span class="home-module-icon"><DataAnalysis aria-hidden="true" /></span>
        <strong>Lottery</strong><span>Draws, signals and data health</span><ArrowRight aria-hidden="true" class="home-module-arrow" />
      </RouterLink>
      <RouterLink to="/reports" class="home-module home-module--reports">
        <span class="home-module-icon"><Document aria-hidden="true" /></span>
        <strong>Reports</strong><span>Daily fund reporting</span><ArrowRight aria-hidden="true" class="home-module-arrow" />
      </RouterLink>
      <RouterLink to="/settings" class="home-module home-module--settings">
        <span class="home-module-icon"><Setting aria-hidden="true" /></span>
        <strong>Settings</strong><span>Backups and notifications</span><ArrowRight aria-hidden="true" class="home-module-arrow" />
      </RouterLink>
    </nav>
  </div>
</template>

<script setup lang="ts">
import { ArrowRight, Coin, DataAnalysis, Document, Setting } from '@element-plus/icons-vue';
import { computed, onMounted, ref } from 'vue';

import { fetchInfrastructureHealth, type InfrastructureHealth } from '@/api/system';
import { fetchDraws, fetchSyncStatus, type DrawPage, type LotterySyncStatus } from '@/plugins/lottery/api';
import { useSystemStore } from '@/stores/system';

const system = useSystemStore();
const draws = ref<DrawPage | null>(null);
const drawSync = ref<LotterySyncStatus | null>(null);
const refreshing = ref(false);
const infrastructureHealth = ref<InfrastructureHealth | null>(null);
const infrastructureLoading = ref(true);
const infrastructureError = ref(false);
const dockerStatus = computed(() => infrastructureHealth.value?.docker ?? null);
const pveStatus = computed(() => infrastructureHealth.value?.pve ?? null);
const latestIssue = computed(() => draws.value?.items[0]?.issue_no ?? (draws.value ? '—' : refreshing.value ? 'Loading' : 'Unavailable'));
const drawDetail = computed(() => draws.value ? `${draws.value.pagination.total} draws on record` : refreshing.value ? 'Loading draw data' : 'Could not load draw data');
const syncStatus = computed(() => {
  if (!drawSync.value) return refreshing.value ? 'Loading' : 'Unavailable';
  const status = drawSync.value.latest_run?.status;
  if (!status) return 'No run yet';
  const labels: Record<string, string> = {
    running: 'Running', success: 'Succeeded', partial_success: 'Partial', failed: 'Failed',
  };
  return labels[status] ?? status;
});
const dockerSummary = computed(() => {
  if (infrastructureLoading.value) return 'Loading';
  if (infrastructureError.value || !infrastructureHealth.value) return 'Unavailable';
  if (!dockerStatus.value?.configured) return 'Not configured';
  if (!dockerStatus.value.reachable) return 'Unavailable';
  if (dockerStatus.value.problematic) return `${dockerStatus.value.problematic} to review`;
  return dockerStatus.value.running < dockerStatus.value.containers
    ? 'Check host states'
    : 'No host issues flagged';
});
const pveSummary = computed(() => {
  if (infrastructureLoading.value) return 'Loading';
  if (infrastructureError.value || !infrastructureHealth.value) return 'Unavailable';
  if (!pveStatus.value?.configured) return 'Not configured';
  return pveStatus.value.reachable ? 'Connected' : 'Unavailable';
});
const infraAlerts = computed(() => infrastructureHealth.value?.alerts ?? []);
const infraAlertDescription = computed(() =>
  `${dockerStatus.value?.problematic ? 'Docker covers every host container, including stopped. ' : ''}${infraAlerts.value.join('；')}`,
);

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
        infrastructureError.value = false;
      }, () => {
        infrastructureHealth.value = null;
        infrastructureError.value = true;
      }).finally(() => { infrastructureLoading.value = false; }),
    ]);
  } finally {
    refreshing.value = false;
  }
}

onMounted(refresh);
</script>

<style scoped>
.home-metric:hover,
.home-metric:focus-visible {
  border-color: var(--color-primary);
}
</style>
