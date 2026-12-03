import assert from 'node:assert/strict';
import test from 'node:test';
import { isSessionRejection } from '../src/api/sessionRejection.ts';

test('only HAP session expiry triggers the global login redirect', async () => {
  assert.equal(await isSessionRejection(401, { code: 'UNAUTHORIZED' }), true);
  assert.equal(await isSessionRejection(403, { code: 'UNAUTHORIZED' }), false);
  assert.equal(await isSessionRejection(401, { code: 'FUND_TTSKILL_UNAUTHORIZED' }), false);
  assert.equal(await isSessionRejection(401, undefined), false);
});

test('download responses preserve the same distinction when Axios supplies a blob', async () => {
  const json = (text) => new Blob([text], { type: 'application/json' });
  assert.equal(await isSessionRejection(401, json('{"code":"UNAUTHORIZED"}')), true);
  assert.equal(await isSessionRejection(401, json('{"code":"FUND_TTSKILL_UNAUTHORIZED"}')), false);
  assert.equal(await isSessionRejection(401, json('invalid')), false);
});
