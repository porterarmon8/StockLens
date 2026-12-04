import React, { useEffect, useRef } from 'react';
import { metricLabel } from './api.js';

const number = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 });

export function Metric({ metric, kind }) {
  const tone = metric.status !== 'ok' ? 'muted' :
    kind === 'peg' && metric.value > 1 ? 'caution' :
    kind === 'peg' && metric.value === 1 ? 'muted' : 'positive';
  const suffix = kind === 'growth' ? '%' : kind === 'pe' ? '×' : '';
  return <div className="metric">
    <strong className={tone}>{metric.value === null ? '—' : number.format(metric.value) + suffix}</strong>
    <small>{metricLabel(metric, kind)}</small>
  </div>;
}

export function InvalidDialog({ message, close }) {
  const dialog = useRef(null);
  useEffect(() => {
    if (message) dialog.current.showModal();
  }, [message]);

  return <dialog ref={dialog} onClose={close} aria-labelledby="invalid-title">
    <h2 id="invalid-title">Ticker not found</h2>
    <p>{message}</p>
    <form method="dialog"><button autoFocus>Try again</button></form>
  </dialog>;
}
