import type { RouteRecordRaw } from 'vue-router';

export const lotteryRoutes: RouteRecordRaw[] = [
  {
    path: 'lottery/dlt',
    name: 'lottery-dlt-overview',
    component: () => import('./views/LotteryOverview.vue'),
  },
  {
    path: 'lottery/dlt/draws',
    name: 'lottery-dlt-draws',
    component: () => import('./views/DrawHistory.vue'),
  },
  {
    path: 'lottery/dlt/statistics',
    name: 'lottery-dlt-statistics',
    component: () => import('./views/StatisticsView.vue'),
  },
  {
    path: 'lottery/dlt/omissions',
    name: 'lottery-dlt-omissions',
    component: () => import('./views/OmissionView.vue'),
  },
  {
    path: 'lottery/dlt/heatmap',
    name: 'lottery-dlt-heatmap',
    component: () => import('./views/HeatmapView.vue'),
  },
  {
    path: 'lottery/dlt/same-period',
    name: 'lottery-dlt-same-period',
    component: () => import('./views/SamePeriodView.vue'),
  },
  {
    path: 'lottery/dlt/co-occurrence',
    name: 'lottery-dlt-co-occurrence',
    component: () => import('./views/CoOccurrenceView.vue'),
  },
  {
    path: 'lottery/dlt/decay',
    name: 'lottery-dlt-decay',
    component: () => import('./views/DecayAnalysisView.vue'),
  },
  {
    path: 'lottery/dlt/recommendations',
    name: 'lottery-dlt-recommendations',
    component: () => import('./views/RecommendationView.vue'),
  },
  {
    path: 'lottery/dlt/random-ticket',
    name: 'lottery-dlt-random-ticket',
    component: () => import('./views/RandomTicketView.vue'),
  },
  {
    path: 'lottery/dlt/simulation',
    name: 'lottery-dlt-simulation',
    component: () => import('./views/SimulationView.vue'),
  },
  {
    path: 'lottery/dlt/coverage',
    name: 'lottery-dlt-coverage',
    component: () => import('./views/CombinationCoverageView.vue'),
  },
  {
    path: 'lottery/dlt/dantuo',
    name: 'lottery-dlt-dantuo',
    component: () => import('./views/DantuoView.vue'),
  },
  {
    path: 'lottery/dlt/backtest',
    name: 'lottery-dlt-backtest',
    component: () => import('./views/BacktestView.vue'),
  },
  {
    path: 'lottery/dlt/replay',
    name: 'lottery-dlt-replay',
    component: () => import('./views/ReplayView.vue'),
  },
  {
    path: 'lottery/dlt/sensitivity',
    name: 'lottery-dlt-sensitivity',
    component: () => import('./views/SensitivityView.vue'),
  },
  {
    path: 'lottery/dlt/randomness',
    name: 'lottery-dlt-randomness',
    component: () => import('./views/RandomnessView.vue'),
  },
  {
    path: 'lottery/dlt/data-health',
    name: 'lottery-dlt-data-health',
    component: () => import('./views/DataHealthView.vue'),
  },
];
