import { onScopeDispose, ref, watch, type Ref } from 'vue';
import type { FundLatestNav, FundNavSyncLatestRequest, FundPosition } from './api';

// The API accepts four decimal places per factor, then rounds half to even in cents.
export function positionCost(shares: number, price: number): number | null {
  if (!(shares > 0 && price > 0) || !Number.isFinite(shares * price)) return null;
  const units = (value: number) => BigInt(Math.round(value * 10_000));
  const product = units(shares) * units(price);
  const divisor = BigInt(1_000_000);
  const cents = product / divisor;
  const remainder = product % divisor;
  const roundUp = remainder > BigInt(500_000)
    || (remainder === BigInt(500_000) && cents % BigInt(2) !== BigInt(0));
  return (Number(cents) + Number(roundUp)) / 100;
}

// Older positions have no cost-source flag. Preserve any difference, including fees.
export function manualPositionCost(position: Pick<FundPosition, 'shares' | 'cost_price' | 'total_cost'>) {
  const total = Number(position.total_cost);
  return total === positionCost(Number(position.shares), Number(position.cost_price)) ? null : total;
}

type PositionNav = Pick<FundPosition, 'id' | 'fund_code' | 'current_nav'>;

export function reconcilePositionNav(
  draft: { fund_code: string; current_nav?: number | null },
  previous?: PositionNav,
  next?: PositionNav,
) {
  if (!previous || !next || previous.id !== next.id || previous.fund_code !== next.fund_code
    || draft.fund_code.trim() !== next.fund_code) return;
  const before = previous.current_nav === null ? null : Number(previous.current_nav);
  const after = next.current_nav === null ? null : Number(next.current_nav);
  const edited = draft.current_nav ?? null;
  if (before === after || edited === after) return;
  return { value: after, conflict: edited !== before };
}

export function useFundLookup(
  form: Readonly<Ref<FundNavSyncLatestRequest>>,
  request: (query: FundNavSyncLatestRequest) => Promise<FundLatestNav>,
  apply: (result: FundLatestNav) => void,
  notify: (message: string) => void,
) {
  const pending = ref(false);
  let revision = 0;
  function invalidate() {
    revision++;
    pending.value = false;
  }

  // Every edit/reset replaces the draft, even when reopening the same fund.
  watch([form, () => form.value.fund_code, () => form.value.fund_type], invalidate, { flush: 'sync' });
  onScopeDispose(invalidate);

  async function lookup() {
    const code = form.value.fund_code.trim();
    if (!code) return notify('请先填写基金代码');
    if (pending.value) return;
    const current = ++revision;
    pending.value = true;
    try {
      const result = await request({ fund_code: code, fund_type: form.value.fund_type || 'unknown' });
      if (revision !== current) return;
      if (result.fund_code.trim() !== code) return notify('查询结果与基金代码不符，未填入表单');
      apply(result);
    } catch (error) {
      if (revision === current) notify(error instanceof Error ? error.message : '查询基金信息失败');
    } finally {
      if (revision === current) pending.value = false;
    }
  }
  return { pending, lookup };
}
