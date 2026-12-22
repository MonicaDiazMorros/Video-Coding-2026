---
name: seminar2-review-change
description: Review a Seminar2 change for correctness and test gaps
---

Review the specified practice2 change:

${input:change or files}

Read the changed code and its direct callers/tests. Report only actionable
findings, ordered by severity, with file and line references. Check API response
compatibility, upload handling, subprocess timeouts and error mapping, temporary
file cleanup, and whether tests cover the changed behavior. Do not modify files
unless asked.
