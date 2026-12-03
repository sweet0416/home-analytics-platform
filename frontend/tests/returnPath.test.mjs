import assert from 'node:assert/strict';
import test from 'node:test';
import { returnPath } from '../src/router/returnPath.ts';

test('a protected deep link retains its query and fragment after sign-in or retry', () => {
  const target = '/lottery/dlt/draws?page=2&name=%E5%A4%A7%E4%B9%90%E9%80%8F#last-draw';
  assert.equal(returnPath(target), target);
  assert.equal(returnPath('/fund/../reports?next=https%3A%2F%2Fexample.org'), '/reports?next=https%3A%2F%2Fexample.org');
});

test('invalid, external and ambiguous destinations fall back to the dashboard', () => {
  for (const value of [
    null, undefined, ['/fund'], '', 'fund', 'https://example.org/',
    '//example.org/', '/\\example.org/', '/a/..//example.org/', '/%2e//example.org/',
    '/\n/example.org/', 'javascript:alert(1)',
  ]) {
    assert.equal(returnPath(value), '/', String(value));
  }
});

test('session and login destinations cannot loop back to themselves', () => {
  for (const path of ['/login?redirect=/fund', '/LOGIN/#anchor', '/private/../login', '/session-unavailable?redirect=/']) {
    assert.equal(returnPath(path), '/', path);
  }
});
