---
name: playwright
description: Control a real Chrome browser using the browser tool (playwright-cli) to open pages visibly, inspect page snapshots, click/fill elements, take screenshots, and debug web apps.
---

# Playwright Browser Automation

Use the `browser` tool (which runs `playwright-cli`) whenever the user wants you to open a website, interact with a page, test a frontend, or take screenshots.

## Standard Workflow

1. **Open Chrome visibly:**
   `browser(command="open https://example.com --headed --browser=chrome")`
2. **Inspect the page before acting:**
   `browser(command="snapshot")`
   Use the element refs (`e1`, `e2`, ...) returned by `snapshot` to reason about the page and pick targets.
   You can also search the snapshot with `browser(command="find 'Sign in'")`.
3. **Interact with elements:**
   - Click: `browser(command="click e1")`
   - Fill input: `browser(command="fill e2 'search query'")`
   - Press key: `browser(command="press Enter")`
   - Navigate: `browser(command="goto https://example.com/about")`
   - Re-run `snapshot` after navigation or major UI updates so refs stay fresh.
4. **Take screenshots:**
   - Viewport: `browser(command="screenshot --filename=step1.png")`
   - Full page: `browser(command="screenshot --filename=full.png --full-page")`
5. **Debug (when testing apps):**
   - Console logs: `browser(command="console")`
   - Network requests: `browser(command="requests")`
6. **Close the browser when finished:**
   `browser(command="close")`

## Rules
- Always pass `--headed --browser=chrome` on `open` so the user can watch the browser.
- Never include the word `playwright-cli` in the `command` argument; pass only the subcommand and flags.
- Always run `snapshot` before guessing element refs.
- Always call `close` at the end of a task so Chrome sessions don't stay dangling.
