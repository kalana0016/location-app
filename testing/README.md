# Testing and evaluation

## What this repository contains

This is the Safe To Go Expo/React Native application, not the Flask speech
evaluation project described in the original request. Tests below exercise
existing TypeScript functions and mock network/provider calls by default.
They do not invent Flask, ML, audio, Firebase, Gemini, Neo4j, teacher-dashboard,
game-score, grade-filtering, or recording-timer behavior. Such cases are marked
Not Applicable in the workbook. Sign-in/sign-up and navigation UI cases that
need an interactive UI are marked Not Run (manual).

### Actual modules and service contracts

- Screens: sign-in/sign-up; destination search and recent searches; route
  selection; turn-by-turn navigation, alerts, incident reporting and weather.
- Hooks: `useLocation`, `usePlaceSuggestions`, `useDrivingSession`,
  `useSpeedWarning`, `useWeatherHazard`, and `useRouteWeather`.
- Libraries: `directions.ts` (OSRM by default; optional Google Directions and
  TomTom), `places.ts` (Photon and device geocoder fallback), `weather.ts`
  (Open-Meteo), `geo.ts`, and `supabase.ts`.
- No Flask route method/path/request/response exists in this repository.
  The “Backend API Testing” sheet contains an explicit Not Applicable row.

The app's actual HTTP provider calls are:

| Method and path | Request | Provider response used by the app |
|---|---|---|
| `GET https://photon.komoot.io/api/` | `q`, `limit`, `lang=en`, optional `lat`/`lon` | JSON `features[]` with `geometry.coordinates` and `properties`; mapped to `PlaceSuggestion[]`. HTTP errors become `Place search failed: <status>`. |
| `GET https://api.open-meteo.com/v1/forecast` | `latitude`, `longitude`, `current=temperature_2m,weather_code,wind_speed_10m` | JSON `current.temperature_2m`, `current.weather_code`, `current.wind_speed_10m`; HTTP errors become `Weather request failed: <status>`. |
| `GET https://router.project-osrm.org/route/v1/driving/{lon,lat;lon,lat}` | `overview=full`, `geometries=polyline`, `steps=true`, `alternatives=3` | JSON `{code, routes[]}`; `Ok` maps to route options, `NoRoute` returns `[]`, other codes throw `Routing request failed: <code> — <message>`. |
| Optional `GET https://maps.googleapis.com/maps/api/directions/json` | `origin`, `destination`, `mode`, `alternatives=true`, `key`; for driving also `departure_time=now` and `traffic_model=best_guess`; toll-free lookup adds `avoid=tolls` | JSON `{status, routes[]}`; `OK` maps to route options, `ZERO_RESULTS` returns `[]`, other statuses throw `Directions request failed: <status> — <error_message>`. |
| Optional `GET https://api.tomtom.com/routing/1/calculateRoute/{lat,lng:lat,lng}/json` | `key`, `traffic=true`, `departAt=now`, `computeTravelTimeFor=all`, `travelMode`, `maxAlternatives=3`, instructions/language/representation options and traffic/toll section types | JSON `routes[]`; non-success HTTP, `detailedError` or `errorText` throws `TomTom routing request failed: <message>`. |

Routing provider selection uses `EXPO_PUBLIC_DIRECTIONS_PROVIDER` when set;
otherwise it chooses TomTom if its key exists, Google if its key exists, and
OSRM otherwise. Optional Google/TomTom providers are not contacted by the
mock-only suite.

Supabase uses SDK operations rather than an app-owned REST route: Auth
`signInWithPassword`/`signUp`, `recent_searches` and `incident_reports` table
operations, and RPC `route_usage_counts(hashes)`.

Important functions covered include `decodePolyline`, `buildRouteKey`,
`metersToDistanceText`, `buildTrafficSegments`, `haversineMeters`,
`routeOverlap`, `fetchPlaceSuggestions`, `resolveDestination`,
`fetchWeatherSnapshot`, `fetchRouteOptions`, `fetchRecentSearches`,
`reportIncident`, and `fetchRouteUsageCounts`.

## Prerequisites and installation

Use Python 3.9+ and Node.js 18+. The project already depends on TypeScript;
the test bridge transpiles the project's TypeScript using that installed
compiler. Python test/report packages are listed in
`testing/requirements-test.txt`.

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r testing\requirements-test.txt
```

### Linux/macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r testing/requirements-test.txt
```

## Run options

Commands assume the repository root as the current directory. The run-all
scripts install the small Python test/report dependencies, run the tests,
create reports and open the HTML test report.

1. **Run everything**

   Windows: `testing\scripts\run_all.bat`

   Linux/macOS: `bash testing/scripts/run_all.sh`

2. **Run by category**

   Windows:

   ```powershell
   python -m pytest -c testing\pytest.ini testing\unit -vv
   python -m pytest -c testing\pytest.ini testing\api -vv
   python -m pytest -c testing\pytest.ini testing\integration -vv
   ```

   Linux/macOS:

   ```bash
   python -m pytest -c testing/pytest.ini testing/unit -vv
   python -m pytest -c testing/pytest.ini testing/api -vv
   python -m pytest -c testing/pytest.ini testing/integration -vv
   ```

   **Frontend only:** no frontend test runner is configured, so there is no
   automated frontend command. UI checks are described in
   `testing/frontend/README.md` and marked manual in the workbook.

3. **Run one test by ID**

   Windows: `python -m pytest -c testing\pytest.ini testing -k UT_017 -vv`

   Linux/macOS: `python -m pytest -c testing/pytest.ini testing -k UT_017 -vv`

4. **Coverage**

   Windows:

   ```powershell
   $env:COVERAGE_FILE = "testing\reports\.coverage"
   python -m pytest -c testing\pytest.ini testing --cov=testing --cov-report=html:testing\reports\python-coverage
   python testing\scripts\report_coverage.py
   ```

   Linux/macOS:

   ```bash
   export COVERAGE_FILE=testing/reports/.coverage
   python -m pytest -c testing/pytest.ini testing --cov=testing --cov-report=html:testing/reports/python-coverage
   python testing/scripts/report_coverage.py
   ```

   `python-coverage` is the Python test-harness coverage. The separate
   `coverage/index.html` and `coverage-summary.json` report V8 **function**
   coverage for TypeScript modules loaded by automated tests (not whole-app
   statement/branch coverage; untested UI modules are excluded).

5. **Verbose live output**

   Windows: `python -m pytest -c testing\pytest.ini testing -vv -s`

   Linux/macOS: `python -m pytest -c testing/pytest.ini testing -vv -s`

6. **Mock-only and optional live provider test**

   All tests use mocks by default; no internet, API keys, Supabase account or
   device is needed. To allow the Photon lookup case to call the real public
   provider, set `RUN_LIVE_TESTS=1`:

   Windows PowerShell:

   ```powershell
   $env:RUN_LIVE_TESTS = "1"
   python -m pytest -c testing\pytest.ini testing\integration -k IT_001 -vv
   Remove-Item Env:RUN_LIVE_TESTS
   ```

   Linux/macOS:

   ```bash
   RUN_LIVE_TESTS=1 python -m pytest -c testing/pytest.ini testing/integration -k IT_001 -vv
   ```

7. **Regenerate Excel and CSV files from the latest test results**

   Windows: `python testing\scripts\generate_excel.py`

   Linux/macOS: `python testing/scripts/generate_excel.py`

## Outputs

`testing/reports/` receives `Test_Cases.xlsx`, one CSV per workbook sheet,
`pytest-report.html`, `junit.xml`, the Python coverage report, and the V8
TypeScript function-coverage report. Automated result values are generated
from the latest pytest run. Cases that cannot run because a feature is absent
or requires a UI/device/credential remain Not Applicable or Not Run (manual);
they are not marked Pass.
