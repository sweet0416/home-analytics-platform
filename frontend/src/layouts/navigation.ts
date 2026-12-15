import { Box, Coin, DataAnalysis, Document, House, MagicStick, Monitor, Operation, Setting, TrendCharts } from '@element-plus/icons-vue';

export const sections = [
  { title: '工作台', items: [
    { path: '/', label: '家庭总览', icon: House },
    { path: '/lottery/dlt', label: '大乐透', icon: DataAnalysis },
    { path: '/fund', label: '基金分析', icon: Coin },
    { path: '/reports', label: '基金日报', icon: Document },
  ] },
  { title: '主机监控', items: [
    { path: '/docker', label: 'Docker', icon: Box },
    { path: '/pve', label: 'Proxmox VE', icon: Monitor },
  ] },
  { title: '预留模块', planned: true, items: [
    { path: '/stocks', label: '股票', icon: TrendCharts },
    { path: '/ai-lab', label: 'AI 实验室', icon: MagicStick },
    { path: '/automation', label: '自动化', icon: Operation },
  ] },
  { title: '管理', items: [{ path: '/settings', label: '系统设置', icon: Setting }] },
];

export function isSection(path: string, current: string) {
  return path === current || (path !== '/' && current.startsWith(path + '/'));
}
