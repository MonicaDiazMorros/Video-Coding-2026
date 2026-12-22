# AI Agent Evaluation

**Evaluation period:** December 6–22, 2026  
**Evidence:** the saved task conversation, repository commits, pull requests,
tests, and the task logs linked below.

## Iterations

The saved conversation contains **14 user messages**; the first two repeat the
same metadata-endpoint request. Those messages cover several separate tasks,
so 14 is not a meaningful count of implementation iterations. Counting only
explicit user reports that something was broken or missing, there were **four
correction loops**:

| Case | What happened | Agent response |
|---|---|---|
| Codec converter | The user reported all four codec options returned HTTP 400. | One repair pass added a stereo downmix for Opus encodes and verified the four output codecs with FFprobe. |
| GUI connectivity | The user reported a network error. | The local API had been stopped while the browser page remained open; the agent restarted it and verified the OpenAPI endpoint returned HTTP 200. |
| GUI progress | The user said a 10-second video appeared to load forever. | The HLS request had completed, but the page still displayed “loading player…”. The agent fixed the completion message and re-tested in a browser. |
| Changes missing from `main` | The user noticed the local Seminar2 changes were not on the main branch. | The agent created and merged PR #3 to bring the two Seminar2 files onto `main`. |

For the codec converter specifically, it took **two implementation passes**:
the initial implementation, then one user-triggered repair. This is a count of
observable work/review loops, not hidden model retries.

## Where the agent did well

- **Recovered from a real media compatibility bug.** The initial codec
  implementation passed its generated-video checks but failed on the user's
  5.1(side) AC-3 source: the default Opus channel mapping was rejected. The
  repair explicitly downmixed Opus outputs to stereo, then checked all four
  outputs with FFprobe. The steps and test results are in
  [the codec-converter log](./logs/codec-converter.md).
- **Found real PR risks through a separate review.** PR #2's AI review pointed
  out that the upload limit is enforced after multipart parsing/spooling and
  that the documented Codec Wars default video is ignored by Git, so the
  benchmark command will not work from a clean clone. These were specific,
  actionable findings, not style comments. See the
  [review and follow-up on PR #2](https://github.com/MonicaDiazMorros/Video-Coding-2026/pull/2#issuecomment-7968901426).
- **Reported limits instead of hiding them.** The Codec Wars report records
  that VP9 undershot the common bitrate target, and explicitly identifies its
  analysis as AI-written rather than claiming it met the “without AI” authorship
  requirement. See the [benchmark report](./reports/codec-wars/codec_wars_20s.md).
- **Validated the GUI behavior in a browser after repair.** The task log records
  HLS playback switching from 360p to 1080p and the corrected ready state:
  [GUI task log](./logs/gui-studio.md).

## Where it failed or lost track

- **The first codec validation was too narrow.** Passing a synthetic sample
  did not predict behavior on the user's surround-audio file. The user's
  end-to-end check exposed the defect that the initial tests missed.
- **The demo server lifecycle caused a user-visible outage.** The API had been
  stopped after validation even though the browser page was still open. The
  user encountered a network error and had to report it before the server was
  restarted. This was an operational mistake, not a defect in the endpoint.
- **The HLS task did not deliver its requested recording.** The requirement
  asked for a video or GIF of quality switching. The HLS log says no recording
  was captured because browser permission was declined. Later browser tests
  verified switching, but the requested video/GIF is still absent. The only
  committed visual in the benchmark report is a chart, not a player recording.
  See the [HLS task log](./logs/hls-streaming.md).
- **The first PR did not include all intended branch changes.** PR #2 imported
  `practice2`, but the existing local Seminar2 changes were still missing from
  `main`; the user had to point this out. PR #3 then merged those changes. The
  resulting main-branch merge is
  [commit `8712ced`](https://github.com/MonicaDiazMorros/Video-Coding-2026/commit/8712cedbbe9af4ebad7bcea9871bf88a209e7d09)
  ([PR #3](https://github.com/MonicaDiazMorros/Video-Coding-2026/pull/3)).
- **Two reviewed risks remained after PR #2 was merged.** The PR's follow-up
  says the merge was at the owner's request and both medium findings remained
  unresolved. The review surfaced them, but merging did not fix them:
  [PR #2 follow-up](https://github.com/MonicaDiazMorros/Video-Coding-2026/pull/2#issuecomment-7969179351).

## Did it lie?

I found **no evidence of an intentional lie** in the available record. I did
find cases where a statement or validation could give too much confidence:

- The initial codec smoke test succeeded on a generated input, but that did
  not establish compatibility with the user's 5.1 audio. The later failure
  exposed a coverage gap; it does not prove the earlier test result was
  fabricated.
- The implementation had a 512 MiB upload check, but the independent review
  correctly noted that checking after multipart parsing does not prevent an
  oversized request from being spooled first.
- When the user asked for analysis “without AI,” the report disclosed that the
  analysis was AI-authored. That was honest, but it did **not** satisfy the
  requested authorship condition.

## Concrete repository evidence

- [`6ef90ae`](https://github.com/MonicaDiazMorros/Video-Coding-2026/commit/6ef90ae9039ba922db488b99e67867d105c4c6c6) added the `practice2` baseline and
  metadata endpoint; it is included in [PR #2](https://github.com/MonicaDiazMorros/Video-Coding-2026/pull/2).
- [`8712ced`](https://github.com/MonicaDiazMorros/Video-Coding-2026/commit/8712cedbbe9af4ebad7bcea9871bf88a209e7d09) is the merge that brought the
  Seminar2 validation changes to `main` through [PR #3](https://github.com/MonicaDiazMorros/Video-Coding-2026/pull/3).
- Local task records: [codec converter](./logs/codec-converter.md),
  [GUI](./logs/gui-studio.md), and [HLS](./logs/hls-streaming.md).

**Bottom line:** the agent was useful for implementation and for recovering
from concrete failures, especially when paired with real media tests and an
independent review. It still needed user testing to catch input-specific bugs,
user intervention to keep branch scope aligned, and stricter tracking of
explicit deliverables. A successful test run or a merged PR should not be
treated as proof that every requirement or review finding has been resolved.
