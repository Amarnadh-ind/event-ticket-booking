# Test report

Generated on 2026-12-12 from a clean checkout. Re-run with the commands in the
README ("Running the tests").

## Backend: pytest + coverage

```
$ cd backend && pytest --cov
........................................................................ [ 43%]
........................................................................ [ 86%]
......................                                                   [100%]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.13.18-final-0 _______________

Name                              Stmts   Miss Branch BrPart  Cover   Missing
-----------------------------------------------------------------------------
app/auth.py                          26      1      6      1    94%   36
app/config.py                        20      1      0      0    95%   37
app/database.py                      24      0      2      1    96%   21->29
app/db_types.py                      18      3      6      3    75%   22, 24, 29
app/dependencies.py                  13      0      0      0   100%
app/errors.py                        38      1      2      0    98%   65
app/main.py                          29      0      0      0   100%
app/models/__init__.py                4      0      0      0   100%
app/models/booking.py                22      0      0      0   100%
app/models/event.py                  25      0      0      0   100%
app/models/user.py                   17      0      0      0   100%
app/routers/auth.py                  14      0      0      0   100%
app/routers/bookings.py              15      0      0      0   100%
app/routers/events.py                26      0      0      0   100%
app/schemas/booking.py               17      0      0      0   100%
app/schemas/event.py                 99      2     24      2    97%   88, 143
app/schemas/user.py                  55      0      8      0   100%
app/security.py                      19      0      2      0   100%
app/seed.py                          37      0      6      0   100%
app/services/booking_service.py      56      1     18      0    99%   43
app/services/event_service.py        97      6     28      0    95%   42-46, 94-98
app/services/user_service.py         30      3      4      0    91%   34-38
-----------------------------------------------------------------------------
TOTAL                               701     18    106      7    97%

4 empty files skipped.
166 passed in 15.59s
```

## Frontend: Vitest + React Testing Library

```
$ cd frontend && npm run coverage
Test Files  11 passed (11)
Tests  69 passed (69)

% Coverage report from v8
-------------------|---------|----------|---------|---------|-------------------
File               | % Stmts | % Branch | % Funcs | % Lines | Uncovered Line #s 
-------------------|---------|----------|---------|---------|-------------------
All files          |   77.92 |    73.91 |    73.5 |   78.11 |                   
 src               |       0 |      100 |       0 |       0 |                   
  App.jsx          |       0 |      100 |       0 |       0 | 13                
 src/auth          |   52.17 |    73.68 |   46.15 |      50 |                   
  AuthContext.jsx  |   18.51 |     37.5 |    12.5 |   19.23 | 11-58             
 src/components    |   84.39 |    68.47 |   77.35 |   86.71 |                   
  ...atsDialog.jsx |   78.94 |       70 |     100 |   78.94 | 17-18,25-26       
  ...ingDialog.jsx |   94.87 |       85 |    90.9 |   97.22 | 92                
  EventCard.jsx    |     100 |    81.81 |     100 |     100 | 19-29             
  ...ormDialog.jsx |   93.54 |    58.82 |     100 |      96 | 32                
  Layout.jsx       |       0 |        0 |       0 |       0 | 7-74              
  Modal.jsx        |   91.66 |       60 |     100 |     100 | 13-25             
  Toast.jsx        |      90 |      100 |      60 |     100 |                   
  ui.jsx           |     100 |    88.23 |     100 |     100 | 35,73             
 src/lib           |     100 |    97.18 |     100 |     100 |                   
  api.js           |     100 |    88.88 |     100 |     100 | 25,46             
 src/pages         |   66.02 |     61.7 |    66.1 |   66.66 |                   
  AdminPage.jsx    |   78.72 |       75 |   86.66 |   78.26 | ...1-74,88-89,137 
  AuthPage.jsx     |       0 |        0 |       0 |       0 | 9-86              
  EventsPage.jsx   |   80.85 |       75 |      64 |   79.48 | 85-92,120-124,160 
  ...kingsPage.jsx |   84.84 |    79.16 |    90.9 |   84.37 | 29-31,62,90       
-------------------|---------|----------|---------|---------|-------------------

=============================== Coverage summary ===============================
Statements   : 77.92% ( 346/444 )
Branches     : 73.91% ( 204/276 )
Functions    : 73.5% ( 111/151 )
Lines        : 78.11% ( 307/393 )
================================================================================
```

`src/lib` (API client, booking rules, search and form mapping) is at 100%
of lines. The remaining gaps are the app shell (`App.jsx`, `Layout.jsx`), the
auth page and `AuthContext.jsx`, which builds the real HTTP client. Those were
exercised end to end in a headless browser against the running API rather than
in unit tests.

## Concurrency regression test

`backend/tests/test_concurrency.py` was run 30 times in a row on 2026-12-12:
**30/30 passed**, with no flakiness. See the README section "Proving it can't
oversell".
