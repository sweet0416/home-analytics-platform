// Run against a local build. Every API response (including the delayed POST) is synthetic.
const assert = require('node:assert/strict');
const { setTimeout: wait } = require('node:timers/promises');

const port = Number(process.env.HAP_MEMLAB_PORT || 4387);
assert.ok(Number.isInteger(port) && port > 0 && port < 65536);
const origin = 'http://127.0.0.1:' + port;
const baseline = '/lottery/dlt/draws';
const target = process.env.HAP_MEMLAB_PAGE === 'data-health' ? '/lottery/dlt/data-health' : '/lottery/dlt';
let delayed;
let running = false;
let statusReads = 0;

async function beforeInitialPageLoad(page) {
  await page.setRequestInterception(true);
  page.on('request', async request => {
    const url = new URL(request.url());
    if (url.protocol === 'data:') return request.continue();
    if (url.origin !== origin) return request.abort();
    if (!url.pathname.startsWith('/api/')) {
      return request.method() === 'GET' ? request.continue() : request.abort();
    }
    const respond = data => request.respond({
      status: 200, contentType: 'application/json',
      body: JSON.stringify({ success: true, code: 'OK', data }),
    });
    if (url.pathname.endsWith('/sync/backfill/start') && request.method() === 'POST') {
      delayed = () => respond({ status: 'queued', message: 'fixture', start_page: 1, page_count: 2 });
      return;
    }
    if (request.method() !== 'GET') return request.abort();
    if (url.pathname.endsWith('/auth/me')) return respond({ csrf_token: 'fixture' });
    if (url.pathname.endsWith('/disclaimer')) return respond({ disclaimer: 'fixture' });
    if (url.pathname.endsWith('/sync/status')) {
      if (running) statusReads++;
      return respond({ enabled: true, running: true, cron: "0 22 * * *", timezone: "Asia/Shanghai", latest_run: null });
    }
    if (url.pathname.endsWith('/sync/runs') || url.pathname.endsWith('/draws')) {
      const items = running && url.pathname.endsWith('/sync/runs')
        ? [{ run_id: 1, sync_type: 'backfill', status: 'running', details: [] }] : [];
      return respond({ items, pagination: { total: items.length, page: 1, page_size: 20 } });
    }
    return respond(null);
  });
}

async function action(page) {
  delayed = undefined;
  running = false;
  statusReads = 0;
  await page.click('.dlt-module-nav a[href="' + target + '"]');
  const button = '.backfill-controls button.el-button--primary';
  await page.waitForSelector(button);
}

async function waitForRequest() {
  for (let i = 0; i < 100 && !delayed; i++) await wait(50);
  return Boolean(delayed);
}

async function back(page) {
  await page.click('.backfill-controls button.el-button--primary');
  assert.ok(await waitForRequest(), 'Expected a held backfill request');
  await Promise.all([
    page.waitForResponse(response => new URL(response.url()).pathname.endsWith('/sync/runs')),
    page.click('.dlt-module-nav a[href="' + baseline + '"]'),
  ]);
  await page.waitForFunction(path => location.pathname === path, {}, baseline);
  const syncButton = '.history-actions button.el-button--primary';
  assert.equal(await page.$eval(syncButton, button => button.classList.contains('is-loading')), true,
    'Navigating must not clear an outstanding submission');
  running = true;
  await delayed();
  delayed = undefined;
  for (let i = 0; i < 100 && !statusReads; i++) await wait(50);
  // The store refreshes once after acknowledgement. An unmounted page must never poll again.
  await wait(3300);
  assert.equal(statusReads, 1, 'The previous page is still polling after navigation');
  running = false;
  assert.equal(await page.$eval(syncButton, button => button.classList.contains('is-loading')), false,
    'A running scheduler must not keep the sync button busy');
}

module.exports = { url: () => origin + baseline, beforeInitialPageLoad, action, back };
