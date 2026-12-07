# Review-loop ledger: Marco Pierre White Soundboard Clips (Batches 1–2)
*Kept by the review-loop skill. Safe to delete this folder once the work is done.*

Success question: If someone clicks any saying on the board (or sets a top take as their phone notification), does it play cleanly with zero distracting tail noise, match the displayed quote, and feel genuinely funny/usable?
Rules confirmed with: Frank, 2026-12-07 (audio priority #1; never cut solely for B-roll visuals; cap active board at 4–6 takes per phrase while preserving extras as `reserve`; auto-cut garbled takes with clarity < 45; notification-ready tag under 3s).
Reviewing: a whole thing (baseline commit `f51707e` — 27 active phrases, 60 active takes, 13 reserve takes across 4 BBC Maestro videos).

## Round 1, 2026-12-07, f51707e
Predictions (written before the round):
- Expect 2–4 verified Tier-1 findings:
  1. Both takes of `"Think about the job in hand"` were over-trimmed at the end (`heard_text`: `"to think about the job."`, missing `"in hand"`).
  2. 2–3 auto-discovered gems are misheard or truncated mid-clause (`"very few people panic correctly"`, `"left it quite coarse for the simple"`).
  3. 1–2 remaining clips with `trailing_noise_spike` or `abrupt_hot_ending` flagged in Step 0.
  4. Possible near-duplicate or overly literal takes inside `Mother Nature is the true artist` or `There we are`.

Cast:
- **Clip Quality & Transcript Critic** (`codex`, `gpt-6.2-sol`, read-only fenced copy): `docs/QUALITY_RUBRIC.md`, `web/public/data/soundboard.json`, `data/audit_report.json`, `data/clips.json`. Saved at `review-loop/r1-codex-gpt-6.2-sol.md`.
- **Soundboard Audience & Coherence Critic** (`claude`, `claude-sonnet-5-5`, read-only fenced copy): `docs/QUALITY_RUBRIC.md`, `web/public/data/soundboard.json`, `data/audit_report.json`. Saved at `review-loop/r1-claude-sonnet-5-5.md`.
- **Disposition Auditor** (`agy`, `gemini-4-neon-medium`, read-only fenced copy): audits ratings, fixes, and declined findings before stop.

### Findings & Dispositions (Round 1)

| ID | Finding | Reader (their rating) | Ours | From | How checked | Done |
|---|---|---|---|---|---|---|
| F1 | Both takes of `think-about-the-job-at-hand` truncated at 0.84s before "in hand" (trailing spike + hot end, loopability 45) | Codex (HIGH) + Claude (HIGH) | Tier 1, HIGH (how used now) | `f51707e` | Reproduced in `audit.py` Fix 1 + verified raw word timestamps (`181.44–182.80s` / `169.62–171.04s`) | **Fixed**: guarded Fix 1 in `audit.py` with `recall >= 0.90` + `raw_end + 0.06` floor. Re-audited at **93.8 overall / 100 loopability (1.52s)**; reused-footage duplicate moved to `reserve`. |
| F2 | Broken/truncated Discovered Gems: `…coarse for the simple` (mid-clause), `…still a little bit of acidity` (clipped "acidity"), `…very few people panic correctly` (misheard), `…peeling as an art form` `SucmIpub4tQ_0163` (abrupt/duplicate) | Codex (HIGH) + Claude (HIGH) | Tier 1, HIGH (how used now) | `f51707e` | Checked exact word timestamps & round-trip Whisper output | **Fixed**: added dangling-clause guard in `mine.py` (`coarse` eliminated); fixed `raw_end` floor (`acidity` now **98.7 overall / 100 loopability**, heard `"Still a little bit of acidity."`); cut `panic correctly` gem; moved duplicate `peeling` take to `reserve`. |
| F3 | Default Take #1 ordering bug: noisy/hot/weaker take pinned as starred `#1` in `there-we-are`, `think-about-it`, `perfection-little-things`; `bestQualityScore` reported Take #1 instead of `max()` | Codex (MEDIUM) + Claude (HIGH) | Tier 1, HIGH (how used now) | `f51707e` | Checked `audit.py` star preservation + `export.py` line 303 | **Fixed**: `audit.py` now re-stars the single cleanest audio-first take per phrase (zero trailing spikes first, then highest `overall`) and un-stars weaker takes; `export.py` uses `max(v["qualityScore"])`. `there-we-are` top 4 are now 99.2/98.6/97.8/97.1 with zero spikes; `think-about-it` leads with 99.5 (100 loop). |
| F4 | Label vs spoken mismatch: `mother-nature` promised `"Mother Nature is the true artist"` while all 5 takes only said `"Mother Nature"`; `little-bit-of-understanding` defaulted to 1-word `"understanding."` | Codex (MEDIUM) + Claude (MEDIUM) | Tier 1, MEDIUM (how used now) | `f51707e` | Checked `SucmIpub4tQ` transcript (`297.1s`, `320.7s`, `370.5s`) — Marco said *"a true artist"* & *"without question, the true artist"* | **Fixed**: added exact patterns in `phrases.json` (recovered 3 full *"true artist"* deliveries + *"Think about what Mother Nature created"*, top 99.2); added single-word demotion in `audit.py` moving bare `"understanding."` to `reserve`. |
| F5 | Cross-video reused celery-montage footage between `SucmIpub4tQ` and `jIN-87ZbyLw` produced duplicate takes in 4 groups | Codex (MEDIUM) | Tier 1, MEDIUM (how used now) | `f51707e` | Verified identical wording & ~12s offset across both transcripts | **Fixed**: added context-overlap cross-video deduplicator in `audit.py` (>=65% context overlap across different video IDs moves lower-scoring duplicate to `reserve`). |
| F6 | `olive-oil__2W06fwhSYPw_0511_25a81d` stretched to 11.13s for 4 words | Codex (MEDIUM) | Tier 1, MEDIUM (how used now) | `f51707e` | Checked `2W06fwhSYPw` word timestamps (`' olive'` spanned `511.14–520.22s`) | **Fixed**: added Whisper stretched-word clamp (`> 2.2s` clamped to `w_end - 0.75s`) in `mine.py`, recovering crisp 0.78s & 2.08s takes (scores 96.1 & 92.8); cut 1 garbled take (`heard='the lollipop'`). |
| F7 | `its-your-choice` sole take hears `"and your choice."` (not exact `"It's your choice"`) | Codex (MEDIUM) + Claude (MEDIUM) | Tier 1, LOW (how used now — known starter-batch gap) | `f51707e` | Checked all 4 transcripts; only 1 `"your choice"` exists in current 4 BBC Maestro videos | **Kept for now (for human)**: preserved as sole placeholder take until Batch 3+ videos (e.g. Knorr Stock Pot) supply true `"It's your choice"` takes; flagged in human decisions box. |
| F8 | Minor `base.en` round-trip misspellings where source speech & `small.en` transcript agree (`Iranian` -> `aerating`, `Perfection` -> `Protection`, `patience is` -> `patience as`) | Codex (MEDIUM) + Claude (LOW / ASR noise) | Tier 0 / ASR artifact | `f51707e` | Checked `small.en` transcript & audio clarity | **Declined to cut**: audio-first rule + `small.en` confirms clear British pronunciation (`base.en` round-trip quirk). |
| F9 | Subjective gem/reaction taste (`Now also some beautiful Iranian walnuts`, `By being generous`, `And all the flavour stays within it`) | Codex (LOW / Tier 3) + Claude (LOW) | Tier 3 (taste) | `f51707e` | Reviewed against owner's *"better to have more than less; I can prune in the future"* rule | **Collected for human**: kept active; listed in human page decisions box. |

### What happened against the predictions:
- Prediction 1 (`Think about the job in hand` truncated): **Hit** — both Codex and Claude flagged it as the #1 HIGH finding, and tracing it uncovered a real bug in `audit.py` Fix 1.
- Prediction 2 (broken Discovered Gems): **Hit** — both flagged `coarse for the simple`, `panic correctly`, `acidity`, and duplicate `peeling`.
- Prediction 3 (remaining trailing noise spikes): **Hit** — both caught stale starred Take #1 ordering on `there-we-are` and `its-as-simple-as-that`.
- Prediction 4 (Mother Nature / duplicates): **Exceeded prediction** — Codex uncovered cross-video reused BBC Maestro footage across `SucmIpub4tQ` and `jIN-87ZbyLw`, and both caught why `Mother Nature` missed the full *"a true artist"* line.

### Believed, and wrong:
- *"Fix 1 in `audit.py` (`trimmed_trailing_words`) only trims genuinely extra trailing words."* — **Wrong.** When `base.en` misheard the final 1–2 words of an intended phrase (`in hand`), `last_hit` stopped early and Fix 1 chopped off the end of the phrase itself. Fixed by gating Fix 1 on `recall >= 0.90` plus a hard `raw_end + 0.06` floor.
- *"Checking `mother nature is the true artist` matched Marco's signature Mother Nature line."* — **Wrong.** He says *"Mother Nature is **a** true artist"* and *"Mother Nature is, without question, the true artist"*, so our pattern missed all 3 full lines and only caught 2-word *"Mother Nature"* fragments.
- *"`bestQualityScore` showed each group's highest score."* — **Wrong.** `export.py` read `variations[0]["qualityScore"]`, which was stale whenever an older starred take sat at `#1`.
- *"Our `trailing_noise_spike` detector only fired on real kitchen clanks."* — **Wrong (caught by Disposition Auditor `gemini-4-neon-medium`).** Comparing `min(rms[-16:-6])` against `max(rms[-6:])` false-positived on natural English stop-consonants (`/t/`, `/k/` in *"that"*, *"artist"*, *"architect"*) even when the final 100ms faded cleanly to `-50 dB`…`-71 dB`! Fixed in `trim.py` by requiring an actual loud ending (`final_40_db > speech_p80 - 20dB` and peak `> speech_p80 - 12dB`), plus `>= 50ms` leading pad and `>= 120ms` trailing decay floor + label-overlap ranking in `audit.py`.

### Disposition Auditor Check & Resolution (`r1-disposition-auditor-gemini-4-neon-medium.md`)
- Auditor (`gemini-4-neon-medium`, fenced `agy` run) blocked stop on `5e27f4d` after catching:
  1. `trailing_noise_spike` jump (`4 -> 18` active takes, `WARN` `6 -> 19`), traced empirically via RMS tail inspection to stop-consonant false positives + tight trailing floor on `its-your-choice`.
  2. Off-label Take #1 promotion on `little-bit-of-understanding` (`"So we understand what's happening,"` ahead of `"a little bit of understanding"`).
  3. Three lightly tracked MEDIUM items (`gem-to-turn-something-so-humble`, `perfection` Take #2 caption typo, `its-your-choice` regression).
- **Resolution verified after fix pass:**
  - Audit summary improved from **37 PASS / 20 WARN / 1 REVIEW** (`5e27f4d`) → **53 PASS / 3 WARN / 0 REVIEW** (`avg_overall: 96.6`, `avg_loopability: 99.4`, **0 trailing spikes**, **40/56 notificationReady**).
  - `little-bit-of-understanding` now leads with `"a little bit of understanding"` (98.8 / 100 loop); `mother-nature` leads with `"Mother Nature is a true artist."` (99.4 / 100 loop); `its-your-choice` recovered to 96.4 / 100 loop (`notificationReady: true`).
  - Only 3 non-PASS clips remain — all 100.0 loopability, zero edge issues, minor `base.en` British-accent ASR quirks — meeting the stop condition (all verified HIGH/MEDIUM audio & edge issues resolved; remaining items are human taste decisions in `review-loop/report.html`).

## Mistakes the next author will make
- Adding a new Whisper round-trip trim heuristic without guarding against `recall < 0.90` or clamping to `raw_end` will silently truncate the end of phrases with soft British endings (`"in hand"`, `"acidity"`).
- Adding exact-wording patterns to `phrases.json` without checking whether Marco says `"a"` vs `"the"` or inserts `"without question"` / `"lots of"` will fall through to shorter 2-word aliases.
- Assuming different YouTube videos from the same channel (like BBC Maestro) contain distinct recordings: BBC Maestro reuses compilation clips across videos, so keep the cross-video context deduplicator in `audit.py` enabled.
