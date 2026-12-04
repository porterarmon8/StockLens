# StockLens

## Project Overview

StockLens is a full-stack stock analysis application that allows users to search U.S. stocks, view financial information, and manage personal watchlists.

The application retrieves financial information from Yahoo Finance and calculates annual net income growth and historical PEG ratios. Users can continue as guests or create an account to save stocks and maintain personal search history.

## Features

- Search U.S. stocks by ticker symbol.
- View the latest available market price.
- View daily price changes and quote timestamps.
- View annual net income growth.
- View trailing P/E and historical PEG ratios.
- Register, log in, and log out.
- Continue as a guest without creating an account.
- Save, refresh, and remove favorite stocks.
- Filter personal favorites by industry.
- View the 20 most recent personal searches.
- Maintain separate data for each user.
- Display error messages for invalid ticker symbols.

## Technologies Used

| Technology | Purpose |
|---|---|
| React | Frontend user interface |
| JavaScript | Frontend functionality |
| CSS | Website styling |
| Python | Backend programming |
| FastAPI | REST API |
| yfinance | Financial data retrieval |
| DynamoDB Local | Database |
| Boto3 | Python database communication |
| Docker Compose | Application deployment |
| Nginx | Frontend web server |
| Pytest | Backend testing |
| Vite | Frontend development and build |

## Project Structure

```text
StockLens/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── provider.py
│   │   ├── metrics.py
│   │   ├── auth.py
│   │   └── storage.py
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── main.jsx
│   │   ├── api.js
│   │   └── style.css
│   ├── test/
│   ├── package.json
│   └── Dockerfile
├── docs/
├── compose.yaml
├── README.md
└── AI_CONTRIBUTIONS.md
```

## Backend Components

| File | Responsibility |
|---|---|
| main.py | Handles API endpoints and requests |
| provider.py | Retrieves Yahoo Finance stock information |
| metrics.py | Calculates financial metrics |
| auth.py | Handles password hashing and session tokens |
| storage.py | Manages DynamoDB records |

## Frontend Components

| File | Responsibility |
|---|---|
| main.jsx | Controls the user interface and interactions |
| api.js | Communicates with the backend API |
| style.css | Controls the website appearance |

## Application Architecture

```text
React Frontend
      |
      v
FastAPI Backend
      |
      +---- Yahoo Finance (yfinance)
      |
      +---- Financial Calculations
      |
      +---- Authentication
      |
      +---- DynamoDB Database
```

The frontend sends requests to the backend using REST API endpoints. The backend retrieves financial information, performs calculations, authenticates users, and returns results in JSON format.

## Installation and Setup

### Requirements

- Docker
- Docker Compose
- Git
- Internet connection

### Clone the Repository

```bash
git clone https://github.com/porterarmon8/StockLens.git
cd StockLens
```

### Start the Application

```bash
docker compose up --build -d
```

Verify that all services are running:

```bash
docker compose ps
```

### Access the Application

| Service | Address |
|---|---|
| Frontend | http://localhost:8080 |
| Backend | http://localhost:8000 |
| API Documentation | http://localhost:8000/docs |
| DynamoDB Local | http://localhost:8001 |

When using GitHub Codespaces, open the Ports tab and forward port 8080 to access the website.

### Stop the Application

```bash
docker compose down
```

Database information is preserved using a persistent Docker volume.

Do not use `docker compose down -v` unless you intend to delete the stored database information.

## Financial Calculations

### Annual Net Income Growth

Growth measures the percentage change between the two most recent completed annual net income figures.

```text
Growth (%) = ((Current Income - Previous Income)
              / Previous Income) × 100
```

### Price-to-Earnings Ratio (P/E)

P/E compares a company's stock price to its earnings per share.

```text
P/E = Stock Price / Earnings Per Share
```

StockLens retrieves the trailing P/E ratio from Yahoo Finance.

### Historical PEG Ratio

PEG compares a company's P/E ratio to its growth rate.

```text
PEG = Trailing P/E / Annual Growth (%)
```

For example, a company with a P/E of 20 and annual growth of 25% has a historical PEG of 0.80.

Missing or unsuitable financial values are handled without displaying invalid calculations.

## Database

StockLens uses DynamoDB Local to store:

- User accounts.
- Hashed passwords.
- Login sessions.
- Personal favorite stocks.
- Personal search history.

The default database table is `stocklens-favorites-personal`.

### Primary Key

The database uses a composite primary key consisting of a partition key (pk) and a sort key (sk).

Example records:

| Partition Key | Sort Key |
|---|---|
| USER#student1 | PROFILE |
| USER#student1 | FAVORITE#AAPL |
| USER#student1 | FAVORITE#MSFT |
| USER#student2 | PROFILE |
| USER#student2 | FAVORITE#AAPL |

This structure allows multiple users to save the same stock without overwriting each other's records.

### Global Secondary Index

The application uses a Global Secondary Index named `user-industry-index`.

The index uses the following attributes:

- Partition key: user_industry
- Sort key: ticker

This allows users to filter their personal favorite stocks by industry without scanning the entire database.

### Data Persistence

DynamoDB uses the `stocklens-data` Docker volume to preserve information when the application restarts.

## Authentication and Security

StockLens implements:

- Salted PBKDF2-SHA256 password hashing.
- 600,000 password hashing iterations.
- Random session tokens.
- Hashed session token storage.
- 12-hour session expiration.
- Authentication requirements for personal database operations.
- Username and ticker validation.

Guests can search stocks without creating an account. Saving stocks and accessing personal search history require authentication.

## REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/health | Check database connectivity |
| POST | /api/register | Create an account |
| POST | /api/login | Authenticate a user |
| POST | /api/logout | End a login session |
| GET | /api/me | Retrieve current user |
| GET | /api/stocks/{ticker} | Retrieve stock information |
| GET | /api/favorites | Retrieve personal favorites |
| PUT | /api/favorites/{ticker} | Save or refresh a stock |
| DELETE | /api/favorites/{ticker} | Remove a saved stock |
| GET | /api/history | Retrieve personal search history |

Interactive API documentation is available at `/docs` on the backend server.

## Manual Testing

| Test | Expected Result |
|---|---|
| Continue as guest | Stock searches are available |
| Search AAPL | Financial information appears |
| Search an invalid ticker | Error message appears |
| Register an account | Account is created |
| Login with incorrect password | Login is rejected |
| Login with correct password | Personal dashboard appears |
| Save a stock | Stock appears in watchlist |
| Filter by industry | Matching stocks appear |
| Refresh a saved stock | Latest available information is retrieved |
| Remove a stock | Stock disappears from watchlist |
| View search history | Recent personal searches appear |
| Switch user accounts | Separate personal records appear |
| Restart application | Saved database records remain |
| Access favorites without login | API returns 401 Unauthorized |

### Manual Backend Testing

Check database connectivity:

```bash
curl http://localhost:8000/api/health
```

Retrieve stock information:

```bash
curl -s http://localhost:8000/api/stocks/AAPL | python3 -m json.tool
```

Test unauthorized access:

```bash
curl -i http://localhost:8000/api/favorites
```

Test invalid ticker handling:

```bash
curl -i 'http://localhost:8000/api/stocks/BAD!'
```

## Automated Testing

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q --disable-warnings
```

### Frontend

```bash
cd frontend
npm install
npm test
npm run build
```

### Test Results

| Component | Passing Tests |
|---|---:|
| Backend | 27 |
| Frontend | 7 |
| Total | 34 |

Backend tests cover financial calculations, authentication, database operations, stock retrieval behavior, and error handling.

Frontend tests cover API communication, authentication requests, and financial data handling.

## Limitations

- Stock information depends on Yahoo Finance availability.
- Market quotes may be delayed.
- Historical PEG may differ from ratios that use projected earnings growth.
- Some stocks may have missing financial information.
- DynamoDB Local is intended for local development and demonstration.
- StockLens provides financial information for educational purposes and does not provide investment recommendations.

## Team Responsibilities

### Backend Development

- REST API development.
- Financial data retrieval.
- Financial calculations.
- Authentication and session management.
- DynamoDB database integration.
- Personal favorites and search history.
- Backend testing.

### Frontend Development

- React user interface.
- Website styling and layout.
- Login and registration interfaces.
- Stock search interface.
- Watchlist and industry filtering interfaces.
- API integration.
- Frontend testing.

## Conclusion

StockLens demonstrates how a full-stack application can combine financial data retrieval, financial calculations, user authentication, and persistent database storage into a single stock analysis platform.

The application provides both guest access and personalized accounts while maintaining a simple and accessible user interface.


## Project materials

- [Project outline and ticket assignments](docs/project_outline.md)
- Paper prototype, [page 1](docs/stocklens_prototype/paper_prototype_1.jpeg) and [page 2](docs/stocklens_prototype/paper_prototype_2.jpeg)
- [Team project brief](docs/brief_template.md)
- [Verification results](docs/verification.md)
- [AI contributions](AI_CONTRIBUTIONS.md)
