# RGR-PUB-001 amendment B1: executor pin and first live use of controlled surfaces

Date: 2 December 2026, 20:08 America/Halifax. Status: **adopted by Will** (in chat, recorded by Claude as outside reviewer). This is a prospective amendment before the 9 December freeze. It resolves two items that Codex's Phase B build report (`harness/BUILD-REPORT.md`) says need an explicit ruling.

## B1.1 Executor pin: the requested model name plus session evidence

**Ruling:** accept the **requested model slug plus per-session evidence** as the executor's operational pin. Per session, the evidence is:
- the agy version, 1.5.22;
- the binary SHA-256;
- the requested slug (for example `gemini-4-neon-high`, only if the local `agy models` lists it) and `--effort high`;
- the permission mode;
- the effective model and mode reported in agy's init event, recorded each session.

**Limitation (to state in §1 claims and §15 limitations):** "Gemini 4 Neon (High)" is a display name, and its API slug is a hosted alias. No immutable model revision or weights identity is available, so Google could change the backend behind the same slug during the pilot without the study detecting it. This is not a weights pin. A missing or changed init model holds further executor use, as built. Results are attributed to "the model served under the requested slug in the recorded sessions", not to a fixed model version.

## B1.2 Controlled surfaces: first live use on 11 December, triggered and watched by Will

**Ruling:** production Zenodo publish and versioning, the live `main`/Pages write and propagation, and the Buttondown send (with its archive entry) are **not tested live before the freeze**. Sandbox, private-repository and draft-only qualification covers everything short of those effects. **The first real use of each controlled surface is the 11 December occurrence.** Will triggers that release manually (D31) and watches it, and every gate holds on `unknown`.

**Why:** a live test before evaluation would create permanent public records, a Zenodo DOI tombstone or a public newsletter archive entry, just to prove the plumbing.

**Limitation (to state in §15):** the first evaluated occurrence is also the first live exercise of those three surfaces. A failure there is a service failure, handled under the existing routes (publish by hand, record it, no reruns by content), not evidence about formation or drafting quality. The 11 December record notes that it is the first live use.

Will's confirmation: 2 December 2026, 20:08 America/Halifax. On Gemini: "please accept the requested model name plus session evidence as the working pin and note the limitation." On live publishing: "December 11th works just fine. I can trigger and watch."
