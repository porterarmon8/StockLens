# Project outline

**Goal** · Look up a US stock, explain its trailing P/E and annual growth, and keep a persistent watchlist grouped by industry.

**Presentation deadline** · Friday, December 4, 2026 at 4:00 p.m. Eastern.

| Ticket | Work item | Acceptance criteria |
| --- | --- | --- |
| SL-01 | Scaffold React, FastAPI, and Compose | Dashboard and API share an origin through the web proxy. The database volume survives a stop and restart. |
| SL-02 | Normalize ticker and fetch annual stock data | Ordinary and share-class tickers normalize consistently. Yahoo provides US equity metadata and annual net income. |
| SL-03 | Calculate and label valuation metrics | Latest two completed fiscal periods feed the formula. Missing values and nonpositive inputs have explicit statuses. |
| SL-04 | Implement lookup and error states | A supported ticker renders metrics and dates. An unknown ticker opens a modal. An upstream failure appears inline. |
| SL-05 | Persist favorites | Save populates the ticker, industry, metrics, and UTC timestamps. Repeated saves preserve the original snapshot. Removal is idempotent. |
| SL-06 | Filter the watchlist | All industries can be listed. Selecting an industry sends a request that queries the industry GSI. |
| SL-07 | Verify the flow | Backend and frontend tests pass. Vite produces a build. Run the Compose and live-provider smoke checks when available. |
| SL-08 | Prepare submission materials | Deliver setup documentation, AI attribution, printable wireframes, a screenshare guide, and individual brief prompts. |

Suggested implementation order is SL-01 through SL-03, SL-04 in parallel with SL-05, then SL-06 through SL-08. Team assignments and individual contributions can be recorded against these ticket IDs.
