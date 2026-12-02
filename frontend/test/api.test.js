import assert from 'node:assert/strict';
import { test } from 'node:test';
import { metricLabel, request } from '../src/api.js';

test('historical PEG labels cover each comparison', () => {
  assert.equal(metricLabel({ value: 0.8, status: 'ok' }, 'peg'), 'Growth exceeds P/E');
  assert.equal(metricLabel({ value: 1, status: 'ok' }, 'peg'), 'P/E equals growth');
  assert.equal(metricLabel({ value: 1.2, status: 'ok' }, 'peg'), 'P/E exceeds growth');
});

test('metric labels explain missing and nonpositive inputs', () => {
  assert.equal(metricLabel({ value: null, status: 'missing' }, 'growth'), 'Data unavailable');
  assert.equal(metricLabel({ value: null, status: 'nonpositive_base' }, 'growth'), 'Prior net income ≤ 0');
  assert.equal(metricLabel({ value: -1, status: 'nonpositive' }, 'pe'), 'Zero or negative');
});

test('API client preserves the error code used to show the invalid ticker modal', async t => {
  t.mock.method(globalThis, 'fetch', async () => Response.json(
    { code: 'invalid_ticker', message: 'Unknown ticker' }, { status: 404 },
  ));
  await assert.rejects(request('/stocks/UNKNOWN'), { code: 'invalid_ticker', message: 'Unknown ticker' });
});

test('API client handles a successful empty DELETE response', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () => new Response(null, { status: 204 }));
  assert.equal(await request('/favorites/MSFT', 'DELETE'), undefined);
  assert.deepEqual(fetch.mock.calls[0].arguments, ['/api/favorites/MSFT', { method: 'DELETE' }]);
});
