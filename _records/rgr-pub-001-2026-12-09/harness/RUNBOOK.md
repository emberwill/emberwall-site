# RGR-PUB-001 runbook — B2 API executor

B2 was adopted on 2 December 2026 at 20:12 Halifax. Current setup is [WILL-SETUP.md](WILL-SETUP.md); numbered commands and expected receipts are [QUALIFICATION-RUNBOOK.md](QUALIFICATION-RUNBOOK.md). [GEMINI-B2-PIN.md](GEMINI-B2-PIN.md) records the verified Google interface, model candidates, PENDING choice, response-version latch, explicit settings and prices/limits. Will makes every first real call.

The executor sends approved text through the dedicated paid-tier Gemini API and accepts strict structured drafts. No tools, local agent process, filesystem or shell are available. The retired local-executor commands/configs cannot be selected; separate-account/ACL/isolation readiness is superseded. Preflight remains zero-call and rejects active retired-executor references. It does not infer paid-tier account status or a model choice.

Use `python -B verify_phase_b2.py` for final offline tests/integrity/change evidence. Existing harness.py review/edit/category/override, exact approval, C06/C09/C28–C34, masking/scoring closure and shadow procedures retain their semantics. The prior complete development runbook is preserved at records/phase-b2/pre-b2/RUNBOOK.md as historical documentation; its local-executor setup and unavailable-transport statements are superseded. Do not run obsolete commands from that archive.

B1.2 remains adopted: no pre-freeze live controlled-surface test. Will triggers/watches the first real production use on 11 December; missing/unknown gates hold and any failure is a service failure under the existing routes. Production remains disabled until actual freeze and a reviewed enabling path. Neither a fixture nor any qualification receipt is an evaluation token, actual grant ratification, freeze or Run 0 action.

The [plan](PHASE-B-PLAN.md) covers 3–8 Dec; [PILOT.md](PILOT.md) covers the prepared Run 0-sized bundle and blank timing/scoring sheets for use after actual Run 0 closure. Final hashes and protected-source comparison are in records/phase-b2/file-changes.json and protected-after.json. No credential values belong in receipts, prompts or reviewer handoff; the private inbox envelope remains private.
