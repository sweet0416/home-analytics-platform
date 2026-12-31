import { defineStore } from 'pinia';
import { isBackfillActive } from './backfillProgress';

import {
  analyzeCombinationCoverage as analyzeCombinationCoverageRequest,
  analyzeRandomTicket as analyzeRandomTicketRequest,
  analyzeDantuo as analyzeDantuoRequest,
  analyzeSensitivity as analyzeSensitivityRequest,
  backtestNumbers as backtestNumbersRequest,
  fetchBasicStatistics,
  fetchCoOccurrenceAnalysis,
  fetchCurrentRule,
  fetchDataStageReport,
  fetchDecayAnalysis,
  fetchDisclaimer,
  fetchDrawCoverage,
  fetchDraws,
  fetchOmissionStatistics,
  fetchRandomnessDiagnostics,
  fetchRandomTicketRuns,
  fetchRecommendationAnalysis,
  fetchReplayContext,
  fetchReplayRun,
  fetchReplayRuns,
  fetchSamePeriodAnalysis,
  fetchSensitivityJob,
  fetchSimulationAnalysis,
  fetchSyncRuns,
  fetchSyncStatus,
  recognizeRandomTicketImage,
  repairDataStageBindings as repairDataStageBindingsRequest,
  runReplay as runReplayRequest,
  startBackfill,
  startSensitivityAnalysis,
  triggerDrawSync,
  type DrawPage,
  type LotteryBacktestAnalysis,
  type LotteryBacktestRequest,
  type LotteryCoOccurrenceAnalysis,
  type LotteryDecayAnalysis,
  type LotteryDantuoAnalysis,
  type LotteryDantuoRequest,
  type LotteryBackfillJob,
  type LotteryBackfillRequest,
  type LotteryBasicStatistics,
  type LotteryCombinationCoverageAnalysis,
  type LotteryCoverageRequest,
  type LotteryDataStageReport,
  type LotteryDrawCoverage,
  type LotteryOmissionStatistics,
  type LotteryRandomnessDiagnostics,
  type LotteryRandomTicketAnalysis,
  type LotteryRandomTicketOcrResult,
  type LotteryRandomTicketRequest,
  type LotteryRandomTicketRun,
  type LotteryRecommendationAnalysis,
  type LotteryRecommendationWeights,
  type LotteryReplayContext,
  type LotteryReplayRequest,
  type LotteryReplayRun,
  type LotteryReplayRunSummary,
  type LotteryRule,
  type LotterySamePeriodAnalysis,
  type LotterySensitivityAnalysis,
  type LotterySensitivityJob,
  type LotterySensitivityRequest,
  type LotterySimulationAnalysis,
  type LotterySyncRun,
  type LotterySyncStatus,
  type SyncRunPage,
} from './api';

export const useLotteryStore = defineStore('lottery', {
  state: () => ({
    rule: null as LotteryRule | null,
    draws: null as DrawPage | null,
    drawCoverage: null as LotteryDrawCoverage | null,
    dataStageReport: null as LotteryDataStageReport | null,
    latestSyncRun: null as LotterySyncRun | null,
    syncStatus: null as LotterySyncStatus | null,
    syncRuns: null as SyncRunPage | null,
    statistics: null as LotteryBasicStatistics | null,
    coOccurrence: null as LotteryCoOccurrenceAnalysis | null,
    decayAnalysis: null as LotteryDecayAnalysis | null,
    omissionStatistics: null as LotteryOmissionStatistics | null,
    randomnessDiagnostics: null as LotteryRandomnessDiagnostics | null,
    randomTicket: null as LotteryRandomTicketAnalysis | null,
    randomTicketOcr: null as LotteryRandomTicketOcrResult | null,
    randomTicketRuns: [] as LotteryRandomTicketRun[],
    samePeriod: null as LotterySamePeriodAnalysis | null,
    recommendations: null as LotteryRecommendationAnalysis | null,
    replayContext: null as LotteryReplayContext | null,
    replayRun: null as LotteryReplayRun | null,
    replayRuns: [] as LotteryReplayRunSummary[],
    sensitivity: null as LotterySensitivityAnalysis | null,
    sensitivityJob: null as LotterySensitivityJob | null,
    simulation: null as LotterySimulationAnalysis | null,
    combinationCoverage: null as LotteryCombinationCoverageAnalysis | null,
    dantuo: null as LotteryDantuoAnalysis | null,
    backtest: null as LotteryBacktestAnalysis | null,
    syncRead: 0,
    latestBackfillJob: null as LotteryBackfillJob | null,
    disclaimer: '',
    loading: false,
    syncing: false,
    error: '',
    syncError: '',
  }),
  getters: {
    hasRunningBackfill: (state): boolean => isBackfillActive(state.latestBackfillJob),
  },
  actions: {
    async loadOverview(): Promise<void> {
      this.loading = true;
      this.error = '';
      try {
        const [rule, draws, coverage, stages, disclaimer] = await Promise.allSettled([
          fetchCurrentRule(), fetchDraws(), fetchDrawCoverage(), fetchDataStageReport(), fetchDisclaimer(),
        ]);
        this.rule = rule.status === 'fulfilled' ? rule.value : null;
        this.draws = draws.status === 'fulfilled' ? draws.value : null;
        this.drawCoverage = coverage.status === 'fulfilled' ? coverage.value : null;
        this.dataStageReport = stages.status === 'fulfilled' ? stages.value : null;
        this.disclaimer = disclaimer.status === 'fulfilled' ? disclaimer.value.disclaimer : '';
        const failed = [
          [rule, '游戏规则'], [draws, '开奖记录'], [coverage, '数据范围'],
          [stages, '分期报告'], [disclaimer, '提示信息'],
        ] as const;
        this.error = failed.filter(([result]) => result.status === 'rejected')
          .map(([, label]) => label).join('、');
        if (this.error) this.error += '读取失败，请刷新重试。';
        await this.loadSyncState();
      } finally {
        this.loading = false;
      }
    },
    async loadDraws(): Promise<void> {
      this.draws = await fetchDraws();
    },
    async loadDrawCoverage(): Promise<void> {
      this.drawCoverage = await fetchDrawCoverage();
    },
    async loadDataStageReport(): Promise<void> {
      this.dataStageReport = await fetchDataStageReport();
    },
    async repairDataStageBindings(): Promise<number> {
      const result = await repairDataStageBindingsRequest();
      this.dataStageReport = result.stage_report;
      return result.repaired_count;
    },
    async loadSyncState(jobId?: number): Promise<void> {
      const read = ++this.syncRead;
      this.syncError = '';
      const [status, runs] = await Promise.allSettled([fetchSyncStatus(jobId), fetchSyncRuns()]);
      if (read !== this.syncRead) return;
      if (jobId !== undefined &&
          (status.status === 'rejected' || status.value.backfill_job?.job_id !== jobId)) {
        throw new Error('无法确认当前回填批次的进度。');
      }
      if (status.status === 'fulfilled') this.latestBackfillJob = status.value.backfill_job ?? null;
      this.syncStatus = status.status === 'fulfilled' ? status.value : null;
      this.syncRuns = runs.status === 'fulfilled' ? runs.value : null;
      this.latestSyncRun = this.syncStatus?.latest_run ?? this.syncRuns?.items[0] ?? null;
      if (status.status === 'rejected' || runs.status === 'rejected') {
        this.syncError = '同步状态或任务记录读取失败，请刷新重试。';
      }
    },
    async loadStatistics(limit = 100, stageCode?: string): Promise<void> {
      this.statistics = await fetchBasicStatistics(limit, stageCode);
    },
    async loadCoOccurrence(
      area: 'front' | 'back' | 'cross' = 'front',
      limit = 500,
      top = 30,
      stageCode?: string,
    ): Promise<void> {
      this.coOccurrence = await fetchCoOccurrenceAnalysis(area, limit, top, stageCode);
    },
    async loadDecayAnalysis(
      limit = 500,
      halfLife = 50,
      top = 10,
      stageCode?: string,
    ): Promise<void> {
      this.decayAnalysis = await fetchDecayAnalysis(limit, halfLife, top, stageCode);
    },
    async loadOmissionStatistics(limit = 100): Promise<void> {
      this.omissionStatistics = await fetchOmissionStatistics(limit);
    },
    async loadRandomnessDiagnostics(limit = 500, stageCode?: string): Promise<void> {
      this.randomnessDiagnostics = await fetchRandomnessDiagnostics(limit, stageCode);
    },
    async loadSamePeriod(issueNo?: string, count = 5): Promise<void> {
      this.samePeriod = await fetchSamePeriodAnalysis(issueNo, count);
    },
    async loadRecommendations(
      issueNo?: string,
      sets = 5,
      samePeriodCount = 10,
      sampleLimit = 200,
      weights?: LotteryRecommendationWeights,
    ): Promise<void> {
      this.recommendations = await fetchRecommendationAnalysis(
        issueNo,
        sets,
        samePeriodCount,
        sampleLimit,
        weights,
      );
    },
    async analyzeRandomTicket(payload: LotteryRandomTicketRequest): Promise<void> {
      this.randomTicket = await analyzeRandomTicketRequest(payload);
      await this.loadRandomTicketRuns();
    },
    async loadRandomTicketRuns(limit = 20): Promise<void> {
      this.randomTicketRuns = await fetchRandomTicketRuns(limit);
    },
    async recognizeRandomTicketImage(file: File): Promise<LotteryRandomTicketOcrResult> {
      this.randomTicketOcr = await recognizeRandomTicketImage(file);
      return this.randomTicketOcr;
    },
    async loadReplayContext(targetIssueNo: string, sampleLimit = 500): Promise<void> {
      this.replayContext = await fetchReplayContext(targetIssueNo, sampleLimit);
    },
    async loadReplayRuns(limit = 20): Promise<void> {
      this.replayRuns = await fetchReplayRuns(limit);
    },
    async loadReplayRun(runId: number): Promise<void> {
      const replayRun = await fetchReplayRun(runId);
      this.replayRun = {
        ...replayRun,
        cutoff_issue_no: replayRun.cutoff_issue_no ?? '--',
        cutoff_draw_date: replayRun.cutoff_draw_date ?? '--',
        sample_size: replayRun.sample_size,
        same_period_count: replayRun.same_period_count,
      } as LotteryReplayRun;
    },
    async runReplay(payload: LotteryReplayRequest): Promise<void> {
      this.replayRun = await runReplayRequest(payload);
      await this.loadReplayRuns();
      const currentRange = this.replayContext?.available_range;
      this.replayContext = {
        target: payload.target_issue_no === this.replayContext?.target.issue_no
          ? this.replayContext.target
          : this.replayRun.target_draw,
        cutoff: null,
        sample_size: this.replayRun.sample_size,
        requested_sample_limit: payload.sample_limit,
        available_range: {
          earliest_issue_no: currentRange?.earliest_issue_no ?? null,
          latest_issue_no: this.replayRun.cutoff_issue_no,
          earliest_draw_date: currentRange?.earliest_draw_date ?? null,
          latest_draw_date: this.replayRun.cutoff_draw_date,
        },
        leakage_check: this.replayRun.leakage_check,
        warnings: this.replayRun.warnings,
        same_period_deviation: this.replayRun.same_period_deviation,
      };
    },
    async analyzeSensitivity(payload: LotterySensitivityRequest): Promise<void> {
      this.sensitivity = await analyzeSensitivityRequest(payload);
    },
    async analyzeSensitivityInBackground(payload: LotterySensitivityRequest): Promise<void> {
      this.sensitivity = null;
      this.sensitivityJob = await startSensitivityAnalysis(payload);
      for (let attempt = 0; attempt < 90; attempt += 1) {
        await new Promise((resolve) => {
          window.setTimeout(resolve, 1000);
        });
        this.sensitivityJob = await fetchSensitivityJob(this.sensitivityJob.job_id);
        if (this.sensitivityJob.status === 'success' && this.sensitivityJob.result) {
          this.sensitivity = this.sensitivityJob.result;
          return;
        }
        if (this.sensitivityJob.status === 'failed') {
          throw new Error(this.sensitivityJob.error_message ?? this.sensitivityJob.message);
        }
      }
      throw new Error('参数敏感度分析仍在后台运行，请稍后刷新状态。');
    },
    async loadSimulation(simulations = 10000, sets = 5, seed?: number): Promise<void> {
      this.simulation = await fetchSimulationAnalysis(simulations, sets, seed);
    },
    async analyzeCombinationCoverage(payload: LotteryCoverageRequest): Promise<void> {
      this.combinationCoverage = await analyzeCombinationCoverageRequest(payload);
    },
    async analyzeDantuo(payload: LotteryDantuoRequest): Promise<void> {
      this.dantuo = await analyzeDantuoRequest(payload);
    },
    async backtestNumbers(payload: LotteryBacktestRequest): Promise<void> {
      this.backtest = await backtestNumbersRequest(payload);
    },
    async backfill(payload: LotteryBackfillRequest): Promise<boolean> {
      if (this.syncing) return false;
      if (this.hasRunningBackfill) return true;
      this.syncing = true;
      this.syncError = '';
      try {
        const job = await startBackfill(payload);
        ++this.syncRead; // A status read started before admission must not replace this batch.
        this.latestBackfillJob = job;
        return true;
      } catch {
        // An admission response may be lost even though the server started the batch.
        await this.loadSyncState();
        if (this.hasRunningBackfill) return true;
        this.syncError = '未能确认回填任务已启动，请检查同步状态后再试。';
        return false;
      } finally {
        this.syncing = false;
      }
    },
    async refreshBackfill(): Promise<boolean> {
      await this.loadSyncState(this.latestBackfillJob?.job_id);
      if (this.hasRunningBackfill) return true;
      await Promise.all([
        this.loadDraws(), this.loadDrawCoverage(), this.loadDataStageReport(),
        this.loadStatistics(), this.loadOmissionStatistics(), this.loadSamePeriod(),
      ]);
      return false;
    },
    async syncNow(): Promise<void> {
      this.syncing = true;
      this.syncError = '';
      try {
        this.latestSyncRun = await triggerDrawSync({
          sync_type: 'manual',
          page: 1,
          page_size: 100,
          force: false,
        });
        await Promise.all([
          this.loadDraws(),
          this.loadDrawCoverage(),
          this.loadDataStageReport(),
          this.loadSyncState(),
          this.loadStatistics(),
          this.loadOmissionStatistics(),
          this.loadSamePeriod(),
        ]);
      } catch (error) {
        this.syncError = error instanceof Error ? error.message : 'Failed to sync lottery draws';
      } finally {
        this.syncing = false;
      }
    },
  },
});
