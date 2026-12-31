import { test } from 'node:test';
import assert from 'node:assert/strict';
import { effectScope, ref } from 'vue';
import { manualPositionCost, positionCost, reconcilePositionNav, useFundLookup } from '../src/plugins/fund/fundForm.ts';

const draft = code => ({ fund_code: code, fund_type: 'ETF' });

function harness(t) {
  const form = ref(draft('000001'));
  const received = [], warnings = [], requests = [];
  const scope = effectScope();
  t.after(() => scope.stop());
  const lookup = scope.run(() => useFundLookup(
    form,
    query => new Promise((resolve, reject) => requests.push({ query, resolve, reject })),
    result => received.push(result.fund_code),
    message => warnings.push(message),
  ));
  return { ...lookup, scope, form, requests, received, warnings };
}

test('switching holdings ignores the old response and preserves the newer loading indicator', async t => {
  const { lookup, pending, form, requests, received, warnings } = harness(t);
  const old = lookup();
  await lookup();
  assert.equal(requests.length, 1);
  form.value = draft('000002');
  assert.equal(pending.value, false);
  const current = lookup();
  requests[0].resolve(draft('000001'));
  await old;
  assert.equal(pending.value, true);
  assert.deepEqual(received, []);
  requests[1].resolve(draft('000002'));
  await current;
  assert.equal(pending.value, false);
  assert.deepEqual(received, ['000002']);
  assert.deepEqual(warnings, []);
});

test('reopening the same draft, cancel, code edits and leaving the page invalidate lookups', async t => {
  const { lookup, form, requests, received, warnings, scope } = harness(t);
  const old = lookup();
  form.value = draft('000001');
  const reopened = lookup();
  form.value.fund_code = '000002';
  form.value.fund_code = '000001';
  const edited = lookup();
  form.value = draft('');
  form.value = draft('000001');
  const newest = lookup();
  requests[3].resolve(draft('000001'));
  await newest;
  requests[0].resolve(draft('000001'));
  requests[1].reject(new Error('stale'));
  requests[2].resolve(draft('000001'));
  await Promise.all([old, reopened, edited]);
  const disposed = lookup();
  scope.stop();
  requests[4].resolve(draft('000001'));
  await disposed;
  assert.deepEqual(received, ['000001']);
  assert.deepEqual(warnings, []);
});

test('reject a mismatched fund code and allow a retry', async t => {
  const { lookup, pending, requests, received, warnings } = harness(t);
  const invalid = lookup();
  requests[0].resolve(draft('000002'));
  await invalid;
  assert.equal(warnings.length, 1);
  assert.deepEqual(received, []);
  assert.equal(pending.value, false);
  const retry = lookup();
  requests[1].resolve(draft('000001'));
  await retry;
  assert.deepEqual(received, ['000001']);
});

test('reopen an inferred automatic total as null and preserve manual fees down to a cent', () => {
  const original = { shares: '10000.0000', cost_price: '1.0000', total_cost: '10000.00' };
  assert.equal(manualPositionCost(original), null);
  assert.equal(positionCost(20000, 1), 20000);
  assert.equal(positionCost(20000, 1.0001), 20002);
  assert.equal(manualPositionCost({ ...original, total_cost: '10000.01' }), 10000.01);
  assert.equal(manualPositionCost({ ...original, total_cost: '9999.99' }), 9999.99);
});

test('preview follows decimal half-even cent rounding used by the server', () => {
  assert.equal(positionCost(1, 1.005), 1);
  assert.equal(positionCost(1, 1.015), 1.02);
  assert.equal(positionCost(12.3456, 1.2345), 15.24);
  assert.equal(positionCost(0, 2), null);
});

const position = current_nav => ({ id: 7, fund_code: '000001', current_nav });

test('unchanged edit follows a corrected, removed or newly available quote', () => {
  assert.deepEqual(reconcilePositionNav(position(1.5), position('1.5000'), position('1.2000')),
    { value: 1.2, conflict: false });
  assert.deepEqual(reconcilePositionNav(position(1.2), position('1.2000'), position(null)),
    { value: null, conflict: false });
  assert.deepEqual(reconcilePositionNav(position(null), position(null), position('1.2000')),
    { value: 1.2, conflict: false });
});

test('manual draft NAV conflicts only if the same holding changed to a different value', () => {
  const before = position('1.2000');
  const next = position('1.3000');
  const edited = position(1.4);
  assert.deepEqual(reconcilePositionNav(edited, before, next), { value: 1.3, conflict: true });
  assert.deepEqual(reconcilePositionNav(position(null), before, next), { value: 1.3, conflict: true });
  assert.equal(edited.current_nav, 1.4);
  assert.equal(reconcilePositionNav(position(1.3), before, next), undefined);
  assert.equal(reconcilePositionNav(edited, before, before), undefined);
  assert.equal(reconcilePositionNav(edited, before, { ...next, id: 8 }), undefined);
  assert.equal(reconcilePositionNav({ ...edited, fund_code: '000002' }, before, next), undefined);
  assert.equal(reconcilePositionNav(edited, before, undefined), undefined);
});
