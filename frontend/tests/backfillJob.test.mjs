import assert from 'node:assert/strict';
import { test } from 'node:test';
import { effectScope } from 'vue';
import { useBackfillPolling } from '../src/plugins/lottery/useBackfillPolling.ts';
import { backfillProgress, isBackfillActive } from '../src/plugins/lottery/backfillProgress.ts';

const job = {
  job_id: 42, page_count: 3, executed_pages: 0, inserted_count: 0, updated_count: 0,
  skipped_count: 0, message: '已排队', status: 'queued',
};

test('batch progress remains active between pages regardless of previous page success', async () => {
  const previousWindow = globalThis.window;
  let nextTick;
  globalThis.window = {
    setTimeout(callback, delay) {
      assert.equal(delay, 3000);
      nextTick = callback;
      return 1;
    },
    clearTimeout() {},
  };
  const statuses = ['queued', 'running', 'running', 'partial_success'];
  const scope = effectScope();
  try {
    const { start, polling } = scope.run(() => useBackfillPolling(
      async () => isBackfillActive({ ...job, status: statuses.shift() }),
      () => assert.fail('unexpected polling failure'),
    ));
    start();
    await Promise.resolve();
    while (statuses.length) {
      assert.equal(polling.value, true);
      const tick = nextTick;
      nextTick = null;
      await tick();
    }
    assert.equal(polling.value, false);
    assert.equal(nextTick, null);
    assert.equal(isBackfillActive({ ...job, status: 'success' }), false);
    assert.equal(isBackfillActive({ ...job, status: 'failed' }), false);
    assert.equal(isBackfillActive(null), false);
  } finally {
    scope.stop();
    if (previousWindow === undefined) delete globalThis.window;
    else globalThis.window = previousWindow;
  }
});

test('display uses batch totals and a terminal message instead of an old queue receipt', () => {
  assert.equal(backfillProgress(null), null);
  assert.equal(backfillProgress(job).label, '已排队');
  const result = backfillProgress({
    ...job, status: 'partial_success', message: '第 3 页未提交', executed_pages: 2,
    inserted_count: 4, updated_count: 1,
  });
  assert.match(result.detail, /#42 .*2\/3 页 .*新增 4 \/ 更新 1/);
  assert.equal(result.label, '部分成功');
  assert.equal(result.message, '第 3 页未提交');
});
