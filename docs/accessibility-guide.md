# Accessibility Testing Guide

## Overview

Creator OS uses **axe-core** (via Playwright) for automated accessibility testing. The test suite in `e2e/accessibility/a11y.spec.ts` scans every major page for WCAG (Web Content Accessibility Guidelines) violations.

### Why axe-core?

axe-core is the industry-standard accessibility testing engine, maintained by Deque Systems. It tests against WCAG 2.1 Level AA standards and returns structured violation data including impact level, description, and remediation guidance.

---

## Running A11y Tests

### All Accessibility Tests

```powershell
# Via Playwright project
npx playwright test --project=accessibility

# Or run the spec file directly
npx playwright test e2e/accessibility/a11y.spec.ts
```

### Single Page Check

```powershell
npx playwright test -g "dashboard page has no critical accessibility violations"
npx playwright test -g "videos page has no critical accessibility violations"
```

### With Test Mode

```powershell
$env:TEST_MODE = "true"
npx playwright test --project=accessibility
```

### Pages Scanned

| Page | URL | Test |
|------|-----|------|
| Dashboard | `/dashboard` | Full axe scan |
| Videos | `/videos` | Full axe scan |
| Growth | `/growth` | Full axe scan |
| Creator Brain | `/creator-brain` | Full axe scan |
| Ideas | `/ideas` | Full axe scan |
| Settings | `/settings` | Full axe scan |

---

## Interpreting Violations

Each axe-core result includes:

```json
{
  "id": "color-contrast",
  "impact": "serious",
  "tags": ["cat.color", "wcag2aa", "wcag143"],
  "description": "Ensures the contrast between foreground and background colors meets WCAG 2 AA minimum contrast ratio thresholds",
  "help": "Elements must have sufficient color contrast",
  "helpUrl": "https://dequeuniversity.com/rules/axe/4.7/color-contrast",
  "nodes": [
    {
      "html": "<button class=\"text-gray-400\">",
      "target": ["button.text-gray-400"],
      "failureSummary": "Fix any of the following: Element has insufficient color contrast (foreground color: #9ca3af, background color: #1f2937, contrast ratio: 3.2:1)"
    }
  ]
}
```

### Impact Levels

| Impact | Meaning | Action Required |
|--------|---------|----------------|
| **Critical** | Severe barrier; users cannot complete task | Fix before deployment |
| **Serious** | Significant barrier; difficult for users | Fix before deployment |
| **Moderate** | Barrier present but workable | Fix in current sprint |
| **Minor** | Enhancement opportunity | Prioritize with UX |

### Current Test Threshold

The suite asserts **zero** violations at `critical` or `serious` levels. Moderate and minor violations are tracked but not enforced in CI.

---

## Fixing Common Issues

### Color Contrast (`color-contrast`)

WCAG 2.1 AA requires a contrast ratio of at least:
- **4.5:1** for normal text (< 18px)
- **3:1** for large text (≥ 18px bold or ≥ 24px)

**Fix:** Adjust text and background colors in Tailwind config:

```typescript
// tailwind.config.ts — ensure proper contrast
theme: {
  extend: {
    colors: {
      'text-primary': '#111827',  // gray-900 on white: 15.3:1 ✓
      'text-muted': '#6B7280',    // gray-500 on white: 4.6:1 ✓
    }
  }
}
```

### Missing Form Labels (`label`)

Every form input needs an associated label:

```tsx
{/* ✅ Good */}
<label htmlFor="search">Search videos</label>
<input id="search" data-testid="video-search" />

{/* ✅ Also good — aria-label */}
<input aria-label="Search videos" data-testid="video-search" />

{/* ❌ Bad */}
<input data-testid="video-search" />
```

### Missing Alt Text (`image-alt`)

Every `<img>` needs meaningful alt text:

```tsx
{/* ✅ Good - descriptive */}
<img src="/avatar.jpg" alt="User profile photo" />

{/* ✅ Good - decorative */}
<img src="/divider.png" alt="" role="presentation" />

{/* ❌ Bad */}
<img src="/avatar.jpg" />
```

### Missing Landmarks (`region`)

Pages should have semantic landmarks:

```tsx
<header role="banner">...</header>
<nav role="navigation" aria-label="Main navigation">...</nav>
<main role="main">...</main>
<footer role="contentinfo">...</footer>
```

### Keyboard Accessibility (`keyboard`)

Ensure all interactive elements are reachable via keyboard:

```tsx
{/* ✅ Good - native button */}
<button onClick={handleClick}>Submit</button>

{/* ✅ Good - div with proper ARIA */}
<div role="button" tabIndex={0} onKeyDown={handleKeyDown} onClick={handleClick}>
  Submit
</div>

{/* ❌ Bad - div without keyboard handler */}
<div onClick={handleClick}>Submit</div>
```

---

## WCAG Compliance Targets

| Level | Target | Status |
|-------|--------|--------|
| **WCAG 2.1 A** | All success criteria | ✅ Automated checks pass |
| **WCAG 2.1 AA** | All success criteria | ✅ Automated checks pass (color contrast, labels, landmarks) |
| **WCAG 2.1 AAA** | Enhanced criteria | ⚠️ Not targeted (gold standard, future enhancement) |

### Key Success Criteria Covered

| Criterion | Level | Check |
|-----------|-------|-------|
| 1.1.1 Non-text Content | A | Alt text on all images |
| 1.3.1 Info and Relationships | A | Semantic landmarks |
| 1.4.3 Contrast (Minimum) | AA | Color contrast ≥ 4.5:1 |
| 2.1.1 Keyboard | A | All interactive elements keyboard-accessible |
| 2.4.1 Bypass Blocks | A | Skip navigation / landmarks |
| 2.4.6 Headings and Labels | AA | Descriptive labels |
| 3.3.2 Labels or Instructions | A | Form input labels |
| 4.1.2 Name, Role, Value | A | ARIA attributes correct |

---

## Keyboard Navigation Testing

The accessibility suite includes tests for keyboard accessibility:

```typescript
test('focus is manageable with keyboard', async ({ page }) => {
  await page.goto('/dashboard');
  await page.waitForLoadState('networkidle');
  await page.keyboard.press('Tab');
  const focused = page.locator(':focus');
  await expect(focused).toBeVisible();
});
```

### Manual Keyboard Testing Checklist

- [ ] Tab through all interactive elements in logical order
- [ ] Shift+Tab reverses focus order correctly
- [ ] Enter/Space activates buttons and links
- [ ] Escape closes modals, dropdowns, and overlays
- [ ] Arrow keys navigate within menus, lists, and tab panels
- [ ] Focus indicator is visible (not `outline: none` without replacement)
- [ ] No focus trap without escape mechanism
- [ ] Skip to main content link is first focusable element

### Focus Indicator

```css
/* Tailwind: ensure focus ring is visible */
@layer base {
  *:focus-visible {
    @apply outline-2 outline-offset-2 outline-blue-500;
  }
}
```

---

## Screen Reader Testing

### Recommended Screen Readers

| Screen Reader | Platform | Browser | Usage |
|---------------|----------|---------|-------|
| NVDA | Windows | Firefox | Primary testing |
| VoiceOver | macOS | Safari | Secondary testing |
| JAWS | Windows | Chrome/Edge | Compatibility check |

### Screen Reader Checklist

- [ ] All content is announced in logical order
- [ ] Dynamic content updates are announced (via `aria-live` regions)
- [ ] Error messages are associated with inputs (via `aria-describedby`)
- [ ] Modal dialogs trap focus and announce on open
- [ ] Loading states are announced
- [ ] Images with alt text are announced appropriately
- [ ] Decorative images are skipped (empty alt + `role="presentation"`)
- [ ] Navigation landmarks are announced
- [ ] Headings form a logical outline (h1 → h2 → h3, no skipping)
- [ ] Links are descriptive (not "click here")

### aria-live Regions

```tsx
{/* Loading state announcement */}
<div aria-live="polite" aria-atomic="true" data-testid="loading">
  {isLoading && "Loading your dashboard..."}
</div>

{/* Error announcement */}
<div role="alert" aria-live="assertive" data-testid="error-card">
  {error && `Error: ${error.message}`}
</div>
```

---

## CI Integration

Accessibility tests run as part of the Playwright CI workflow (`playwright.yml`). The `accessibility` project is configured in `playwright.config.ts`:

```typescript
{
  name: 'accessibility',
  testMatch: '**/accessibility/**',
  dependencies: ['setup'],
  use: { ...devices['Desktop Chrome'] },
}
```

### CI Enforcement

| Check | Enforced | Failure Action |
|-------|----------|---------------|
| Critical violations | ✅ | PR blocked |
| Serious violations | ✅ | PR blocked |
| Moderate violations | ❌ | Warning (logged) |
| Minor violations | ❌ | Warning (logged) |

### Adding a New Page to Accessibility Scan

```typescript
// In e2e/accessibility/a11y.spec.ts
const pages = [
  { name: 'dashboard', url: '/dashboard' },
  { name: 'videos', url: '/videos' },
  { name: 'growth', url: '/growth' },
  { name: 'creator-brain', url: '/creator-brain' },
  { name: 'ideas', url: '/ideas' },
  { name: 'settings', url: '/settings' },
  // Add new page here
  { name: 'new-feature', url: '/new-feature' },
];
```

### Future Automation

To run axe-core as a GitHub Action step rather than within Playwright, consider adding:

```yaml
# Future: axe-core CI check
- name: Run axe-core
  uses: dequelabs/axe-core-github-actions@v3
  with:
    urls: https://staging.domain.com/dashboard,https://staging.domain.com/videos
```
