import type { RouteRecordRaw } from 'vue-router';

export const pveRoutes: RouteRecordRaw[] = [
  {
    path: 'pve',
    name: 'pve',
    component: () => import('./views/PveView.vue'),
  },
];
