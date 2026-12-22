---
applyTo: "**/*.py"
---

# Python rules for practice2

- Match the existing Python version, module layout, naming, and type conventions
  in `practice2/`. The sibling `Seminar2/` project is reference material only.
- Keep public API code, worker routing, and media-processing logic in their
  existing layers.
- Catch only expected exceptions; map them explicitly at the API boundary.
- Test edge cases that exercise meaningful behavior, not constants or internal
  implementation details.
- Avoid dependencies unless the standard library and current requirements are
  insufficient.
