export async function request(path, method = 'GET') {
  const response = await fetch('/api' + path, { method });
  if (response.status === 204) return;
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const error = new Error(body.message || 'The request failed. Try again.');
    error.code = body.code;
    throw error;
  }
  return response.json();
}

export function metricLabel(metric, kind) {
  if (metric.value === null) {
    return {
      nonannual_gap: 'Annual statements are not consecutive',
      nonpositive_base: 'Prior net income ≤ 0',
      nonpositive_input: 'Requires positive P/E and growth',
    }[metric.status] || 'Data unavailable';
  }
  if (kind === 'peg') {
    if (metric.value < 1) return 'Growth exceeds P/E';
    if (metric.value > 1) return 'P/E exceeds growth';
    return 'P/E equals growth';
  }
  if (metric.status === 'nonpositive') return 'Zero or negative';
  return kind === 'growth' ? 'Annual net income' : 'Trailing 12 months';
}
