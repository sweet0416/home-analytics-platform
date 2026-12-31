import type { LotteryBackfillJob } from './api';

export function isBackfillActive(job: LotteryBackfillJob | null | undefined): boolean {
  return job?.status === 'queued' || job?.status === 'running';
}

export function backfillProgress(job: LotteryBackfillJob | null) {
  if (!job) return null;
  const labels = {
    queued: ['已排队', 'info'],
    running: ['运行中', 'warning'],
    success: ['成功', 'success'],
    partial_success: ['部分成功', 'warning'],
    failed: ['失败', 'danger'],
  } as const;
  const [label, tag] = labels[job.status];
  return {
    label,
    tag,
    message: job.message,
    detail: '批次 #' + job.job_id + ' · 已执行 ' + job.executed_pages + '/' + job.page_count +
      ' 页 · 新增 ' + job.inserted_count + ' / 更新 ' + job.updated_count + ' / 跳过 ' + job.skipped_count,
  };
}
