<template>
  <div class="lottery-workbench">
    <section class="page-header lottery-header">
      <h1 class="page-title">超级大乐透</h1>
      <div class="page-subtitle">{{ drawScheduleLabel }}</div>
      <el-button
        type="primary"
        :icon="Refresh"
        :loading="lottery.syncing || polling"
        @click="handleSync"
      >
        立即同步
      </el-button>
    </section>

    <DltModuleNav />

    <el-alert
      v-if="lottery.error || lottery.syncError || statsError"
      class="sync-alert"
      type="warning"
      :closable="false"
      :title="[lottery.error, lottery.syncError, statsError].filter(Boolean).join(' ')"
      show-icon
    />

    <section class="panel draw-panel">
      <div class="latest-draw-panel">
        <header class="draw-heading">
          <h2 class="panel-title">最新开奖</h2>
          <strong v-if="latestDraw" class="issue-badge">第 {{ latestDraw.issue_no }} 期</strong>
          <span class="panel-meta">{{ latestDrawDate }}</span>
          <RouterLink to="/lottery/dlt/draws" class="panel-link">查看全部</RouterLink>
        </header>
        <div v-if="latestDraw" class="latest-draw">
          <div class="draw-line">
            <div class="number-group">
              <span class="draw-label">前区</span>
              <LotteryBall
                v-for="number in latestDraw.front_numbers"
                :key="`front-${number}`"
                :value="number"
                area="front"
              />
            </div>
            <div class="number-group">
              <span class="draw-label back-label">后区</span>
              <LotteryBall
                v-for="number in latestDraw.back_numbers"
                :key="`back-${number}`"
                :value="number"
                area="back"
              />
            </div>
          </div>
          <div class="draw-extra">
            <span>销售额（元） <b>{{ formatMoney(latestDraw.sales_amount) }}</b></span>
            <span>奖池（元） <b>{{ formatMoney(latestDraw.pool_amount) }}</b></span>
          </div>
        </div>
        <p v-else-if="!lottery.draws" role="status">{{ lottery.loading ? '正在读取开奖数据…' : '开奖数据暂不可用' }}</p>
        <EmptyState
          v-else
          title="暂无开奖数据"
          description="点击立即同步后会拉取大乐透开奖历史。"
        />
      </div>

      <div class="countdown-panel">
        <div class="draw-heading">
          <h2 class="panel-title">预计下期开奖</h2>
          <span class="panel-meta">{{ nextDrawDateTime }}</span>
        </div>
        <div class="countdown-value" role="timer">{{ nextDrawCountdown }}</div>
        <div class="countdown-note">倒计时用于提醒开奖时间，不代表任何预测信号。</div>
      </div>

      <div class="overview-metrics">
        <InfoBlock label="开奖数据" :value="drawTotal" :meta="coverageStatus" />
        <InfoBlock label="数据范围" :value="coverageYears" :meta="coverageYearSpan" />
        <InfoBlock label="同步状态" :value="syncStatusText" :meta="syncMeta" />
        <InfoBlock label="统计样本" :value="statisticsSampleSize" :meta="statisticsLatestIssue" />
      </div>
    </section>

    <DisclaimerAlert v-if="lottery.disclaimer" :text="lottery.disclaimer" />

    <section class="panel signal-panel">
      <div class="panel-header">
        <div>
          <h2 class="panel-title">号码冷热</h2>
          <span class="panel-meta">最近 {{ lottery.statistics?.sample_size ?? '--' }} 期出现次数</span>
        </div>
        <RouterLink to="/lottery/dlt/statistics" class="panel-link">完整统计</RouterLink>
      </div>
      <div class="panel-body signal-grid">
        <NumberSignal title="前区热号" :items="frontHotNumbers" />
        <NumberSignal title="前区冷号" :items="frontColdNumbers" />
        <NumberSignal title="后区热号" :items="backHotNumbers" area="back" />
        <NumberSignal title="后区冷号" :items="backColdNumbers" area="back" />
      </div>
    </section>

    <section class="panel tool-panel">
      <div class="panel-header">
        <h2 class="panel-title">常用工具</h2>
      </div>
      <div class="tool-grid">
        <RouterLink
          v-for="item in toolCards"
          :key="item.path"
          :to="item.path"
          class="tool-link"
        >
          <strong>{{ item.title }}</strong>
          <p>{{ item.description }}</p>
          <span>{{ item.action }} <ArrowRight aria-hidden="true" /></span>
        </RouterLink>
      </div>
    </section>

    <section class="panel data-range-panel">
      <div class="panel-header">
        <h2 class="panel-title">数据范围</h2>
        <span class="panel-meta">{{ coverageStatus }}</span>
      </div>
      <div class="panel-body data-range-grid">
        <InfoBlock label="最新期号" :value="coverageLatestIssue" :meta="coverageLatestDate" />
        <InfoBlock label="最早期号" :value="coverageEarliestIssue" :meta="coverageEarliestDate" />
        <InfoBlock label="覆盖年份" :value="coverageYears" :meta="coverageDescription" />
        <InfoBlock label="变更统计" :value="syncChangeSummary" meta="新增 / 更新 / 跳过" />
      </div>
    </section>

    <section class="panel sync-panel">
      <div class="panel-header">
        <div>
          <h2 class="panel-title">同步与回填</h2>
          <span class="panel-meta">{{ schedulerSummary }}</span>
        </div>
        <RouterLink to="/lottery/dlt/data-health" class="panel-link">同步明细</RouterLink>
      </div>
      <div class="panel-body sync-grid">
        <InfoBlock label="自动调度" :value="schedulerStatusText" :meta="schedulerMeta" />
        <InfoBlock label="下次运行" :value="nextRunLabel" :meta="schedulerTimezone" />
        <InfoBlock label="同步批量" :value="syncPageSize" meta="每次拉取期数" />
        <InfoBlock label="最近任务" :value="latestRunLabel" :meta="latestRunMeta" />
      </div>
      <div class="backfill-box">
        <div class="backfill-controls">
          <div class="backfill-field">
            <span>起始页</span>
            <el-input-number aria-label="起始页" v-model="backfillStartPage" :min="1" :max="200" size="small" />
          </div>
          <div class="backfill-field">
            <span>页数</span>
            <el-input-number aria-label="页数" v-model="backfillPageCount" :min="1" :max="20" size="small" />
          </div>
          <div class="backfill-field">
            <span>每页</span>
            <el-input-number
              aria-label="每页"
              v-model="backfillPageSize"
              :min="20"
              :max="500"
              :step="20"
              size="small"
            />
          </div>
          <el-checkbox v-model="backfillForce">覆盖更新</el-checkbox>
          <el-button
            type="primary"
            plain
            :loading="lottery.syncing || polling"
            @click="handleBackfill"
          >
            历史回填
          </el-button>
        </div>
        <div class="backfill-summary">{{ backfillSummary }}</div>
        <div v-if="backfillProgressText" class="backfill-progress">
          <span>{{ backfillProgressText }}</span>
          <el-tag v-if="backfillProgressTag" :type="backfillProgressTag" effect="dark">
            {{ backfillProgressStatus }}
          </el-tag>
        </div>
      </div>
    </section>

    <section class="panel rule-panel">
      <div class="panel-header">
        <h2 class="panel-title">规则速览</h2>
        <a v-if="lottery.rule?.official_url" :href="lottery.rule.official_url" target="_blank" rel="noopener noreferrer">
          官方来源
        </a>
      </div>
      <div class="panel-body rule-summary">
        <InfoBlock label="前区" :value="frontRule" :meta="frontMeta" />
        <InfoBlock label="后区" :value="backRule" :meta="backMeta" />
        <InfoBlock label="基本投注" :value="basePrice" meta="每注价格" />
        <InfoBlock label="追加投注" :value="addonPrice" :meta="addonMeta" />
      </div>
      <details v-if="fixedPrizeTiers.length" class="fixed-prizes">
        <summary>现行固定奖金额</summary>
        <table>
          <thead><tr><th>奖级</th><th>奖池低于 8 亿元</th><th>奖池达到 8 亿元</th></tr></thead>
          <tbody>
            <tr v-for="row in fixedPrizeTiers" :key="row.tier">
              <th scope="row">{{ row.tier_name }}</th>
              <td>{{ formatMoney(row.base_prize_amount) }} 元</td>
              <td>{{ row.base_prize_amount_high_pool == null ? '未提供' : formatMoney(row.base_prize_amount_high_pool) + ' 元' }}</td>
            </tr>
          </tbody>
        </table>
      </details>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ArrowRight, Refresh } from '@element-plus/icons-vue';
import { computed, defineComponent, h, onBeforeUnmount, onMounted, ref, type PropType } from 'vue';

import EmptyState from '@/components/common/EmptyState.vue';
import type { LotteryDraw, LotteryNumberFrequency } from '@/plugins/lottery/api';
import DisclaimerAlert from '@/plugins/lottery/components/DisclaimerAlert.vue';
import DltModuleNav from '@/plugins/lottery/components/DltModuleNav.vue';
import LotteryBall from '@/plugins/lottery/components/LotteryBall.vue';
import { calculateNextDltDraw, drawScheduleLabel, formatDrawTime, formatCountdown } from '@/plugins/lottery/drawSchedule';
import { lotterySyncSourceLabel } from '@/plugins/lottery/sourceLabels';
import { useLotteryStore } from '@/plugins/lottery/store';
import { useBackfillPolling } from '@/plugins/lottery/useBackfillPolling';

const lottery = useLotteryStore();
const now = ref(new Date());
const statsError = ref('');
const backfillStartPage = ref(2);
const backfillPageCount = ref(5);
const backfillPageSize = ref(100);
const backfillForce = ref(false);
let countdownTimer: number | undefined;
const { start: startBackfillPolling, polling } = useBackfillPolling(refreshBackfillProgress, () => {
  lottery.syncError = '回填进度读取失败，请刷新页面重试。';
});

const InfoBlock = defineComponent({
  name: 'InfoBlock',
  props: {
    label: { type: String, required: true },
    value: { type: String, required: true },
    meta: { type: String, required: true },
  },
  setup(props) {
    return () =>
      h('div', { class: 'info-block' }, [
        h('div', { class: 'info-label' }, props.label),
        h('div', { class: 'info-value' }, props.value),
        h('div', { class: 'info-meta' }, props.meta),
      ]);
  },
});

const NumberSignal = defineComponent({
  name: 'NumberSignal',
  props: {
    title: { type: String, required: true },
    items: { type: Array as PropType<LotteryNumberFrequency[]>, required: true },
    area: { type: String as PropType<'front' | 'back'>, default: 'front' },
  },
  setup(props) {
    return () =>
      h('div', { class: 'number-signal' }, [
        h('div', { class: 'signal-title' }, props.title),
        props.items.length
          ? h(
              'div',
              { class: 'signal-balls' },
              props.items.map((item) =>
                h('div', { class: 'signal-ball-wrap', key: `${props.area}-${item.number}` }, [
                  h(LotteryBall, { value: item.number, area: props.area }),
                  h('small', `${item.count}次`),
                ]),
              ),
            )
          : h('div', { class: 'signal-empty' }, '等待统计数据'),
      ]);
  },
});

const toolCards = [
  {
    title: '选号推荐',
    description: '结合历史同期、冷热、遗漏和结构平衡生成 5 组候选号码。',
    action: '生成推荐',
    path: '/lottery/dlt/recommendations',
  },
  {
    title: '组合回测',
    description: '把一组 5+2 放回历史开奖库，查看历史命中和固定奖回报。',
    action: '开始回测',
    path: '/lottery/dlt/backtest',
  },
  {
    title: '胆拖辅助',
    description: '管理定胆、拖码、杀号和成本，辅助构造复式/胆拖方案。',
    action: '配置方案',
    path: '/lottery/dlt/dantuo',
  },
  {
    title: '历史同期',
    description: '按期号后三位对比往年同期开奖，观察重复号码和结构。',
    action: '查看同期',
    path: '/lottery/dlt/same-period',
  },
  {
    title: '模拟选号',
    description: '用随机模拟和理论概率快速生成候选组合，作为娱乐参考。',
    action: '运行模拟',
    path: '/lottery/dlt/simulation',
  },
  {
    title: '热力图',
    description: '查看号码近期出现密度、遗漏和热冷变化。',
    action: '打开热图',
    path: '/lottery/dlt/heatmap',
  },
];

const latestDraw = computed<LotteryDraw | null>(() => lottery.draws?.items[0] ?? null);
const latestDrawDate = computed(() =>
  latestDraw.value ? `${latestDraw.value.draw_date} 开奖` : '等待同步',
);
const nextDrawAt = computed(() => calculateNextDltDraw(now.value));
const nextDrawDateTime = computed(() => formatDrawTime(nextDrawAt.value));
const nextDrawCountdown = computed(() =>
  formatCountdown(nextDrawAt.value.getTime() - now.value.getTime()),
);
const fixedPrizeTiers = computed(() => {
  const tiers = lottery.rule?.prize_tiers.filter(row => !row.is_floating) ?? [];
  return tiers.filter((row, index) => tiers.findIndex(other => other.tier === row.tier) === index);
});
const frontRule = computed(() =>
  lottery.rule ? `${lottery.rule.front.min}-${lottery.rule.front.max}` : '--',
);
const backRule = computed(() =>
  lottery.rule ? `${lottery.rule.back.min}-${lottery.rule.back.max}` : '--',
);
const frontMeta = computed(() => `${lottery.rule?.front.count ?? 5} 个号码`);
const backMeta = computed(() => `${lottery.rule?.back.count ?? 2} 个号码`);
const basePrice = computed(() => (lottery.rule ? `${lottery.rule.base_price} 元` : '--'));
const addonPrice = computed(() => (lottery.rule ? `${lottery.rule.addon_price} 元` : '--'));
const addonMeta = computed(() => (lottery.rule?.addon_supported ? '支持追加' : '不支持追加'));
const drawTotal = computed(() => String(lottery.draws?.pagination.total ?? '--'));
const coverageLatestIssue = computed(() => lottery.drawCoverage?.latest_issue_no ?? '--');
const coverageLatestDate = computed(() =>
  lottery.drawCoverage?.latest_draw_date ?? '等待同步',
);
const coverageEarliestIssue = computed(() => lottery.drawCoverage?.earliest_issue_no ?? '--');
const coverageEarliestDate = computed(() =>
  lottery.drawCoverage?.earliest_draw_date ?? '等待回填',
);
const coverageYears = computed(() => {
  const coverage = lottery.drawCoverage;
  if (!coverage?.start_year || !coverage.end_year) return '--';
  return `${coverage.start_year} - ${coverage.end_year}`;
});
const coverageYearSpan = computed(() => {
  const span = lottery.drawCoverage?.year_span ?? 0;
  return span > 0 ? `约 ${span} 年数据` : '暂无覆盖年份';
});
const coverageStatus = computed(() => lottery.drawCoverage?.status_label ?? '读取中');
const coverageDescription = computed(
  () => lottery.drawCoverage?.description ?? '正在读取数据库覆盖范围。',
);
const statisticsSampleSize = computed(() => String(lottery.statistics?.sample_size ?? '--'));
const statisticsLatestIssue = computed(() =>
  lottery.statistics?.latest_issue_no ? `最新样本 ${lottery.statistics.latest_issue_no}` : '等待统计',
);
const frontHotNumbers = computed(() => lottery.statistics?.hot_numbers.front.slice(0, 6) ?? []);
const frontColdNumbers = computed(() => lottery.statistics?.cold_numbers.front.slice(0, 6) ?? []);
const backHotNumbers = computed(() => lottery.statistics?.hot_numbers.back.slice(0, 4) ?? []);
const backColdNumbers = computed(() => lottery.statistics?.cold_numbers.back.slice(0, 4) ?? []);
const syncStatusText = computed(() => {
  const status = lottery.latestSyncRun?.status;
  if (!status) return lottery.syncStatus ? '未同步' : '--';
  const labels: Record<string, string> = {
    running: '同步中',
    success: '成功',
    partial_success: '部分成功',
    failed: '失败',
  };
  return labels[status] ?? status;
});
const syncMeta = computed(() =>
  lottery.latestSyncRun?.finished_at
    ? formatDateTime(lottery.latestSyncRun.finished_at)
    : '等待首次同步',
);
const latestRunLabel = computed(() =>
  lottery.latestSyncRun ? `#${lottery.latestSyncRun.run_id}` : '--',
);
const latestRunMeta = computed(() => {
  if (!lottery.latestSyncRun) return '暂无同步记录';
  const source = lotterySyncSourceLabel(lottery.latestSyncRun.source);
  return `${source} · ${lottery.latestSyncRun.sync_type}`;
});
const syncChangeSummary = computed(() => {
  const run = lottery.latestSyncRun;
  if (!run) return '--';
  return `${run.inserted_count} / ${run.updated_count} / ${run.skipped_count}`;
});
const schedulerStatusText = computed(() => {
  if (!lottery.syncStatus) return '读取中';
  if (!lottery.syncStatus.enabled) return '已关闭';
  return lottery.syncStatus.running ? '运行中' : '待命';
});
const schedulerMeta = computed(() => {
  if (!lottery.syncStatus) return '等待后端状态';
  return `Cron ${lottery.syncStatus.cron}`;
});
const schedulerSummary = computed(() => {
  if (!lottery.syncStatus) return '自动同步状态加载中';
  return lottery.syncStatus.enabled
    ? `自动同步已启用 · ${lottery.syncStatus.cron}`
    : '自动同步已关闭';
});
const schedulerTimezone = computed(() => lottery.syncStatus?.timezone ?? 'Asia/Shanghai');
const syncPageSize = computed(() => String(lottery.syncStatus?.page_size ?? 100));
const nextRunLabel = computed(() =>
  lottery.syncStatus?.next_run_at ? formatDateTime(lottery.syncStatus.next_run_at) : '--',
);
const latestBackfillTask = computed(
  () => lottery.syncRuns?.items.find((run) => run.sync_type === 'backfill') ?? null,
);
const backfillSummary = computed(() => {
  const run = lottery.latestBackfillRun;
  if (lottery.latestBackfillJob) return lottery.latestBackfillJob.message;
  if (!run) return '历史回填用于补齐更早年份数据，完成后同期分析和统计样本会更完整。';
  return [
    `状态 ${run.status}`,
    `执行 ${run.executed_pages}/${run.page_count} 页`,
    `新增 ${run.inserted_count}`,
    `更新 ${run.updated_count}`,
    `跳过 ${run.skipped_count}`,
  ].join(' · ');
});
const backfillProgressText = computed(() => {
  const task = latestBackfillTask.value;
  if (!task && lottery.latestBackfillJob) {
    return `后台任务已排队：从第 ${lottery.latestBackfillJob.start_page} 页开始，计划执行 ${lottery.latestBackfillJob.page_count} 页。`;
  }
  if (!task) return '';
  const page = task.requested_page ? `第 ${task.requested_page} 页` : '回填页';
  return `最近回填任务 #${task.run_id} · ${page} · 新增 ${task.inserted_count} / 更新 ${task.updated_count} / 跳过 ${task.skipped_count}`;
});
const backfillProgressStatus = computed(() => {
  const status = latestBackfillTask.value?.status;
  if (!status && lottery.latestBackfillJob) return '已排队';
  if (status === 'running') return '运行中';
  if (status === 'success') return '成功';
  if (status === 'partial_success') return '部分成功';
  if (status === 'failed') return '失败';
  return status ?? '';
});
const backfillProgressTag = computed((): 'success' | 'warning' | 'danger' | 'info' | '' => {
  const status = latestBackfillTask.value?.status;
  if (!status && lottery.latestBackfillJob) return 'info';
  if (status === 'success') return 'success';
  if (status === 'partial_success' || status === 'running') return 'warning';
  if (status === 'failed') return 'danger';
  return '';
});

function formatMoney(value: string | null): string {
  if (!value) return '--';
  return Number(value).toLocaleString('zh-CN', { maximumFractionDigits: 2 });
}

function formatDateTime(value: string | null): string {
  if (!value) return '--';
  return new Date(value).toLocaleString('zh-CN', { hour12: false });
}

async function handleSync(): Promise<void> {
  await lottery.syncNow();
  if (!lottery.syncError) statsError.value = '';
}

async function handleBackfill(): Promise<void> {
  const accepted = await lottery.backfill({
    start_page: backfillStartPage.value,
    page_count: backfillPageCount.value,
    page_size: backfillPageSize.value,
    force: backfillForce.value,
  });
  if (accepted) startBackfillPolling();
}

async function loadWorkbench(): Promise<void> {
  const [, stats] = await Promise.allSettled([lottery.loadOverview(), lottery.loadStatistics()]);
  if (stats.status === 'rejected') {
    lottery.statistics = null;
    statsError.value = '统计样本读取失败，请刷新重试。';
  }
}

onMounted(() => {
  void loadWorkbench().then(() => {
    if (lottery.hasRunningBackfill) startBackfillPolling();
  });
  countdownTimer = window.setInterval(() => {
    now.value = new Date();
  }, 1000);
});

onBeforeUnmount(() => {
  if (countdownTimer !== undefined) {
    window.clearInterval(countdownTimer);
  }
});

async function refreshBackfillProgress(): Promise<boolean> {
  await Promise.all([lottery.loadSyncState(), lottery.loadDraws(), lottery.loadDrawCoverage()]);
  const runningBackfill = lottery.hasRunningBackfill;
  if (!runningBackfill) {
    await lottery.loadStatistics();
  }
  return runningBackfill;
}
</script>

<style scoped>
.lottery-workbench {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 16px;
  font-variant-numeric: tabular-nums;
  container-type: inline-size;
}

.lottery-workbench .lottery-header {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 4px 12px;
  align-items: center;
  margin-bottom: 0;
}

.lottery-header .page-subtitle { margin: 0; }
.lottery-header .el-button { grid-area: 1 / 2 / 3 / 3; }
.lottery-workbench .dlt-module-nav { margin-bottom: 0; }

.draw-heading,
.draw-line,
.draw-extra,
.backfill-controls,
.backfill-progress,
.backfill-field {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.draw-heading a,
.panel-header a {
  color: var(--color-primary);
  font-size: 13px;
}

.draw-heading a { margin-left: auto; }
.panel-header a { flex: none; }
.draw-heading a:hover,
.panel-header a:hover { text-decoration: underline; text-underline-offset: 4px; }

.draw-panel {
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(300px, 1fr);
}

.latest-draw-panel,
.countdown-panel {
  min-width: 0;
  padding: 24px;
}

.draw-heading { gap: 6px 14px; }
.issue-badge { font-size: 14px; color: var(--color-primary); }

.panel-meta,
.draw-extra,
.countdown-note,
.backfill-field span,
.backfill-summary,
.backfill-progress,
:deep(.signal-ball-wrap small),
:deep(.signal-empty),
:deep(.info-meta) {
  color: var(--color-muted);
  font-size: 12px;
}

.draw-line {
  --ball-size: 44px;
  --ball-font: 20px;
  gap: 12px 22px;
  margin-block: 20px;
}

.number-group {
  display: flex;
  gap: 8px;
  align-items: center;
  color: var(--color-primary);
}

.number-group + .number-group { color: var(--color-accent); }

.number-group :deep(.lottery-ball) {
  background: var(--color-primary);
  color: var(--color-bg);
}

.number-group :deep(.lottery-ball.back) { background: var(--color-accent); }
.draw-label { font-size: 13px; margin-right: 2px; }
.draw-extra { gap: 6px 28px; }
.draw-extra b { color: var(--color-text-soft); font-size: 14px; font-weight: 600; }
.countdown-panel { border-inline-start: 1px solid var(--color-border-soft); }

.countdown-value {
  color: var(--color-accent);
  font-size: 36px;
  font-weight: 620;
  letter-spacing: 0.01em;
  line-height: 44px;
  margin-block: 20px;
}

.overview-metrics,
.signal-grid,
.data-range-grid,
.sync-grid,
.rule-summary {
  display: grid;
  gap: 16px 24px;
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.overview-metrics {
  grid-column: 1 / -1;
  border-top: 1px solid var(--color-border-soft);
  padding: 17px 24px;
}

:deep(.info-value) {
  margin: 3px 0;
  overflow-wrap: anywhere;
  font-size: 18px;
  font-weight: 650;
}

:deep(.signal-title),
:deep(.info-label) {
  color: var(--color-text-soft);
  font-size: 13px;
}

:deep(.number-signal),
:deep(.info-block) {
  min-width: 0;
  overflow-wrap: anywhere;
}

.signal-grid {
  grid-template-columns: repeat(2, minmax(0, 1.4fr)) repeat(2, minmax(0, 1fr));
}

:deep(.signal-balls) {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}

:deep(.signal-ball-wrap) {
  display: grid;
  gap: 6px;
  justify-items: center;
}

:deep(.signal-empty) { margin-top: 10px; }

.panel-header > div {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 4px 12px;
}

.tool-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.tool-link {
  display: grid;
  align-items: baseline;
  grid-template-columns: 1fr auto;
  gap: 5px 12px;
  padding: 16px 22px;
  outline-offset: -3px;
}

.tool-link:nth-child(odd) { border-right: 1px solid var(--color-border-soft); }
.tool-link:nth-child(n + 3) { border-top: 1px solid var(--color-border-soft); }
.tool-link:hover { background: var(--color-card-hover); }

.tool-link p {
  grid-column: 1 / -1;
  margin: 0;
  color: var(--color-muted);
  font-size: 13px;
  line-height: 1.6;
}

.tool-link span {
  grid-row: 1;
  grid-column: 2;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--color-primary);
  font-size: 13px;
}

.tool-link svg { width: 13px; height: 13px; }

.backfill-box {
  border-top: 1px solid var(--color-border-soft);
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 12px;
  padding: 18px 22px;
}

.backfill-controls { gap: 12px 18px; }
.backfill-field { gap: 7px; }
.backfill-progress { overflow-wrap: anywhere; }

.fixed-prizes {
  padding: 0 22px 18px;
  overflow-x: auto;
}

.fixed-prizes summary {
  cursor: pointer;
  color: var(--color-primary);
}

.fixed-prizes table {
  width: 100%;
  margin-top: 10px;
  text-align: left;
  border-collapse: collapse;
}

.fixed-prizes th,
.fixed-prizes td {
  border-bottom: 1px solid var(--color-border-soft);
  padding: 10px;
  font-size: 13px;
}

@container (max-width: 1080px) {
  .signal-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .draw-line { --ball-size: 38px; --ball-font: 17px; }
  .countdown-value { font-size: 30px; line-height: 38px; }
  .latest-draw-panel, .countdown-panel { padding: 20px; }
}

@container (max-width: 800px) {
  .draw-panel { grid-template-columns: minmax(0, 1fr); }
  .countdown-panel { border-inline-start: none; border-top: 1px solid var(--color-border-soft); }
  .countdown-value { margin-block: 10px; }
  .overview-metrics, .data-range-grid, .sync-grid, .rule-summary {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@container (max-width: 620px) {
  .lottery-header .page-subtitle { grid-column: 1 / -1; }
  .lottery-header .el-button { grid-row: 1; }
  .latest-draw-panel .panel-meta { order: 1; flex-basis: 100%; }
  .latest-draw-panel, .countdown-panel, .overview-metrics, .tool-link,
  .backfill-box, .fixed-prizes { padding: 16px; }
  .tool-grid, .signal-grid { grid-template-columns: minmax(0, 1fr); }
  .tool-link:nth-child(odd) { border-right: none; }
  .tool-link + .tool-link { border-top: 1px solid var(--color-border-soft); }
  .draw-line { --ball-size: 34px; --ball-font: 16px; margin-block: 16px; }
  .number-group { gap: 6px; }
  .draw-extra { flex-direction: column; align-items: stretch; }
  .draw-extra span { display: flex; justify-content: space-between; align-items: center; }
  .backfill-controls { flex-direction: column; align-items: stretch; }
  .backfill-field { justify-content: space-between; }
  .backfill-field :deep(.el-input-number) { width: 70%; }
  .backfill-field :deep(.el-input-number--small) { height: 36px; line-height: 34px; }
  .backfill-field :deep(.el-input__wrapper) { min-height: 36px; }
  .overview-metrics, .data-range-grid, .sync-grid, .rule-summary { column-gap: 12px; }
  :deep(.info-value) { font-size: 16px; }
  .fixed-prizes th, .fixed-prizes td { padding: 6px 4px; font-size: 12px; }
}

@container (max-width: 315px) {
  .draw-line { --ball-size: 29px; --ball-font: 14px; }
  .number-group { gap: 4px; }
}
</style>
