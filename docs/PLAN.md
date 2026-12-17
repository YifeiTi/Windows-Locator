# Window Locator — Project Plan

## 1. What we're building

A web app for a window store, used from phones on the store floor and from a computer for setup.
It installs to a phone's home screen (PWA), so no app store is involved.

1. **Store map.** The store's floor plan, drawn to rough scale. Each storage location (rack,
   wall, bay, shelf) is a zone. Tap a zone to see every window stored there.
2. **Search.** Type a size like `35 1/2 x 59 1/2`, or a brand, type, or customer/job reference.
   Matching zones light up on the map and results are listed by location.
3. **Photo scan.** Standing at a location, take a few photos. An AI reads the windows' size
   labels and details, the user confirms on one review screen, and that location's inventory
   updates.

Users: the owners plus maybe 1–3 staff. Expect a few hundred windows and 10–40 locations.

## 2. Key decisions and why

**D1. The AI proposes; a person confirms.** Nothing from a photo reaches inventory without the
review screen. A wrong size in inventory is worse than a missing entry, because someone will
sell or install the wrong window based on it. The review screen is designed so confirming a
good scan takes one tap per window.

**D2. Read labels; don't measure geometry.** The reliable path is reading the size printed on a
manufacturer label, sticker, or tag. Vision models are good at that. Estimating size from the
image itself is not reliable: perspective, lens distortion, windows leaning at angles, and no
known scale reference produce errors of inches, while window sizes matter to 1/8". So a
visual estimate is shown as a hint ("≈ 36 × 60, measure to confirm") and never prefilled into a
size field. The store's windows do have size labels (confirmed); some will be blurry or
partly covered in photos, which D11 handles.

**D11. Every detection says how readable its label was, and the UI shows it on the photo.** Each
window gets a readability rating (`clear`, `uncertain`, `unreadable`, `no_label_visible`) with
reasons (blurry, glare, covered, cut off, steep angle, too far, damaged label). The review
screen outlines each window on the photo in green, amber, or red, so the owners can see at a
glance which windows need a closer look and can retake a close-up of just those.

Readability is decided by structural signals the server checks, not by the model's confidence
number, because self-reported confidence is poorly calibrated. The main signal: the model
transcribes the size character by character and writes `?` for any character it can't make out
(`35 ?/2 x 59 1/2`). Any `?`, an impossible fraction, or a missing half of the size makes the
reading `uncertain` or `unreadable` no matter how confident the model says it is. The most
dangerous error is a partly hidden fraction read as a whole number (`35 1/2` read as `35`), so
the prompt and the validation both target it.

**D3. The person picks the location; the AI only extracts windows.** A scan always starts from a
location: tap it on the map, or scan the QR sticker posted on that rack. Inferring location from
a photo would be unreliable and unnecessary.

**D4. Stack.** FastAPI + PostgreSQL + SQLAlchemy 2 + Alembic on the backend; a React + TypeScript
+ Vite single-page app on the frontend. In production FastAPI serves the built SPA, so there is
one origin, one container, no CORS, and simple cookie auth. Server-side rendering buys nothing
for a logged-in internal tool.

**D5. Sizes are integer sixteenths of an inch.** No floats. One module parses and formats. The
API returns display strings so the frontend never does fraction math.

**D6. Inventory rows are stacks.** A row is "N identical windows at one location". Moving part of
a stack splits it; moving into a location that has an identical stack merges into it. This
matches how windows sit in racks and keeps the list short.

**D7. Every change is logged.** Each mutation writes an `inventory_events` row (who, what, when,
manual or scan). It's cheap, and it answers "who moved the 36 × 60?" and makes mistakes
recoverable by hand.

**D8. The map is data, rendered as SVG.** Zones are axis-aligned rectangles in feet within the
store outline. The SVG `viewBox` scales to any screen. The owner can upload a photo of a
hand-drawn floor plan as a background to trace zones over.

**D9. Keep the moving parts few.** No native app, no offline mode, no Redis or Celery, no
microservices. Photo processing runs as a FastAPI background task and the client polls for
status. Revisit only if it actually hurts.

**D10. Removing a window must be the fastest action.** The inventory is only useful if it stays
true. "Sold / removed" and "Move" must each take two taps from the location panel.

## 3. Assumptions to check with the owners before Milestone 1

1. ~~Do most windows carry a size label?~~ Answered: yes. Some will be blurry or covered in
   photos (see D11). Still worth asking: what do the labels look like? Bring 3–4 photos of real
   labels to Milestone 6 so the prompt can name the common formats.
2. Are windows general stock, or ordered for specific customers and waiting to be installed? If
   the latter, the `reference` field (customer or job name) becomes a primary search field.
3. When someone asks "do we have a 36 × 60?", do they mean the unit size or the rough opening?
4. Roughly how many locations and windows? More than about 20 zones means the phone map needs
   pinch-zoom (planned as part of Milestone 3 if so).
5. Who will use it, and on which phones?

## 4. Architecture

```
Phone / computer browser (React PWA)
   │  HTTPS, same origin, httpOnly session cookie
   ▼
FastAPI  ── /api/*  JSON API
   │      ── /*      built SPA (production only; Vite dev server in development)
   ├── PostgreSQL 16 (+ pg_trgm): layout, locations, items, events, scans, users
   ├── Photo storage: local disk in dev, private S3 bucket in prod (same interface)
   └── Vision model via VisionExtractor interface
         ├── GeminiExtractor (real)
         └── MockExtractor (tests and frontend development)
```

### Repo layout

```
window-locator/
  AGENTS.md
  README.md
  Makefile
  docker-compose.yml          # postgres for dev; app + caddy under the "prod" profile
  .env.example
  .github/
    pull_request_template.md
    workflows/ci.yml
  docs/
    PLAN.md
    COLLABORATION.md          # how Claude Code and Codex share this repo
    ASSIGNMENTS.md            # who builds and reviews each milestone (human-owned)
    DECISIONS.md              # decisions made during milestones
    handoff/claude.md
    handoff/codex.md
  scripts/
    agent_setup.sh            # prepares a Docker-less container for cloud agents
  backend/
    pyproject.toml
    alembic.ini
    alembic/versions/
    app/
      main.py                 # app factory, routers, SPA static serving in prod
      config.py               # pydantic-settings
      db.py                   # engine, session, naming convention, Base
      cli.py                  # create-user, seed
      models/                 # SQLAlchemy models, one file per aggregate
      schemas/                # Pydantic request/response models
      api/                    # routers: auth, layout, locations, items, search, scans, events, photos
      services/
        dimensions.py         # the ONLY place sizes are parsed/formatted
        inventory.py          # create/update/move/split/merge/adjust/remove + events
        search.py
        layout.py
        scans.py              # scan pipeline orchestration, validation, matching, commit
        storage.py            # LocalStorage / S3Storage behind one Protocol
        vision/
          base.py             # VisionExtractor Protocol + ExtractionResult models
          prompt.py           # prompt text + PROMPT_VERSION
          gemini.py
          mock.py
    scripts/
      eval_vision.py          # accuracy check against real labeled photos
    tests/
      fixtures/
  frontend/
    package.json
    vite.config.ts
    src/
      api/                    # generated types + thin fetch client
      app/                    # router, layout shell, auth guard
      features/
        map/                  # StoreMap (SVG), zone rendering, highlight, pan/zoom
        location/             # LocationPanel, item list, add/edit/move/remove forms
        search/
        scan/                 # capture, upload, polling, review
        layout-editor/
        history/
      components/             # small shared pieces (Button, Sheet, Toast, SizeInput)
```

## 5. Data model

All tables have `created_at` and `updated_at` (timestamptz, server defaults) unless noted.
Primary keys are UUIDs except `inventory_events` (bigserial).

### store_layout (single row)
| column | type | notes |
|---|---|---|
| id | int pk | always 1 |
| width_ft, height_ft | numeric(6,1) | store outline, default 60 × 40 |
| background_key | text null | storage key of traced floor-plan image |
| background_opacity | numeric(3,2) | default 0.35 |

### locations
| column | type | notes |
|---|---|---|
| id | uuid pk | |
| code | text unique | short, printed on QR sticker: `A1`, `BACK-WALL` |
| name | text | "Rack A, left side" |
| kind | enum | rack, wall, floor, shelf, other |
| x_ft, y_ft, w_ft, h_ft | numeric(6,1) | rectangle in store coordinates, origin top-left |
| color | text null | optional override of the kind's default fill |
| notes | text null | |
| archived_at | timestamptz null | archive instead of delete; only allowed when empty |

### items (inventory stacks)
| column | type | notes |
|---|---|---|
| id | uuid pk | |
| location_id | uuid fk | |
| quantity | int | check > 0 |
| width_16ths, height_16ths | int | unit size; check between 128 (8") and 2304 (144") |
| ro_width_16ths, ro_height_16ths | int null | rough opening, if the label lists it |
| perimeter_16ths | int generated | `2 * (width + height)`, stored; useful for perimeter-based pricing later |
| window_type | enum | double_hung, single_hung, slider, casement, awning, picture, bay_bow, specialty, other, unknown |
| brand, series | text null | |
| frame_material | text null | vinyl, wood, aluminum, fiberglass, composite |
| color, glass, grid | text null | free text (e.g. "Low-E argon", "colonial 6/6") |
| reference | text null | customer, job, PO, or product code; searchable |
| notes | text null | |
| primary_photo_key | text null | |

Indexes: `(width_16ths, height_16ths)`, `location_id`, GIN trigram on `brand`, `series`,
`reference`, `notes`.

**Stack identity** (used for merge): same `location_id`, width, height, `window_type`, `brand`,
`series`, `frame_material`, `color`, `glass`, `grid`, `reference`, comparing nulls as equal and
text case-insensitively after trimming. Implemented in `services/inventory.py`, not as a DB
constraint.

### inventory_events
| column | type | notes |
|---|---|---|
| id | bigserial pk | no updated_at |
| item_id | uuid null | not a cascading FK; history survives deletes |
| action | enum | create, update, move, adjust, remove |
| reason | enum null | for remove/adjust: sold, removed, damaged, correction |
| from_location_id, to_location_id | uuid null | |
| qty_delta | int null | |
| before, after | jsonb null | item snapshot |
| source | enum | manual, scan |
| scan_id | uuid null | |
| user_id | uuid fk | |

### scans, scan_photos, scan_detections
`scans`: id, location_id, created_by, status (`uploading`, `processing`, `ready_for_review`,
`committed`, `failed`, `discarded`), provider, model, prompt_version, error, committed_at.

`scan_photos`: id, scan_id, storage_key, width_px, height_px, position, kind (`overview` or
`closeup`), for_detection_id (uuid null, set for a close-up retake of one window), photo_issues
(jsonb, from the model: blur, glare, too dark).

`scan_detections`: id, scan_id, photo_id, bbox (jsonb null, normalized 0–1),
label_bbox (jsonb null, the label's box, used to show a zoomed label crop),
raw (jsonb, the model's exact output for this window), the same size and detail fields as
`items` (all nullable), label_text, size_transcription (text, with `?` for unreadable
characters), measurement_source (`label`, `visual_estimate`, `none`),
readability (`clear`, `uncertain`, `unreadable`, `no_label_visible`; the server's final rating
after validation), readability_reasons (jsonb array of `blurry`, `glare`, `covered`, `cut_off`,
`steep_angle`, `too_far`, `damaged_label`, `ambiguous_sizes`, `invalid_value`),
model_readability (what the model said, kept for the eval), confidence (numeric 0–1),
needs_attention (bool), possible_duplicate_of (uuid null),
match_item_id (uuid null, an existing stack at this location that looks identical),
decision (`pending`, `accept_new`, `accept_merge`, `reject`), resulting_item_id (uuid null).

### users
id, email (unique, citext), name, password_hash (argon2), role (`owner`, `staff`),
last_login_at. No public signup; the owner creates users with `python -m app.cli create-user`.

## 6. API

All endpoints are under `/api`, JSON, and require the session cookie except login and health.
Item responses always include `size_display` (`"35 1/2 × 59 1/2"`) and `ro_display` (or null).
Size inputs are accepted as strings (`"35 1/2"`) and parsed server-side; bad input returns 422
with a message the UI can show directly.

| method & path | purpose |
|---|---|
| `GET /health` | liveness |
| `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` | session |
| `GET /layout` | store outline, background, all active locations with `stack_count` and `window_count`. One call draws the map. |
| `PUT /layout` | owner only. Bulk upsert of outline and zones from the editor, in one transaction. |
| `POST /layout/background` | owner only. Upload the traced floor-plan image. |
| `GET /locations/{id}` | location plus its items |
| `POST /locations`, `PATCH /locations/{id}` | owner only |
| `POST /locations/{id}/archive` | owner only; 409 if not empty |
| `POST /items` | add a stack (merges if an identical stack exists; response says which) |
| `PATCH /items/{id}` | edit details |
| `POST /items/{id}/move` | body `{to_location_id, quantity}`; splits/merges |
| `POST /items/{id}/adjust` | body `{delta, reason}`; reaching 0 removes the stack |
| `GET /search` | `q`, `tol` (`exact`, `quarter`, `half`, `inch`; default `quarter`), `type`, `swap` (bool) |
| `POST /scans` | body `{location_id}` |
| `POST /scans/{id}/photos` | multipart, one photo per request, up to 6 per scan, 10 MB max |
| `POST /scans/{id}/process` | starts background processing |
| `GET /scans/{id}` | status, photos, detections, and current items at the location (for the diff) |
| `PATCH /scans/{id}/detections/{det_id}` | edit fields or set decision |
| `POST /scans/{id}/detections/{det_id}/retake` | multipart close-up of one window's label; re-reads that one window and updates the detection in place (status returns to `processing` for that detection only) |
| `POST /scans/{id}/commit` | applies accepted detections in one transaction; 409 if already committed |
| `POST /scans/{id}/discard` | |
| `GET /events` | filters: `location_id`, `item_id`, `user_id`, paginated |
| `GET /photos/{key}` | auth-checked; streams locally, redirects to a short-lived presigned URL on S3 |

## 7. Search

`services/search.py` parses the query into an optional size filter plus optional text terms.

**Size patterns** (case-insensitive, whitespace-tolerant): `<dim> <sep> <dim>` where `sep` is
`x`, `×`, `*`, or `by`, and `dim` is any of `36`, `35.5`, `35 1/2`, `35-1/2`, `35½`, optionally
followed by `"` or `in`. A single dimension (`36`) matches width or height.

**Text** is everything else, matched with trigram/ILIKE against brand, series, reference, notes,
color, glass, window type, and location code and name. `andersen 36x60` applies both filters.

**Tolerance** defaults to ±1/4". Orientation matters (a 36 × 60 is not a 60 × 36), so
`swap=true` is opt-in. Ordering: exact matches first, then by `|Δw| + |Δh|`, then quantity.

**Response** is grouped by location: `{total, groups: [{location: {id, code, name}, items: [...]}]}`.
The frontend uses the location ids to highlight zones.

## 8. Frontend

### Screens
- `/login`
- `/` **Map.** Full-width SVG map. Each zone shows its code and window count. A search bar is
  pinned on top ("Where is it?"). Tapping a zone opens the location panel: a bottom sheet under
  768px wide, a right-side panel above. Search results highlight zones in safety yellow and
  list below the bar.
- `/locations/:id` **Location panel** (same screen, URL-driven so QR stickers deep-link here).
  Lists stacks with the size large and bold, then type, brand, and quantity. Actions per stack:
  Move, Sold / removed, Edit, and +/− quantity. Panel actions: Add window, Scan windows here.
  Moving offers a destination list and also accepts a tap on the map.
- `/scan/:id` **Scan flow:** capture → upload → processing → review → done.
- `/admin/layout` **Layout editor** (owner): add a zone, drag to move, drag a corner to resize,
  snap to a 0.5 ft grid, rename, set kind and color, archive (empty zones only), upload and fade
  a background image, Save. Uses pointer events so it works with touch and mouse. A "Print QR
  labels" page renders one label per location (code, name, QR linking to `/locations/:id`) with
  print CSS.
- `/history` event log, filterable by location and person.

### Map rendering
`StoreMap` takes the layout and renders `<svg viewBox="0 0 width_ft height_ft">`. Zones are
`<rect>` with a text label; selected and highlighted states change stroke and fill. If there are
more than about 20 zones, add pinch-zoom and pan by manipulating the viewBox (no library).

### Camera and uploads
Use `<input type="file" accept="image/*" capture="environment">`, one photo per pick with an
"Add another photo" button (up to 6). This opens the camera directly on phones and, unlike
`getUserMedia`, doesn't require HTTPS, so it works when testing on a real phone over the local
network. Before uploading, decode with `createImageBitmap`, draw to a canvas capped at 2048 px on
the long edge, and re-encode as JPEG at quality 0.85. That cuts upload size, normalizes iPhone
HEIC, and strips EXIF location data. Show per-photo upload progress.

### Data fetching
TanStack Query. After any mutation, invalidate `layout` (counts) and the affected location(s).
Poll `GET /scans/{id}` every 2 s while processing; stop on `ready_for_review` or `failed`, and
give up after 2 minutes with a retry button.

## 9. AI scan pipeline

### Flow
1. From a location, "Scan windows here" → `POST /scans`.
2. Take 1–6 overview photos → each uploaded and stored. Photo tips above the camera button: get
   close enough to read the labels, one stack per photo, avoid glare. After each shot the
   browser runs a quick blur check (see "Instant blur warning") and offers a retake.
3. `POST /process` → background task. For each photo: call `VisionExtractor.extract()`, run the
   readability rules below on each detected window, flag possible cross-photo duplicates, match
   against existing stacks at this location, save detections. Status becomes
   `ready_for_review` (or `failed` with a readable error).
4. Review screen (details in "Review screen" below): the photo with every window outlined by
   readability color, then one card per window, the ones that need a closer look first.
5. Optional: for any amber or red window, "Retake close-up" → one close-up photo of that label →
   `POST /detections/{id}/retake` → the window is re-read in close-up mode and its card updates.
6. `POST /commit` → one transaction: create or merge stacks for accepted cards, write events
   with `source=scan` and the scan id, mark the scan committed. Cards left undecided are not
   saved; the confirm dialog says how many. Committing twice returns 409.

### Readability rules (server-side, after the model responds)
The model gives its own rating; the server can only keep it or downgrade it, never upgrade.
Rules run in `services/scans.py`, are pure functions, and each one has a unit test.

- **clear** requires all of: the model rated it clear; `size_transcription` has no `?`; width
  and height both parse with `dimensions.py`; both are within 8"–144"; every fraction has
  denominator 2, 4, 8, or 16 and is less than 1; the parsed transcription equals the parsed
  width and height fields; and the label isn't ambiguous between unit size and rough opening.
- **uncertain** if any of: the model rated it uncertain; the transcription contains `?`; an
  impossible fraction (like `1/3` or `5/4`); transcription and fields disagree; size confidence
  below 0.6; two unlabeled size pairs on one label (`ambiguous_sizes`). Also: a **whole-number
  size with any of `blurry`, `covered`, `cut_off`, or `damaged_label`** is downgraded to
  uncertain, because a hidden or smeared fraction is the most likely misread.
- **unreadable** if the model rated it unreadable, or a label is visible but neither dimension
  can be parsed.
- **no_label_visible** if the model saw no label on that window. Any `visual_estimate` lands
  here or in unreadable and is shown only as a hint.
- Each downgrade appends its reason to `readability_reasons` (`invalid_value` for impossible or
  out-of-range numbers). The model's original rating is kept in `model_readability`.
- Two detections in the same scan with the same `label_text`, or the same size and type from
  different photos → the second gets `possible_duplicate_of` and defaults to Reject.
- Store the model's raw output per detection for debugging and prompt iteration.

### Review screen
**Photo with outlines.** Each overview photo is shown with every detected window outlined:
green for clear, amber for uncertain, red for unreadable or no label. Each outline has a small
number matching its card, because the owners need to connect a box on the photo to a card. Tap
an outline to jump to its card; tap a card's photo to jump back. Detections without a bbox say
"Position in photo unknown" on the card.

**Summary line** above the cards, in plain words: "Found 5 windows. 3 read clearly. 2 need a
closer look." Cards are sorted amber and red first, then green.

**Green card (clear):** size fields prefilled, small label crop shown beside them for a
glance-check, match hint if it looks like an existing stack ("Same as 35 1/2 × 59 1/2
double-hung here (2). Add to that?", default merge). One tap to Accept. An "Accept all clear
windows" button at the top handles a good scan in one tap.

**Amber card (uncertain):** a large zoomed crop of the label (from `label_bbox`, falling back to
the window bbox, then the full photo). The model's reading is shown with unreadable characters
highlighted in signal red (`35 ?/2 × 59 1/2`). The reasons are shown in words ("Label is
blurry", "Part of the label is covered"). Size fields start **empty**. Actions: Retake close-up,
type the size, Reject, and "Use this reading" — shown only when the transcription has no `?`
(for example, it was downgraded for blur but every character was read), and it copies the
reading into the fields so the person still sees and saves it deliberately.

**Red card (unreadable or no label):** zoomed crop, reasons, any visual estimate as a hint
("≈ 36 × 60, measure to confirm"), empty size fields. Actions: Retake close-up, type the size,
Reject. If a close-up retake is also unreadable, the card says "Still can't read this label.
Measure the window and type the size."

**Every card:** editable type, brand, and other fields; can't be accepted without a size.

**Below the cards:** "Already here but not in these photos": existing stacks at this location
that no detection matched. Informational, with an optional per-stack "Sold / removed" tap.
Never auto-removed, because the photos may not have covered everything.

### Instant blur warning (client-side)
Right after each photo is taken, before upload: downscale to about 512 px, convert to grayscale,
and compute the variance of a Laplacian filter in a small canvas routine (no library). Below a
threshold, show "This photo looks blurry. Retake it?" with Retake and Use anyway. Never block.
The threshold is a constant in one file; log the values during the eval and tune it from real
store photos. This catches whole-photo blur in a second, without waiting on the AI.

### Interface
```python
class VisionExtractor(Protocol):
    provider: str
    model: str

    def extract(self, image: bytes, mime_type: str,
                mode: Literal["overview", "closeup"] = "overview") -> ExtractionResult: ...
```
`closeup` mode uses the close-up prompt and expects exactly one window. Provider and model come
from env (`VISION_PROVIDER=gemini|mock`, `VISION_MODEL`, `GEMINI_API_KEY`). Use the official
Google Gen AI Python SDK with structured JSON output, passing the Pydantic model below as the
response schema, temperature 0. Check the current SDK docs for the right vision-capable model
name and schema support; don't hardcode the model in code. 60 s timeout, one retry on timeout
or 5xx. `MockExtractor` returns deterministic fixtures that include at least one window of each
readability level, so the review screen can be built and tested without API calls.

### Output schema (source of truth; adapt syntax to what the SDK accepts)
```python
WindowType = Literal["double_hung", "single_hung", "slider", "casement", "awning",
                     "picture", "bay_bow", "specialty", "other", "unknown"]
Readability = Literal["clear", "uncertain", "unreadable", "no_label_visible"]
ReadabilityReason = Literal["blurry", "glare", "covered", "cut_off", "steep_angle",
                            "too_far", "damaged_label", "ambiguous_sizes"]

class DetectedWindow(BaseModel):
    bbox: list[int] | None            # window box [ymin, xmin, ymax, xmax], each 0–1000
    label_bbox: list[int] | None      # the size label's box, same format
    readability: Readability
    readability_reasons: list[ReadabilityReason]
    label_text: str | None            # all text read from the label, ? for unreadable chars
    size_transcription: str | None    # just the size as printed, ? for each unreadable char
    measurement_source: Literal["label", "visual_estimate", "none"]
    width: str | None                 # as written, e.g. "35 1/2"; null if any char is unclear
    height: str | None
    ro_width: str | None              # rough opening, only if labeled as such
    ro_height: str | None
    window_type: WindowType
    brand: str | None
    series: str | None
    frame_material: str | None
    color: str | None
    glass: str | None
    grid: str | None
    product_code: str | None
    partially_visible: bool
    confidence: float                 # 0–1, confidence in the size specifically
    notes: str | None

class ExtractionResult(BaseModel):
    windows: list[DetectedWindow]
    photo_issues: list[str]           # e.g. "glare on left labels", "too dark"
```

### Overview prompt (store as `PROMPT_VERSION = "v2"` in `prompt.py`)
```
You are reading inventory data from a photo taken inside a window store. The photo shows one
or more new window units, usually leaning in racks or stacked. Almost every window has a
manufacturer label or sticker that shows its size. Some labels will be blurry, at an angle,
covered by another window, or cut off by the edge of the photo.

Return one entry for each distinct physical window you can see, including windows whose label
you cannot read. Being honest about what you cannot read matters more than reading everything.

Reading the size:
- Window sizes are printed width × height in inches, often with fractions (35 1/2 x 59 1/2).
- In size_transcription, copy the size exactly as printed, one character at a time. Write ?
  for every character you cannot clearly make out. Example: "35 ?/2 x 59 1/2". Do not fill in
  a character from context or from other windows.
- Fill width and height only if every character of that dimension is clear. Report them as
  strings exactly as written. Do not convert or round.
- If part of the label could be hidden, check whether a fraction might be covered. If it
  might, use ? for it rather than reporting a whole number.
- If the label shows both a unit size and a rough opening (R.O.), put the unit size in
  width/height and the rough opening in ro_width/ro_height. If you cannot tell which is which,
  put both in label_text, leave the size fields null, and add "ambiguous_sizes".

Readability, for each window:
- "clear": you can read every character of the size with no doubt.
- "uncertain": you can read some or most of the size but at least one character is in doubt.
- "unreadable": a label is visible but you cannot read the size.
- "no_label_visible": you cannot see a label on this window.
- In readability_reasons, list every cause that applies: blurry, glare, covered, cut_off,
  steep_angle, too_far, damaged_label, ambiguous_sizes.
- Set measurement_source to "label" only when the size came from a label you read.
- If no size is readable, you may give a rough estimate from proportions with
  measurement_source "visual_estimate" and confidence no higher than 0.3. Otherwise "none".

Other fields: fill only what is printed or clearly visible; null when unknown; "unknown" for
window_type if you can't tell.

bbox: the window's box as [ymin, xmin, ymax, xmax] scaled 0–1000. label_bbox: the size label's
box in the same format, or null if no label is visible. Set partially_visible to true for
windows cut off at the frame edge. List problems with the whole photo in photo_issues.
```

### Close-up prompt (same version)
```
This is a close-up photo of the size label on one window in a window store. Return exactly one
window entry. Apply the same rules for size_transcription, ? characters, width and height,
rough openings, readability, and readability_reasons as for a full photo. bbox may be null;
set label_bbox to the label's box in this photo.
```

### Evaluation (do this early in Milestone 6, not at the end)
Collect 15–30 real photos from the store into `backend/tests/fixtures/scan_photos/`
(gitignored), deliberately including blurry, angled, and partly covered labels, plus a few
close-ups. `truth.json` records for each window its true size (measured or read from the label
in person) and whether a person could read the label in that photo.

`scripts/eval_vision.py` runs the live extractor and the server's readability rules, then
reports per prompt version and model:
- **Clear-but-wrong rate:** rated clear after server rules, but the size is wrong. This is the
  number that matters most, because these sizes are prefilled. Target: zero on the eval set.
- **Flag rate on hard labels:** of the windows a person couldn't read in that photo, the share
  rated uncertain, unreadable, or no label. Target: all of them.
- **Over-flagging rate:** rated amber or red, but the reading was actually correct. Too high
  means needless retakes; tune the prompt or rules if it passes about 30%.
- **Recall:** windows found ÷ windows present.
- A 4 × 2 table of final readability versus correct/incorrect, and which server rule caused
  each downgrade.
- The blur-check value for each photo, to set the client-side threshold.

Rerun whenever the prompt, the model, or a readability rule changes.

## 10. Auth and security

- argon2 password hashes. Session JWT in an httpOnly, Secure (prod), SameSite=Lax cookie with a
  30-day sliding expiry, because the owners shouldn't have to log in every day.
- Mutating requests must carry an `X-Requested-With: fetch` header (simple CSRF guard on top of
  SameSite, since everything is same-origin).
- Roles: owner (layout editor, users, archive locations) and staff (everything else). Enforced
  in the API with a dependency; the UI hides what the role can't do.
- Login rate limit: 10 attempts per 15 minutes per IP+email, in memory.
- Uploads: verify the image with Pillow, enforce size limits, store under random keys.
- The vision API key lives only on the server.

## 11. Deployment

- One Docker image, multi-stage: Node builds the SPA, then a Python image runs Uvicorn and serves
  the API plus static files. `alembic upgrade head` runs on container start.
- One small AWS Lightsail or EC2 instance running docker compose: app, Postgres (named volume),
  and Caddy for automatic HTTPS on a subdomain of the store's domain.
- Photos in a private S3 bucket. Nightly `pg_dump` to S3 with a 30-day lifecycle rule. Test a
  restore once before calling it done.
- GitHub Actions: lint and test on every push; on `main`, build and push the image, then SSH
  deploy (`docker compose pull && docker compose up -d`).
- PWA manifest and icons so it installs to the home screen.

## 12. Milestones

Each milestone ends with the report described in AGENTS.md and a stop for review.

### M0 — Scaffold
Repo layout from §4. FastAPI app with `GET /api/health`. pydantic-settings config. SQLAlchemy
engine/session and the Alembic setup with a constraint naming convention. docker compose with
Postgres 16 and `pg_trgm` enabled. Vite + React + TS + Tailwind, dev proxy for `/api`. Makefile
targets. ruff, ESLint, pytest with a Postgres test database, Vitest. GitHub Actions running lint
and tests with a Postgres service.
`.gitignore` covers `.env`, `.consult/`, `node_modules/`, virtualenvs, build output, local
photo storage, and `backend/tests/fixtures/scan_photos/`. Ports and the compose project name come from `.env` (`DB_PORT`, `API_PORT`, `WEB_PORT`,
`COMPOSE_PROJECT_NAME`) so two clones can run side by side. Tests read `DATABASE_URL` /
`TEST_DATABASE_URL` from env and don't assume Docker. `scripts/agent_setup.sh`: idempotent
setup for a fresh Ubuntu container without Docker (used as the Codex cloud setup script and by
cloud agents): installs Python and Node dependencies, installs and starts PostgreSQL 16 via apt
if no database is reachable, enables `pg_trgm`, and creates the dev and test databases.
Done when: `make dev` shows a page that displays the health check result; `make test` and CI
are green; `bash scripts/agent_setup.sh && make test` passes in a fresh `ubuntu:24.04`
container with no Docker inside it; two clones with different `.env` ports run `make dev` at
the same time.

### M1 — Data model and dimensions
Models and the first migration for every table in §5. `services/dimensions.py` with
`parse_dim`, `parse_size`, `format_dim`, `format_size`; round to the nearest 1/16 and reduce
fractions (`8/16` → `1/2`). Table-driven tests with at least 30 cases, including `35½`,
`35-1/2`, `35 1/2"`, `35.5`, `35.125`, `35 9/16`, `1/2`, ` 36 X 60 `, `36 by 60`, `36*60`,
and rejects for empty strings, negatives, `abc`, and `3' 0"` (feet aren't supported in v1).
A seed command that loads 10–12 zones and about 30 sample windows, safe to run twice.
Done when: upgrade from an empty DB and downgrade to base both work; tests pass; seed is
idempotent.

### M2 — Inventory and locations API
Layout, locations, items, and events endpoints from §6 (auth is stubbed with a fixed dev user
until M8). All mutations through `services/inventory.py`. Tests cover: partial move splits a
stack; moving into an identical stack merges; adding an identical stack merges; adjusting to
zero removes and logs `remove`; every mutation writes exactly one event with correct before and
after; archiving a non-empty location returns 409.
Done when: the endpoints appear in `/docs` and tests pass.

### M3 — Map and location panel
Generated API types. `StoreMap` SVG from `GET /layout` with codes and counts. Location panel
(bottom sheet on phone, side panel on desktop), URL-driven. Add window form with a `SizeInput`
that accepts typed fractions and shows the server's validation message. Edit, +/−, Sold /
removed, Move (list, plus tap on map). Pinch-zoom if seed data shows it's needed.
Done when: at 390px and 1280px you can open a zone, add, edit, move, and remove a window, and a
refresh keeps you on the same location.

### M4 — Search
`services/search.py` per §7 with tests for each pattern, tolerance levels, swap, mixed text and
size, and ordering. Search bar on the map screen, debounced 250 ms, zone highlighting, grouped
results, tap a result to open its location.
Done when: `35 1/2 x 59 1/2` finds a 35 7/16 × 59 1/2 at the default tolerance but not at
`exact`; `andersen` finds by brand; matching zones light up.

### M5 — Layout editor and QR labels
Editor per §8 with a single bulk save. Background image upload with opacity. Printable QR label
page.
Done when: a store layout can be built from scratch on a desktop, persists, and scanning a
printed QR code with a phone camera opens the right location.

### M6 — Scan pipeline (backend)
`storage.py` (local and S3), scan endpoints including close-up retake, background processing,
`VisionExtractor` with overview and close-up modes, `GeminiExtractor`, `MockExtractor`, the
readability rules from §9 (each with a unit test, including the whole-number-with-blur
downgrade and the never-upgrade rule), matching, duplicate flagging, transactional commit.
`scripts/eval_vision.py`. All default tests use the mock; one `@pytest.mark.live` test.
Done when: the full create → upload → process → retake → commit flow passes in tests with the
mock; commit is idempotent; an eval run on real store photos is reported with all §9 metrics,
and the clear-but-wrong rate is zero on that set.

### M7 — Scan UI
"Scan windows here" entry point, capture with client-side resize and the instant blur warning,
upload progress, processing state with timeout, the review screen per §9 (photo outlines in
readability colors with numbered markers linked to cards, summary line, amber/red cards first,
zoomed label crops, highlighted `?` characters, "Accept all clear windows", close-up retake),
"already here but not in these photos" list, commit, success toast, refreshed location panel.
Done when: on a real phone, a scan that includes at least one hard-to-read label can be
reviewed, the hard one retaken as a close-up, and everything committed. Amber and red cards
never start with prefilled sizes. Outline colors are also distinguishable without color
(solid, dashed, dotted strokes) for color-blind users.

### M8 — Auth, roles, history
Users, login page, cookie sessions, role guards on API and UI, `create-user` CLI, CSRF header,
login rate limit, history page with names.
Done when: signed-out users are sent to login; staff get 403 on owner endpoints and don't see
the layout editor; every event shows who made it.

### M9 — Deploy and PWA
Dockerfile, prod compose with Caddy, S3 storage and backups, GitHub Actions deploy, PWA
manifest and icons, owner accounts created.
Done when: the app is reachable over HTTPS from a phone, installs to the home screen, a backup
lands in S3, and a restore has been tested.

## 13. Prompts for the coding agents

All prompts, for both Claude Code and Codex, are in `docs/COLLABORATION.md`, along with the setup
steps, the per-milestone loop, and how to resolve merge conflicts.

## 14. Out of scope for v1

Pricing and quotes, sales and checkout, multiple stores, offline mode, native apps, reading
manufacturer barcodes, and automatic removal of windows not seen in a scan.

## 15. Risks

- **A blurry or covered label is misread as clear** (worst case: a hidden fraction read as a
  whole number). Mitigations: `?` transcription, server rules that only downgrade, the
  whole-number-with-blur rule, label crops on green cards, and the clear-but-wrong eval metric.
- **Too many windows flagged**, so the owners start skipping the review. Mitigations: the
  over-flagging metric, "Accept all clear windows", and close-up retakes instead of measuring.
- **The inventory drifts from reality** because recording removals is tedious. Mitigation: D10,
  plus the "already here but not in these photos" list doubling as a quick audit.
- **Phone map too cramped.** Mitigation: pinch-zoom, short zone codes, search as the main entry.
- **Model or SDK changes.** Mitigation: the `VisionExtractor` interface, model name in env, and
  the eval script to compare before switching.
