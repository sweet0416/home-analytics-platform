import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router';
import { isAxiosError } from 'axios';

import MainLayout from '@/layouts/MainLayout.vue';
import LoginView from '@/views/LoginView.vue';
import RouteStatusView from '@/views/RouteStatusView.vue';
import { getApiData, setCsrfToken } from '@/api/client';
import { dockerRoutes } from '@/plugins/docker/routes';
import { fundRoutes } from '@/plugins/fund/routes';
import { lotteryRoutes } from '@/plugins/lottery/routes';
import { pveRoutes } from '@/plugins/pve/routes';
import { returnPath } from './returnPath';

const routes: RouteRecordRaw[] = [
  { path: '/session-unavailable', name: 'session-unavailable', component: RouteStatusView },
  {
    path: '/login',
    name: 'login',
    component: LoginView,
  },
  {
    path: '/',
    component: MainLayout,
    children: [
      {
        path: '',
        name: 'dashboard',
        component: () => import('@/views/DashboardView.vue'),
      },
      ...lotteryRoutes,
      ...fundRoutes,
      ...pveRoutes,
      ...dockerRoutes,
      {
        path: 'stocks',
        name: 'stocks-placeholder',
        component: () => import('@/views/PlaceholderView.vue'),
        meta: { title: 'Stocks', subtitle: '股票行情、持仓与走势图模块' },
      },
      {
        path: 'pve-legacy',
        redirect: '/pve',
      },
      {
        path: 'ai-lab',
        name: 'ai-lab-placeholder',
        component: () => import('@/views/PlaceholderView.vue'),
        meta: { title: 'AI Lab', subtitle: '本地 AI 实验与自动化能力模块' },
      },
      {
        path: 'automation',
        name: 'automation-placeholder',
        component: () => import('@/views/PlaceholderView.vue'),
        meta: { title: 'Automation', subtitle: '自动更新、日报、备份与定时任务模块' },
      },
      {
        path: 'reports',
        name: 'reports',
        component: () => import('@/views/ReportsView.vue'),
      },
      {
        path: 'settings',
        name: 'settings',
        component: () => import('@/views/SettingsView.vue'),
      },
      { path: ':pathMatch(.*)*', name: 'not-found', component: RouteStatusView },
    ],
  },
];

export const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) return savedPosition;
    if (to.hash) {
      const el = document.getElementById(to.hash.slice(1));
      if (el) return { el };
    }
    if (to.path !== from.path) return { top: 0 };
  },
});

router.beforeEach(async (to) => {
  if (to.name === 'session-unavailable' || (to.name === 'login' && to.redirectedFrom)) return true;
  try {
    const session = await getApiData<{ csrf_token: string }>('/auth/me');
    setCsrfToken(session.csrf_token);
    return to.name === 'login' ? returnPath(to.query.redirect) : true;
  } catch (error) {
    const expired = isAxiosError(error) && error.response?.status === 401;
    if (expired) setCsrfToken('');
    if (to.name === 'login') return true;
    return { name: expired ? 'login' : 'session-unavailable', query: { redirect: to.fullPath } };
  }
});
