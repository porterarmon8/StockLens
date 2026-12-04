# StockLens team project brief

**Team** · Armon Porter (frontend) and Donovan Reed (backend)  
**Repository** · [StockLens on GitHub](https://github.com/porterarmon8/StockLens)

## What we built

StockLens lets someone look up a US stock by ticker, compare annual net income growth with trailing P/E, and save the stock to a watchlist. The results show historical PEG, and the watchlist can be filtered by industry.

## Armon Porter · Frontend

Armon was responsible for the React interface. His part covers the ticker search, the results view, and the watchlist controls for saving, removing, and filtering stocks. The results show the company, industry, growth, P/E, and PEG. An unknown ticker opens a dialog, while a data-provider outage appears as an inline message. These are the frontend tickets SL-01a, SL-04a, SL-04b, SL-05c, and SL-06b in the project outline.

## Donovan Reed · Backend

Donovan was responsible for the FastAPI service, stock data, and database. His part covers retrieving annual net income and trailing P/E through yfinance, calculating growth and historical PEG, and returning a clear status when a metric is unavailable. The backend also saves and removes watchlist entries in DynamoDB Local and uses an industry index to retrieve matching favorites. These responsibilities are covered by the backend tickets SL-01b, SL-02a through SL-02c, SL-03a, SL-03b, SL-05a, SL-05b, and SL-06a.

## Lessons and setbacks

One tricky part was deciding what to show when a lookup only partly succeeds. A valid ticker can return a P/E even when there is too little annual income data to calculate growth. The backend sends the metric status so the frontend can explain what is missing and still show what is available.

The watchlist raised a second issue. Looking up a ticker again can return different values from the ones already saved. The watchlist keeps a dated snapshot, so the save time helps explain the difference during a demo.

## How we would approach a similar project next time

We would sketch the main screens and agree on a few sample API responses before building either side. A successful lookup, an invalid ticker, and a valid stock with missing financial data would give us enough to work in parallel. We would connect one feature end to end early, then use that setup to test saving, filtering, and restarting the app before rehearsing the demo.

## AI assistance

Codex assisted with project code and documentation. The [AI contributions record](../AI_CONTRIBUTIONS.md) describes that assistance.
