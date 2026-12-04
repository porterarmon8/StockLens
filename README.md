# StockLens

StockLens is a single-dashboard stock lookup and watchlist for US-listed equities. It uses React and Vite, FastAPI, Yahoo Finance through yfinance, and DynamoDB Local. The dashboard shows trailing P/E, one-year net income growth, and historical PEG.

## Run the app

1. Install Docker with Compose v2 and start Docker Desktop or your Docker Engine.
2. Extract the ZIP and open a terminal in the `StockLens` folder.
3. Run `docker compose up --build`.
4. Open [StockLens](http://localhost:8080). The [API documentation](http://localhost:8000/docs) and [database health check](http://localhost:8000/api/health) are also available.

The first startup downloads images and dependencies. The backend creates the favorites table and its index. Use `docker compose down` to stop while preserving saved stocks. Use `docker compose down -v` only when you want to erase the local database.

### Environment

Compose works with the defaults below. To change a host port or table name, copy `.env.example` to `.env` and edit it before running Compose.

| Setting | Default | Used for |
| --- | --- | --- |
| `WEB_PORT` | `8080` | Dashboard on the host |
| `API_PORT` | `8000` | API on the host |
| `DYNAMODB_PORT` | `8001` | DynamoDB Local on the host |
| `DYNAMODB_TABLE` | `stocklens-favorites` | Table created on startup |
| `AWS_DEFAULT_REGION` | `us-east-1` | DynamoDB signing region |

For development outside Compose, the backend accepts `DYNAMODB_ENDPOINT_URL` (default `http://localhost:8001`) and `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` (both default to the dummy value `local`). Vite accepts `API_PROXY_TARGET` (default `http://localhost:8000`). Compose uses internal service addresses and dummy credentials. No market-data key or AWS account is required. Services are bound to loopback on the host. The watchlist is shared among visitors to this instance.

## How the metrics work

- **Annual growth** is `(latest net income − prior net income) / prior net income × 100`. The API ranks completed fiscal-year dates in Yahoo's annual income statement and uses the newest two. A gap outside 330–400 days makes one-year growth and historical PEG unavailable. Yahoo sometimes labels fiscal periods with a normalized month-end date. A missing value in either period makes growth unavailable. A zero or negative prior value makes the percentage unsuitable for this comparison. With a positive base, flat or declining growth is displayed with its numerical value.
- **Trailing P/E** is Yahoo's `trailingPE` field. That value changes with the market and is supplied by the provider. The UI identifies absent and nonpositive values.
- **Historical PEG** is trailing P/E divided by growth in percentage points. P/E of 20 and growth of 25% give PEG of 0.80. Growth exceeds P/E when valid PEG is below 1.00, correcting the inequality in the original assignment note. PEG is unavailable unless both inputs are positive. The dashboard uses green for a favorable comparison, amber for PEG above 1, and gray for parity or unavailable values. Text labels carry the same information.
- **Freshness** is shown as lookup time. Saved stocks retain their metrics, industry, fiscal dates, and UTC save time. Look up the ticker again for current provider data. To replace a saved snapshot, remove the old favorite and save it again.

Yahoo Finance controls its data availability and update timing. Live calls can be throttled or fail. The API uses annual income data per [yfinance's income statement interface](https://ranaroussi.github.io/yfinance/reference/api/yfinance.Ticker.get_income_stmt.html). The lookup distinguishes an unsupported or unknown ticker (404) from provider trouble (502). StockLens is designed for local educational use.

## API and storage

| Method | Path | Result |
| --- | --- | --- |
| GET | `/api/health` | Checks database connectivity |
| GET | `/api/stocks/{ticker}` | Current metrics and lookup timestamp |
| GET | `/api/favorites` | Saved snapshots, sorted by ticker |
| GET | `/api/favorites?industry=Software` | Snapshots queried through the industry GSI |
| PUT | `/api/favorites/{ticker}` | Saves a snapshot or returns the existing one |
| DELETE | `/api/favorites/{ticker}` | Removes a favorite and returns 204 |

Ticker is the table partition key. The `industry-index` global secondary index uses industry as the partition key and ticker as the sort key. Industry strings are the provider's labels, with `Unknown` used when a label is unavailable. The unfiltered list uses a paginated scan and the filtered list uses a paginated key query. GSI reads are eventually consistent. The frontend reloads after changes. DynamoDB errors during requests produce a 503.

## Development and verification

Use Python 3.12 and Node 22 or later. The examples use a POSIX shell.

```sh
docker compose up -d dynamodb
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
STOCKLENS_TEST_DYNAMODB_URL=http://localhost:8001 python -m pytest -q tests/test_api.py
uvicorn app.main:app --reload
```

Run the frontend from a second terminal.

```sh
cd frontend
npm ci
npm test
npm run build
npm run dev
```

Vite prints the browser address. Backend unit tests cover the calculations and the Yahoo adapter. API integration tests use a fixture provider and Moto by default. The optional endpoint command repeats the integration tests against DynamoDB Local using disposable test tables. Frontend tests cover metric labels and API response handling.

| Path | Responsibility |
| --- | --- |
| `backend/app/metrics.py` | Data models and calculation |
| `backend/app/provider.py` | Ticker normalization and Yahoo data adapter |
| `backend/app/storage.py` | Table creation, snapshot persistence, and industry queries |
| `backend/app/main.py` | FastAPI routes and error responses |
| `frontend/src/main.jsx` | Lookup and watchlist UI |
| `frontend/src/StockDisplay.jsx` | Metric display and invalid-ticker dialog |
| `frontend/src/api.js` | API requests and metric labels |

## Troubleshooting

- **Port already in use**. Set an unused host port in `.env` and rerun Compose.
- **Docker is paused**. Resume Docker Desktop and retry the startup command.
- **Dashboard waits for the API**. Check `docker compose ps` and `docker compose logs backend dynamodb`. The API waits for DynamoDB before the frontend starts.
- **Yahoo is unavailable**. Try again after a short pause. Existing saves can still load and be removed while Yahoo is unavailable.
- **A previous table is missing its industry index**. Set `DYNAMODB_TABLE` to a new name to initialize a separate empty table. The old table remains in the volume.

## Project materials

- [Project outline and ticket assignments](docs/project_outline.md)
- Paper prototype, [page 1](docs/stocklens_prototype/paper_prototype_1.jpeg) and [page 2](docs/stocklens_prototype/paper_prototype_2.jpeg)
- [Team project brief](docs/brief_template.md)
- [Verification results](docs/verification.md)
- [AI contributions](AI_CONTRIBUTIONS.md)
