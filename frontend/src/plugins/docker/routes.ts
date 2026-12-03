import type { RouteRecordRaw } from 'vue-router';

export const dockerRoutes: RouteRecordRaw[] = [
  {
    path: 'docker',
    name: 'docker',
    component: () => import('./views/DockerView.vue'),
  },
];
