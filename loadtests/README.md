# Load Testing

Uses k6 (https://k6.io) for load and stress testing.

## Quick Start

```bash
# Install k6 (Windows)
winget install k6

# Run smoke test
k6 run smoke.js

# Run stress test
k6 run stress.js
```

## Test Scripts

- `smoke.js` — Minimal smoke test (1 VU, 30s)
- `stress.js` — Ramp-up stress test (1→50 VU, 3min)
- `soak.js` — Endurance test (10 VU, 30min)

## Target Endpoints

| Endpoint | Description |
|---|---|
| `GET /api/v1/health` | Health check |
| `GET /api/v1/dashboard/summary` | Dashboard (authenticated) |
| `GET /api/v1/creator-brain/insights` | Creator Brain (authenticated) |

Run against staging: `k6 run -e BASE_URL=https://staging.example.com smoke.js`
