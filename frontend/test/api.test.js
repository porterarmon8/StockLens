import assert from 'node:assert/strict';
import { test } from 'node:test';
import { metricLabel, request } from '../src/api.js';

// Simulate browser session storage
const storage = new Map();

globalThis.sessionStorage = {
  getItem: key => storage.get(key) ?? null,
  setItem: (key, value) => storage.set(key, value),
  removeItem: key => storage.delete(key)
};


// Test PEG calculations
test('PEG labels', () => {
  assert.equal(
    metricLabel({ value: 0.8, status: 'ok' }, 'peg'),
    'Growth exceeds P/E'
  );

  assert.equal(
    metricLabel({ value: 1, status: 'ok' }, 'peg'),
    'P/E equals growth'
  );

  assert.equal(
    metricLabel({ value: 1.2, status: 'ok' }, 'peg'),
    'P/E exceeds growth'
  );
});


// Test missing financial data
test('Missing data', () => {
  assert.equal(
    metricLabel({ value: null, status: 'missing' }, 'growth'),
    'Data unavailable'
  );
});


// Test invalid ticker
test('Invalid ticker', async t => {
  t.mock.method(globalThis, 'fetch', async () =>
    Response.json(
      { code: 'invalid_ticker', message: 'Unknown ticker' },
      { status: 404 }
    )
  );

  await assert.rejects(request('/stocks/UNKNOWN'), {
    code: 'invalid_ticker',
    message: 'Unknown ticker'
  });
});


// Test guest access
test('Guest request', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () =>
    Response.json({ ticker: 'AAPL' })
  );

  const result = await request('/stocks/AAPL');

  assert.equal(result.ticker, 'AAPL');
  assert.equal(
    fetch.mock.calls[0].arguments[1].headers.Authorization,
    undefined
  );
});


// Test authenticated requests
test('Authenticated request', async t => {
  sessionStorage.setItem('token', 'test-token');

  const fetch = t.mock.method(globalThis, 'fetch', async () =>
    Response.json([])
  );

  try {
    await request('/favorites');

    assert.equal(
      fetch.mock.calls[0].arguments[1].headers.Authorization,
      'Bearer test-token'
    );
  } finally {
    sessionStorage.removeItem('token');
  }
});


// Test removing a favorite
test('Delete favorite', async t => {
  t.mock.method(globalThis, 'fetch', async () =>
    new Response(null, { status: 204 })
  );

  assert.equal(
    await request('/favorites/MSFT', 'DELETE'),
    undefined
  );
});


// Test login request
test('Login request', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () =>
    Response.json({ username: 'student1', token: 'test-token' })
  );

  const result = await request('/login', 'POST', {
    username: 'student1',
    password: 'TestPass123'
  });

  assert.equal(result.token, 'test-token');
  assert.equal(fetch.mock.calls[0].arguments[1].method, 'POST');
});