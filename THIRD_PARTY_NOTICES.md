# Third-party software and licences

Versions are those pinned in `backend/uv.lock` and `frontend/package-lock.json` (licences read from
the installed package metadata).

## Bundled

| Component | Version | Licence | Where |
|---|---|---|---|
| axe-core (Deque Systems) | 4.10.3 | MPL-2.0 | `backend/accesspath/vendor/axe.min.js`, unmodified; licence text in `backend/accesspath/vendor/axe-core-LICENSE.txt`. Source: https://github.com/dequelabs/axe-core |

## Python runtime dependencies

| Package | Version | Licence |
|---|---|---|
| fastapi | 0.116.1 | MIT |
| starlette (via fastapi) | 0.47.3 | BSD-3-Clause |
| uvicorn | 0.35.0 | BSD-3-Clause |
| playwright | 1.58.0 | Apache-2.0 (downloads Chromium, which has its own BSD-style licence) |
| pydantic | 2.12.5 | MIT |
| PyYAML | 6.0.4 | MIT |
| httpx | 0.29.0 | BSD-3-Clause |
| sse-starlette | 3.0.3 | BSD-3-Clause |
| anthropic (optional extra, not installed by default) | — | MIT |

Development: pytest 9.0.2 (MIT), pytest-asyncio 1.5.0 (Apache-2.0).

## Frontend

| Package | Version | Licence |
|---|---|---|
| react, react-dom | 18.3.1 | MIT |
| vite | 6.3.5 | MIT |
| @vitejs/plugin-react | 4.5.2 | MIT |
| typescript | 5.8.3 | Apache-2.0 |
| vitest | 3.2.4 | MIT |
| @testing-library/react / dom / jest-dom / user-event | 16.3.0 / 10.4.0 / 6.6.3 / 14.6.1 | MIT |
| jsdom | 26.1.0 | MIT |

## External services

OpenRouter (https://openrouter.ai) is used at run time for site exploration when
`OPENROUTER_API_KEY` is set. The default model is DeepSeek V4.1 Flash. Their terms of service
apply to those calls. No other external service is contacted. Agent browsers are restricted to
authorized origins.
