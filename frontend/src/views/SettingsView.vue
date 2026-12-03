<template>
  <div>
    <section class="page-header">
      <div>
        <h1 class="page-title">Settings</h1>
        <div class="page-subtitle">平台配置、插件配置、数据源与备份策略</div>
      </div>
    </section>
    <section class="settings-grid">
      <div class="panel">
        <div class="panel-header">
          <div>
            <h2 class="panel-title">数据库备份</h2>
            <div class="panel-hint">保护 Docker Volume 里的 SQLite 数据</div>
          </div>
          <el-button :icon="Refresh" :loading="system.backupLoading" @click="reloadBackups">
            刷新
          </el-button>
        </div>
        <div class="panel-body">
          <div v-if="system.backups" class="backup-summary">
            <div class="backup-summary-item">
              <span>数据库</span>
              <strong>{{ databaseEngine }}</strong>
            </div>
            <div class="backup-summary-item">
              <span>备份数量</span>
              <strong>{{ backupCount }}</strong>
            </div>
            <div class="backup-summary-item">
              <span>最近备份</span>
              <strong>{{ latestBackupTime }}</strong>
            </div>
            <div class="backup-summary-item">
              <span>备份总大小</span>
              <strong>{{ totalBackupSize }}</strong>
            </div>
          </div>

          <details v-if="system.backups" class="explain-box">
            <summary class="explain-title">关于数据库备份</summary>
            <p>
              备份会把当前 SQLite 数据库复制一份到 Docker 的备份卷里，路径是
              <code>{{ backupDirectory }}</code>。如果 GitHub 远程备份已配置，会同时上传一份加密副本。
              备份不会覆盖正在使用的数据。
            </p>
            <p>
              恢复数据库属于高风险操作，需要输入确认短语才会执行；
              系统会在恢复前先创建一份安全备份，并记录恢复审计。
            </p>
            <p>
              当前建议最多保留 {{ retentionCount }} 份备份；后续会增加自动清理和恢复审计。
            </p>
          </details>

          <div v-if="system.backups" class="settings-status-list" aria-label="备份运行状态">
          <div class="scheduler-box">
            <div class="scheduler-status">
              <span class="status-dot" :class="{ online: autoBackupRunning }" aria-hidden="true" />
              <span class="settings-status-label">自动备份</span>
              <strong>{{ autoBackupStatusText }}</strong>
            </div>
            <div class="scheduler-meta">
              <span>计划：{{ autoBackupCron }}</span>
              <span>下次：{{ nextAutoBackupTime }}</span>
              <span>最近：{{ lastAutoBackupText }}</span>
            </div>
          </div>

          <div class="remote-box">
            <div class="scheduler-status">
              <span class="status-dot" :class="{ online: githubBackupReady }" aria-hidden="true" />
              <span class="settings-status-label">GitHub 备份</span>
              <strong>{{ githubBackupStatusText }}</strong>
            </div>
            <div class="scheduler-meta">
              <span>仓库：{{ githubBackupRepo }}</span>
              <span>Release：{{ githubBackupReleaseTag }}</span>
              <span>最近：{{ lastGithubBackupText }}</span>
            </div>
            <details class="settings-row-help">
              <summary>远程备份说明</summary>
              <p>远程备份会先压缩并加密数据库，再上传到 GitHub Release；Token 和加密密码只通过后端环境变量配置，不会在页面显示。</p>
              <p>推荐使用单独的私有备份仓库，Token 只授予该仓库 Contents 读写权限。</p>
            </details>
          </div>

          <div class="restore-box">
            <div class="scheduler-status">
              <span class="status-dot" :class="{ online: latestRestoreSuccess }" aria-hidden="true" />
              <span class="settings-status-label">恢复安全</span>
              <strong>{{ latestRestoreStatusText }}</strong>
            </div>
            <div class="scheduler-meta">
              <span>最近恢复：{{ latestRestoreTime }}</span>
              <span>审计记录：{{ restoreRunCount }}</span>
            </div>
            <p v-if="latestRestore">
              从 <code>{{ latestRestore.source_file_name }}</code> 恢复；
              恢复前安全备份为 <code>{{ latestRestore.safety_backup_file_name }}</code>。
            </p>
            <p v-else>
              还没有执行过数据库恢复。只有输入确认短语后，恢复动作才会写入这里。
            </p>
            <el-table
              v-if="system.backups?.restore_runs.length"
              :data="system.backups.restore_runs"
              class="restore-table"
              size="small"
            >
              <el-table-column prop="source_file_name" label="来源备份" min-width="210" />
              <el-table-column prop="safety_backup_file_name" label="安全备份" min-width="230" />
              <el-table-column label="状态" width="110">
                <template #default="{ row }">
                  <el-tag size="small" :type="row.status === 'success' ? 'success' : 'danger'">
                    {{ row.status }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column label="恢复时间" min-width="180">
                <template #default="{ row }">
                  {{ formatDateTime(row.created_at) }}
                </template>
              </el-table-column>
            </el-table>
          </div>
          </div>

          <div class="backup-actions">
            <el-button type="primary" :icon="FolderChecked" :loading="system.backupLoading" @click="createBackup">
              创建当前数据库备份
            </el-button>
            <span v-if="system.backupError" class="error-text">{{ system.backupError }}</span>
          </div>

          <p v-if="system.backupLoading && !system.backups" role="status">正在读取备份…</p>
          <div v-if="system.backups" class="settings-backup-heading">
            <h3>可用备份</h3>
            <p>恢复会覆盖当前数据库；请先下载备份核对。执行前仍需输入确认短语。</p>
          </div>

          <el-table
            v-if="system.backups?.items.length"
            :data="system.backups.items"
            class="backup-table"
            size="small"
          >
            <el-table-column prop="file_name" label="备份文件" min-width="210" />
            <el-table-column label="大小" width="120">
              <template #default="{ row }">
                {{ formatBytes(row.size_bytes) }}
              </template>
            </el-table-column>
            <el-table-column label="创建时间" min-width="180">
              <template #default="{ row }">
                {{ formatDateTime(row.created_at) }}
              </template>
            </el-table-column>
            <el-table-column label="操作" width="170" fixed="right">
              <template #default="{ row }">
                <el-button text type="primary" @click="downloadBackup(row.file_name)">
                  下载
                </el-button>
                <el-button text type="danger" :disabled="system.backupLoading" @click="restoreBackup(row.file_name)">
                  恢复
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <EmptyState
            v-else-if="system.backups"
            title="还没有数据库备份"
            description="点击“创建当前数据库备份”后，会在 Docker 数据卷中生成一份 SQLite 备份。"
          />
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <div>
            <h2 class="panel-title">推送通知</h2>
            <div class="panel-hint">开奖提醒、日报、备份异常和系统告警会复用这里的通道</div>
          </div>
          <el-button :icon="Refresh" :loading="system.notificationLoading" @click="reloadNotifications">
            刷新
          </el-button>
        </div>
        <div class="panel-body">
          <div class="notification-summary">
            <div class="scheduler-status">
              <span class="status-dot" :class="{ online: notificationReadyCount > 0 }" aria-hidden="true" />
              <span class="settings-status-label">系统状态</span>
              <strong>{{ notificationStatusText }}</strong>
            </div>
            <p>{{ system.notifications?.note ?? '推送配置只从后端环境变量读取，页面不会显示密钥。' }}</p>
          </div>

          <p v-if="system.schedulerError" class="error-text" role="status">{{ system.schedulerError }}</p>
          <div v-if="healthScheduler" class="notification-scheduler">
            <div class="notification-scheduler-header">
              <strong>基础设施异常监控</strong>
              <el-tag size="small" :type="healthSchedulerTagType">
                {{ healthSchedulerStatusText }}
              </el-tag>
            </div>
            <div class="scheduler-meta">
              <span>频率：{{ healthSchedulerCron }}</span>
              <span>通道：{{ healthSchedulerChannel }}</span>
              <span>下次检查：{{ healthSchedulerNextRun }}</span>
              <span>最近推送：{{ healthSchedulerDeliveryStatus }}</span>
            </div>
            <p>{{ healthSchedulerHint }}</p>
          </div>

          <h3 class="settings-subsection-title">推送通道</h3>
          <div class="notification-grid">
            <div
              v-for="channel in notificationChannels"
              :key="channel.channel"
              class="notification-card"
            >
              <div class="notification-card-header">
                <strong>{{ channel.label }}</strong>
                <el-tag size="small" :type="channelStatusType(channel)">
                  {{ channelStatusText(channel) }}
                </el-tag>
              </div>
              <p>{{ channel.description }}</p>
              <div v-if="channel.configured" class="notification-target">{{ channel.target }}</div>
            </div>
          </div>

          <div class="notification-test-form">
            <h3 class="settings-subsection-title">发送测试通知</h3>
            <el-form label-position="top">
              <el-form-item label="推送通道">
                <el-select v-model="notificationForm.channel" class="notification-select">
                  <el-option
                    v-for="option in notificationChannelOptions"
                    :key="option.value"
                    :label="option.label"
                    :value="option.value"
                  />
                </el-select>
              </el-form-item>
              <el-form-item label="标题">
                <el-input v-model="notificationForm.title" maxlength="120" show-word-limit />
              </el-form-item>
              <el-form-item label="内容">
                <el-input
                  v-model="notificationForm.message"
                  type="textarea"
                  :rows="3"
                  maxlength="2048"
                  show-word-limit
                />
              </el-form-item>
              <div class="backup-actions">
                <el-button
                  type="primary"
                  :icon="Bell"
                  :loading="system.notificationLoading"
                  :disabled="!notificationReadyCount || !notificationForm.title.trim() || !notificationForm.message.trim() || !notificationChannelOptions.some(item => item.value === notificationForm.channel)"
                  @click="sendNotificationTest"
                >
                  发送测试
                </el-button>
                <span v-if="system.notificationError" class="error-text">{{ system.notificationError }}</span>
              </div>
            </el-form>
          </div>

          <div v-if="notificationResults.length" class="notification-result-list">
            <div
              v-for="result in notificationResults"
              :key="`${result.channel}-${result.status}`"
              class="notification-result-item"
            >
              <el-tag size="small" :type="notificationResultTagType(result.status)">
                {{ notificationResultStatusText(result.status) }}
              </el-tag>
              <span>{{ notificationChannelLabel(result.channel) }}</span>
              <em>{{ result.message }}</em>
            </div>
          </div>

          <div class="notification-history">
            <div class="notification-history-header">
              <div>
                <strong>最近推送记录</strong>
                <span>记录最近 {{ notificationRunCount }} 条发送、跳过和失败结果</span>
              </div>
              <el-button text :icon="Refresh" :loading="system.runsLoading" :disabled="system.notificationLoading" @click="reloadNotificationRuns">
                刷新记录
              </el-button>
            </div>
            <el-table
              v-if="notificationRuns.length"
              :data="notificationRuns"
              class="notification-history-table"
              size="small"
            >
              <el-table-column label="状态" width="90">
                <template #default="{ row }">
                  <el-tag size="small" :type="notificationResultTagType(row.status)">
                    {{ notificationResultStatusText(row.status) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column label="通道" width="130">
                <template #default="{ row }">
                  {{ notificationChannelLabel(row.channel) }}
                </template>
              </el-table-column>
              <el-table-column label="来源" width="130">
                <template #default="{ row }">
                  {{ notificationSourceLabel(row.source) }}
                </template>
              </el-table-column>
              <el-table-column label="标题 / 摘要" min-width="260">
                <template #default="{ row }">
                  <div class="notification-history-title">{{ row.title }}</div>
                  <div class="notification-history-message">{{ row.message_preview }}</div>
                </template>
              </el-table-column>
              <el-table-column label="结果" min-width="180">
                <template #default="{ row }">
                  {{ row.result_message }}
                </template>
              </el-table-column>
              <el-table-column label="时间" width="170">
                <template #default="{ row }">
                  {{ formatDateTime(row.created_at) }}
                </template>
              </el-table-column>
            </el-table>
            <EmptyState
              v-else-if="system.notificationRuns"
              title="暂无推送记录"
              description="发送测试通知或等待同步任务推送后，这里会显示最近记录。"
            />
            <p v-if="system.notificationRunsError" class="error-text" role="status">{{ system.notificationRunsError }}</p>
          </div>
        </div>
      </div>

    </section>
  </div>
</template>

<script setup lang="ts">
import { Bell, FolderChecked, Refresh } from '@element-plus/icons-vue';
import { isAxiosError } from 'axios';
import { ElMessage, ElMessageBox } from 'element-plus';
import { computed, onMounted, ref } from 'vue';

import { downloadApiFile } from '@/api/client';
import EmptyState from '@/components/common/EmptyState.vue';
import {
  type NotificationChannel,
  type NotificationChannelStatus,
  type NotificationDeliveryRun,
  type NotificationSendResult,
  useSystemStore,
} from '@/stores/system';

const system = useSystemStore();
const RESTORE_CONFIRMATION = 'RESTORE HAP DATABASE';
const notificationForm = ref({
  channel: 'all' as NotificationChannel,
  title: 'HAP 通知测试',
  message: '如果你收到这条消息，说明 Home Analytics Platform 推送通道已经连通。',
});
const notificationResults = ref<NotificationSendResult[]>([]);

const backupCount = computed(() => String(system.backups?.items.length ?? 0));
const databaseEngine = computed(() => system.backups?.database_engine.toUpperCase() ?? 'SQLITE');
const backupDirectory = computed(() => system.backups?.directory ?? '/app/data/sqlite/backups');
const retentionCount = computed(() => system.backups?.retention_count ?? 30);
const totalBackupSize = computed(() => formatBytes(system.backups?.total_size_bytes ?? 0));
const autoBackupRunning = computed(() => Boolean(system.backups?.scheduler.running));
const autoBackupStatusText = computed(() => {
  if (!system.backups) return system.backupError ? '不可用' : '待读取';
  if (!system.backups?.scheduler.enabled) {
    return '已关闭';
  }
  return autoBackupRunning.value ? '运行中' : '未运行';
});
const autoBackupCron = computed(() => system.backups?.scheduler.cron ?? '10 3 * * *');
const nextAutoBackupTime = computed(() => {
  const value = system.backups?.scheduler.next_run_at;
  return value ? formatDateTime(value) : '暂无';
});
const lastAutoBackupText = computed(() => {
  const scheduler = system.backups?.scheduler;
  if (!scheduler?.last_run_at) {
    return '暂无自动备份记录';
  }
  const status = scheduler.last_status === 'success' ? '成功' : '失败';
  return `${formatDateTime(scheduler.last_run_at)} · ${status}`;
});
const githubBackup = computed(() => system.backups?.scheduler.remote ?? {});
const githubBackupReady = computed(() => {
  return Boolean(githubBackup.value.enabled && githubBackup.value.configured);
});
const githubBackupStatusText = computed(() => {
  if (!system.backups) return system.backupError ? '不可用' : '待读取';
  if (!githubBackup.value.enabled) {
    return '已关闭';
  }
  if (!githubBackup.value.configured) {
    return '未配置';
  }
  return '已配置';
});
const githubBackupRepo = computed(() => githubBackup.value.repo || '未配置');
const githubBackupReleaseTag = computed(() => githubBackup.value.release_tag || 'hap-backups');
const lastGithubBackupText = computed(() => {
  if (!githubBackup.value.last_uploaded_at) {
    return githubBackup.value.last_message || '暂无远程备份记录';
  }
  const asset = githubBackup.value.last_asset_name ?? '加密备份';
  return `${formatDateTime(githubBackup.value.last_uploaded_at)} · ${asset}`;
});
const latestRestore = computed(() => system.backups?.latest_restore ?? null);
const latestRestoreSuccess = computed(() => latestRestore.value?.status === 'success');
const latestRestoreStatusText = computed(() => {
  if (!system.backups) return system.backupError ? '不可用' : '待读取';
  if (!latestRestore.value) {
    return '无记录';
  }
  return latestRestoreSuccess.value ? '最近成功' : '最近异常';
});
const latestRestoreTime = computed(() => {
  return latestRestore.value ? formatDateTime(latestRestore.value.created_at) : '暂无';
});
const restoreRunCount = computed(() => String(system.backups?.restore_runs.length ?? 0));
const latestBackupTime = computed(() => {
  const latest = system.backups?.items[0];
  return latest ? formatDateTime(latest.created_at) : '暂无';
});
const notificationChannels = computed(() => system.notifications?.channels ?? []);
const notificationRuns = computed<NotificationDeliveryRun[]>(() => system.notificationRuns?.items ?? []);
const notificationRunCount = computed(() => String(notificationRuns.value.length));
const notificationReadyCount = computed(() => {
  return notificationChannels.value.filter((channel) => channel.enabled && channel.configured).length;
});
const notificationStatusText = computed(() => {
  if (!system.notifications) {
    return system.notificationError ? '读取失败' : '待读取';
  }
  if (notificationReadyCount.value === 0) {
    return '无可用通道';
  }
  return `${notificationReadyCount.value} 个通道就绪`;
});
function channelStatusText(channel: NotificationChannelStatus): string {
  if (channel.enabled && channel.configured) return '已启用';
  if (channel.enabled) return '需配置';
  return channel.configured ? '已关闭' : '未配置';
}
function channelStatusType(channel: NotificationChannelStatus): 'success' | 'warning' | 'info' {
  if (channel.enabled && channel.configured) return 'success';
  return channel.enabled ? 'warning' : 'info';
}
const healthScheduler = computed(() => system.infrastructureHealthScheduler);
const healthSchedulerStatusText = computed(() => {
  if (!healthScheduler.value) return '状态待读取';
  if (!healthScheduler.value.enabled) return '未开启';
  return healthScheduler.value.running ? '监控运行中' : '已开启但未运行';
});
const healthSchedulerTagType = computed<'success' | 'warning' | 'info'>(() => {
  if (!healthScheduler.value?.enabled) return 'info';
  return healthScheduler.value.running ? 'success' : 'warning';
});
const healthSchedulerCron = computed(() => healthScheduler.value?.cron ?? '未读取');
const healthSchedulerChannel = computed(() => {
  const channel = healthScheduler.value?.channel;
  return notificationChannelLabel(channel ?? 'bark');
});
const healthSchedulerNextRun = computed(() => {
  const value = healthScheduler.value?.next_run_at;
  return value ? formatDateTime(value) : '暂无';
});
const healthSchedulerDeliveryStatus = computed(() => {
  const status = healthScheduler.value?.last_delivery_status;
  if (status === 'sent') return '已推送';
  if (status === 'failed') return '推送失败';
  if (status === 'skipped') return '已跳过';
  return '暂无';
});
const healthSchedulerHint = computed(() => {
  if (!healthScheduler.value?.enabled) {
    return '监控默认关闭。开启 INFRASTRUCTURE_HEALTH_NOTIFY_ENABLED 后，Docker/PVE 状态变化才会触发 Bark 推送。';
  }
  if (!healthScheduler.value.running) {
    return '监控开关已开启，但当前进程没有运行调度器，请检查容器是否已完成重启。';
  }
  if (healthScheduler.value.last_delivery_status === 'failed') {
    return '监控正在运行，但最近一次 Bark 推送失败，请查看下方推送记录中的失败原因。';
  }
  return healthScheduler.value.last_message
    ? `最近一次检查：${healthScheduler.value.last_message}`
    : '监控正在运行，异常状态变化会复用上方推送通道。';
});
const notificationChannelOptions = computed(() => [
  { label: '全部已启用通道', value: 'all' as NotificationChannel },
  ...notificationChannels.value.filter(channel => channel.enabled && channel.configured).map((channel) => ({
    label: channel.label,
    value: channel.channel,
  })),
]);

function formatDateTime(value: string): string {
  return new Date(value).toLocaleString('zh-CN', { hour12: false });
}

function formatBytes(value: number): string {
  if (value < 1024) {
    return `${value} B`;
  }
  if (value < 1024 * 1024) {
    return `${(value / 1024).toFixed(1)} KB`;
  }
  return `${(value / 1024 / 1024).toFixed(2)} MB`;
}

async function reloadBackups(): Promise<void> {
  await system.fetchBackups();
}

async function reloadNotifications(): Promise<void> {
  await system.fetchNotifications();
}

async function reloadNotificationRuns(): Promise<void> {
  await system.fetchNotificationRuns();
}

async function createBackup(): Promise<void> {
  try {
    const backup = await system.createBackup();
    ElMessage.success(`备份已创建：${backup.file_name}`);
  } catch {
    ElMessage.error('数据库备份失败，请查看后端日志。');
  }
}

function downloadBackup(fileName: string): void {
  void downloadApiFile(`/api/v1/system/backups/${encodeURIComponent(fileName)}/download`, fileName).catch(() => {
    ElMessage.error('备份下载失败');
  });
}

async function restoreBackup(fileName: string): Promise<void> {
  try {
    const promptMessage = [
      `恢复期间将暂停数据库访问，先创建安全备份，再恢复 ${fileName}、执行迁移并校验；失败时会尝试回滚。`,
      `请输入 ${RESTORE_CONFIRMATION} 确认。`,
    ].join('');
    const { value } = await ElMessageBox.prompt(
      promptMessage,
      '恢复数据库',
      {
        confirmButtonText: '确认恢复',
        cancelButtonText: '取消',
        inputPattern: /^RESTORE HAP DATABASE$/,
        inputErrorMessage: `请输入 ${RESTORE_CONFIRMATION}`,
        type: 'warning',
        distinguishCancelAndClose: true,
      },
    );
    const result = await system.restoreBackup(fileName, String(value ?? ''));
    ElMessage.success(`数据库已恢复，安全备份：${result.safety_backup_file_name}`);
  } catch (error) {
    if (error === 'cancel' || error === 'close') {
      return;
    }
    if (isAxiosError(error)) {
      const details = error.response?.data?.details;
      if (details?.maintenance || details?.rollback === 'failed') {
        ElMessage.error('恢复未完成，系统保持维护状态，需要人工检查。请勿重复提交。');
        return;
      }
      if (details?.rollback === 'success') {
        ElMessage.error('恢复失败，已回滚并验证原数据库可用。');
        return;
      }
      if (!error.response) {
        ElMessage.warning('请求结果尚未确认，恢复可能仍在进行。请检查恢复状态，勿重复提交。');
        return;
      }
      if ([409, 503].includes(error.response.status)) {
        ElMessage.warning('数据库繁忙或处于恢复维护状态，请检查恢复状态后再操作。');
        return;
      }
    }
    ElMessage.error('恢复未通过校验或执行失败，请检查恢复记录和后端日志。');
  }
}

async function sendNotificationTest(): Promise<void> {
  if (system.notificationLoading) return;
  notificationResults.value = [];
  try {
    const result = await system.sendNotificationTest(notificationForm.value);
    notificationResults.value = result.results;
    const sentCount = result.results.filter((item) => item.status === 'sent').length;
    if (sentCount > 0) {
      ElMessage.success(`推送测试完成：${sentCount} 个通道发送成功`);
      return;
    }
    ElMessage.warning('推送测试完成，但没有通道成功发送。');
  } catch {
    ElMessage.error('推送测试失败，请查看后端日志。');
  }
}

function notificationChannelLabel(channel: NotificationChannel): string {
  if (channel === 'all') {
    return '全部通道';
  }
  return notificationChannels.value.find((item) => item.channel === channel)?.label ?? channel;
}

function notificationSourceLabel(source: string): string {
  const sourceMap: Record<string, string> = {
    manual_test: '手动测试',
    lottery_dlt_sync: '大乐透同步',
  };
  return sourceMap[source] ?? source;
}

function notificationResultStatusText(status: NotificationSendResult['status']): string {
  const statusMap: Record<NotificationSendResult['status'], string> = {
    sent: '已发送',
    skipped: '已跳过',
    failed: '失败',
  };
  return statusMap[status];
}

function notificationResultTagType(status: NotificationSendResult['status']): 'success' | 'warning' | 'danger' {
  if (status === 'sent') {
    return 'success';
  }
  return status === 'skipped' ? 'warning' : 'danger';
}

onMounted(() => {
  void system.fetchBackups();
  void system.fetchNotifications();
});
</script>

<style scoped>
.settings-grid {
  display: grid;
  gap: 16px;
}

.panel-hint {
  margin-top: 4px;
  color: var(--color-muted);
  font-size: 12px;
}

.backup-summary {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 14px;
}

.backup-summary-item {
  min-width: 0;
  border: 1px solid rgba(148, 163, 184, 0.16);
  border-radius: 8px;
  background: rgba(15, 23, 42, 0.42);
  padding: 12px;
}

.backup-summary-item span {
  display: block;
  color: var(--color-muted);
  font-size: 12px;
}

.backup-summary-item strong {
  display: block;
  margin-top: 7px;
  overflow-wrap: anywhere;
  color: var(--color-text);
  font-size: 17px;
}

.explain-box {
  border: 1px solid rgba(56, 189, 248, 0.18);
  border-radius: 8px;
  background: rgba(56, 189, 248, 0.08);
  color: var(--color-muted);
  line-height: 1.7;
  margin-bottom: 14px;
  padding: 13px 14px;
}

.explain-box p {
  margin: 6px 0 0;
}

.explain-box code {
  color: var(--color-primary);
}

.explain-title {
  color: var(--color-text);
  font-weight: 650;
}

.backup-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 14px;
}

.scheduler-box {
  display: grid;
  gap: 8px;
  border: 1px solid rgba(34, 197, 94, 0.18);
  border-radius: 8px;
  background: rgba(34, 197, 94, 0.07);
  margin-bottom: 14px;
  padding: 12px 14px;
}

.remote-box {
  display: grid;
  gap: 8px;
  border: 1px solid rgba(167, 139, 250, 0.2);
  border-radius: 8px;
  background: rgba(167, 139, 250, 0.08);
  color: var(--color-muted);
  line-height: 1.6;
  margin-bottom: 14px;
  padding: 12px 14px;
}

.remote-box p {
  margin: 0;
}

.restore-box {
  display: grid;
  gap: 8px;
  border: 1px solid rgba(251, 191, 36, 0.22);
  border-radius: 8px;
  background: rgba(251, 191, 36, 0.08);
  color: var(--color-muted);
  line-height: 1.6;
  margin-bottom: 14px;
  padding: 12px 14px;
}

.restore-box p {
  margin: 0;
}

.restore-box code {
  color: var(--color-warning);
}

.notification-summary {
  display: grid;
  gap: 8px;
  border: 1px solid rgba(45, 212, 191, 0.2);
  border-radius: 8px;
  background: rgba(45, 212, 191, 0.07);
  color: var(--color-muted);
  line-height: 1.6;
  margin-bottom: 14px;
  padding: 12px 14px;
}

.notification-summary p {
  margin: 0;
}

.notification-scheduler {
  display: grid;
  gap: 8px;
  border: 1px solid rgba(96, 165, 250, 0.2);
  border-radius: 8px;
  background: rgba(30, 64, 175, 0.08);
  margin-bottom: 14px;
  padding: 12px 14px;
}

.notification-scheduler-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.notification-scheduler-header strong {
  color: var(--color-text);
}

.notification-scheduler p {
  margin: 0;
  color: var(--color-muted);
  font-size: 13px;
  line-height: 1.55;
}

.notification-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 14px;
}

.notification-card {
  min-width: 0;
  border: 1px solid rgba(148, 163, 184, 0.16);
  border-radius: 8px;
  background: rgba(15, 23, 42, 0.42);
  padding: 12px;
}

.notification-card-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
}

.notification-card-header strong {
  color: var(--color-text);
}

.notification-card p {
  min-height: 40px;
  margin: 9px 0;
  color: var(--color-muted);
  font-size: 13px;
  line-height: 1.55;
}

.notification-target {
  overflow-wrap: anywhere;
  border-radius: 6px;
  background: rgba(2, 6, 23, 0.38);
  color: var(--color-primary);
  font-family: var(--font-mono);
  font-size: 12px;
  padding: 7px 8px;
}

.notification-test-form {
  border: 1px solid rgba(148, 163, 184, 0.14);
  border-radius: 8px;
  background: rgba(2, 6, 23, 0.2);
  margin-bottom: 14px;
  padding: 14px;
}

.notification-select {
  width: min(100%, 320px);
}

.notification-result-list {
  display: grid;
  gap: 8px;
}

.notification-result-item {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  border: 1px solid rgba(148, 163, 184, 0.14);
  border-radius: 8px;
  background: rgba(15, 23, 42, 0.34);
  padding: 9px 10px;
}

.notification-result-item span {
  color: var(--color-text);
  font-weight: 650;
}

.notification-result-item em {
  color: var(--color-muted);
  font-style: normal;
}

.notification-history {
  display: grid;
  gap: 10px;
  border: 1px solid rgba(148, 163, 184, 0.14);
  border-radius: 8px;
  background: rgba(2, 6, 23, 0.18);
  margin-top: 14px;
  padding: 14px;
}

.notification-history-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.notification-history-header strong {
  display: block;
  color: var(--color-text);
  font-size: 15px;
}

.notification-history-header span {
  display: block;
  margin-top: 4px;
  color: var(--color-muted);
  font-size: 12px;
}

.notification-history-table {
  width: 100%;
}

.notification-history-title {
  color: var(--color-text);
  font-weight: 650;
}

.notification-history-message {
  color: var(--color-muted);
  font-size: 12px;
  margin-top: 3px;
  overflow-wrap: anywhere;
}

.scheduler-status {
  display: flex;
  align-items: center;
  gap: 8px;
}

.scheduler-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 16px;
  color: var(--color-muted);
  font-size: 13px;
}

.error-text {
  color: var(--color-danger);
  font-size: 13px;
}

.backup-table {
  width: 100%;
}

.restore-table {
  width: 100%;
}

@media (max-width: 760px) {
  .backup-summary {
    grid-template-columns: 1fr;
  }

  .notification-grid {
    grid-template-columns: 1fr;
  }
}

@media (min-width: 761px) and (max-width: 1100px) {
  .backup-summary {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .notification-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
