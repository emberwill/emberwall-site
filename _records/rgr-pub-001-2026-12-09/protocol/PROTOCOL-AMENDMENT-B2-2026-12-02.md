# RGR-PUB-001 amendment B2: executor through the Gemini API, not agy

Date: 2 December 2026, 20:12 America/Halifax. Status: **adopted by Will** (in chat, recorded by Claude as outside reviewer). This is a prospective amendment before the 9 December freeze. **It supersedes B1.1** (the agy pin). B1.2 (first live use of controlled surfaces on 11 December) stands.

## Why

Developer-forum reports (read 2 December 2026) describe personal Google accounts having Antigravity, Gemini CLI and Code Assist access suspended for terms-of-service violations. That includes at least one report after a single headless `agy` run launched by another local program, which is the v0.3 harness design. Answers on the forum that appear to speak for Google contradict each other about whether a local harness may launch headless `agy` on a consumer AI Pro login. Suspended users report that the safe route for programmatic or agent workflows is an AI Studio or Vertex **API key**. Will (20:12): "just to be safe we might as well go the API route. The cost is small compared to losing a Gmail account."

## Changes

| Item | v0.3 / B1.1 | B2 |
|---|---|---|
| Executor access | `agy` 1.5.22 CLI, headless, on Will's personal Google AI Pro login | **Gemini API** with a **dedicated API key** in a separate Google Cloud / AI Studio project with billing (paid tier). No personal OAuth login is used. |
| Executor capability | Agent CLI with tools, under OS isolation (separate Windows account, ACLs, canaries) | **Text-only generation.** The harness sends approved context and receives structured JSON drafts. The model has no tools, no filesystem, no shell and no network beyond the API call. |
| Isolation requirement | Separate Windows account and ACL qualification (critical path) | **Removed.** The executor runs inside the API, so no local process could read publishing credentials. The harness still never puts a credential, private path or private file into the executor's context. |
| Pin | Requested agy slug plus session evidence (B1.1) | The **most specific model ID the Gemini API offers** for the intended Gemini model (a versioned ID if one exists), plus the response's reported model version on every call. If only an alias exists, B1.1's limitation applies to that API name: the backend may change, and a changed reported version holds further use. |
| Spend | — | Counted inside the existing **CAD $25** guard at recorded prices. Expected cost is a few cents per occurrence. |
| Data use | Consumer AI Pro terms | Paid-tier Gemini API terms. Will verifies in AI Studio that inputs are not used for training, and records the terms page and date. Avoid the free tier. |

Unchanged:
- D41: no Gemini-family model authors the protocol, grant or rubric;
- the regular route has no semantic review;
- the drafting responsibilities, checks C28–C34, the approval token, the windows, Mistral formation and the local Qwen3 annotator.

Will's confirmation: 2 December 2026, 20:12 America/Halifax ("I think just to be safe we might as well go the API route. The cost is small compared to losing a Gmail account").
