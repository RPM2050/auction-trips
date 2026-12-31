# Auction Trips

Test copy. A phone-friendly page for planning auction drives with a trailer: safest route, stops, roads, cameras and forecast.

- `index.html` – layout and look
- `app.js` – how it works, shared by every trip
- `trips/places.js` – stops and cameras shared by every trip
- `trips/<city>.js` – one file per destination: its routes, map lines and links
- `helper/roads.py` – copies Washington, Montana, Idaho, Oregon and Utah road reports to the `data` branch. It needs the repository secrets `IDAHO_KEY`, `OREGON_KEY` and `UTAH_KEY`

## Adding a city

1. Make `trips/<city>.js` like `trips/chehalis.js` (stops and routes, then map lines and a saved forecast).
2. Add one `<script>` line for it in `index.html`, above `app.js`.
3. If it runs through a state the helper doesn't cover yet, add that state's road report to `helper/roads.py`, or list its 511 site under `links`.

After changing `app.js` or a trip file, raise its `?v=` number in `index.html` so phones pick it up.

No personal details, dates, lots or pickup information go in this repository; it is public.
