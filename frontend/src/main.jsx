import React, { useState, useEffect, useRef } from 'react';
import { createRoot } from 'react-dom/client';
import { request, metricLabel } from './api.js';
import './style.css';


// FORMAT FINANCIAL VALUES

function money(value, currency = 'USD') {
  if (value == null) return 'N/A';

  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: currency || 'USD'
  }).format(value);
}

function income(value, currency) {
  if (value == null) return 'N/A';

  return `${(value / 1e9).toFixed(3)}B ${currency || ''}`;
}

function dateTime(value) {
  return value ? new Date(value).toLocaleString() : 'Unavailable';
}


// LOGIN AND REGISTRATION

function Login({ onLogin, onGuest }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [register, setRegister] = useState(false);
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setMessage('');

    try {
      const data = { username, password };

      if (register) {
        await request('/register', 'POST', data);
        setRegister(false);
        setMessage('Account created. Please log in.');
      } else {
        const user = await request('/login', 'POST', data);
        sessionStorage.setItem('token', user.token);
        onLogin(user.username);
      }
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
      setPassword('');
    }
  }

  return (
    <main style={{ maxWidth: 450 }}>
      <section className="lookup">
        <h1>StockLens</h1>
        <h2>{register ? 'Create Account' : 'Login'}</h2>

        <form onSubmit={submit}>
          <label htmlFor="username">Username</label>
          <input
            id="username"
            value={username}
            onChange={e => setUsername(e.target.value)}
            minLength={3}
            maxLength={32}
            required
            style={{ width: '100%', textTransform: 'none' }}
          />

          <br /><br />

          <label htmlFor="password">Password</label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={e => setPassword(e.target.value)}
            minLength={8}
            maxLength={128}
            required
            style={{ width: '100%', textTransform: 'none' }}
          />

          <br /><br />

          <button disabled={busy} style={{ width: '100%' }}>
            {register ? 'Register' : 'Login'}
          </button>
        </form>

        <p role="status">{message}</p>

        <br />

        <button
          className="secondary"
          disabled={busy}
          style={{ width: '100%' }}
          onClick={() => {
            setRegister(!register);
            setMessage('');
          }}
        >
          {register ? 'Back to Login' : 'Create Account'}
        </button>

        <br /><br />

        <button
          className="secondary"
          disabled={busy}
          style={{ width: '100%' }}
          onClick={onGuest}
        >
          Continue as Guest
        </button>

        <br /><br />
        <small>Log in to save stocks and search history.</small>
      </section>
    </main>
  );
}


// FINANCIAL METRICS

function Metric({ metric, kind }) {
  return (
    <div className="metric">
      <strong>
        {metric.value == null
          ? 'N/A'
          : metric.value.toFixed(2) + (kind === 'growth' ? '%' : '')}
      </strong>

      <small>{metricLabel(metric, kind)}</small>
    </div>
  );
}


// STOCK RESULTS

function StockResult({ stock, guest, saved, busy, search, save, logout }) {
  const currency = stock.currency || 'USD';

  return (
    <article className="result">
      <h2>{stock.name} ({stock.ticker})</h2>
      <p>{stock.industry}</p>

      <br />

      <h1>{money(stock.price, currency)}</h1>

      <p className={stock.change < 0 ? 'caution' : 'positive'}>
        {stock.change == null
          ? 'Daily change unavailable'
          : money(stock.change, currency)}

        {stock.change_percent != null &&
          ` (${stock.change_percent.toFixed(2)}%)`}
      </p>

      <small>Quote time: {dateTime(stock.quote_time)}</small>

      <p className="meta">
        {stock.delay_minutes == null
          ? 'Quote delay unknown'
          : `Provider-reported delay: ${stock.delay_minutes} minutes`}
      </p>

      <div className="metrics">
        <div>
          Annual Net Income Growth
          <Metric metric={stock.growth} kind="growth" />
        </div>

        <div>
          Trailing P/E
          <Metric metric={stock.trailing_pe} kind="pe" />
        </div>

        <div>
          Historical PEG
          <Metric metric={stock.peg} kind="peg" />
        </div>
      </div>

      <p>
        Latest annual net income:
        {' '}{income(stock.current_income, stock.financial_currency)}
      </p>

      <p>
        Previous annual net income:
        {' '}{income(stock.previous_income, stock.financial_currency)}
      </p>

      <p>Fiscal years: {stock.fiscal_year_ends.join(' / ')}</p>

      <small>Retrieved: {dateTime(stock.fetched_at)}</small>

      <br /><br />

      <button disabled={busy} onClick={() => search(stock.ticker)}>
        Refresh Stock
      </button>

      {' '}

      <button
        className="secondary"
        disabled={busy || saved}
        onClick={() => guest ? logout() : save(stock.ticker, 'PUT')}
      >
        {guest ? 'Login to Save' : saved ? 'Saved' : '+ Save Stock'}
      </button>
    </article>
  );
}


// MAIN DASHBOARD

function Dashboard({ username, onLogout }) {
  const guest = !username;

  const [ticker, setTicker] = useState('');
  const [stock, setStock] = useState(null);
  const [all, setAll] = useState([]);
  const [favorites, setFavorites] = useState([]);
  const [history, setHistory] = useState([]);
  const [industry, setIndustry] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(!guest);
  const [revision, setRevision] = useState(0);

  const dialog = useRef(null);

  function handleError(error) {
    if (error.status === 401) onLogout();
    else setError(error.message);
  }


  // Load personal favorites and history

  useEffect(() => {
    if (guest) return;

    let active = true;

    async function load() {
      setLoading(true);

      try {
        const saved = await request('/favorites');
        const searches = await request('/history');

        if (!active) return;

        const filtered = industry
          ? await request('/favorites?industry=' + encodeURIComponent(industry))
          : saved;

        if (active) {
          setAll(saved);
          setFavorites(filtered);
          setHistory(searches);
        }
      } catch (error) {
        if (active) handleError(error);
      } finally {
        if (active) setLoading(false);
      }
    }

    load();

    return () => { active = false; };

  }, [industry, revision, guest]);


  // Search or refresh a stock

  async function search(symbol) {
    if (busy) return;

    setBusy(true);
    setError('');

    const clean = symbol.trim().toUpperCase();
    setTicker(clean);

    try {
      if (!/^[A-Z][A-Z0-9]{0,9}(?:[.-][A-Z0-9]{1,5})?$/.test(clean)) {
        setStock(null);
        dialog.current.showModal();
        return;
      }

      const result = await request(
        '/stocks/' + encodeURIComponent(clean)
      );

      setStock(result);

      if (!guest) setRevision(value => value + 1);

    } catch (error) {
      if (error.code === 'invalid_ticker') {
        setStock(null);
        dialog.current.showModal();
      } else {
        handleError(error);
      }
    } finally {
      setBusy(false);
    }
  }


  // Save, refresh or remove a favorite

  async function changeFavorite(symbol, method) {
    if (guest || busy) return;

    setBusy(true);
    setError('');

    try {
      const result = await request(
        '/favorites/' + encodeURIComponent(symbol),
        method
      );

      if (method === 'PUT' && stock?.ticker === symbol) {
        setStock(result);
      }

      setRevision(value => value + 1);

    } catch (error) {
      handleError(error);
    } finally {
      setBusy(false);
    }
  }


  // Logout

  async function logout() {
    setBusy(true);

    try {
      if (!guest) await request('/logout', 'POST');
      onLogout();
    } catch (error) {
      handleError(error);
    } finally {
      setBusy(false);
    }
  }


  const industries = [...new Set(all.map(item => item.industry))].sort();
  const saved = stock && all.some(item => item.ticker === stock.ticker);


  return (
    <>
      <header className="top">
        <div>
          <span className="brand">StockLens.</span>

          <div>
            Welcome, {guest ? 'Guest' : username}{' '}
            <button disabled={busy || loading} onClick={logout}>
              {guest ? 'Login / Register' : 'Logout'}
            </button>
          </div>
        </div>
      </header>

      <main>

        {/* STOCK LOOKUP */}

        <section className="lookup">
          <h1>Stock Lookup</h1>

          {guest && <p>Log in to save stocks and search history.</p>}

          <form onSubmit={e => {
            e.preventDefault();
            search(ticker);
          }}>
            <label htmlFor="ticker">Ticker symbol</label>

            <div className="search">
              <input
                id="ticker"
                value={ticker}
                onChange={e => setTicker(e.target.value)}
                placeholder="AAPL"
                maxLength={24}
                required
              />

              <button disabled={busy || loading}>
                {busy ? 'Please wait...' : 'Look up'}
              </button>
            </div>
          </form>

          {error && <p className="error" role="alert">{error}</p>}

          {stock && (
            <StockResult
              stock={stock}
              guest={guest}
              saved={saved}
              busy={busy || loading}
              search={search}
              save={changeFavorite}
              logout={logout}
            />
          )}
        </section>


        {/* PERSONAL WATCHLIST */}

        {!guest && (
          <section className="watchlist">
            <h2>My Watchlist</h2>
            <p>Refresh a saved stock to retrieve updated information.</p>

            <label>
              Filter by Industry

              <select
                value={industry}
                disabled={busy || loading}
                onChange={e => setIndustry(e.target.value)}
              >
                <option value="">All industries</option>

                {industries.map(item => (
                  <option key={item}>{item}</option>
                ))}

                {industry && !industries.includes(industry) && (
                  <option>{industry}</option>
                )}
              </select>
            </label>

            {loading ? <p>Loading...</p> : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Stock</th>
                      <th>Industry</th>
                      <th>Price</th>
                      <th>Growth</th>
                      <th>P/E</th>
                      <th>PEG</th>
                      <th>Action</th>
                    </tr>
                  </thead>

                  <tbody>
                    {favorites.map(item => (
                      <tr key={item.ticker}>
                        <td>{item.ticker}</td>
                        <td>{item.industry}</td>

                        <td>
                          {money(item.price, item.currency)}
                          <small style={{ display: 'block' }}>
                            {dateTime(item.quote_time)}
                          </small>
                        </td>

                        <td>
                          <Metric metric={item.growth} kind="growth" />
                        </td>

                        <td>
                          <Metric metric={item.trailing_pe} kind="pe" />
                        </td>

                        <td>
                          <Metric metric={item.peg} kind="peg" />
                        </td>

                        <td>
                          <button
                            className="secondary"
                            disabled={busy}
                            onClick={() =>
                              changeFavorite(item.ticker, 'PUT')
                            }
                          >
                            Refresh
                          </button>

                          {' '}

                          <button
                            className="secondary"
                            disabled={busy}
                            onClick={() =>
                              changeFavorite(item.ticker, 'DELETE')
                            }
                          >
                            Remove
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>

                {!favorites.length && <p>No saved stocks.</p>}
              </div>
            )}
          </section>
        )}


        {/* SEARCH HISTORY */}

        {!guest && (
          <section className="watchlist">
            <h2>My Search History</h2>

            {!history.length && <p>No searches yet.</p>}

            {history.map((item, index) => (
              <p key={index} style={{ marginTop: 12 }}>
                <button
                  className="secondary"
                  disabled={busy || loading}
                  onClick={() => search(item.ticker)}
                >
                  {item.ticker}
                </button>

                {' — '}

                {dateTime(item.searched_at)}
              </p>
            ))}
          </section>
        )}

        <footer>
          Market data: Yahoo Finance via yfinance.
          Quotes may be delayed. Historical PEG uses annual net income growth.
        </footer>

      </main>

      <dialog ref={dialog}>
        <h2>Ticker not found</h2>
        <p>Please enter a valid US stock symbol.</p>

        <form method="dialog">
          <button>Try again</button>
        </form>
      </dialog>
    </>
  );
}


// APPLICATION ENTRY POINT

function App() {
  const [username, setUsername] = useState('');
  const [guest, setGuest] = useState(
    sessionStorage.getItem('guest') === 'true'
  );
  const [checking, setChecking] = useState(true);
  const [error, setError] = useState('');

  function logout() {
    sessionStorage.removeItem('token');
    sessionStorage.removeItem('guest');
    setUsername('');
    setGuest(false);
  }

  function login(name) {
    sessionStorage.removeItem('guest');
    setGuest(false);
    setUsername(name);
  }

  function continueAsGuest() {
    sessionStorage.removeItem('token');
    sessionStorage.setItem('guest', 'true');
    setUsername('');
    setGuest(true);
  }

  useEffect(() => {
    async function checkLogin() {
      try {
        if (sessionStorage.getItem('token')) {
          const user = await request('/me');
          login(user.username);
        }
      } catch (error) {
        if (error.status === 401) logout();
        else setError(error.message);
      } finally {
        setChecking(false);
      }
    }

    checkLogin();
  }, []);

  if (checking) return <main>Loading...</main>;

  if (error) return (
    <main>
      <p>{error}</p>
      <button onClick={() => window.location.reload()}>Retry</button>
    </main>
  );

  return username || guest
    ? (
      <Dashboard
        key={username || 'guest'}
        username={username}
        onLogout={logout}
      />
    )
    : (
      <Login
        onLogin={login}
        onGuest={continueAsGuest}
      />
    );
}

createRoot(document.getElementById('root')).render(<App />);