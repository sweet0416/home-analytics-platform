import assert from 'node:assert/strict';
import { test } from 'node:test';
import { effectScope } from 'vue';
import { useBackfillPolling } from '../src/plugins/lottery/useBackfillPolling.ts';

test('a failed progress read unlocks the controls and a retry cannot overlap', async () => {
  let reads = 0;
  let failures = 0;
  let rejectRead;
  let resolveRead;
  const scope = effectScope();
  const previousWindow = globalThis.window;
  globalThis.window = {
    setTimeout: () => assert.fail('Failed or disposed pages must not schedule a timer'),
    clearTimeout() {},
  };
  try {
    const { start, polling } = scope.run(() => useBackfillPolling(() => {
      reads++;
      return new Promise((resolve, reject) => { resolveRead = resolve; rejectRead = reject; });
    }, () => failures++));
    start();
    start();
    assert.equal(reads, 1);
    assert.equal(polling.value, true);
    rejectRead(new Error('offline'));
    await Promise.resolve();
    assert.equal(failures, 1);
    assert.equal(polling.value, false);
    start();
    assert.equal(reads, 2);
    scope.stop();
    resolveRead(true);
    await Promise.resolve();
    start();
    assert.equal(reads, 2);
    assert.equal(polling.value, false);
  } finally {
    scope.stop();
    if (previousWindow === undefined) delete globalThis.window;
    else globalThis.window = previousWindow;
  }
});
