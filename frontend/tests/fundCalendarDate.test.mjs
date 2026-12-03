import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import test from 'node:test';

const moduleUrl = new URL('../src/plugins/fund/calendarDate.ts', import.meta.url).href;
for (const [timezone, instant, expected] of [
  ['Asia/Shanghai', '2026-12-02T16:01:00Z', '2026-12-03'],
  ['America/New_York', '2026-12-03T03:00:00Z', '2026-12-02'],
]) {
  test(`fund entry date follows the local calendar in ${timezone}`, () => {
    const result = spawnSync(process.execPath, ['--experimental-strip-types', '--input-type=module', '-e',
      `import { localCalendarDate } from ${JSON.stringify(moduleUrl)};
       console.log(localCalendarDate(new Date(${JSON.stringify(instant)})));`,
    ], { env: { ...process.env, TZ: timezone }, encoding: 'utf8' });
    assert.equal(result.status, 0, result.stderr);
    assert.equal(result.stdout.trim(), expected);
  });
}
