# StockLens screenshare guide

**Final presentation** · Friday, December 4, 2026 at 4:00 p.m. Eastern.

## Rehearse before presenting

Start the app with `docker compose up --build`. Open the dashboard and API docs in separate tabs. Try AAPL, MSFT, or JPM beforehand and verify two working tickers in different industries. Check that the demo watchlist contains only rows you are prepared to show. Keep a previously saved snapshot available in case Yahoo throttles requests during the presentation.

## Four-minute walkthrough

1. **0:00–0:50 · Find a stock.** Search the first ticker and point out its industry, fiscal dates, trailing P/E, growth, and historical PEG. Explain the calculation with the illustrative numbers 20 ÷ 25 = 0.80.
2. **0:50–1:40 · Save and filter.** Save the lookup, then save a stock in another industry. Refresh the browser to show persistence. Select an industry, then return to All industries.
3. **1:40–2:10 · Show errors and removal.** Enter `BAD!` to demonstrate the invalid-ticker dialog independently of provider availability. Remove one watchlist row and reload the page.
4. **2:10–3:20 · Explain the implementation.** Show `provider.py`, `metrics.py`, and `storage.py`. Trace React → FastAPI → yfinance or DynamoDB. Show where the industry GSI query is constructed.
5. **3:20–4:00 · Show verification.** Run the backend and frontend tests or show their terminal output. Mention one case each for missing data, nonpositive growth, and upstream failure.

If the live provider fails, show the inline error and stored watchlist snapshots, then run the fixture-backed integration tests. Describe those test values as simulated. For a recorded submission, capture the dashboard, terminal, and narration with the required screenshare software and review the recording before uploading.
