# Clip Quality Rubric & Review-Loop Proposal

This document defines the objective quality goals for Marco Pierre White soundboard clips — used both by the automated **Step-0 mechanical audit** (`uv run marco audit`) and by any optional multi-reader **Agent Office `review-loop`** pass.

---

## Quality Dimensions (0–100 Composite)

| Dimension | Weight | What It Measures | Auto-Fix Behavior in Step 0 (`marco audit`) |
| --- | ---: | --- | --- |
| **1. Clarity** | 35% | Round-trip Whisper transcript recall + word confidence on the *exported* `.mp3`, plus noise floor and loudness consistency (`-16 LUFS`, no clipping). | Upgrades `cleanup_preset` (`gentle → standard → kitchen_heavy`); auto-cuts garbled non-core clips (`recall < 0.45`). |
| **2. Loopability & Edge Cleanliness** | 30% | First 60 ms & last 160 ms RMS energy envelope on the exported `.mp3`. Flags trailing noise spikes (pan clanks, breaths, next-word bleed), hot abrupt endings, and dead trailing tails (`> 0.35s`). | Automatically tightens `audio_end` before trailing spikes/words and pads `.mp4` stare tail with clean silence (`apad`). |
| **3. Memeability & Punchiness** | 25% | Sweet-spot duration (`0.8s – 4.2s` ideal for notifications and meme replies), standalone completeness (not mid-clause cutoff), zero extra trailing words. | Trims stray trailing words detected by round-trip Whisper; flags awkward fragments for review. |
| **4. Visual Finish (The Stare)** | 10% | Scene-cut detection (`ffmpeg scdet`) in the last 0.45 s of `.mp4` so the clip doesn't flash to a pan/cutting board right at the end; valid H.264/AAC streams. | Trims `end` 50 ms before late camera cuts. |

### Confirmed Rules (Approved by Owner)

- **Audio is Priority #1 (Never Cut B-Roll):** Never cut a take just because the video shows pots, pans, or hands instead of Marco's face. Strong audio deliveries are always kept; visual stare framing is used only as a soft tie-breaker/bonus for default poster and Take #1 ordering.
- **5-Take Active Cap + Reserve Vault:** Cap active published variations on the board at **5 takes per saying** (within the 4–6 range). Extra valid takes (#6+) are marked `status: "reserve"` — preserved in `data/clips.json` for future use rather than deleted, while omitted from the published static web media so GitHub Pages stays fast and punchy.
- **Auto-Cut Garbled False Positives:** Automatically mark any take (including core phrases, provided ≥1 clean take remains) as `status: "cut"` if round-trip Whisper clarity is `< 45`. Cut entries remain recorded in `data/clips.json` for traceability.
- **Notification-Ready Badge:** Auto-tag crisp takes with `audioDuration <= 3.0s`, `loopability >= 85`, and `clarity >= 80` as `notificationReady`.

---

## Proposed Agent Office `review-loop` Setup (Confirmed)

- **Stakes:** Personal / public GitHub Pages meme soundboard & downloadable phone notifications. Audio clarity and clean endings matter most; noisy tails, misheard false positives, or broken sentence fragments hurt usability and humor.
- **Success Question:** *"If someone clicks any saying on the board (or sets a top take as their phone notification), does it play cleanly with zero distracting tail noise, match the displayed quote, and feel genuinely funny/usable?"*
- **Light 1-Round Cast:**
  1. **Step-0 Mechanical Auditor** (`uv run marco audit`): checks every exported clip mechanically and applies auto-trims, clarity auto-cuts, and the 5-take reserve cap.
  2. **2× Independent Fresh Critics** (Codex `gpt-6.2-sol` + Claude `claude-sonnet-5-5`, read-only in fenced scratch copies): review `audit_report.json` + `soundboard.json` for coherence, false positives, mid-sentence fragments, redundant takes, and missed quality issues.
  3. **1× Disposition Auditor** (fresh model): audits every finding rating and declined item, followed by `review-loop/report.html` for a 60-second human scan.
