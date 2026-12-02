import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { metricLabel, request } from './api.js';
import './style.css';

const number = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 });

function Metric({ metric, kind }) {
  const tone = metric.status !== 'ok' ? 'muted' :
    kind === 'peg' && metric.value > 1 ? 'caution' :
    kind === 'peg' && metric.value === 1 ? 'muted' : 'positive';
  const suffix = kind === 'growth' ? '%' : kind === 'pe' ? '×' : '';
  return <div className="metric">
    <strong className={tone}>{metric.value === null ? '—' : number.format(metric.value) + suffix}</strong>
    <small>{metricLabel(metric, kind)}</small>
  </div>;
}

function InvalidDialog({ message, close }) {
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

function App() {
  const [ticker, setTicker] = useState('');
  const [stock, setStock] = useState(null);
  const [invalid, setInvalid] = useState('');
  const [searchError, setSearchError] = useState('');
  const [watchError, setWatchError] = useState('');
  const [all, setAll] = useState([]);
  const [favorites, setFavorites] = useState([]);
  const [industry, setIndustry] = useState('');
  const [searching, setSearching] = useState(false);
  const [loading, setLoading] = useState(true);
  const [mutating, setMutating] = useState(false);
  const [revision, setRevision] = useState(0);
  const searchInput = useRef(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setWatchError('');
      try {
        const list = await request('/favorites');
        if (!active) return;
        setAll(list);
        if (industry && !list.some(item => item.industry === industry)) {
          setIndustry('');
          return;
        }
        const visible = industry ? await request('/favorites?industry=' + encodeURIComponent(industry)) : list;
        if (active) setFavorites(visible);
      } catch (error) {
        if (active) {
          setFavorites([]);
          setWatchError(error.message);
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => { active = false; };
  }, [industry, revision]);

  async function search(event) {
    event.preventDefault();
    if (searching) return;
    setSearching(true);
    setStock(null);
    setSearchError('');
    try {
      const symbol = ticker.trim();
      if (!/^[a-z][a-z0-9]{0,9}(?:[.-][a-z0-9]{1,5})?$/i.test(symbol)) {
        setInvalid('Enter a listed US stock symbol such as AAPL or BRK-B.');
        return;
      }
      setStock(await request('/stocks/' + encodeURIComponent(symbol)));
    } catch (error) {
      if (error.code === 'invalid_ticker') setInvalid(error.message);
      else setSearchError(error.message);
    } finally {
      setSearching(false);
    }
  }

  async function changeFavorite(symbol, method) {
    setMutating(true);
    setWatchError('');
    try {
      await request('/favorites/' + encodeURIComponent(symbol), method);
      setRevision(value => value + 1);
    } catch (error) {
      setWatchError(error.message);
    } finally {
      setMutating(false);
    }
  }

  return <>
    <header className="top"><div><span className="brand">StockLens<span>.</span></span><a href="#watchlist">Watchlist ↓</a></div></header>
    <main>
      <section className="lookup" aria-labelledby="lookup-title">
        <h1 id="lookup-title">Stock lookup</h1>
        <p>Compare trailing P/E with the latest annual net income growth.</p>
        <form onSubmit={search}>
          <label htmlFor="ticker">US ticker symbol</label>
          <div className="search">
            <input ref={searchInput} id="ticker" value={ticker} onChange={event => setTicker(event.target.value)}
              placeholder="e.g. AAPL" required maxLength={24} spellCheck={false} autoCapitalize="characters" />
            <button disabled={searching || !ticker.trim()}>{searching ? 'Looking up…' : 'Look up'}</button>
          </div>
        </form>
        {searchError && <p className="error" role="alert">{searchError}</p>}
        {stock && <article className="result">
          <div className="result-head">
            <div><span className="symbol">{stock.ticker}</span><h2>{stock.name}</h2><p>{stock.industry}</p></div>
            <button className="secondary" disabled={loading || mutating || all.some(item => item.ticker === stock.ticker)}
              onClick={() => changeFavorite(stock.ticker, 'PUT')}>
              {all.some(item => item.ticker === stock.ticker) ? 'Saved to watchlist' : '+ Save stock'}
            </button>
          </div>
          <dl className="metrics">
            <div><dt>Net income growth</dt><dd><Metric metric={stock.growth} kind="growth" /></dd></div>
            <div><dt>Trailing P/E</dt><dd><Metric metric={stock.trailing_pe} kind="pe" /></dd></div>
            <div><dt>Historical PEG</dt><dd><Metric metric={stock.peg} kind="peg" /></dd></div>
          </dl>
          <p className="meta">Fiscal year ends {stock.fiscal_year_ends.join(' / ') || 'unavailable'} · Looked up {new Date(stock.fetched_at).toLocaleString()}</p>
        </article>}
      </section>
      <section id="watchlist" className="watchlist" aria-labelledby="watchlist-title">
        <div className="watch-head">
          <div><h2 id="watchlist-title">Watchlist</h2><p>Metrics reflect the lookup used when each stock was saved.</p></div>
          <label>Industry
            <select value={industry} onChange={event => setIndustry(event.target.value)}>
              <option value="">All industries</option>
              {[...new Set(all.map(item => item.industry))].sort().map(value => <option key={value}>{value}</option>)}
            </select>
          </label>
        </div>
        {watchError && <p className="error" role="alert">{watchError} <button className="secondary" onClick={() => setRevision(value => value + 1)}>Reload watchlist</button></p>}
        {loading ? <p role="status">Loading watchlist…</p> : favorites.length ?
          <div className="table-wrap"><table>
            <thead><tr><th scope="col">Stock</th><th scope="col">Industry</th><th scope="col">Growth</th><th scope="col">P/E</th><th scope="col">PEG</th><th scope="col">Saved</th><th scope="col">Action</th></tr></thead>
            <tbody>{favorites.map(item => <tr key={item.ticker}>
              <th scope="row">{item.ticker}<small>{item.name}</small></th><td>{item.industry}</td>
              <td><Metric metric={item.growth} kind="growth" /></td>
              <td><Metric metric={item.trailing_pe} kind="pe" /></td>
              <td><Metric metric={item.peg} kind="peg" /></td>
              <td>{new Date(item.saved_at).toLocaleString()}</td>
              <td><button className="secondary" disabled={mutating} aria-label={'Remove ' + item.ticker}
                onClick={() => changeFavorite(item.ticker, 'DELETE')}>Remove</button></td>
            </tr>)}</tbody>
          </table></div> : !watchError && <p className="empty">{industry ? 'No saved stocks in this industry.' : 'No saved stocks yet. Look up a ticker to add one.'}</p>}
      </section>
      <footer>Market data from Yahoo Finance via yfinance. Historical PEG uses trailing P/E ÷ annual growth in percentage points.</footer>
    </main>
    <InvalidDialog message={invalid} close={() => { setInvalid(''); searchInput.current.focus(); }} />
  </>;
}

createRoot(document.getElementById('root')).render(<App />);
