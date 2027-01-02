# Pass Runner

A phone-friendly page for planning drives with a trailer: safest route, pickups, stops, roads, cameras and forecast.

- `index.html` – layout and look
- `app.js` – the version before the compact layout, kept as it was. A phone that still has the old page saved asks for it by this name, so don't change or remove it
- `app2.js` – the version before Home, Trips, Drive and More, kept for the same reason
- `app3.js` – how it works, shared by every trip. The Trip section plans the whole run: drive out, pickups, overnight, drive home
- `trips/places.js` – stops and cameras shared by every trip
- `trips/<city>.js` – one file per destination: its routes, map lines and links
- `sw.js` – saves the app for use with no signal. New files the app needs go in its `CORE` list
- `helper/roads.py` – copies Washington, Montana, Idaho, Oregon and Utah road reports to the `data` branch. It needs the repository secrets `IDAHO_KEY`, `OREGON_KEY` and `UTAH_KEY`
- `tests/` – see below

## Branches

- `main` is the live app. Anything pushed there goes live, so only tested releases the owner approved go there.
- `dev` is where work happens. Its pages say "Preview, not live".
- `data` holds road reports only. The helper writes it.

## Tests

`python3 tests/test_app.py` runs the real page on saved weather and road reports with the clock frozen. `python3 tests/test_safety.py` starts from perfect weather, adds one fault at a time, and checks the headline never stays green. Both must pass before a release. They need Python Playwright with Chromium. `python3 tests/capture.py` saves a new set of real reports; the dates in the tests go with the saved set, so change them together.

## Adding a city

1. Make `trips/<city>.js` like `trips/chehalis.js` (stops and routes, then map lines and a saved forecast).
2. Add one `<script>` line for it in `index.html`, above `app3.js`, and its name in `sw.js`.
3. If it runs through a state the helper doesn't cover yet, add that state's road report to `helper/roads.py`, or list its 511 site under `links`.

After changing `app3.js` or a trip file, raise its `?v=` number in `index.html` so phones pick it up. If a change needs new parts on the page, give the script a new file name instead, and leave the old file in place.

No personal details, dates, lots or pickup information go in this repository; it is public.

## Road report refresh
`refresh/` is a small Cloudflare Worker that asks GitHub to run the Road helper when the reports are over 40 minutes old. Not switched on yet. Test it with `node refresh/test.mjs`.
`python3 tests/test_rescue.py` checks the rule for a refused state: its last good copy stays untouched, and new closures are only ever added.

## Everyday Drive
`everyday.js` holds saved places and errand runs, apart from the trip planner. Places live on the phone under `at-pl`, each with an ID that never changes. Test it with `python3 tests/test_everyday.py`.
`miles.js` is the mileage log (`at-mi`) and `costs.js` is receipts, fuel and trip costs (`at-ex`), with photos in the phone's own database (`pr-photos`). Each record has one home and an ID that never changes. Its `x` field holds the ID of the same record in another system, so a sync can match it without making a second copy. Test them with `python3 tests/test_miles.py` and `python3 tests/test_costs.py`.
