import type { RouteRecordRaw } from 'vue-router';

export const fundRoutes: RouteRecordRaw[] = [
  {
    path: 'fund',
    name: 'fund-overview',
    component: () => import('./views/FundOverview.vue'),
  },
];
