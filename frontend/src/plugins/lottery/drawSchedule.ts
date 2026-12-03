// National Sports Lottery Center schedule, effective issue 23001.
// https://m.lottery.gov.cn/xxgk/tzggz/20221220/10027143.html
export const drawScheduleLabel = '北京时间周一、三、六 21:25，休市除外';

export function calculateNextDltDraw(current: Date): Date {
  // 21:25 in Beijing is 13:25 UTC on the same calendar day.
  const candidate = new Date(current);
  candidate.setUTCHours(13, 25, 0, 0);
  if (candidate <= current) candidate.setUTCDate(candidate.getUTCDate() + 1);
  while (![1, 3, 6].includes(candidate.getUTCDay())) {
    candidate.setUTCDate(candidate.getUTCDate() + 1);
  }
  return candidate;
}

export function formatDrawTime(date: Date): string {
  return date.toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai', hour12: false });
}

export function formatCountdown(milliseconds: number): string {
  const totalSeconds = Math.max(0, Math.floor(milliseconds / 1000));
  const days = Math.floor(totalSeconds / 86400);
  const hours = Math.floor((totalSeconds % 86400) / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;
  const clock = [hours, minutes, seconds].map((item) => String(item).padStart(2, '0')).join(':');
  return days > 0 ? `${days}天 ${clock}` : clock;
}
