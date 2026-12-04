# StockLens project outline and ticket assignments

**Goal** · Look up a US stock, compare trailing P/E with annual net income growth, and save stocks to an industry-filtered watchlist.

**Presentation deadline** · Friday, December 4, 2026 at 4:00 p.m. Eastern.

**Team** · Armon Porter owns the React frontend. Donovan Reed owns the FastAPI backend, stock-data integration, and database. The feature tickets show who is responsible for each part of the app. The final submission tickets are the team’s handoff plan.

| Ticket | Work item | Owner | Acceptance criteria |
| --- | --- | --- | --- |
| SL-01a | Set up the React dashboard | Armon Porter | The Vite app serves the search and watchlist on one page. |
| SL-01b | Set up FastAPI and Compose | Donovan Reed | Compose starts the API, frontend, and database. The frontend can reach the API through its proxy. |
| SL-02a | Normalize ticker input | Donovan Reed | Lowercase, whitespace, and dot-style share-class tickers normalize consistently. Malformed symbols are rejected. |
| SL-02b | Fetch Yahoo Finance data | Donovan Reed | The adapter reads US equity metadata, trailing P/E, industry, and annual net income. Provider failures remain distinct from unknown symbols. |
| SL-02c | Select fiscal years | Donovan Reed | The calculation uses the latest two completed fiscal periods and reports missing inputs without falling back to an older period. |
| SL-03a | Calculate annual growth | Donovan Reed | Growth uses the two annual net income values. A nonpositive prior-year base has its own status. |
| SL-03b | Calculate historical PEG | Donovan Reed | P/E divided by growth in percentage points yields 0.80 for a P/E of 20 and growth of 25%. The API returns a status for missing or nonpositive inputs. |
| SL-04a | Build the lookup results view | Armon Porter | A successful lookup shows the company, industry, three metrics, fiscal dates, and lookup time. Labels explain missing or nonpositive values. |
| SL-04b | Display lookup errors | Armon Porter | An invalid ticker opens a dismissible modal. An upstream failure appears inline. |
| SL-05a | Create the persistent favorites table | Donovan Reed | DynamoDB Local creates the ticker-keyed table, and the Docker volume preserves rows across restart. |
| SL-05b | Implement save and remove endpoints | Donovan Reed | Saving stores metrics, industry, and timestamps. Duplicate saves keep the original snapshot. Repeated removal succeeds. |
| SL-05c | Build watchlist actions and rows | Armon Porter | Users can save from a lookup and remove a saved row. The watchlist shows the saved metrics, industry, and save time. |
| SL-06a | Create and query the industry index | Donovan Reed | A filtered API request queries the GSI by industry. An unfiltered request returns all favorites. |
| SL-06b | Build the industry selector | Armon Porter | Selecting an industry updates the rows. Choosing All industries restores the full list. |
| SL-07a | Test frontend behavior | Armon Porter | Tests cover metric labels and frontend API error handling. |
| SL-07d | Test financial calculations | Donovan Reed | Tests cover fiscal-year selection and missing, skipped, or nonpositive inputs. |
| SL-07b | Test API and database integration | Donovan Reed | Tests cover lookup errors, save, filter, reload, and removal with a mocked market provider and a DynamoDB Local run. |
| SL-07c | Verify build and live demo flow | Donovan Reed | Verify the production build, Compose startup, live lookup, and watchlist persistence. Record results and limits. |
| SL-08a | Prepare the paper prototype and metric walkthrough | Armon Porter | Printable screens show lookup, save, filter, removal, and error states. The walkthrough explains the PEG example. |
| SL-08b | Prepare the README and contribution materials | Donovan Reed | Include setup instructions, AI attribution, and the shared team project brief. |
| SL-08c | Rehearse the screenshare and handoff | Donovan Reed | The demo covers lookup, save, refresh, filter, remove, and the invalid-ticker dialog. Keep a saved snapshot available if Yahoo Finance is unavailable. |

## Final submission tickets

| Ticket | Work item | Owner | Acceptance criteria |
| --- | --- | --- | --- |
| SL-09a | Confirm the outline and prototype submissions | Armon Porter | Check the course portal for receipts from November 20. If either is missing, check the course's late-submission process. |
| SL-09b | Publish final repository files | Donovan Reed | Commit and push the revised docs to the team repository, then verify the grading audience can open the final revision. |
| SL-09c | Submit Armon’s individual brief | Armon Porter | Submit your own DOC or PDF with your actual contributions, lessons, setbacks, repository link, and plan for a similar project. |
| SL-09d | Submit Donovan’s individual brief | Donovan Reed | Submit a separate DOC or PDF covering the same prompts using Donovan’s own work and experience. |
| SL-09e | Finalize the slide deck and submission | Armon Porter | Replace both presenter-name placeholders, verify the final submission instructions, and handle any required upload. |
| SL-09f | Lead the demo rehearsal and screenshare | Donovan Reed | Rehearse with both presenters and show the working app during the December 4 presentation. Confirm whether a separate recording is required. |

See the [README](../README.md#project-materials) for the submission materials and the [verification record](verification.md) for test results. The [team brief](brief_template.md) summarizes the work together. The assignment calls for separate individual briefs.

## Implementation order

Armon’s dashboard and Donovan’s API can be worked on in parallel once they agree on the data each screen needs. The watchlist comes together when saving, removing, and filtering work through the API. The final demo runs through that flow in the browser, including an invalid ticker.
