# Architecture and privacy model

## Data path

```mermaid
flowchart LR
    A[Original prompt or document] --> B[Loopback FastAPI]
    B --> C[Presidio and spaCy detect spans]
    C --> D[Browser review and exposure estimate]
    D --> E[Presidio transforms selected spans]
    E --> F[Sanitized prompt copied by user]
    F -. User pastes .-> G[External AI of choice]
    G -. User pastes reply .-> H[Local exact-token restore]
    E <--> I[Temporary server-memory map]
    I --> H
```

The release build is same-origin. The PowerShell and Command Prompt entry point is `start.cmd`, which serves only loopback. Vite development uses port 5173 and a local API proxy. Host checks and CORS allow the documented loopback hosts and ports. The API rejects foreign browser origins, screens mutation content types and counts received bytes before parsing. Responses include no-store cache directives and the release UI enforces a same-origin content security policy. React escapes prompt text and inserts highlights as text inside buttons. Access logs are disabled by the launcher, and errors omit raw request values and parser exceptions.

The app uses an installed spaCy model and brings up a degraded API/UI if the model cannot load. Presidio's email pattern uses the bundled public suffix snapshot with fetch and disk caching disabled. Document bytes go straight to the API in a bounded in-memory request. The application discards the bytes after extraction and the browser sends only the file type.

## Review and score

API spans are zero-based Unicode code point offsets with an exclusive end. The browser converts its selection from UTF-16 to those offsets. Detection filters by profile and confidence, then resolves overlaps by category specificity, confidence, span length and source position. A single accepted span can have one category and transformation. Manual selections can replace matching or fully contained detections. Partial overlap requires expanding the selection to cover the existing span.

Each category has a documented weight in [the catalog](../backend/app/catalog.py). For profile `p`, category `e`, and count `n_e` of accepted spans in that category:

```text
points = sum(base_weight[e] * profile_multiplier[p, group(e)] * sqrt(n_e)) + combination_points
score = min(100, floor(points + 0.5))
```

The default multiplier is 1. Where identity is present, a qualifying payment identifier adds 10 points, contact information adds 5, and a patient reference adds 8. The UI shows the largest category contributions and applied combinations. Scores 0–19 are Low, 20–44 Moderate, 45–74 High, and 75–100 Critical. A base weight of at least 20 counts as high sensitivity. The before score includes accepted spans. The after score includes accepted spans marked **Keep as-is**. **Ignore** removes a false positive from both scores and leaves the text as entered. Missed values, contextual identification and hidden document metadata are outside the estimate.

## Session mapping

A local tab receives a randomly issued UUID. It sends it in a dedicated header on map operations and keeps it in memory. Tokens contain a category prefix, a sequence for that category, and a randomly generated session discriminator. The same exact category and source value have one token for the session. New tokens skip matching literal sequences already present in an original. If a later original contains an already-issued token, the API asks the user to remove the token or use original text.

The map is bounded and updates atomically under a process lock. Idle maps expire after 30 minutes and are pruned on map access and on a periodic timer. Reset deletes the current UUID, aborts pending operations, clears UI data, and prevents requests for the deleted UUID from recreating it. Preview operations may create mappings even if the user never exports that preview. Use one server process for the MVP.

Restoration replaces only exact, standalone, known tokens in one pass. A recognizable modified token stays unchanged and produces an on-screen warning. Raw values in restored text are not parsed again. Mask and remove do not create map entries. Scans accept up to 40,000 code points and return at most 1,500 spans. Restoration accepts up to 120,000 code points to account for token expansion.

## HTTP endpoints

API schemas are available from `GET /openapi.json`. Calls with a JSON body use `Content-Type: application/json`. Use `X-PrivacyShield-Session` for sanitize, restore, and delete.

| Endpoint | Purpose |
| --- | --- |
| `GET /api/health` | App process liveness |
| `GET /api/ready` | Local analyzer readiness, with 503 when unavailable |
| `GET /api/catalog` | Categories, weights, profiles and input limits |
| `POST /api/analyze` | Text, optional categories, profile, threshold and default operator |
| `POST /api/documents?kind=pdf` (also TXT, CSV, DOCX, PNG, JPG or JPEG) | Extract raw bytes sent as `application/octet-stream` and return JSON |
| `POST /api/documents/progress?kind=pdf` (same formats) | Stream page progress, OCR status and final text or a user-facing error as newline-delimited JSON |
| `POST /api/session` | Create an in-memory session with an empty JSON object |
| `POST /api/sanitize` | Apply reviewed spans and calculate before/after exposure |
| `POST /api/restore` | Restore known tokens and return warnings |
| `DELETE /api/session` | Invalidate the current mapping |

The recovery path for an expired UUID is to start a new session and sanitize the original input again. Older replies belong to the expired map.

