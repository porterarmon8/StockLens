export async function request(path, method = 'GET', data) {
  const token = sessionStorage.getItem('token');

  const response = await fetch('/api' + path, {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {})
    },
    body: data === undefined ? undefined : JSON.stringify(data)
  });

  if (response.status === 204) return;

  const result = await response.json();

  if (!response.ok) {
    const error = new Error(
      result.message ||
      (typeof result.detail === 'string' ? result.detail : 'Request failed.')
    );

    error.status = response.status;
    error.code = result.code;
    throw error;
  }

  return result;
}


export function metricLabel(metric, kind) {
  if (metric.value === null) {
    return {
      nonannual_gap: 'Annual statements are not consecutive',
      nonpositive_base: 'Prior net income ≤ 0',
      nonpositive_input: 'Requires positive P/E and growth'
    }[metric.status] || 'Data unavailable';
  }

  if (kind === 'peg') {
    if (metric.value < 1) return 'Growth exceeds P/E';
    if (metric.value > 1) return 'P/E exceeds growth';
    return 'P/E equals growth';
  }

  if (metric.status === 'nonpositive') return 'Zero or negative';

  return kind === 'growth'
    ? 'Annual net income'
    : 'Trailing 12 months';
}