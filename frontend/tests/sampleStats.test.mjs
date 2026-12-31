import assert from 'node:assert/strict';
import test from 'node:test';
import { sampleStats } from '../src/plugins/docker/sampleStats.ts';

const ids = Array.from({length: 25}, (_, i) => String(i));
test('sample all running containers in bounded batches', async () => {
  const calls = [], progress = [];
  const { stats, failed } = await sampleStats(ids, 6, async batch => {
    calls.push(batch);
    return {data: batch.map(id => ({id}))};
  }, n => progress.push(n));
  assert.deepEqual(calls.flat(), ids);
  assert.deepEqual(progress, [6, 12, 18, 24, 25]);
  assert.equal(stats.size, 25);
  assert.equal(failed, false);
});
test('retain other samples after failed and incomplete batches', async () => {
  const { stats, failed } = await sampleStats(ids.slice(0,5), 2, async batch => {
    if (batch[0] === '2') throw new Error('timeout');
    return {data: [{id: batch[0]}, {id: 'unrelated'}]};
  }, () => {});
  assert.deepEqual([...stats.keys()], ['0', '4']);
  assert.equal(failed, true);
});
