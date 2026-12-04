# Verification record

The table records the original November 30, 2026 verification on macOS. A December 4 rerun of the local test suites passed 19 backend tests and 4 frontend tests. The backend rerun reported 28 dependency deprecation warnings. The Docker, browser, and live Yahoo checks below are from the original run.

| Check | Result |
| --- | --- |
| Backend suite with Moto and fixture provider | 18 passed, 28 dependency deprecation warnings |
| API integration suite against DynamoDB Local 2.6.1 and fixture provider | 2 passed, 30 dependency deprecation warnings |
| Frontend unit tests | 4 passed |
| Production frontend build | Vite 6.4.6 succeeded, 24 modules transformed |
| Docker Compose | Configuration validated. Images built and all three services started. Backend health returned HTTP 200 through Nginx. |
| Live Yahoo Finance lookup through Compose | AAPL returned HTTP 200, 18.00% annual growth, 39.12 trailing P/E, and 2.17 historical PEG at the time of the check. Yahoo labeled the fiscal periods 2026-09-30 and 2025-09-30. |
| Unknown ticker through Compose | ZZZXXQ returned HTTP 404 with `invalid_ticker`. The browser displayed the invalid-ticker dialog for ZZZXXQ and BAD!. |
| Browser watchlist | Saved AAPL, reloaded, filtered to Consumer Electronics, and removed the row. |
| Persistent volume | The same saved AAPL snapshot was returned through the industry index after restarting DynamoDB and FastAPI. Nginx returned two transient 502s during restart before the retry succeeded. The test favorite was removed afterward. |
| Paper prototype | Both US Letter pages rendered and were visually reviewed. |

The reported figures describe one live lookup, and Yahoo data changes over time. Provider-outage behavior was verified with a simulated failure in automated tests. Browser verification covered the desktop viewport in the in-app browser.
