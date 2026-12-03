import assert from 'node:assert/strict';
import test from 'node:test';
import { calculateNextDltDraw, formatDrawTime } from '../src/plugins/lottery/drawSchedule.ts';

test('Wednesday 21:10 Beijing still counts down to the same evening at 21:25', () => {
  const now = new Date('2026-12-02T21:10:00+08:00');
  const next = calculateNextDltDraw(now);
  assert.equal(next.toISOString(), '2026-12-02T13:25:00.000Z');
  assert.equal(next.getTime() - now.getTime(), 15 * 60_000);
  assert.match(formatDrawTime(next), /21:25/);
});

test('exact draw boundaries advance to the next scheduled weekday', () => {
  for (const [start, expected] of [
    ['2026-12-02', '2026-12-05'], // Wednesday → Saturday
    ['2026-12-05', '2026-12-07'], // Saturday → Monday
    ['2026-12-07', '2026-12-09'], // Monday → Wednesday
  ]) {
    assert.equal(calculateNextDltDraw(new Date(start + 'T13:25:00Z')).toISOString(), expected + 'T13:25:00.000Z');
  }
});
