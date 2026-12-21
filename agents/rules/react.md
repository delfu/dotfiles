---
paths:
  - "**/*.{tsx,jsx}"
---

# React naming

- name variables with descriptive verbs like `isSomeState` or `shouldOpenSomeModal` or `hasSomeProperty` instead of just `someState` or `openSomeModal` (when it's not a callback) or `someProperty`. Having a verb there conveys more clearly what it's describing.
- callbacks should always be named `on`Something. Callbacks are reactive on an event so should be prefixed with `on`
