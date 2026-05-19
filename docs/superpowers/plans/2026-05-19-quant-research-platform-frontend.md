# Quant Research Platform — Frontend Implementation Plan (Plan B)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Next.js 15 browser UI on top of the proven Plan A FastAPI backend that lets a non-coder create IF/THEN signals, run backtests, view equity curves, launch parameter optimizations, and explore live-filled heatmaps — implementing spec §10 plus the visual/E2E test layer from spec §12.

**Architecture:** Next.js 15 App Router served from `web/` alongside the Python backend. TanStack Query owns server state, EventSource consumes SSE, hyparquet decodes heatmap Parquet client-side, Monaco edits custom indicators, and the heatmap is a hand-rolled SVG component with D3 scales for full control over the KPI dropdown / window dropdown / facet grid / drill-in interactions. UI primitives are Radix + Tailwind, deliberately avoiding the default shadcn look per `web/design-quality.md`.

**Tech Stack:** Next.js 15 (App Router), React 19, TypeScript strict, Tailwind 3.x, Radix UI primitives, TanStack Query 5, React Hook Form 7, Zod 3 (request/response validation mirroring the backend Pydantic models), `@monaco-editor/react`, `hyparquet` (pure-JS Parquet decoder, ~50 KB), `d3-scale` + `d3-array` (scales only, not full d3), Recharts (equity curves), Playwright + axe-core (visual + E2E + a11y).

**Backend contract:** All endpoints from Plan A (`docs/superpowers/plans/2026-05-18-quant-research-platform-backend.md` §11 "What Plan B will need from Plan A"). FastAPI runs on `http://127.0.0.1:8000`; Next.js dev server on `http://127.0.0.1:3000` with API proxy via `next.config.ts` `rewrites`.

---

## Plan structure

12 themes, 42 tasks. Themes sequenced so each builds on the previous one — no back-references.

| # | Theme | Tasks |
|---|---|---|
| 1 | Project bootstrap | F1–F4 |
| 2 | Design system + base UI primitives | F5–F8 |
| 3 | Typed API client (TanStack Query hooks) | F9–F12 |
| 4 | Root layout + navigation + dashboard | F13–F15 |
| 5 | Strategy list + Strategy Builder (rule editor) | F16–F20 |
| 6 | Indicator library + Monaco editor | F21–F23 |
| 7 | Backtest runner (form + equity chart + KPI cards) | F24–F26 |
| 8 | Optimizer setup + live job view (SSE) | F27–F30 |
| 9 | Heatmap viewer (parquet decode + SVG + drill-in) | F31–F34 |
| 10 | Run history | F35–F36 |
| 11 | Settings | F37 |
| 12 | E2E + visual regression + a11y | F38–F42 |

---

## File structure (locked at planning time)

The frontend lives in `web/` at the repo root, sibling to `engine/`.

```
web/
├── package.json
├── pnpm-lock.yaml
├── tsconfig.json
├── next.config.ts
├── tailwind.config.ts
├── postcss.config.mjs
├── playwright.config.ts
├── .eslintrc.json
├── .gitignore                              # node_modules, .next, playwright-report
│
├── app/                                    # Next.js App Router
│   ├── layout.tsx                          # root layout + providers
│   ├── globals.css                         # CSS custom properties / design tokens
│   ├── providers.tsx                       # TanStack Query, Toast, Theme
│   ├── page.tsx                            # Dashboard "/"
│   ├── strategies/
│   │   ├── page.tsx                        # /strategies (list)
│   │   └── [id]/
│   │       └── edit/page.tsx               # /strategies/[id]/edit (rule builder)
│   ├── indicators/
│   │   ├── page.tsx                        # /indicators (library)
│   │   └── [name]/page.tsx                 # /indicators/[name] (Monaco editor)
│   ├── optimize/
│   │   └── new/page.tsx                    # /optimize/new (setup)
│   ├── jobs/
│   │   └── [id]/page.tsx                   # /jobs/[id] (live SSE view)
│   ├── runs/
│   │   ├── page.tsx                        # /runs (history)
│   │   └── [id]/page.tsx                   # /runs/[id] (heatmap dashboard)
│   └── settings/page.tsx                   # /settings
│
├── components/                             # organized by feature/surface
│   ├── nav/
│   │   └── TopNav.tsx
│   ├── strategy-builder/
│   │   ├── RuleList.tsx                    # entry/exit rule editor
│   │   ├── ConditionRow.tsx
│   │   ├── ExpressionPicker.tsx            # field | indicator | constant | $param
│   │   ├── OperatorSelect.tsx
│   │   ├── ParameterList.tsx
│   │   └── ExecutionPanel.tsx
│   ├── backtest/
│   │   ├── BacktestForm.tsx
│   │   ├── EquityChart.tsx                 # Recharts
│   │   └── KpiCards.tsx
│   ├── optimizer/
│   │   ├── OptimizerForm.tsx
│   │   ├── GridAxisInput.tsx
│   │   ├── LiveJobProgress.tsx             # SSE consumer
│   │   └── JobEventStream.tsx
│   ├── heatmap/
│   │   ├── HeatmapViewer.tsx               # top-level: axes/window/KPI dropdowns + facets
│   │   ├── HeatmapGrid.tsx                 # one SVG matrix
│   │   ├── HeatmapCell.tsx
│   │   ├── HeatmapFacets.tsx
│   │   └── CellDrawer.tsx                  # drill-in single-combo backtest
│   ├── indicators/
│   │   ├── IndicatorTable.tsx
│   │   └── MonacoEditor.tsx                # @monaco-editor/react wrapper
│   ├── runs/
│   │   └── RunCard.tsx
│   └── ui/                                 # primitives
│       ├── Button.tsx
│       ├── Input.tsx
│       ├── Select.tsx                      # Radix Select
│       ├── Dialog.tsx                      # Radix Dialog
│       ├── Dropdown.tsx                    # Radix DropdownMenu
│       ├── Tabs.tsx                        # Radix Tabs
│       ├── Card.tsx
│       ├── Banner.tsx
│       └── Toast.tsx                       # Radix Toast
│
├── lib/
│   ├── api/
│   │   ├── client.ts                       # fetch wrapper + error normalization
│   │   ├── types.ts                        # Zod schemas mirroring backend
│   │   ├── universe.ts                     # /universe, /data/*
│   │   ├── indicators.ts                   # /indicators CRUD
│   │   ├── strategies.ts                   # /strategies CRUD
│   │   ├── backtest.ts                     # /backtest
│   │   ├── optimize.ts                     # /optimize
│   │   ├── jobs.ts                         # /jobs (REST + SSE)
│   │   ├── runs.ts                         # /runs
│   │   └── heatmap.ts                      # parquet fetch + hyparquet decode
│   ├── hooks/                              # TanStack Query hooks
│   │   ├── useUniverse.ts
│   │   ├── useDataStatus.ts
│   │   ├── useIndicators.ts
│   │   ├── useStrategies.ts
│   │   ├── useBacktest.ts
│   │   ├── useOptimizer.ts
│   │   ├── useJobStream.ts                 # SSE → React state
│   │   ├── useHeatmap.ts                   # fetch + decode parquet
│   │   └── useRuns.ts
│   ├── strategy/
│   │   ├── compile-to-json.ts              # rule-builder state → backend Strategy DSL
│   │   └── validators.ts
│   └── design/
│       ├── tokens.ts                       # exported tokens (mirrors CSS vars)
│       └── colormaps.ts                    # diverging + sequential for heatmap
│
└── tests/
    ├── e2e/
    │   ├── golden-path.spec.ts             # strategy → backtest → optimize → heatmap
    │   ├── monaco.spec.ts                  # save custom indicator
    │   └── error-recovery.spec.ts          # API errors surface in UI
    └── visual/
        ├── strategy-builder.spec.ts
        ├── heatmap.spec.ts
        └── monaco.spec.ts
```

---

## Theme 1 — Project bootstrap

### Task F1: Initialize Next.js 15 project with pnpm

**Files:**
- Create: `web/package.json`
- Create: `web/pnpm-lock.yaml`
- Create: `web/tsconfig.json`
- Create: `web/next.config.ts`
- Create: `web/.gitignore`

- [ ] **Step 1: Scaffold with create-next-app**

Run:
```bash
cd /Users/btn/research_platform
pnpm create next-app@latest web \
  --typescript --tailwind --eslint --app \
  --no-src-dir --import-alias "@/*" \
  --use-pnpm --turbopack --skip-install
cd web
pnpm install
```

Expected: Creates `web/` with Next 15, TypeScript, Tailwind, App Router. `pnpm install` resolves ~400 packages.

- [ ] **Step 2: Tighten tsconfig**

Open `web/tsconfig.json` and replace `"strict": true` block with:
```json
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["dom", "dom.iterable", "esnext"],
    "allowJs": false,
    "skipLibCheck": true,
    "strict": true,
    "noImplicitAny": true,
    "noImplicitOverride": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "exactOptionalPropertyTypes": false,
    "forceConsistentCasingInFileNames": true,
    "noEmit": true,
    "esModuleInterop": true,
    "module": "esnext",
    "moduleResolution": "bundler",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "jsx": "preserve",
    "incremental": true,
    "plugins": [{ "name": "next" }],
    "paths": { "@/*": ["./*"] }
  },
  "include": ["next-env.d.ts", "**/*.ts", "**/*.tsx", ".next/types/**/*.ts"],
  "exclude": ["node_modules"]
}
```

- [ ] **Step 3: Add API proxy to next.config.ts**

Replace `web/next.config.ts` with:
```ts
import type { NextConfig } from "next";

const BACKEND = process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${BACKEND}/:path*` }];
  },
  experimental: { typedRoutes: true },
};

export default nextConfig;
```

- [ ] **Step 4: Smoke check the dev server**

Run (in `web/`):
```bash
pnpm dev &
sleep 4
curl -s http://127.0.0.1:3000 | head -5
kill %1 2>/dev/null
```

Expected: HTML containing `<title>` and Next.js scaffold markup.

- [ ] **Step 5: Commit**

```bash
cd /Users/btn/research_platform
git add web/
git commit -m "chore(web): bootstrap Next.js 15 project with strict TS + API proxy"
```

---

### Task F2: Install runtime dependencies

**Files:**
- Modify: `web/package.json`

- [ ] **Step 1: Add dependencies**

Run (in `web/`):
```bash
pnpm add @tanstack/react-query@^5 @tanstack/react-query-devtools@^5 \
  zod@^3 react-hook-form@^7 @hookform/resolvers@^3 \
  @radix-ui/react-dialog @radix-ui/react-dropdown-menu \
  @radix-ui/react-select @radix-ui/react-tabs \
  @radix-ui/react-toast @radix-ui/react-tooltip @radix-ui/react-slot \
  @monaco-editor/react@^4 \
  hyparquet@^1 \
  d3-scale@^4 d3-array@^3 \
  recharts@^2 \
  clsx@^2 class-variance-authority@^0.7 \
  lucide-react@^0.460
```

- [ ] **Step 2: Add dev dependencies**

```bash
pnpm add -D @types/d3-scale @types/d3-array \
  @playwright/test@^1.48 axe-playwright@^2 \
  prettier@^3 prettier-plugin-tailwindcss@^0.6
```

- [ ] **Step 3: Verify everything resolves**

```bash
pnpm install
pnpm exec tsc --noEmit
```

Expected: clean install, zero TS errors (no code yet, just config).

- [ ] **Step 4: Commit**

```bash
cd /Users/btn/research_platform
git add web/package.json web/pnpm-lock.yaml
git commit -m "chore(web): add runtime + dev dependencies"
```

---

### Task F3: Quality scripts (lint, format, type, test)

**Files:**
- Create: `web/.prettierrc.json`
- Create: `web/scripts/check.sh`
- Modify: `web/package.json` (scripts block)

- [ ] **Step 1: Create Prettier config**

Create `web/.prettierrc.json`:
```json
{
  "semi": true,
  "singleQuote": false,
  "trailingComma": "all",
  "printWidth": 100,
  "tabWidth": 2,
  "plugins": ["prettier-plugin-tailwindcss"]
}
```

- [ ] **Step 2: Add scripts to package.json**

In `web/package.json`, replace the `"scripts"` block with:
```json
"scripts": {
  "dev": "next dev --turbopack",
  "build": "next build",
  "start": "next start",
  "lint": "next lint",
  "type": "tsc --noEmit",
  "format": "prettier --check .",
  "format:fix": "prettier --write .",
  "test:e2e": "playwright test"
}
```

- [ ] **Step 3: Create unified check script**

Create `web/scripts/check.sh`:
```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
pnpm lint
pnpm type
pnpm format
```

```bash
chmod +x web/scripts/check.sh
```

- [ ] **Step 4: Run the check script**

```bash
cd web && ./scripts/check.sh
```

Expected: all three gates pass on the empty-ish project.

- [ ] **Step 5: Commit**

```bash
cd /Users/btn/research_platform
git add web/.prettierrc.json web/scripts/check.sh web/package.json
git commit -m "chore(web): add lint/type/format check script"
```

---

### Task F4: Playwright bootstrap

**Files:**
- Create: `web/playwright.config.ts`
- Create: `web/tests/e2e/smoke.spec.ts`

- [ ] **Step 1: Initialize Playwright**

Run (in `web/`):
```bash
pnpm exec playwright install chromium
```

- [ ] **Step 2: Write the failing smoke test**

Create `web/tests/e2e/smoke.spec.ts`:
```ts
import { test, expect } from "@playwright/test";

test("dev server serves the root page", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/Quant Research|Next/);
});
```

- [ ] **Step 3: Create Playwright config**

Create `web/playwright.config.ts`:
```ts
import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./tests",
  fullyParallel: false,
  retries: 0,
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL: "http://127.0.0.1:3000",
    trace: "on-first-retry",
    screenshot: "only-on-failure",
  },
  webServer: {
    command: "pnpm dev",
    url: "http://127.0.0.1:3000",
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  },
  projects: [{ name: "chromium", use: devices["Desktop Chrome"] }],
});
```

- [ ] **Step 4: Run the smoke test**

```bash
cd web && pnpm test:e2e tests/e2e/smoke.spec.ts
```

Expected: 1 passed. Playwright boots `pnpm dev` automatically.

- [ ] **Step 5: Commit**

```bash
cd /Users/btn/research_platform
git add web/playwright.config.ts web/tests/
git commit -m "test(web): playwright bootstrap + smoke test"
```

---

## Theme 2 — Design system + base UI primitives

### Task F5: Design tokens (CSS variables + Tailwind theme)

**Files:**
- Modify: `web/app/globals.css`
- Modify: `web/tailwind.config.ts`
- Create: `web/lib/design/tokens.ts`

- [ ] **Step 1: Replace globals.css with design tokens**

Replace `web/app/globals.css` with:
```css
@tailwind base;
@tailwind components;
@tailwind utilities;

:root {
  /* Surfaces */
  --color-surface:        oklch(98% 0 0);
  --color-surface-2:      oklch(96% 0 0);
  --color-surface-3:      oklch(93% 0 0);
  --color-border:         oklch(88% 0 0);

  /* Text */
  --color-text:           oklch(18% 0 0);
  --color-text-muted:     oklch(48% 0 0);

  /* Accents */
  --color-accent:         oklch(58% 0.18 250);
  --color-accent-fg:      oklch(98% 0 0);
  --color-success:        oklch(62% 0.16 145);
  --color-warning:        oklch(74% 0.16  75);
  --color-danger:         oklch(58% 0.20  25);

  /* Heatmap diverging (red → neutral → green) */
  --color-heat-pos:       oklch(62% 0.18 145);
  --color-heat-mid:       oklch(92% 0 0);
  --color-heat-neg:       oklch(58% 0.20  25);

  /* Typography */
  --font-sans:            "Inter", ui-sans-serif, system-ui, sans-serif;
  --font-mono:            "JetBrains Mono", ui-monospace, monospace;
  --text-xs:              0.75rem;
  --text-sm:              0.875rem;
  --text-base:            1rem;
  --text-lg:              1.125rem;
  --text-xl:              1.5rem;
  --text-2xl:             clamp(1.75rem, 1.5rem + 1vw, 2.5rem);

  /* Spacing rhythm */
  --space-section:        clamp(3rem, 2rem + 4vw, 6rem);

  /* Motion */
  --duration-fast:        120ms;
  --duration-normal:      240ms;
  --ease-out:             cubic-bezier(0.16, 1, 0.3, 1);
}

html, body { background: var(--color-surface); color: var(--color-text); font-family: var(--font-sans); }

* { border-color: var(--color-border); }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: 0ms !important; transition-duration: 0ms !important; }
}
```

- [ ] **Step 2: Wire tokens into Tailwind**

Replace `web/tailwind.config.ts` with:
```ts
import type { Config } from "tailwindcss";

export default {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        surface:    "var(--color-surface)",
        "surface-2":"var(--color-surface-2)",
        "surface-3":"var(--color-surface-3)",
        border:     "var(--color-border)",
        text:       "var(--color-text)",
        "text-muted":"var(--color-text-muted)",
        accent:     "var(--color-accent)",
        "accent-fg":"var(--color-accent-fg)",
        success:    "var(--color-success)",
        warning:    "var(--color-warning)",
        danger:     "var(--color-danger)",
      },
      fontFamily: {
        sans: "var(--font-sans)",
        mono: "var(--font-mono)",
      },
      transitionTimingFunction: { "out-expo": "var(--ease-out)" },
    },
  },
  plugins: [],
} satisfies Config;
```

- [ ] **Step 3: Mirror tokens in TS**

Create `web/lib/design/tokens.ts`:
```ts
export const tokens = {
  duration: { fast: 120, normal: 240 },
  ease: "cubic-bezier(0.16, 1, 0.3, 1)",
} as const;
```

- [ ] **Step 4: Verify**

```bash
cd web && ./scripts/check.sh
```

- [ ] **Step 5: Commit**

```bash
cd /Users/btn/research_platform
git add web/app/globals.css web/tailwind.config.ts web/lib/design/tokens.ts
git commit -m "feat(web): design tokens (CSS vars + Tailwind + TS mirror)"
```

---

### Task F6: Button + Input primitives

**Files:**
- Create: `web/components/ui/Button.tsx`
- Create: `web/components/ui/Input.tsx`
- Create: `web/lib/utils.ts`
- Create: `web/tests/visual/primitives.spec.ts`

- [ ] **Step 1: Add `cn` utility**

Create `web/lib/utils.ts`:
```ts
import { clsx, type ClassValue } from "clsx";

export function cn(...inputs: ClassValue[]): string {
  return clsx(inputs);
}
```

- [ ] **Step 2: Implement Button**

Create `web/components/ui/Button.tsx`:
```tsx
"use client";
import { cva, type VariantProps } from "class-variance-authority";
import { forwardRef, type ButtonHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

const button = cva(
  "inline-flex items-center justify-center gap-2 rounded-md text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        primary:   "bg-accent text-accent-fg hover:opacity-90",
        secondary: "bg-surface-2 text-text hover:bg-surface-3",
        ghost:     "text-text hover:bg-surface-2",
        danger:    "bg-danger text-accent-fg hover:opacity-90",
      },
      size: {
        sm: "h-8 px-3",
        md: "h-10 px-4",
        lg: "h-12 px-6 text-base",
      },
    },
    defaultVariants: { variant: "primary", size: "md" },
  },
);

export interface ButtonProps
  extends ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof button> {}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { className, variant, size, ...props },
  ref,
) {
  return <button ref={ref} className={cn(button({ variant, size }), className)} {...props} />;
});
```

- [ ] **Step 3: Implement Input**

Create `web/components/ui/Input.tsx`:
```tsx
"use client";
import { forwardRef, type InputHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement>>(
  function Input({ className, ...props }, ref) {
    return (
      <input
        ref={ref}
        className={cn(
          "h-10 w-full rounded-md border border-border bg-surface px-3 text-sm",
          "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent",
          "disabled:cursor-not-allowed disabled:opacity-50",
          className,
        )}
        {...props}
      />
    );
  },
);
```

- [ ] **Step 4: Visual snapshot test**

Create `web/tests/visual/primitives.spec.ts`:
```ts
import { test, expect } from "@playwright/test";

test("button + input variants render", async ({ page }) => {
  await page.setContent(`
    <html><head><link rel="stylesheet" href="/_next/static/css/app.css" /></head>
    <body><h1>primitives smoke</h1></body></html>
  `);
  // Real visual test arrives in F38; this is just a placeholder smoke check
  await expect(page.locator("h1")).toHaveText("primitives smoke");
});
```

- [ ] **Step 5: Commit**

```bash
cd /Users/btn/research_platform
git add web/components/ui/Button.tsx web/components/ui/Input.tsx web/lib/utils.ts web/tests/visual/primitives.spec.ts
git commit -m "feat(web): Button + Input primitives with CVA variants"
```

---

### Task F7: Select, Dialog, Dropdown, Tabs (Radix wrappers)

**Files:**
- Create: `web/components/ui/Select.tsx`
- Create: `web/components/ui/Dialog.tsx`
- Create: `web/components/ui/Dropdown.tsx`
- Create: `web/components/ui/Tabs.tsx`

- [ ] **Step 1: Implement Select**

Create `web/components/ui/Select.tsx`:
```tsx
"use client";
import * as RS from "@radix-ui/react-select";
import { Check, ChevronDown } from "lucide-react";
import { forwardRef, type ReactNode } from "react";
import { cn } from "@/lib/utils";

export const Select = RS.Root;
export const SelectValue = RS.Value;

export const SelectTrigger = forwardRef<
  HTMLButtonElement,
  RS.SelectTriggerProps & { className?: string }
>(function SelectTrigger({ className, children, ...props }, ref) {
  return (
    <RS.Trigger
      ref={ref}
      className={cn(
        "flex h-10 w-full items-center justify-between gap-2 rounded-md border border-border bg-surface px-3 text-sm",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent",
        className,
      )}
      {...props}
    >
      {children}
      <RS.Icon><ChevronDown className="h-4 w-4 opacity-60" /></RS.Icon>
    </RS.Trigger>
  );
});

export function SelectContent({ children }: { children: ReactNode }) {
  return (
    <RS.Portal>
      <RS.Content
        className="z-50 overflow-hidden rounded-md border border-border bg-surface shadow-lg"
        position="popper"
        sideOffset={4}
      >
        <RS.Viewport className="p-1">{children}</RS.Viewport>
      </RS.Content>
    </RS.Portal>
  );
}

export const SelectItem = forwardRef<HTMLDivElement, RS.SelectItemProps>(function SelectItem(
  { className, children, ...props },
  ref,
) {
  return (
    <RS.Item
      ref={ref}
      className={cn(
        "relative flex h-9 cursor-pointer select-none items-center rounded-sm pl-8 pr-3 text-sm",
        "data-[highlighted]:bg-surface-2 data-[highlighted]:outline-none",
        className,
      )}
      {...props}
    >
      <span className="absolute left-2 inline-flex h-4 w-4 items-center justify-center">
        <RS.ItemIndicator><Check className="h-4 w-4" /></RS.ItemIndicator>
      </span>
      <RS.ItemText>{children}</RS.ItemText>
    </RS.Item>
  );
});
```

- [ ] **Step 2: Implement Dialog**

Create `web/components/ui/Dialog.tsx`:
```tsx
"use client";
import * as RD from "@radix-ui/react-dialog";
import { X } from "lucide-react";
import { type ReactNode } from "react";
import { cn } from "@/lib/utils";

export const Dialog = RD.Root;
export const DialogTrigger = RD.Trigger;

export function DialogContent({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <RD.Portal>
      <RD.Overlay className="fixed inset-0 z-40 bg-black/40 backdrop-blur-sm" />
      <RD.Content
        className={cn(
          "fixed left-1/2 top-1/2 z-50 w-full max-w-lg -translate-x-1/2 -translate-y-1/2 rounded-lg border border-border bg-surface p-6 shadow-xl",
          className,
        )}
      >
        {children}
        <RD.Close className="absolute right-4 top-4 rounded-md p-1 text-text-muted hover:bg-surface-2">
          <X className="h-4 w-4" />
        </RD.Close>
      </RD.Content>
    </RD.Portal>
  );
}

export const DialogTitle = RD.Title;
export const DialogDescription = RD.Description;
```

- [ ] **Step 3: Implement Dropdown**

Create `web/components/ui/Dropdown.tsx`:
```tsx
"use client";
import * as RM from "@radix-ui/react-dropdown-menu";
import { type ReactNode } from "react";
import { cn } from "@/lib/utils";

export const Dropdown = RM.Root;
export const DropdownTrigger = RM.Trigger;

export function DropdownContent({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <RM.Portal>
      <RM.Content
        sideOffset={4}
        className={cn(
          "z-50 min-w-[10rem] overflow-hidden rounded-md border border-border bg-surface p-1 shadow-lg",
          className,
        )}
      >
        {children}
      </RM.Content>
    </RM.Portal>
  );
}

export function DropdownItem({ children, onSelect }: { children: ReactNode; onSelect?: () => void }) {
  return (
    <RM.Item
      onSelect={onSelect}
      className="flex h-9 cursor-pointer select-none items-center rounded-sm px-3 text-sm data-[highlighted]:bg-surface-2 data-[highlighted]:outline-none"
    >
      {children}
    </RM.Item>
  );
}
```

- [ ] **Step 4: Implement Tabs**

Create `web/components/ui/Tabs.tsx`:
```tsx
"use client";
import * as RT from "@radix-ui/react-tabs";
import { type ReactNode } from "react";
import { cn } from "@/lib/utils";

export const Tabs = RT.Root;

export function TabsList({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <RT.List
      className={cn(
        "inline-flex h-10 items-center justify-center rounded-md bg-surface-2 p-1 text-text-muted",
        className,
      )}
    >
      {children}
    </RT.List>
  );
}

export function TabsTrigger({ value, children }: { value: string; children: ReactNode }) {
  return (
    <RT.Trigger
      value={value}
      className="inline-flex items-center justify-center whitespace-nowrap rounded-sm px-3 py-1.5 text-sm font-medium data-[state=active]:bg-surface data-[state=active]:text-text data-[state=active]:shadow-sm"
    >
      {children}
    </RT.Trigger>
  );
}

export function TabsContent({ value, children }: { value: string; children: ReactNode }) {
  return <RT.Content value={value} className="mt-4 focus-visible:outline-none">{children}</RT.Content>;
}
```

- [ ] **Step 5: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/components/ui/
git commit -m "feat(web): Radix-backed Select/Dialog/Dropdown/Tabs primitives"
```

---

### Task F8: Card + Banner + Toast

**Files:**
- Create: `web/components/ui/Card.tsx`
- Create: `web/components/ui/Banner.tsx`
- Create: `web/components/ui/Toast.tsx`

- [ ] **Step 1: Card**

Create `web/components/ui/Card.tsx`:
```tsx
import { type HTMLAttributes } from "react";
import { cn } from "@/lib/utils";

export function Card({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn("rounded-lg border border-border bg-surface p-5 shadow-sm", className)}
      {...props}
    />
  );
}

export function CardHeader({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("mb-3 flex items-start justify-between gap-3", className)} {...props} />;
}

export function CardTitle({ className, ...props }: HTMLAttributes<HTMLHeadingElement>) {
  return <h3 className={cn("text-lg font-semibold text-text", className)} {...props} />;
}
```

- [ ] **Step 2: Banner (used for survivorship-bias warning, etc.)**

Create `web/components/ui/Banner.tsx`:
```tsx
import { AlertTriangle, Info } from "lucide-react";
import { type ReactNode } from "react";
import { cn } from "@/lib/utils";

type Tone = "info" | "warning";

const styles: Record<Tone, string> = {
  info: "bg-surface-2 text-text border-border",
  warning: "bg-warning/15 text-text border-warning/50",
};

export function Banner({ tone = "info", children, className }: { tone?: Tone; children: ReactNode; className?: string }) {
  const Icon = tone === "warning" ? AlertTriangle : Info;
  return (
    <div className={cn("flex items-start gap-3 rounded-md border p-3 text-sm", styles[tone], className)}>
      <Icon className="h-4 w-4 mt-0.5 flex-shrink-0" />
      <div>{children}</div>
    </div>
  );
}
```

- [ ] **Step 3: Toast (Radix wrapper, used by mutation hooks)**

Create `web/components/ui/Toast.tsx`:
```tsx
"use client";
import * as RT from "@radix-ui/react-toast";
import { createContext, useCallback, useContext, useState, type ReactNode } from "react";
import { cn } from "@/lib/utils";

type Tone = "info" | "success" | "error";
type Msg = { id: number; title: string; description?: string; tone: Tone };

const Ctx = createContext<(t: Omit<Msg, "id">) => void>(() => {});

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<Msg[]>([]);
  const push = useCallback((t: Omit<Msg, "id">) => {
    setItems((prev) => [...prev, { ...t, id: Date.now() + Math.random() }]);
  }, []);
  return (
    <Ctx.Provider value={push}>
      <RT.Provider swipeDirection="right">
        {children}
        {items.map((m) => (
          <RT.Root
            key={m.id}
            onOpenChange={(open) => !open && setItems((p) => p.filter((x) => x.id !== m.id))}
            className={cn(
              "rounded-md border bg-surface p-3 shadow-lg",
              m.tone === "success" && "border-success/50",
              m.tone === "error" && "border-danger/50",
              m.tone === "info" && "border-border",
            )}
          >
            <RT.Title className="text-sm font-medium">{m.title}</RT.Title>
            {m.description && <RT.Description className="mt-1 text-xs text-text-muted">{m.description}</RT.Description>}
          </RT.Root>
        ))}
        <RT.Viewport className="fixed bottom-4 right-4 z-50 flex w-80 flex-col gap-2" />
      </RT.Provider>
    </Ctx.Provider>
  );
}

export const useToast = () => useContext(Ctx);
```

- [ ] **Step 4: Verify gates**

```bash
cd web && ./scripts/check.sh
```

- [ ] **Step 5: Commit**

```bash
cd /Users/btn/research_platform
git add web/components/ui/Card.tsx web/components/ui/Banner.tsx web/components/ui/Toast.tsx
git commit -m "feat(web): Card + Banner + Toast primitives"
```

---

## Theme 3 — Typed API client

### Task F9: API fetch wrapper + Zod schemas mirroring backend

**Files:**
- Create: `web/lib/api/client.ts`
- Create: `web/lib/api/types.ts`

- [ ] **Step 1: Implement fetch wrapper**

Create `web/lib/api/client.ts`:
```ts
export type ApiError = {
  status: number;
  code: string;
  message: string;
  details?: Record<string, unknown>;
};

async function parseError(res: Response): Promise<ApiError> {
  let body: unknown;
  try { body = await res.json(); } catch { body = null; }
  const err = (body as { error?: { code?: string; message?: string; details?: Record<string, unknown> } } | null)?.error;
  return {
    status: res.status,
    code: err?.code ?? "HTTP_ERROR",
    message: err?.message ?? res.statusText,
    details: err?.details,
  };
}

export async function apiFetch<T>(
  path: string,
  init?: RequestInit & { json?: unknown },
): Promise<T> {
  const headers = new Headers(init?.headers);
  if (init?.json !== undefined) headers.set("Content-Type", "application/json");
  const res = await fetch(`/api${path}`, {
    ...init,
    headers,
    body: init?.json !== undefined ? JSON.stringify(init.json) : init?.body,
  });
  if (!res.ok) throw await parseError(res);
  if (res.status === 204) return undefined as T;
  const ct = res.headers.get("content-type") ?? "";
  if (ct.includes("application/json")) return (await res.json()) as T;
  if (ct.includes("application/octet-stream")) return (await res.arrayBuffer()) as T;
  return (await res.text()) as T;
}
```

- [ ] **Step 2: Define Zod schemas for backend types**

Create `web/lib/api/types.ts`:
```ts
import { z } from "zod";

export const TickerStatus = z.object({
  last_fetched: z.string().nullable(),
  rows: z.number().int().nonnegative(),
  error: z.string().nullable(),
});
export type TickerStatus = z.infer<typeof TickerStatus>;

export const DataStatus = z.object({
  configured: z.number().int(),
  loaded: z.number().int(),
  errored: z.number().int(),
  unloaded: z.number().int(),
  tickers: z.record(z.string(), TickerStatus),
});
export type DataStatus = z.infer<typeof DataStatus>;

export const Universe = z.object({ tickers: z.array(z.string()) });
export type Universe = z.infer<typeof Universe>;

export const IndicatorSpec = z.object({
  name: z.string(),
  category: z.string(),
  inputs: z.array(z.object({ name: z.string(), kind: z.string() })),
  params: z.array(
    z.object({
      name: z.string(),
      type: z.enum(["int", "float"]),
      default: z.number(),
      range: z.tuple([z.number(), z.number()]),
    }),
  ),
  outputs: z.array(z.string()),
});
export type IndicatorSpec = z.infer<typeof IndicatorSpec>;

export const ComparisonOp = z.enum([">", "<", ">=", "<=", "==", "crosses_above", "crosses_below"]);
export type ComparisonOp = z.infer<typeof ComparisonOp>;

export const FieldName = z.enum(["open", "high", "low", "close", "volume"]);

export const IndicatorCall = z.object({
  fn: z.string(),
  args: z.array(z.union([z.number(), z.string()])),
});

export const Expression = z.union([z.number(), z.string(), IndicatorCall]);

export const Comparison = z.object({
  lhs: Expression,
  op: ComparisonOp,
  rhs: Expression,
});

export const BuiltinExit = z.object({
  type: z.enum(["stop_loss", "take_profit"]),
  pct: z.number(),
});

export const Group: z.ZodType<{ op: "AND" | "OR"; conditions: Condition[] }> = z.lazy(() =>
  z.object({
    op: z.enum(["AND", "OR"]),
    conditions: z.array(Condition),
  }),
);
export const Condition = z.union([Comparison, BuiltinExit, Group]);
export type Condition = z.infer<typeof Comparison> | z.infer<typeof BuiltinExit> | { op: "AND" | "OR"; conditions: Condition[] };

export const Parameter = z.object({
  name: z.string(),
  type: z.enum(["int", "float"]),
  default: z.number(),
  range: z.tuple([z.number(), z.number(), z.number()]),
});

export const Sizing = z.object({
  type: z.enum(["fixed_cash", "pct_equity", "vol_target"]),
  value: z.number().positive(),
});

export const Execution = z.object({
  commission_pct: z.number().nonnegative(),
  slippage_bps: z.number().nonnegative(),
  fill: z.literal("next_open"),
  sizing: Sizing,
});

export const Strategy = z.object({
  name: z.string(),
  description: z.string().optional().default(""),
  universe: z.union([z.array(z.string()), z.literal("SET100")]),
  parameters: z.array(Parameter).default([]),
  entry_rules: Group,
  exit_rules: Group,
  execution: Execution,
});
export type Strategy = z.infer<typeof Strategy>;

export const StoredStrategy = Strategy.extend({ id: z.string() });
export type StoredStrategy = z.infer<typeof StoredStrategy>;

export const Kpis = z.object({
  cagr: z.number().nullable(), total_return: z.number().nullable(), annualized_return: z.number().nullable(),
  sharpe: z.number().nullable(), sortino: z.number().nullable(), calmar: z.number().nullable(),
  max_dd: z.number().nullable(), avg_dd: z.number().nullable(), dd_duration_days: z.number().nullable(),
  win_rate: z.number().nullable(), profit_factor: z.number().nullable(),
  avg_win: z.number().nullable(), avg_loss: z.number().nullable(),
  expectancy: z.number().nullable(), n_trades: z.number().int().nonnegative(),
}).partial();
export type Kpis = z.infer<typeof Kpis>;
```

- [ ] **Step 3: Verify**

```bash
cd web && ./scripts/check.sh
```

- [ ] **Step 4: Commit**

```bash
cd /Users/btn/research_platform
git add web/lib/api/client.ts web/lib/api/types.ts
git commit -m "feat(web): typed API client + Zod schemas mirroring backend"
```

---

### Task F10: Resource API modules

**Files:**
- Create: `web/lib/api/universe.ts`
- Create: `web/lib/api/indicators.ts`
- Create: `web/lib/api/strategies.ts`
- Create: `web/lib/api/backtest.ts`
- Create: `web/lib/api/optimize.ts`
- Create: `web/lib/api/jobs.ts`
- Create: `web/lib/api/runs.ts`

- [ ] **Step 1: universe.ts**

```ts
import { apiFetch } from "./client";
import { DataStatus, Universe } from "./types";

export const getUniverse = () => apiFetch<unknown>("/universe").then(Universe.parse);
export const reloadUniverse = () => apiFetch<{ ok: boolean }>("/universe/reload", { method: "POST", json: {} });
export const getDataStatus = () => apiFetch<unknown>("/data/status").then(DataStatus.parse);
export const refreshData = () => apiFetch<{ ok: boolean }>("/data/refresh", { method: "POST", json: {} });
```

- [ ] **Step 2: indicators.ts**

```ts
import { apiFetch } from "./client";
import { IndicatorSpec } from "./types";
import { z } from "zod";

const ListResponse = z.object({ indicators: z.array(IndicatorSpec) });

export const listIndicators = () => apiFetch<unknown>("/indicators").then(ListResponse.parse);

export const getIndicator = (name: string) =>
  apiFetch<{ name: string; source: string | null }>(`/indicators/${encodeURIComponent(name)}`);

export const putIndicator = (name: string, source: string) =>
  apiFetch<{ name: string; smoke_seconds: number }>(
    `/indicators/${encodeURIComponent(name)}`,
    { method: "PUT", json: { source } },
  );

export const deleteIndicator = (name: string) =>
  apiFetch<{ ok: boolean }>(`/indicators/${encodeURIComponent(name)}`, { method: "DELETE" });
```

- [ ] **Step 3: strategies.ts**

```ts
import { apiFetch } from "./client";
import { Strategy, StoredStrategy } from "./types";
import { z } from "zod";

const ListResponse = z.object({ strategies: z.array(StoredStrategy) });

export const listStrategies = () => apiFetch<unknown>("/strategies").then(ListResponse.parse);
export const getStrategy = (id: string) =>
  apiFetch<unknown>(`/strategies/${encodeURIComponent(id)}`).then(StoredStrategy.parse);
export const putStrategy = (id: string, body: Strategy) =>
  apiFetch<{ ok: boolean; id: string }>(`/strategies/${encodeURIComponent(id)}`, {
    method: "PUT",
    json: body,
  });
export const deleteStrategy = (id: string) =>
  apiFetch<{ ok: boolean }>(`/strategies/${encodeURIComponent(id)}`, { method: "DELETE" });
```

- [ ] **Step 4: backtest.ts**

```ts
import { apiFetch } from "./client";
import { Kpis, Strategy } from "./types";
import { z } from "zod";

export type BacktestMode = "per_symbol" | "portfolio";

export const BacktestResponse = z.object({
  mode: z.enum(["per_symbol", "portfolio"]),
  kpis: Kpis,
  per_symbol: z.record(z.string(), Kpis).nullable(),
  equity_curve: z.array(z.object({ date: z.string(), value: z.number() })),
});
export type BacktestResponse = z.infer<typeof BacktestResponse>;

export const runBacktest = (body: {
  strategy: Strategy;
  params: Record<string, number>;
  mode: BacktestMode;
}) =>
  apiFetch<unknown>("/backtest", { method: "POST", json: body }).then(BacktestResponse.parse);
```

- [ ] **Step 5: optimize.ts + jobs.ts + runs.ts**

Create `web/lib/api/optimize.ts`:
```ts
import { apiFetch } from "./client";
import { Strategy } from "./types";
import { z } from "zod";

export type AxisSpec = { start: number; stop: number; step: number };
export type ParamGrid = Record<string, AxisSpec>;
export type WalkForward = { enabled: boolean; train_years?: number; test_years?: number; step_months?: number };

const SubmitResponse = z.object({ job_id: z.string() });

export const submitOptimize = (body: {
  strategy: Strategy;
  mode: "per_symbol" | "portfolio";
  param_grid: ParamGrid;
  walk_forward: WalkForward;
  metric_for_selection: string;
}) => apiFetch<unknown>("/optimize", { method: "POST", json: body }).then(SubmitResponse.parse);
```

Create `web/lib/api/jobs.ts`:
```ts
import { apiFetch } from "./client";
import { z } from "zod";

export const JobMeta = z.object({
  id: z.string(),
  type: z.string(),
  created_at: z.string(),
  status: z.enum(["queued", "running", "completed", "cancelled", "interrupted", "error"]),
  duration_seconds: z.number(),
  strategy_snapshot: z.record(z.string(), z.unknown()),
  param_grid: z.record(z.string(), z.object({ start: z.number(), stop: z.number(), step: z.number() })),
  walk_forward: z.record(z.string(), z.unknown()),
  universe_snapshot: z.array(z.string()),
  data_snapshot_hash: z.string(),
  engine_version: z.string(),
  totals: z.object({ combos: z.number(), completed: z.number(), failed: z.number() }),
  summary: z.unknown().nullable(),
});
export type JobMeta = z.infer<typeof JobMeta>;

export const listJobs = () =>
  apiFetch<unknown>("/jobs").then((d) => z.object({ jobs: z.array(JobMeta) }).parse(d).jobs);

export const getJob = (id: string) =>
  apiFetch<unknown>(`/jobs/${encodeURIComponent(id)}`).then(JobMeta.parse);

export const cancelJob = (id: string) =>
  apiFetch<{ ok: boolean }>(`/jobs/${encodeURIComponent(id)}`, { method: "DELETE" });

export const fetchHeatmapBytes = (id: string) =>
  apiFetch<ArrayBuffer>(`/jobs/${encodeURIComponent(id)}/heatmap`);
```

Create `web/lib/api/runs.ts`:
```ts
import { apiFetch } from "./client";
import { z } from "zod";

export const RunRecord = z.object({
  id: z.string(),
  type: z.enum(["backtest", "optimization"]),
  created_at: z.string(),
  strategy_id: z.string(),
  status: z.string(),
});
export type RunRecord = z.infer<typeof RunRecord>;

export const listRuns = () =>
  apiFetch<unknown>("/runs").then((d) => z.object({ runs: z.array(RunRecord) }).parse(d).runs);

export const getRun = (id: string) =>
  apiFetch<Record<string, unknown>>(`/runs/${encodeURIComponent(id)}`);
```

- [ ] **Step 6: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/lib/api/
git commit -m "feat(web): resource API modules for all backend endpoints"
```

---

### Task F11: TanStack Query hooks (queries)

**Files:**
- Create: `web/app/providers.tsx`
- Create: `web/lib/hooks/useUniverse.ts`
- Create: `web/lib/hooks/useDataStatus.ts`
- Create: `web/lib/hooks/useIndicators.ts`
- Create: `web/lib/hooks/useStrategies.ts`
- Create: `web/lib/hooks/useRuns.ts`

- [ ] **Step 1: Providers wrapper**

Create `web/app/providers.tsx`:
```tsx
"use client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ReactQueryDevtools } from "@tanstack/react-query-devtools";
import { useState, type ReactNode } from "react";
import { ToastProvider } from "@/components/ui/Toast";

export function Providers({ children }: { children: ReactNode }) {
  const [qc] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: { refetchOnWindowFocus: false, staleTime: 30_000, retry: 1 },
          mutations: { retry: 0 },
        },
      }),
  );
  return (
    <QueryClientProvider client={qc}>
      <ToastProvider>{children}</ToastProvider>
      <ReactQueryDevtools initialIsOpen={false} />
    </QueryClientProvider>
  );
}
```

- [ ] **Step 2: useUniverse + useDataStatus**

Create `web/lib/hooks/useUniverse.ts`:
```ts
import { useQuery } from "@tanstack/react-query";
import { getUniverse } from "@/lib/api/universe";

export const useUniverse = () =>
  useQuery({ queryKey: ["universe"], queryFn: getUniverse });
```

Create `web/lib/hooks/useDataStatus.ts`:
```ts
import { useQuery } from "@tanstack/react-query";
import { getDataStatus } from "@/lib/api/universe";

export const useDataStatus = () =>
  useQuery({ queryKey: ["data-status"], queryFn: getDataStatus, refetchInterval: 30_000 });
```

- [ ] **Step 3: useIndicators (list only)**

Create `web/lib/hooks/useIndicators.ts`:
```ts
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { deleteIndicator, listIndicators, putIndicator } from "@/lib/api/indicators";

export const useIndicators = () =>
  useQuery({ queryKey: ["indicators"], queryFn: listIndicators });

export function usePutIndicator() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ name, source }: { name: string; source: string }) => putIndicator(name, source),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["indicators"] }),
  });
}

export function useDeleteIndicator() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: deleteIndicator,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["indicators"] }),
  });
}
```

- [ ] **Step 4: useStrategies + useRuns**

Create `web/lib/hooks/useStrategies.ts`:
```ts
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { deleteStrategy, getStrategy, listStrategies, putStrategy } from "@/lib/api/strategies";
import type { Strategy } from "@/lib/api/types";

export const useStrategies = () =>
  useQuery({ queryKey: ["strategies"], queryFn: listStrategies });

export const useStrategy = (id: string) =>
  useQuery({ queryKey: ["strategy", id], queryFn: () => getStrategy(id), enabled: !!id });

export function usePutStrategy() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, body }: { id: string; body: Strategy }) => putStrategy(id, body),
    onSuccess: (_d, vars) => {
      qc.invalidateQueries({ queryKey: ["strategies"] });
      qc.invalidateQueries({ queryKey: ["strategy", vars.id] });
    },
  });
}

export function useDeleteStrategy() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: deleteStrategy,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["strategies"] }),
  });
}
```

Create `web/lib/hooks/useRuns.ts`:
```ts
import { useQuery } from "@tanstack/react-query";
import { getRun, listRuns } from "@/lib/api/runs";

export const useRuns = () => useQuery({ queryKey: ["runs"], queryFn: listRuns });
export const useRun = (id: string) =>
  useQuery({ queryKey: ["run", id], queryFn: () => getRun(id), enabled: !!id });
```

- [ ] **Step 5: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/app/providers.tsx web/lib/hooks/
git commit -m "feat(web): TanStack Query providers + read hooks"
```

---

### Task F12: SSE consumer hook + heatmap fetch hook

**Files:**
- Create: `web/lib/hooks/useJobStream.ts`
- Create: `web/lib/hooks/useHeatmap.ts`
- Create: `web/lib/api/heatmap.ts`

- [ ] **Step 1: SSE consumer**

Create `web/lib/hooks/useJobStream.ts`:
```ts
"use client";
import { useEffect, useReducer } from "react";

export type Cell = { combo_id: number; params: Record<string, number>; kpis: Record<string, number | null> };

export type StreamState = {
  status: "idle" | "running" | "done" | "error" | "cancelled";
  total: number;
  completed: number;
  cells: Cell[];
  error?: string;
};

type Action =
  | { kind: "started"; total: number }
  | { kind: "cell"; cell: Cell }
  | { kind: "progress"; completed: number }
  | { kind: "done" }
  | { kind: "error"; message: string };

function reducer(s: StreamState, a: Action): StreamState {
  switch (a.kind) {
    case "started": return { ...s, status: "running", total: a.total, completed: 0, cells: [] };
    case "cell":    return { ...s, completed: s.completed + 1, cells: [...s.cells, a.cell] };
    case "progress":return { ...s, completed: a.completed };
    case "done":    return { ...s, status: "done" };
    case "error":   return { ...s, status: "error", error: a.message };
  }
}

const initial: StreamState = { status: "idle", total: 0, completed: 0, cells: [] };

export function useJobStream(jobId: string | null): StreamState {
  const [state, dispatch] = useReducer(reducer, initial);
  useEffect(() => {
    if (!jobId) return;
    const es = new EventSource(`/api/jobs/${encodeURIComponent(jobId)}/stream`);
    es.addEventListener("started", (e) => {
      const data = JSON.parse((e as MessageEvent).data) as { total_combos: number };
      dispatch({ kind: "started", total: data.total_combos });
    });
    es.addEventListener("cell", (e) => {
      const cell = JSON.parse((e as MessageEvent).data) as Cell;
      dispatch({ kind: "cell", cell });
    });
    es.addEventListener("progress", (e) => {
      const data = JSON.parse((e as MessageEvent).data) as { done: number };
      dispatch({ kind: "progress", completed: data.done });
    });
    es.addEventListener("done", () => { dispatch({ kind: "done" }); es.close(); });
    es.addEventListener("error", (e) => {
      let msg = "stream error";
      try { msg = JSON.parse((e as MessageEvent).data).message ?? msg; } catch { /* network error */ }
      dispatch({ kind: "error", message: msg });
      es.close();
    });
    return () => es.close();
  }, [jobId]);
  return state;
}
```

- [ ] **Step 2: Heatmap decode helper**

Create `web/lib/api/heatmap.ts`:
```ts
import { parquetReadObjects } from "hyparquet";
import { fetchHeatmapBytes } from "./jobs";

export type HeatmapRow = {
  combo_id: number;
  window: string;
  [k: `param_${string}`]: number;
  [k: `kpi_${string}`]: number | null;
};

export async function fetchHeatmap(jobId: string): Promise<HeatmapRow[]> {
  const buf = await fetchHeatmapBytes(jobId);
  const rows = await parquetReadObjects({ file: buf });
  return rows as HeatmapRow[];
}
```

- [ ] **Step 3: Heatmap hook**

Create `web/lib/hooks/useHeatmap.ts`:
```ts
import { useQuery } from "@tanstack/react-query";
import { fetchHeatmap } from "@/lib/api/heatmap";

export const useHeatmap = (jobId: string | null) =>
  useQuery({
    queryKey: ["heatmap", jobId],
    queryFn: () => fetchHeatmap(jobId!),
    enabled: !!jobId,
    staleTime: Infinity,
  });
```

- [ ] **Step 4: Verify**

```bash
cd web && ./scripts/check.sh
```

- [ ] **Step 5: Commit**

```bash
cd /Users/btn/research_platform
git add web/lib/hooks/useJobStream.ts web/lib/hooks/useHeatmap.ts web/lib/api/heatmap.ts
git commit -m "feat(web): SSE stream hook + parquet heatmap fetch hook"
```

---

## Theme 4 — Root layout, navigation, dashboard

### Task F13: Root layout + providers

**Files:**
- Modify: `web/app/layout.tsx`

- [ ] **Step 1: Replace layout.tsx**

Replace `web/app/layout.tsx` with:
```tsx
import type { Metadata } from "next";
import { Providers } from "./providers";
import "./globals.css";

export const metadata: Metadata = {
  title: "Quant Research Platform",
  description: "Local SET100 backtesting + optimization",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-surface text-text antialiased">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
```

- [ ] **Step 2: Verify dev server boots**

```bash
cd web && pnpm dev &
sleep 4
curl -s http://127.0.0.1:3000 | grep -c "Quant Research"
kill %1 2>/dev/null
```

Expected: prints `1` (title appears in HTML).

- [ ] **Step 3: Commit**

```bash
cd /Users/btn/research_platform
git add web/app/layout.tsx
git commit -m "feat(web): root layout with providers + theme"
```

---

### Task F14: TopNav component

**Files:**
- Create: `web/components/nav/TopNav.tsx`

- [ ] **Step 1: Implement**

Create `web/components/nav/TopNav.tsx`:
```tsx
import Link from "next/link";
import { BarChart3, Beaker, FileCode2, Layers, ListTree, Settings } from "lucide-react";

const items = [
  { href: "/", label: "Dashboard", icon: BarChart3 },
  { href: "/strategies", label: "Strategies", icon: ListTree },
  { href: "/indicators", label: "Indicators", icon: FileCode2 },
  { href: "/optimize/new", label: "Optimize", icon: Beaker },
  { href: "/runs", label: "Runs", icon: Layers },
  { href: "/settings", label: "Settings", icon: Settings },
] as const;

export function TopNav() {
  return (
    <header className="border-b border-border bg-surface-2/50 backdrop-blur">
      <nav aria-label="Main navigation" className="mx-auto flex max-w-7xl items-center gap-1 px-4 py-3">
        <span className="mr-6 font-mono text-sm font-semibold">qrp</span>
        {items.map(({ href, label, icon: Icon }) => (
          <Link
            key={href}
            href={href}
            className="inline-flex h-9 items-center gap-2 rounded-md px-3 text-sm text-text-muted transition-colors hover:bg-surface-3 hover:text-text"
          >
            <Icon className="h-4 w-4" />
            {label}
          </Link>
        ))}
      </nav>
    </header>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/components/nav/TopNav.tsx
git commit -m "feat(web): TopNav with route links"
```

---

### Task F15: Dashboard page

**Files:**
- Replace: `web/app/page.tsx`

- [ ] **Step 1: Replace page.tsx**

Replace `web/app/page.tsx` with:
```tsx
"use client";
import Link from "next/link";
import { TopNav } from "@/components/nav/TopNav";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Banner } from "@/components/ui/Banner";
import { useRuns } from "@/lib/hooks/useRuns";
import { useDataStatus } from "@/lib/hooks/useDataStatus";

export default function Dashboard() {
  const runs = useRuns();
  const data = useDataStatus();
  const recent = runs.data?.slice(0, 5) ?? [];

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-7xl px-4 py-10">
        <h1 className="mb-2 text-2xl font-semibold">Dashboard</h1>
        <p className="mb-8 text-text-muted">
          Recent runs and quick actions for the SET100 research workspace.
        </p>

        {data.data && data.data.loaded < data.data.configured && (
          <Banner tone="warning" className="mb-6">
            {data.data.loaded} of {data.data.configured} tickers loaded.{" "}
            <Link href="/settings" className="underline">Open settings</Link> to refresh data.
          </Banner>
        )}

        <div className="mb-8 flex gap-3">
          <Link href="/strategies"><Button>New backtest</Button></Link>
          <Link href="/optimize/new"><Button variant="secondary">New optimization</Button></Link>
        </div>

        <h2 className="mb-3 text-lg font-semibold">Recent runs</h2>
        {runs.isLoading && <p className="text-text-muted">Loading…</p>}
        {recent.length === 0 && !runs.isLoading && (
          <p className="text-text-muted">No runs yet. Create a strategy and run a backtest to get started.</p>
        )}
        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
          {recent.map((r) => (
            <Link key={r.id} href={r.type === "optimization" ? `/runs/${r.id}` : `/runs/${r.id}`}>
              <Card className="transition-colors hover:bg-surface-2">
                <CardHeader>
                  <CardTitle className="font-mono text-sm">{r.id}</CardTitle>
                  <span className="rounded bg-surface-3 px-2 py-0.5 text-xs uppercase tracking-wide text-text-muted">
                    {r.type}
                  </span>
                </CardHeader>
                <p className="text-sm text-text-muted">Strategy: {r.strategy_id}</p>
                <p className="mt-1 text-xs text-text-muted">{r.created_at}</p>
              </Card>
            </Link>
          ))}
        </div>
      </main>
    </div>
  );
}
```

- [ ] **Step 2: Visual check**

```bash
cd web && pnpm dev &
sleep 4
curl -s http://127.0.0.1:3000 | grep -c "Dashboard"
kill %1 2>/dev/null
```

Expected: `1`.

- [ ] **Step 3: Commit**

```bash
cd /Users/btn/research_platform
git add web/app/page.tsx
git commit -m "feat(web): dashboard with recent runs + data freshness banner"
```

---

## Theme 5 — Strategy list + Strategy Builder (rule editor)

### Task F16: Strategy list page

**Files:**
- Create: `web/app/strategies/page.tsx`

- [ ] **Step 1: Implement**

Create `web/app/strategies/page.tsx`:
```tsx
"use client";
import Link from "next/link";
import { Plus, Trash2 } from "lucide-react";
import { TopNav } from "@/components/nav/TopNav";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { useDeleteStrategy, useStrategies } from "@/lib/hooks/useStrategies";
import { useToast } from "@/components/ui/Toast";

export default function StrategiesPage() {
  const { data, isLoading } = useStrategies();
  const del = useDeleteStrategy();
  const toast = useToast();

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-7xl px-4 py-10">
        <div className="mb-8 flex items-center justify-between">
          <h1 className="text-2xl font-semibold">Strategies</h1>
          <Link href={`/strategies/${encodeURIComponent("new-" + Date.now())}/edit`}>
            <Button><Plus className="h-4 w-4" /> New strategy</Button>
          </Link>
        </div>

        {isLoading && <p className="text-text-muted">Loading…</p>}
        {data?.strategies.length === 0 && (
          <p className="text-text-muted">No strategies yet. Click “New strategy” to create one.</p>
        )}

        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {data?.strategies.map((s) => (
            <Card key={s.id}>
              <CardHeader>
                <CardTitle>{s.name}</CardTitle>
                <button
                  aria-label={`Delete ${s.name}`}
                  className="rounded p-1 text-text-muted hover:bg-surface-2 hover:text-danger"
                  onClick={() => {
                    del.mutate(s.id, {
                      onSuccess: () => toast({ tone: "success", title: "Strategy archived" }),
                      onError: (e) => toast({ tone: "error", title: "Delete failed", description: String(e) }),
                    });
                  }}
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </CardHeader>
              <p className="text-xs font-mono text-text-muted">{s.id}</p>
              <Link href={`/strategies/${encodeURIComponent(s.id)}/edit`} className="mt-3 inline-block text-sm text-accent">
                Edit →
              </Link>
            </Card>
          ))}
        </div>
      </main>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/app/strategies/page.tsx
git commit -m "feat(web): strategies list page with delete (archive)"
```

---

### Task F17: Strategy Builder — local state model

**Files:**
- Create: `web/lib/strategy/compile-to-json.ts`
- Create: `web/lib/strategy/builder-state.ts`

- [ ] **Step 1: Define builder state types**

Create `web/lib/strategy/builder-state.ts`:
```ts
import type { ComparisonOp, FieldName, ParamType, SizingType } from "@/lib/api/types";

export type ExprNode =
  | { kind: "const"; value: number }
  | { kind: "field"; field: FieldName }
  | { kind: "param"; name: string }
  | { kind: "indicator"; fn: string; args: (ExprNode | { kind: "param"; name: string } | { kind: "field"; field: FieldName } | { kind: "const"; value: number })[] };

export type ConditionNode =
  | { kind: "cmp"; id: string; lhs: ExprNode; op: ComparisonOp; rhs: ExprNode }
  | { kind: "exit"; id: string; type: "stop_loss" | "take_profit"; pct: number }
  | { kind: "group"; id: string; op: "AND" | "OR"; conditions: ConditionNode[] };

export type BuilderParam = {
  name: string;
  type: ParamType;
  default: number;
  range: [number, number, number];
};

export type BuilderExecution = {
  commission_pct: number;
  slippage_bps: number;
  sizing: { type: SizingType; value: number };
};

export type BuilderState = {
  name: string;
  description: string;
  universe: "SET100" | string[];
  parameters: BuilderParam[];
  entry: ConditionNode;
  exit: ConditionNode;
  execution: BuilderExecution;
};

export const newId = () => Math.random().toString(36).slice(2, 10);

export const emptyState: BuilderState = {
  name: "Untitled strategy",
  description: "",
  universe: "SET100",
  parameters: [],
  entry: { kind: "group", id: newId(), op: "AND", conditions: [] },
  exit: { kind: "group", id: newId(), op: "OR", conditions: [] },
  execution: {
    commission_pct: 0.15,
    slippage_bps: 5,
    sizing: { type: "pct_equity", value: 10 },
  },
};
```

- [ ] **Step 2: Compile builder state to backend Strategy JSON**

Create `web/lib/strategy/compile-to-json.ts`:
```ts
import type { Strategy } from "@/lib/api/types";
import type { BuilderState, ConditionNode, ExprNode } from "./builder-state";

function exprToJson(e: ExprNode): unknown {
  switch (e.kind) {
    case "const":     return e.value;
    case "field":     return e.field;
    case "param":     return `$${e.name}`;
    case "indicator": return { fn: e.fn, args: e.args.map(exprToJson) };
  }
}

function condToJson(c: ConditionNode): unknown {
  switch (c.kind) {
    case "cmp":   return { lhs: exprToJson(c.lhs), op: c.op, rhs: exprToJson(c.rhs) };
    case "exit":  return { type: c.type, pct: c.pct };
    case "group": return { op: c.op, conditions: c.conditions.map(condToJson) };
  }
}

export function compileToJson(s: BuilderState): Strategy {
  return {
    name: s.name,
    description: s.description,
    universe: s.universe,
    parameters: s.parameters,
    entry_rules: condToJson(s.entry) as Strategy["entry_rules"],
    exit_rules: condToJson(s.exit) as Strategy["exit_rules"],
    execution: {
      commission_pct: s.execution.commission_pct,
      slippage_bps: s.execution.slippage_bps,
      fill: "next_open",
      sizing: s.execution.sizing,
    },
  };
}
```

- [ ] **Step 3: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/lib/strategy/
git commit -m "feat(web): strategy builder state model + JSON compiler"
```

---

### Task F18: ConditionRow + ExpressionPicker + OperatorSelect

**Files:**
- Create: `web/components/strategy-builder/ExpressionPicker.tsx`
- Create: `web/components/strategy-builder/OperatorSelect.tsx`
- Create: `web/components/strategy-builder/ConditionRow.tsx`

- [ ] **Step 1: OperatorSelect**

Create `web/components/strategy-builder/OperatorSelect.tsx`:
```tsx
"use client";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/Select";
import type { ComparisonOp } from "@/lib/api/types";

const labels: Record<ComparisonOp, string> = {
  ">": ">", "<": "<", ">=": "≥", "<=": "≤", "==": "=",
  crosses_above: "crosses above", crosses_below: "crosses below",
};

export function OperatorSelect({ value, onChange }: { value: ComparisonOp; onChange: (v: ComparisonOp) => void }) {
  return (
    <Select value={value} onValueChange={(v) => onChange(v as ComparisonOp)}>
      <SelectTrigger className="w-44"><SelectValue /></SelectTrigger>
      <SelectContent>
        {(Object.keys(labels) as ComparisonOp[]).map((op) => (
          <SelectItem key={op} value={op}>{labels[op]}</SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}
```

- [ ] **Step 2: ExpressionPicker**

Create `web/components/strategy-builder/ExpressionPicker.tsx`:
```tsx
"use client";
import { Input } from "@/components/ui/Input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/Select";
import type { IndicatorSpec } from "@/lib/api/types";
import type { ExprNode } from "@/lib/strategy/builder-state";

const FIELDS = ["close", "open", "high", "low", "volume"] as const;

export function ExpressionPicker({
  value,
  onChange,
  indicators,
  params,
}: {
  value: ExprNode;
  onChange: (v: ExprNode) => void;
  indicators: IndicatorSpec[];
  params: string[];
}) {
  const kind = value.kind;

  return (
    <div className="flex flex-wrap items-center gap-2">
      <Select
        value={kind}
        onValueChange={(k) => {
          if (k === "const") onChange({ kind: "const", value: 0 });
          else if (k === "field") onChange({ kind: "field", field: "close" });
          else if (k === "param") onChange({ kind: "param", name: params[0] ?? "" });
          else onChange({ kind: "indicator", fn: indicators[0]?.name ?? "SMA", args: [{ kind: "field", field: "close" }, { kind: "const", value: 20 }] });
        }}
      >
        <SelectTrigger className="w-32"><SelectValue /></SelectTrigger>
        <SelectContent>
          <SelectItem value="field">field</SelectItem>
          <SelectItem value="indicator">indicator</SelectItem>
          <SelectItem value="const">constant</SelectItem>
          <SelectItem value="param" disabled={params.length === 0}>parameter</SelectItem>
        </SelectContent>
      </Select>

      {value.kind === "const" && (
        <Input
          type="number"
          step="any"
          className="w-32"
          value={value.value}
          onChange={(e) => onChange({ kind: "const", value: parseFloat(e.target.value || "0") })}
        />
      )}
      {value.kind === "field" && (
        <Select value={value.field} onValueChange={(v) => onChange({ kind: "field", field: v as typeof FIELDS[number] })}>
          <SelectTrigger className="w-28"><SelectValue /></SelectTrigger>
          <SelectContent>{FIELDS.map((f) => <SelectItem key={f} value={f}>{f}</SelectItem>)}</SelectContent>
        </Select>
      )}
      {value.kind === "param" && (
        <Select value={value.name} onValueChange={(v) => onChange({ kind: "param", name: v })}>
          <SelectTrigger className="w-32"><SelectValue placeholder="$param" /></SelectTrigger>
          <SelectContent>{params.map((p) => <SelectItem key={p} value={p}>${p}</SelectItem>)}</SelectContent>
        </Select>
      )}
      {value.kind === "indicator" && (
        <IndicatorInline value={value} onChange={onChange} indicators={indicators} params={params} />
      )}
    </div>
  );
}

function IndicatorInline({
  value,
  onChange,
  indicators,
  params,
}: {
  value: Extract<ExprNode, { kind: "indicator" }>;
  onChange: (v: ExprNode) => void;
  indicators: IndicatorSpec[];
  params: string[];
}) {
  const spec = indicators.find((i) => i.name === value.fn);
  return (
    <div className="flex flex-wrap items-center gap-2">
      <Select value={value.fn} onValueChange={(fn) => onChange({ ...value, fn })}>
        <SelectTrigger className="w-32"><SelectValue /></SelectTrigger>
        <SelectContent>
          {indicators.map((i) => <SelectItem key={i.name} value={i.name}>{i.name}</SelectItem>)}
        </SelectContent>
      </Select>
      <span className="text-text-muted">(</span>
      {value.args.map((a, idx) => (
        <ExpressionPicker
          key={idx}
          value={a as ExprNode}
          onChange={(next) => {
            const newArgs = [...value.args];
            newArgs[idx] = next;
            onChange({ ...value, args: newArgs });
          }}
          indicators={indicators}
          params={params}
        />
      ))}
      <span className="text-text-muted">)</span>
      {spec && <span className="text-xs text-text-muted">{spec.category}</span>}
    </div>
  );
}
```

- [ ] **Step 3: ConditionRow**

Create `web/components/strategy-builder/ConditionRow.tsx`:
```tsx
"use client";
import { Trash2 } from "lucide-react";
import { ExpressionPicker } from "./ExpressionPicker";
import { OperatorSelect } from "./OperatorSelect";
import { Input } from "@/components/ui/Input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/Select";
import type { IndicatorSpec } from "@/lib/api/types";
import type { ConditionNode } from "@/lib/strategy/builder-state";

export function ConditionRow({
  value,
  onChange,
  onDelete,
  indicators,
  params,
}: {
  value: ConditionNode;
  onChange: (v: ConditionNode) => void;
  onDelete: () => void;
  indicators: IndicatorSpec[];
  params: string[];
}) {
  if (value.kind === "exit") {
    return (
      <div className="flex items-center gap-2 rounded-md border border-border bg-surface-2 p-3">
        <Select value={value.type} onValueChange={(t) => onChange({ ...value, type: t as "stop_loss" | "take_profit" })}>
          <SelectTrigger className="w-32"><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="stop_loss">stop loss</SelectItem>
            <SelectItem value="take_profit">take profit</SelectItem>
          </SelectContent>
        </Select>
        <Input
          type="number"
          className="w-24"
          value={value.pct}
          onChange={(e) => onChange({ ...value, pct: parseFloat(e.target.value || "0") })}
        />
        <span className="text-sm text-text-muted">%</span>
        <button onClick={onDelete} aria-label="Delete condition" className="ml-auto text-text-muted hover:text-danger">
          <Trash2 className="h-4 w-4" />
        </button>
      </div>
    );
  }
  if (value.kind === "cmp") {
    return (
      <div className="flex flex-wrap items-center gap-2 rounded-md border border-border bg-surface-2 p-3">
        <ExpressionPicker value={value.lhs} onChange={(lhs) => onChange({ ...value, lhs })} indicators={indicators} params={params} />
        <OperatorSelect value={value.op} onChange={(op) => onChange({ ...value, op })} />
        <ExpressionPicker value={value.rhs} onChange={(rhs) => onChange({ ...value, rhs })} indicators={indicators} params={params} />
        <button onClick={onDelete} aria-label="Delete condition" className="ml-auto text-text-muted hover:text-danger">
          <Trash2 className="h-4 w-4" />
        </button>
      </div>
    );
  }
  return null; // groups are rendered by RuleList
}
```

- [ ] **Step 4: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/components/strategy-builder/
git commit -m "feat(web): ConditionRow + ExpressionPicker + OperatorSelect"
```

---

### Task F19: RuleList + ParameterList + ExecutionPanel

**Files:**
- Create: `web/components/strategy-builder/RuleList.tsx`
- Create: `web/components/strategy-builder/ParameterList.tsx`
- Create: `web/components/strategy-builder/ExecutionPanel.tsx`

- [ ] **Step 1: RuleList**

Create `web/components/strategy-builder/RuleList.tsx`:
```tsx
"use client";
import { Plus } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/Select";
import { ConditionRow } from "./ConditionRow";
import type { IndicatorSpec } from "@/lib/api/types";
import type { ConditionNode } from "@/lib/strategy/builder-state";
import { newId } from "@/lib/strategy/builder-state";

export function RuleList({
  group,
  onChange,
  indicators,
  params,
  allowExits,
}: {
  group: Extract<ConditionNode, { kind: "group" }>;
  onChange: (g: Extract<ConditionNode, { kind: "group" }>) => void;
  indicators: IndicatorSpec[];
  params: string[];
  allowExits: boolean;
}) {
  const addCmp = () =>
    onChange({
      ...group,
      conditions: [
        ...group.conditions,
        {
          kind: "cmp",
          id: newId(),
          lhs: { kind: "field", field: "close" },
          op: ">",
          rhs: { kind: "const", value: 0 },
        },
      ],
    });
  const addExit = () =>
    onChange({
      ...group,
      conditions: [...group.conditions, { kind: "exit", id: newId(), type: "stop_loss", pct: -5 }],
    });

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <span className="text-sm text-text-muted">Match</span>
        <Select value={group.op} onValueChange={(v) => onChange({ ...group, op: v as "AND" | "OR" })}>
          <SelectTrigger className="w-24"><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="AND">all (AND)</SelectItem>
            <SelectItem value="OR">any (OR)</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {group.conditions.map((c, idx) => (
        <ConditionRow
          key={c.id}
          value={c}
          onChange={(next) => {
            const conds = [...group.conditions];
            conds[idx] = next;
            onChange({ ...group, conditions: conds });
          }}
          onDelete={() => onChange({ ...group, conditions: group.conditions.filter((_, i) => i !== idx) })}
          indicators={indicators}
          params={params}
        />
      ))}

      <div className="flex gap-2">
        <Button variant="secondary" size="sm" onClick={addCmp}>
          <Plus className="h-4 w-4" /> Add condition
        </Button>
        {allowExits && (
          <Button variant="ghost" size="sm" onClick={addExit}>
            <Plus className="h-4 w-4" /> Add stop / take-profit
          </Button>
        )}
      </div>
    </div>
  );
}
```

- [ ] **Step 2: ParameterList**

Create `web/components/strategy-builder/ParameterList.tsx`:
```tsx
"use client";
import { Plus, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/Select";
import type { BuilderParam } from "@/lib/strategy/builder-state";

export function ParameterList({
  params,
  onChange,
}: {
  params: BuilderParam[];
  onChange: (p: BuilderParam[]) => void;
}) {
  const add = () =>
    onChange([
      ...params,
      { name: `p${params.length + 1}`, type: "int", default: 10, range: [1, 50, 1] },
    ]);
  return (
    <div className="space-y-2">
      {params.map((p, idx) => (
        <div key={idx} className="grid grid-cols-[1fr_8rem_6rem_6rem_6rem_6rem_auto] items-center gap-2">
          <Input
            placeholder="name"
            value={p.name}
            onChange={(e) => {
              const next = [...params]; next[idx] = { ...p, name: e.target.value }; onChange(next);
            }}
          />
          <Select value={p.type} onValueChange={(v) => { const n = [...params]; n[idx] = { ...p, type: v as "int" | "float" }; onChange(n); }}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="int">int</SelectItem>
              <SelectItem value="float">float</SelectItem>
            </SelectContent>
          </Select>
          <Input type="number" placeholder="default" value={p.default}
            onChange={(e) => { const n = [...params]; n[idx] = { ...p, default: parseFloat(e.target.value || "0") }; onChange(n); }} />
          <Input type="number" placeholder="min" value={p.range[0]}
            onChange={(e) => { const n = [...params]; const r = [...p.range] as [number, number, number]; r[0] = parseFloat(e.target.value || "0"); n[idx] = { ...p, range: r }; onChange(n); }} />
          <Input type="number" placeholder="max" value={p.range[1]}
            onChange={(e) => { const n = [...params]; const r = [...p.range] as [number, number, number]; r[1] = parseFloat(e.target.value || "0"); n[idx] = { ...p, range: r }; onChange(n); }} />
          <Input type="number" placeholder="step" value={p.range[2]}
            onChange={(e) => { const n = [...params]; const r = [...p.range] as [number, number, number]; r[2] = parseFloat(e.target.value || "0"); n[idx] = { ...p, range: r }; onChange(n); }} />
          <button aria-label="Delete parameter" onClick={() => onChange(params.filter((_, i) => i !== idx))} className="text-text-muted hover:text-danger">
            <Trash2 className="h-4 w-4" />
          </button>
        </div>
      ))}
      <Button variant="secondary" size="sm" onClick={add}><Plus className="h-4 w-4" /> Add parameter</Button>
    </div>
  );
}
```

- [ ] **Step 3: ExecutionPanel**

Create `web/components/strategy-builder/ExecutionPanel.tsx`:
```tsx
"use client";
import { Input } from "@/components/ui/Input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/Select";
import type { BuilderExecution } from "@/lib/strategy/builder-state";

export function ExecutionPanel({
  value,
  onChange,
}: {
  value: BuilderExecution;
  onChange: (v: BuilderExecution) => void;
}) {
  return (
    <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
      <Field label="Commission %">
        <Input type="number" step="0.01" value={value.commission_pct}
          onChange={(e) => onChange({ ...value, commission_pct: parseFloat(e.target.value || "0") })} />
      </Field>
      <Field label="Slippage bps">
        <Input type="number" step="1" value={value.slippage_bps}
          onChange={(e) => onChange({ ...value, slippage_bps: parseFloat(e.target.value || "0") })} />
      </Field>
      <Field label="Sizing">
        <Select
          value={value.sizing.type}
          onValueChange={(t) => onChange({ ...value, sizing: { ...value.sizing, type: t as BuilderExecution["sizing"]["type"] } })}
        >
          <SelectTrigger><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="pct_equity">% equity</SelectItem>
            <SelectItem value="fixed_cash">fixed cash</SelectItem>
            <SelectItem value="vol_target">vol target</SelectItem>
          </SelectContent>
        </Select>
      </Field>
      <Field label="Value">
        <Input type="number" value={value.sizing.value}
          onChange={(e) => onChange({ ...value, sizing: { ...value.sizing, value: parseFloat(e.target.value || "0") } })} />
      </Field>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block text-sm">
      <span className="mb-1 block text-text-muted">{label}</span>
      {children}
    </label>
  );
}
```

- [ ] **Step 4: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/components/strategy-builder/
git commit -m "feat(web): RuleList + ParameterList + ExecutionPanel"
```

---

### Task F20: Strategy Builder page (wire it all together)

**Files:**
- Create: `web/app/strategies/[id]/edit/page.tsx`

- [ ] **Step 1: Implement**

Create `web/app/strategies/[id]/edit/page.tsx`:
```tsx
"use client";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { TopNav } from "@/components/nav/TopNav";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { ExecutionPanel } from "@/components/strategy-builder/ExecutionPanel";
import { ParameterList } from "@/components/strategy-builder/ParameterList";
import { RuleList } from "@/components/strategy-builder/RuleList";
import { emptyState, type BuilderState } from "@/lib/strategy/builder-state";
import { compileToJson } from "@/lib/strategy/compile-to-json";
import { useIndicators } from "@/lib/hooks/useIndicators";
import { useStrategy, usePutStrategy } from "@/lib/hooks/useStrategies";
import { useToast } from "@/components/ui/Toast";

export default function StrategyEditPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const toast = useToast();

  const indicatorsQ = useIndicators();
  const strategyQ = useStrategy(id);
  const put = usePutStrategy();

  const [state, setState] = useState<BuilderState>(emptyState);

  useEffect(() => {
    if (strategyQ.data) {
      // For v1 we don't reverse-compile JSON back to builder state — we show name + execution and offer to start fresh.
      setState((s) => ({ ...s, name: strategyQ.data.name, description: strategyQ.data.description ?? s.description }));
    }
  }, [strategyQ.data]);

  const indicators = indicatorsQ.data?.indicators ?? [];
  const paramNames = useMemo(() => state.parameters.map((p) => p.name), [state.parameters]);

  function save() {
    const body = compileToJson(state);
    put.mutate(
      { id, body },
      {
        onSuccess: () => toast({ tone: "success", title: "Saved" }),
        onError: (e) => toast({ tone: "error", title: "Save failed", description: String(e) }),
      },
    );
  }

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-5xl space-y-6 px-4 py-10">
        <header className="flex items-center justify-between">
          <h1 className="text-2xl font-semibold">Edit strategy</h1>
          <div className="flex gap-2">
            <Button variant="secondary" onClick={() => router.push("/strategies")}>Cancel</Button>
            <Button onClick={save} disabled={put.isPending}>{put.isPending ? "Saving…" : "Save"}</Button>
          </div>
        </header>

        <Card>
          <CardHeader><CardTitle>Identity</CardTitle></CardHeader>
          <div className="grid gap-3 md:grid-cols-2">
            <label className="text-sm"><span className="mb-1 block text-text-muted">Name</span>
              <Input value={state.name} onChange={(e) => setState({ ...state, name: e.target.value })} />
            </label>
            <label className="text-sm"><span className="mb-1 block text-text-muted">ID</span>
              <Input value={id} disabled />
            </label>
            <label className="text-sm md:col-span-2"><span className="mb-1 block text-text-muted">Description</span>
              <Input value={state.description} onChange={(e) => setState({ ...state, description: e.target.value })} />
            </label>
          </div>
        </Card>

        <Card>
          <CardHeader><CardTitle>Parameters</CardTitle></CardHeader>
          <ParameterList params={state.parameters} onChange={(p) => setState({ ...state, parameters: p })} />
        </Card>

        <Card>
          <CardHeader><CardTitle>Entry rules</CardTitle></CardHeader>
          <RuleList
            group={state.entry as Extract<typeof state.entry, { kind: "group" }>}
            onChange={(g) => setState({ ...state, entry: g })}
            indicators={indicators}
            params={paramNames}
            allowExits={false}
          />
        </Card>

        <Card>
          <CardHeader><CardTitle>Exit rules</CardTitle></CardHeader>
          <RuleList
            group={state.exit as Extract<typeof state.exit, { kind: "group" }>}
            onChange={(g) => setState({ ...state, exit: g })}
            indicators={indicators}
            params={paramNames}
            allowExits={true}
          />
        </Card>

        <Card>
          <CardHeader><CardTitle>Execution</CardTitle></CardHeader>
          <ExecutionPanel value={state.execution} onChange={(e) => setState({ ...state, execution: e })} />
        </Card>
      </main>
    </div>
  );
}
```

- [ ] **Step 2: Smoke check**

```bash
cd web && pnpm dev &
sleep 4
curl -s "http://127.0.0.1:3000/strategies/test-id/edit" | grep -c "Edit strategy"
kill %1 2>/dev/null
```

Expected: `1`.

- [ ] **Step 3: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/app/strategies/[id]/edit/page.tsx
git commit -m "feat(web): strategy builder page"
```

---

## Theme 6 — Indicator library + Monaco editor

### Task F21: Indicator library page

**Files:**
- Create: `web/app/indicators/page.tsx`
- Create: `web/components/indicators/IndicatorTable.tsx`

- [ ] **Step 1: IndicatorTable**

Create `web/components/indicators/IndicatorTable.tsx`:
```tsx
"use client";
import Link from "next/link";
import { Pencil, Trash2 } from "lucide-react";
import type { IndicatorSpec } from "@/lib/api/types";

export function IndicatorTable({
  indicators,
  category,
  onDelete,
}: {
  indicators: IndicatorSpec[];
  category: "builtin" | "custom";
  onDelete?: (name: string) => void;
}) {
  const rows = indicators.filter((i) => (category === "custom" ? i.category === "custom" : i.category !== "custom"));
  if (rows.length === 0) {
    return <p className="text-text-muted">No {category} indicators.</p>;
  }
  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="border-b border-border text-left text-text-muted">
          <th className="py-2 font-medium">Name</th>
          <th className="py-2 font-medium">Category</th>
          <th className="py-2 font-medium">Inputs</th>
          <th className="py-2 font-medium">Params</th>
          <th className="py-2 font-medium">Outputs</th>
          <th className="py-2"></th>
        </tr>
      </thead>
      <tbody>
        {rows.map((i) => (
          <tr key={i.name} className="border-b border-border/60">
            <td className="py-2 font-mono">{i.name}</td>
            <td className="py-2 text-text-muted">{i.category}</td>
            <td className="py-2 text-text-muted">{i.inputs.map((x) => x.name).join(", ")}</td>
            <td className="py-2 text-text-muted">{i.params.map((p) => p.name).join(", ") || "—"}</td>
            <td className="py-2 text-text-muted">{i.outputs.join(", ")}</td>
            <td className="py-2 text-right">
              {category === "custom" && (
                <div className="inline-flex gap-2">
                  <Link href={`/indicators/${encodeURIComponent(i.name)}`} aria-label="Edit"
                    className="rounded p-1 text-text-muted hover:bg-surface-2 hover:text-text">
                    <Pencil className="h-4 w-4" />
                  </Link>
                  <button aria-label="Delete" onClick={() => onDelete?.(i.name)}
                    className="rounded p-1 text-text-muted hover:bg-surface-2 hover:text-danger">
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              )}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
```

- [ ] **Step 2: Indicators page**

Create `web/app/indicators/page.tsx`:
```tsx
"use client";
import Link from "next/link";
import { Plus } from "lucide-react";
import { TopNav } from "@/components/nav/TopNav";
import { Button } from "@/components/ui/Button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/Tabs";
import { IndicatorTable } from "@/components/indicators/IndicatorTable";
import { useDeleteIndicator, useIndicators } from "@/lib/hooks/useIndicators";
import { useToast } from "@/components/ui/Toast";

export default function IndicatorsPage() {
  const { data, isLoading } = useIndicators();
  const del = useDeleteIndicator();
  const toast = useToast();
  const indicators = data?.indicators ?? [];

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-7xl px-4 py-10">
        <div className="mb-8 flex items-center justify-between">
          <h1 className="text-2xl font-semibold">Indicators</h1>
          <Link href={`/indicators/${encodeURIComponent("MyIndicator")}`}>
            <Button><Plus className="h-4 w-4" /> New indicator</Button>
          </Link>
        </div>

        {isLoading ? (
          <p className="text-text-muted">Loading…</p>
        ) : (
          <Tabs defaultValue="builtin">
            <TabsList>
              <TabsTrigger value="builtin">Built-in</TabsTrigger>
              <TabsTrigger value="custom">Custom</TabsTrigger>
            </TabsList>
            <TabsContent value="builtin">
              <IndicatorTable indicators={indicators} category="builtin" />
            </TabsContent>
            <TabsContent value="custom">
              <IndicatorTable
                indicators={indicators}
                category="custom"
                onDelete={(name) =>
                  del.mutate(name, {
                    onSuccess: () => toast({ tone: "success", title: `Deleted ${name}` }),
                    onError: (e) => toast({ tone: "error", title: "Delete failed", description: String(e) }),
                  })
                }
              />
            </TabsContent>
          </Tabs>
        )}
      </main>
    </div>
  );
}
```

- [ ] **Step 3: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/components/indicators/IndicatorTable.tsx web/app/indicators/page.tsx
git commit -m "feat(web): indicator library page (built-in + custom tabs)"
```

---

### Task F22: Monaco editor wrapper

**Files:**
- Create: `web/components/indicators/MonacoEditor.tsx`

- [ ] **Step 1: Wrapper**

Create `web/components/indicators/MonacoEditor.tsx`:
```tsx
"use client";
import Editor, { type OnMount } from "@monaco-editor/react";

export function MonacoEditor({
  value,
  onChange,
  height = "60vh",
}: {
  value: string;
  onChange: (v: string) => void;
  height?: string | number;
}) {
  const handleMount: OnMount = (editor) => {
    editor.updateOptions({
      fontSize: 13,
      fontFamily: "var(--font-mono)",
      minimap: { enabled: false },
      scrollBeyondLastLine: false,
      tabSize: 4,
    });
  };
  return (
    <div className="overflow-hidden rounded-md border border-border">
      <Editor
        height={height}
        defaultLanguage="python"
        theme="vs-light"
        value={value}
        onChange={(v) => onChange(v ?? "")}
        onMount={handleMount}
        options={{ automaticLayout: true }}
      />
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/components/indicators/MonacoEditor.tsx
git commit -m "feat(web): MonacoEditor wrapper"
```

---

### Task F23: Indicator editor page (`/indicators/[name]`)

**Files:**
- Create: `web/app/indicators/[name]/page.tsx`

- [ ] **Step 1: Implement**

Create `web/app/indicators/[name]/page.tsx`:
```tsx
"use client";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { TopNav } from "@/components/nav/TopNav";
import { Button } from "@/components/ui/Button";
import { Banner } from "@/components/ui/Banner";
import { MonacoEditor } from "@/components/indicators/MonacoEditor";
import { useToast } from "@/components/ui/Toast";
import { getIndicator } from "@/lib/api/indicators";
import { usePutIndicator } from "@/lib/hooks/useIndicators";

const TEMPLATE = (name: string) => `import numpy as np
from engine.indicators.api import indicator


@indicator(
    name="${name}",
    category="custom",
    inputs=[("series", "price")],
    params=[("period", "int", 10, (2, 100))],
    outputs=["value"],
)
def fn(series, period=10):
    # Your implementation here. Must return a NumPy array of the same length as series.
    return series
`;

export default function IndicatorEditorPage() {
  const { name } = useParams<{ name: string }>();
  const router = useRouter();
  const toast = useToast();
  const put = usePutIndicator();
  const [source, setSource] = useState<string>(TEMPLATE(name));

  useEffect(() => {
    getIndicator(name)
      .then((r) => { if (r.source) setSource(r.source); })
      .catch(() => { /* new indicator: keep template */ });
  }, [name]);

  function save() {
    put.mutate(
      { name, source },
      {
        onSuccess: (r) => {
          toast({ tone: "success", title: `Saved ${r.name}`, description: `smoke test ${r.smoke_seconds.toFixed(2)}s` });
          router.push("/indicators");
        },
        onError: (e) => toast({ tone: "error", title: "Validation failed", description: String((e as { message?: string }).message ?? e) }),
      },
    );
  }

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-6xl px-4 py-10">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-semibold">{name}</h1>
            <p className="text-sm text-text-muted">Edit custom Python indicator</p>
          </div>
          <div className="flex gap-2">
            <Button variant="secondary" onClick={() => router.push("/indicators")}>Cancel</Button>
            <Button onClick={save} disabled={put.isPending}>{put.isPending ? "Validating…" : "Save"}</Button>
          </div>
        </div>

        <Banner tone="warning" className="mb-4">
          This code runs as you, in your Python interpreter. Don&apos;t paste code you don&apos;t trust.
        </Banner>

        <MonacoEditor value={source} onChange={setSource} />
      </main>
    </div>
  );
}
```

- [ ] **Step 2: Smoke check Monaco loads (it's heavy — first dev compile is slow)**

```bash
cd web && pnpm dev &
sleep 8
curl -s "http://127.0.0.1:3000/indicators/MyIndicator" | grep -c "Edit custom Python"
kill %1 2>/dev/null
```

Expected: `1`.

- [ ] **Step 3: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/app/indicators/[name]/page.tsx
git commit -m "feat(web): Monaco editor page with template + save"
```

---

## Theme 7 — Backtest runner

### Task F24: useBacktest hook + KpiCards

**Files:**
- Create: `web/lib/hooks/useBacktest.ts`
- Create: `web/components/backtest/KpiCards.tsx`

- [ ] **Step 1: useBacktest mutation**

Create `web/lib/hooks/useBacktest.ts`:
```ts
import { useMutation } from "@tanstack/react-query";
import { runBacktest } from "@/lib/api/backtest";

export const useBacktest = () => useMutation({ mutationFn: runBacktest });
```

- [ ] **Step 2: KpiCards**

Create `web/components/backtest/KpiCards.tsx`:
```tsx
import { Card } from "@/components/ui/Card";
import type { Kpis } from "@/lib/api/types";

const fmtPct = (v: number | null | undefined) =>
  v == null || Number.isNaN(v) ? "—" : `${(v * 100).toFixed(2)}%`;
const fmtNum = (v: number | null | undefined, digits = 2) =>
  v == null || Number.isNaN(v) ? "—" : v.toFixed(digits);
const fmtInt = (v: number | null | undefined) =>
  v == null || Number.isNaN(v) ? "—" : String(Math.round(v));

const ROWS: { label: string; key: keyof Kpis; format: (v: number | null | undefined) => string }[] = [
  { label: "CAGR",          key: "cagr",          format: fmtPct },
  { label: "Total return",  key: "total_return",  format: fmtPct },
  { label: "Sharpe",        key: "sharpe",        format: fmtNum },
  { label: "Sortino",       key: "sortino",       format: fmtNum },
  { label: "Calmar",        key: "calmar",        format: fmtNum },
  { label: "Max DD",        key: "max_dd",        format: fmtPct },
  { label: "Win rate",      key: "win_rate",      format: fmtPct },
  { label: "Profit factor", key: "profit_factor", format: fmtNum },
  { label: "Expectancy",    key: "expectancy",    format: (v) => fmtNum(v, 4) },
  { label: "# trades",      key: "n_trades",      format: fmtInt },
];

export function KpiCards({ kpis }: { kpis: Kpis }) {
  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
      {ROWS.map(({ label, key, format }) => (
        <Card key={label} className="p-3">
          <div className="text-xs uppercase tracking-wide text-text-muted">{label}</div>
          <div className="mt-1 font-mono text-lg">{format(kpis[key])}</div>
        </Card>
      ))}
    </div>
  );
}
```

- [ ] **Step 3: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/lib/hooks/useBacktest.ts web/components/backtest/KpiCards.tsx
git commit -m "feat(web): useBacktest hook + KpiCards"
```

---

### Task F25: EquityChart (Recharts)

**Files:**
- Create: `web/components/backtest/EquityChart.tsx`

- [ ] **Step 1: Implement**

Create `web/components/backtest/EquityChart.tsx`:
```tsx
"use client";
import { LineChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis, CartesianGrid } from "recharts";

export function EquityChart({ data }: { data: { date: string; value: number }[] }) {
  if (data.length === 0) return <p className="text-text-muted">No equity data.</p>;
  return (
    <div className="h-80 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 16, bottom: 8, left: 24 }}>
          <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
          <XAxis dataKey="date" tickFormatter={(d) => d.slice(0, 7)} tick={{ fontSize: 11 }} />
          <YAxis tickFormatter={(v) => v.toLocaleString()} tick={{ fontSize: 11 }} width={70} />
          <Tooltip
            labelFormatter={(d) => d}
            formatter={(v: number) => v.toLocaleString()}
            contentStyle={{ background: "var(--color-surface)", border: "1px solid var(--color-border)" }}
          />
          <Line type="monotone" dataKey="value" stroke="var(--color-accent)" strokeWidth={2} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/components/backtest/EquityChart.tsx
git commit -m "feat(web): EquityChart (Recharts)"
```

---

### Task F26: BacktestForm + wire into Strategy Builder

**Files:**
- Create: `web/components/backtest/BacktestForm.tsx`
- Modify: `web/app/strategies/[id]/edit/page.tsx`

- [ ] **Step 1: BacktestForm**

Create `web/components/backtest/BacktestForm.tsx`:
```tsx
"use client";
import { useMemo, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/Select";
import { EquityChart } from "./EquityChart";
import { KpiCards } from "./KpiCards";
import type { BuilderState } from "@/lib/strategy/builder-state";
import { compileToJson } from "@/lib/strategy/compile-to-json";
import { useBacktest } from "@/lib/hooks/useBacktest";

export function BacktestForm({ state }: { state: BuilderState }) {
  const bt = useBacktest();
  const [mode, setMode] = useState<"per_symbol" | "portfolio">("per_symbol");
  const [params, setParams] = useState<Record<string, number>>({});
  const paramRows = useMemo(() => state.parameters.map((p) => p.name), [state.parameters]);

  function run() {
    const body = {
      strategy: compileToJson(state),
      params: Object.fromEntries(state.parameters.map((p) => [p.name, params[p.name] ?? p.default])),
      mode,
    };
    bt.mutate(body);
  }

  return (
    <Card>
      <CardHeader><CardTitle>Quick backtest</CardTitle></CardHeader>
      <div className="grid gap-3 md:grid-cols-3">
        <label className="text-sm">
          <span className="mb-1 block text-text-muted">Mode</span>
          <Select value={mode} onValueChange={(v) => setMode(v as typeof mode)}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="per_symbol">per-symbol</SelectItem>
              <SelectItem value="portfolio">portfolio</SelectItem>
            </SelectContent>
          </Select>
        </label>
        {paramRows.map((n) => (
          <label key={n} className="text-sm">
            <span className="mb-1 block text-text-muted">${n}</span>
            <Input type="number" value={params[n] ?? ""} placeholder="default"
              onChange={(e) => setParams({ ...params, [n]: parseFloat(e.target.value || "NaN") })} />
          </label>
        ))}
      </div>
      <Button className="mt-4" onClick={run} disabled={bt.isPending}>
        {bt.isPending ? "Running…" : "Run backtest"}
      </Button>

      {bt.isError && <p className="mt-4 text-sm text-danger">{(bt.error as { message?: string }).message ?? "Backtest failed"}</p>}

      {bt.data && (
        <div className="mt-6 space-y-4">
          <KpiCards kpis={bt.data.kpis} />
          <EquityChart data={bt.data.equity_curve} />
        </div>
      )}
    </Card>
  );
}
```

- [ ] **Step 2: Wire BacktestForm into the edit page**

In `web/app/strategies/[id]/edit/page.tsx`, add this import near the top:
```tsx
import { BacktestForm } from "@/components/backtest/BacktestForm";
```

Then add — after the `Execution` Card and before the closing `</main>` — a new Card:
```tsx
        <BacktestForm state={state} />
```

(Exact location: as the final child of `<main>`, after `</Card>` for Execution.)

- [ ] **Step 3: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/components/backtest/BacktestForm.tsx web/app/strategies/[id]/edit/page.tsx
git commit -m "feat(web): inline BacktestForm in strategy builder"
```

---

## Theme 8 — Optimizer setup + live job view (SSE)

### Task F27: GridAxisInput component

**Files:**
- Create: `web/components/optimizer/GridAxisInput.tsx`

- [ ] **Step 1: Implement**

Create `web/components/optimizer/GridAxisInput.tsx`:
```tsx
"use client";
import { Trash2 } from "lucide-react";
import { Input } from "@/components/ui/Input";

export type GridAxis = { name: string; start: number; stop: number; step: number };

export function GridAxisInput({
  axis,
  onChange,
  onDelete,
  combos,
}: {
  axis: GridAxis;
  onChange: (a: GridAxis) => void;
  onDelete: () => void;
  combos: number;
}) {
  return (
    <div className="grid grid-cols-[1fr_5rem_5rem_5rem_5rem_auto] items-center gap-2">
      <Input value={axis.name} onChange={(e) => onChange({ ...axis, name: e.target.value })} placeholder="param name" />
      <Input type="number" value={axis.start} onChange={(e) => onChange({ ...axis, start: parseFloat(e.target.value || "0") })} />
      <Input type="number" value={axis.stop}  onChange={(e) => onChange({ ...axis, stop:  parseFloat(e.target.value || "0") })} />
      <Input type="number" value={axis.step}  onChange={(e) => onChange({ ...axis, step:  parseFloat(e.target.value || "1") })} />
      <span className="text-xs font-mono text-text-muted">{combos} pts</span>
      <button aria-label="Remove axis" onClick={onDelete} className="text-text-muted hover:text-danger">
        <Trash2 className="h-4 w-4" />
      </button>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/components/optimizer/GridAxisInput.tsx
git commit -m "feat(web): GridAxisInput row"
```

---

### Task F28: OptimizerForm + /optimize/new page

**Files:**
- Create: `web/components/optimizer/OptimizerForm.tsx`
- Create: `web/app/optimize/new/page.tsx`

- [ ] **Step 1: OptimizerForm**

Create `web/components/optimizer/OptimizerForm.tsx`:
```tsx
"use client";
import { Plus } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/Select";
import { GridAxisInput, type GridAxis } from "./GridAxisInput";
import { useToast } from "@/components/ui/Toast";
import type { ParamGrid } from "@/lib/api/optimize";
import { submitOptimize } from "@/lib/api/optimize";
import type { Strategy } from "@/lib/api/types";

function combos(a: GridAxis): number {
  if (a.step <= 0) return 0;
  return Math.max(0, Math.floor((a.stop - a.start) / a.step) + 1);
}

export function OptimizerForm({ strategy }: { strategy: Strategy }) {
  const router = useRouter();
  const toast = useToast();

  const initialAxes: GridAxis[] = strategy.parameters.map((p) => ({
    name: p.name, start: p.range[0], stop: p.range[1], step: p.range[2],
  }));
  const [axes, setAxes] = useState<GridAxis[]>(initialAxes.length ? initialAxes : [{ name: "fast", start: 5, stop: 20, step: 1 }]);
  const [mode, setMode] = useState<"per_symbol" | "portfolio">("per_symbol");
  const [wfEnabled, setWf] = useState(false);
  const [trainYears, setTrain] = useState(3);
  const [testYears, setTest] = useState(1);
  const [stepMonths, setStepM] = useState(6);
  const [metric, setMetric] = useState("sharpe");
  const [pending, setPending] = useState(false);

  const totalCombos = axes.reduce((acc, a) => acc * Math.max(1, combos(a)), 1);

  async function submit() {
    setPending(true);
    try {
      const param_grid: ParamGrid = Object.fromEntries(
        axes.map((a) => [a.name, { start: a.start, stop: a.stop, step: a.step }]),
      );
      const r = await submitOptimize({
        strategy,
        mode,
        param_grid,
        walk_forward: {
          enabled: wfEnabled,
          train_years: trainYears,
          test_years: testYears,
          step_months: stepMonths,
        },
        metric_for_selection: metric,
      });
      toast({ tone: "success", title: "Optimization submitted", description: r.job_id });
      router.push(`/jobs/${encodeURIComponent(r.job_id)}`);
    } catch (e) {
      toast({ tone: "error", title: "Submit failed", description: String((e as { message?: string }).message ?? e) });
    } finally {
      setPending(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Optimizer setup</CardTitle>
        <span className="font-mono text-sm text-text-muted">{totalCombos} combos</span>
      </CardHeader>

      <div className="space-y-4">
        <div className="grid gap-3 md:grid-cols-3">
          <label className="text-sm">
            <span className="mb-1 block text-text-muted">Mode</span>
            <Select value={mode} onValueChange={(v) => setMode(v as typeof mode)}>
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="per_symbol">per-symbol</SelectItem>
                <SelectItem value="portfolio">portfolio</SelectItem>
              </SelectContent>
            </Select>
          </label>
          <label className="text-sm">
            <span className="mb-1 block text-text-muted">Metric to optimize</span>
            <Select value={metric} onValueChange={setMetric}>
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent>
                {["sharpe", "sortino", "calmar", "cagr", "total_return", "max_dd", "win_rate", "profit_factor"].map((m) => (
                  <SelectItem key={m} value={m}>{m}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </label>
        </div>

        <div className="rounded-md border border-border p-4">
          <div className="mb-2 flex items-center justify-between">
            <span className="text-sm font-medium">Parameter grid (max 4 axes)</span>
            <Button variant="secondary" size="sm" disabled={axes.length >= 4}
              onClick={() => setAxes([...axes, { name: `p${axes.length + 1}`, start: 0, stop: 10, step: 1 }])}>
              <Plus className="h-4 w-4" /> Add axis
            </Button>
          </div>
          <div className="space-y-2">
            {axes.map((a, idx) => (
              <GridAxisInput
                key={idx}
                axis={a}
                combos={combos(a)}
                onChange={(next) => { const n = [...axes]; n[idx] = next; setAxes(n); }}
                onDelete={() => setAxes(axes.filter((_, i) => i !== idx))}
              />
            ))}
          </div>
        </div>

        <div className="rounded-md border border-border p-4">
          <label className="mb-2 flex items-center gap-2 text-sm">
            <input type="checkbox" checked={wfEnabled} onChange={(e) => setWf(e.target.checked)} />
            <span>Walk-forward (rolling train / test windows)</span>
          </label>
          {wfEnabled && (
            <div className="grid gap-3 md:grid-cols-3">
              <label className="text-sm"><span className="mb-1 block text-text-muted">Train years</span>
                <Input type="number" value={trainYears} onChange={(e) => setTrain(parseInt(e.target.value || "3", 10))} />
              </label>
              <label className="text-sm"><span className="mb-1 block text-text-muted">Test years</span>
                <Input type="number" value={testYears} onChange={(e) => setTest(parseInt(e.target.value || "1", 10))} />
              </label>
              <label className="text-sm"><span className="mb-1 block text-text-muted">Step months</span>
                <Input type="number" value={stepMonths} onChange={(e) => setStepM(parseInt(e.target.value || "6", 10))} />
              </label>
            </div>
          )}
        </div>

        <Button onClick={submit} disabled={pending}>{pending ? "Submitting…" : "Submit optimization"}</Button>
      </div>
    </Card>
  );
}
```

- [ ] **Step 2: /optimize/new page**

Create `web/app/optimize/new/page.tsx`:
```tsx
"use client";
import { useState } from "react";
import { TopNav } from "@/components/nav/TopNav";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/Select";
import { OptimizerForm } from "@/components/optimizer/OptimizerForm";
import { useStrategies, useStrategy } from "@/lib/hooks/useStrategies";

export default function NewOptimizePage() {
  const list = useStrategies();
  const [id, setId] = useState<string>("");
  const detail = useStrategy(id);

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-5xl space-y-6 px-4 py-10">
        <h1 className="text-2xl font-semibold">New optimization</h1>

        <Card>
          <CardHeader><CardTitle>Pick a strategy</CardTitle></CardHeader>
          {list.isLoading ? (
            <p className="text-text-muted">Loading…</p>
          ) : (
            <Select value={id} onValueChange={setId}>
              <SelectTrigger className="w-80"><SelectValue placeholder="Choose strategy" /></SelectTrigger>
              <SelectContent>
                {list.data?.strategies.map((s) => (
                  <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}
        </Card>

        {detail.data && <OptimizerForm strategy={detail.data} />}
      </main>
    </div>
  );
}
```

- [ ] **Step 3: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/components/optimizer/OptimizerForm.tsx web/app/optimize/new/page.tsx
git commit -m "feat(web): optimizer form + /optimize/new"
```

---

### Task F29: LiveJobProgress component

**Files:**
- Create: `web/components/optimizer/LiveJobProgress.tsx`

- [ ] **Step 1: Implement**

Create `web/components/optimizer/LiveJobProgress.tsx`:
```tsx
"use client";
import { Card } from "@/components/ui/Card";
import type { StreamState } from "@/lib/hooks/useJobStream";

export function LiveJobProgress({ state }: { state: StreamState }) {
  const pct = state.total === 0 ? 0 : Math.round((state.completed / state.total) * 100);
  return (
    <Card className="space-y-3">
      <div className="flex items-center justify-between">
        <span className="text-sm font-medium">
          {state.status === "running" ? "Running" : state.status === "done" ? "Done" : state.status}
        </span>
        <span className="font-mono text-sm text-text-muted">
          {state.completed} / {state.total} ({pct}%)
        </span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded bg-surface-2">
        <div className="h-full bg-accent transition-[width] duration-200 ease-out" style={{ width: `${pct}%` }} />
      </div>
      {state.error && <p className="text-sm text-danger">{state.error}</p>}
    </Card>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/components/optimizer/LiveJobProgress.tsx
git commit -m "feat(web): LiveJobProgress bar"
```

---

### Task F30: /jobs/[id] page — live heatmap fill via SSE

**Files:**
- Create: `web/app/jobs/[id]/page.tsx`

- [ ] **Step 1: Implement**

Create `web/app/jobs/[id]/page.tsx`:
```tsx
"use client";
import { useParams, useRouter } from "next/navigation";
import { useEffect } from "react";
import { TopNav } from "@/components/nav/TopNav";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { LiveJobProgress } from "@/components/optimizer/LiveJobProgress";
import { useJobStream } from "@/lib/hooks/useJobStream";
import { cancelJob } from "@/lib/api/jobs";
import { useToast } from "@/components/ui/Toast";

export default function JobPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const stream = useJobStream(id);
  const toast = useToast();

  useEffect(() => {
    if (stream.status === "done") {
      // brief delay to let the user see "Done", then go to the run viewer
      const t = setTimeout(() => router.push(`/runs/${encodeURIComponent(id)}`), 600);
      return () => clearTimeout(t);
    }
  }, [stream.status, id, router]);

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-5xl space-y-6 px-4 py-10">
        <header className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-semibold">Live optimization</h1>
            <p className="font-mono text-sm text-text-muted">{id}</p>
          </div>
          {stream.status === "running" && (
            <Button variant="danger" onClick={() => cancelJob(id).then(() => toast({ tone: "info", title: "Cancellation requested" }))}>
              Cancel
            </Button>
          )}
        </header>

        <LiveJobProgress state={stream} />

        <Card>
          <CardHeader><CardTitle>Cells received</CardTitle></CardHeader>
          <p className="text-sm text-text-muted">
            {stream.cells.length === 0
              ? "Waiting for the first result…"
              : `Latest: combo ${stream.cells[stream.cells.length - 1].combo_id} (sharpe=${stream.cells[stream.cells.length - 1].kpis.sharpe?.toFixed(2) ?? "—"})`}
          </p>
        </Card>
      </main>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/app/jobs/[id]/page.tsx
git commit -m "feat(web): live job page with SSE progress + auto-redirect on done"
```

---

## Theme 9 — Heatmap viewer (the centerpiece)

### Task F31: Colormap utility

**Files:**
- Create: `web/lib/design/colormaps.ts`

- [ ] **Step 1: Implement**

Create `web/lib/design/colormaps.ts`:
```ts
import { scaleLinear } from "d3-scale";
import { extent } from "d3-array";

export type ColormapKind = "diverging" | "sequential";

export function buildColormap(values: (number | null | undefined)[], kind: ColormapKind = "diverging") {
  const finite = values.filter((v): v is number => v != null && Number.isFinite(v));
  const [min, max] = extent(finite);
  if (min == null || max == null) return (_v: number | null | undefined) => "var(--color-heat-mid)";
  if (kind === "sequential") {
    const scale = scaleLinear<string>().domain([min, max]).range(["var(--color-heat-mid)", "var(--color-heat-pos)"]);
    return (v: number | null | undefined) => (v == null || !Number.isFinite(v) ? "var(--color-surface-3)" : scale(v));
  }
  const absMax = Math.max(Math.abs(min), Math.abs(max));
  const scale = scaleLinear<string>()
    .domain([-absMax, 0, absMax])
    .range(["var(--color-heat-neg)", "var(--color-heat-mid)", "var(--color-heat-pos)"]);
  return (v: number | null | undefined) => (v == null || !Number.isFinite(v) ? "var(--color-surface-3)" : scale(v));
}
```

- [ ] **Step 2: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/lib/design/colormaps.ts
git commit -m "feat(web): colormap helper for heatmap cells"
```

---

### Task F32: HeatmapGrid (single SVG matrix)

**Files:**
- Create: `web/components/heatmap/HeatmapGrid.tsx`

- [ ] **Step 1: Implement**

Create `web/components/heatmap/HeatmapGrid.tsx`:
```tsx
"use client";
import { useMemo } from "react";
import type { HeatmapRow } from "@/lib/api/heatmap";
import { buildColormap, type ColormapKind } from "@/lib/design/colormaps";

export type GridProps = {
  rows: HeatmapRow[];
  xParam: string;
  yParam: string;
  kpi: string;
  kind?: ColormapKind;
  onCellClick?: (combo_id: number, params: Record<string, number>) => void;
};

export function HeatmapGrid({ rows, xParam, yParam, kpi, kind = "diverging", onCellClick }: GridProps) {
  const { xs, ys, valueByXY, paramsByXY } = useMemo(() => {
    const xSet = new Set<number>();
    const ySet = new Set<number>();
    const v = new Map<string, number | null>();
    const p = new Map<string, Record<string, number>>();
    for (const r of rows) {
      const x = r[`param_${xParam}`] as number;
      const y = r[`param_${yParam}`] as number;
      if (x == null || y == null) continue;
      xSet.add(x);
      ySet.add(y);
      v.set(`${x}|${y}`, (r[`kpi_${kpi}`] as number | null) ?? null);
      const params: Record<string, number> = {};
      for (const key of Object.keys(r)) {
        if (key.startsWith("param_")) params[key.slice(6)] = r[key as `param_${string}`] as number;
      }
      p.set(`${x}|${y}`, params);
    }
    return {
      xs: [...xSet].sort((a, b) => a - b),
      ys: [...ySet].sort((a, b) => a - b),
      valueByXY: v,
      paramsByXY: p,
    };
  }, [rows, xParam, yParam, kpi]);

  const colorFor = useMemo(
    () => buildColormap(rows.map((r) => r[`kpi_${kpi}`] as number | null), kind),
    [rows, kpi, kind],
  );

  const cellSize = 40;
  const padLeft = 70;
  const padTop = 30;
  const width = padLeft + xs.length * cellSize + 10;
  const height = padTop + ys.length * cellSize + 10;
  if (xs.length === 0 || ys.length === 0) return <p className="text-text-muted">Not enough data to render.</p>;

  return (
    <svg width={width} height={height} role="img" aria-label={`Heatmap of ${kpi} over ${xParam} and ${yParam}`}>
      {xs.map((x, ix) => (
        <text key={`x-${x}`} x={padLeft + ix * cellSize + cellSize / 2} y={padTop - 6}
              textAnchor="middle" fontSize="10" fill="var(--color-text-muted)">{x}</text>
      ))}
      {ys.map((y, iy) => (
        <text key={`y-${y}`} x={padLeft - 6} y={padTop + iy * cellSize + cellSize / 2 + 4}
              textAnchor="end" fontSize="10" fill="var(--color-text-muted)">{y}</text>
      ))}
      {ys.map((y, iy) =>
        xs.map((x, ix) => {
          const v = valueByXY.get(`${x}|${y}`);
          return (
            <g key={`${x}-${y}`} transform={`translate(${padLeft + ix * cellSize}, ${padTop + iy * cellSize})`}>
              <rect
                width={cellSize - 1}
                height={cellSize - 1}
                fill={colorFor(v ?? null)}
                stroke="var(--color-border)"
                style={{ cursor: onCellClick ? "pointer" : "default" }}
                onClick={() => {
                  if (!onCellClick) return;
                  const p = paramsByXY.get(`${x}|${y}`);
                  if (p) {
                    const row = rows.find((r) => r[`param_${xParam}`] === x && r[`param_${yParam}`] === y);
                    if (row) onCellClick(row.combo_id, p);
                  }
                }}
              >
                <title>{`${xParam}=${x}, ${yParam}=${y}, ${kpi}=${v ?? "NaN"}`}</title>
              </rect>
              <text x={cellSize / 2} y={cellSize / 2 + 3} textAnchor="middle" fontSize="9" fill="var(--color-text)">
                {v == null || !Number.isFinite(v) ? "" : v.toFixed(2)}
              </text>
            </g>
          );
        }),
      )}
    </svg>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/components/heatmap/HeatmapGrid.tsx
git commit -m "feat(web): HeatmapGrid SVG component"
```

---

### Task F33: HeatmapViewer with KPI/window dropdowns + axis pickers

**Files:**
- Create: `web/components/heatmap/HeatmapViewer.tsx`

- [ ] **Step 1: Implement**

Create `web/components/heatmap/HeatmapViewer.tsx`:
```tsx
"use client";
import { useMemo, useState } from "react";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/Select";
import { HeatmapGrid } from "./HeatmapGrid";
import type { HeatmapRow } from "@/lib/api/heatmap";

const KPIS = [
  "sharpe", "sortino", "calmar", "cagr", "total_return",
  "max_dd", "avg_dd", "dd_duration_days",
  "win_rate", "profit_factor", "expectancy", "n_trades",
];

const LOWER_IS_BETTER = new Set(["max_dd", "avg_dd", "dd_duration_days"]);

export function HeatmapViewer({
  rows,
  onCellClick,
}: {
  rows: HeatmapRow[];
  onCellClick?: (combo_id: number, params: Record<string, number>) => void;
}) {
  const paramNames = useMemo(() => {
    if (rows.length === 0) return [] as string[];
    return Object.keys(rows[0])
      .filter((k) => k.startsWith("param_") && k !== "param___default__")
      .map((k) => k.slice(6));
  }, [rows]);

  const windows = useMemo(() => {
    const s = new Set<string>();
    rows.forEach((r) => s.add(r.window));
    return [...s];
  }, [rows]);

  const [xParam, setX] = useState<string>(paramNames[0] ?? "");
  const [yParam, setY] = useState<string>(paramNames[1] ?? paramNames[0] ?? "");
  const [kpi, setKpi] = useState<string>("sharpe");
  const [window, setWindow] = useState<string>(windows[0] ?? "full");

  const sliced = useMemo(() => rows.filter((r) => r.window === window), [rows, window]);
  const kind = LOWER_IS_BETTER.has(kpi) ? "sequential" : "diverging";

  if (paramNames.length === 0) return <p className="text-text-muted">No parameter columns in heatmap.</p>;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <Picker label="x-axis" value={xParam} onChange={setX} options={paramNames} />
        <Picker label="y-axis" value={yParam} onChange={setY} options={paramNames} />
        <Picker label="KPI" value={kpi} onChange={setKpi} options={KPIS} />
        <Picker label="Window" value={window} onChange={setWindow} options={windows} />
      </div>
      <div className="overflow-auto rounded-md border border-border bg-surface p-3">
        <HeatmapGrid rows={sliced} xParam={xParam} yParam={yParam} kpi={kpi} kind={kind} onCellClick={onCellClick} />
      </div>
    </div>
  );
}

function Picker({ label, value, onChange, options }: { label: string; value: string; onChange: (v: string) => void; options: string[] }) {
  return (
    <label className="text-sm">
      <span className="mr-2 text-text-muted">{label}</span>
      <Select value={value} onValueChange={onChange}>
        <SelectTrigger className="inline-flex w-40"><SelectValue /></SelectTrigger>
        <SelectContent>{options.map((o) => <SelectItem key={o} value={o}>{o}</SelectItem>)}</SelectContent>
      </Select>
    </label>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/components/heatmap/HeatmapViewer.tsx
git commit -m "feat(web): HeatmapViewer with KPI/window/axis dropdowns"
```

---

### Task F34: CellDrawer (drill-in single-combo backtest)

**Files:**
- Create: `web/components/heatmap/CellDrawer.tsx`

- [ ] **Step 1: Implement**

Create `web/components/heatmap/CellDrawer.tsx`:
```tsx
"use client";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/Dialog";
import { KpiCards } from "@/components/backtest/KpiCards";
import { EquityChart } from "@/components/backtest/EquityChart";
import { Button } from "@/components/ui/Button";
import { useBacktest } from "@/lib/hooks/useBacktest";
import { useEffect } from "react";
import type { Strategy } from "@/lib/api/types";

export function CellDrawer({
  open,
  onClose,
  strategy,
  params,
  combo_id,
}: {
  open: boolean;
  onClose: () => void;
  strategy: Strategy;
  params: Record<string, number> | null;
  combo_id: number | null;
}) {
  const bt = useBacktest();

  useEffect(() => {
    if (open && params) bt.mutate({ strategy, params, mode: "per_symbol" });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, params, combo_id]);

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-3xl">
        <DialogTitle className="mb-3">Combo #{combo_id ?? "?"}</DialogTitle>
        {params && (
          <p className="mb-4 font-mono text-xs text-text-muted">
            {Object.entries(params).map(([k, v]) => `${k}=${v}`).join("  ")}
          </p>
        )}
        {bt.isPending && <p className="text-text-muted">Running single-combo backtest…</p>}
        {bt.isError && <p className="text-sm text-danger">{(bt.error as { message?: string }).message ?? "Backtest failed"}</p>}
        {bt.data && (
          <div className="space-y-4">
            <KpiCards kpis={bt.data.kpis} />
            <EquityChart data={bt.data.equity_curve} />
          </div>
        )}
        <div className="mt-4 flex justify-end">
          <Button variant="secondary" onClick={onClose}>Close</Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/components/heatmap/CellDrawer.tsx
git commit -m "feat(web): CellDrawer drill-in backtest"
```

---

## Theme 10 — Run history

### Task F35: /runs page

**Files:**
- Create: `web/app/runs/page.tsx`

- [ ] **Step 1: Implement**

Create `web/app/runs/page.tsx`:
```tsx
"use client";
import Link from "next/link";
import { TopNav } from "@/components/nav/TopNav";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { useRuns } from "@/lib/hooks/useRuns";

export default function RunsPage() {
  const { data, isLoading } = useRuns();
  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-7xl px-4 py-10">
        <h1 className="mb-8 text-2xl font-semibold">Runs</h1>
        {isLoading && <p className="text-text-muted">Loading…</p>}
        {data?.length === 0 && <p className="text-text-muted">No runs yet.</p>}
        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
          {data?.map((r) => (
            <Link key={r.id} href={`/runs/${encodeURIComponent(r.id)}`}>
              <Card className="transition-colors hover:bg-surface-2">
                <CardHeader>
                  <CardTitle className="font-mono text-sm">{r.id}</CardTitle>
                  <span className="rounded bg-surface-3 px-2 py-0.5 text-xs uppercase tracking-wide text-text-muted">{r.type}</span>
                </CardHeader>
                <p className="text-sm text-text-muted">Strategy: {r.strategy_id}</p>
                <p className="mt-1 text-xs text-text-muted">{r.created_at}</p>
                <p className="mt-1 text-xs text-text-muted">Status: {r.status}</p>
              </Card>
            </Link>
          ))}
        </div>
      </main>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/app/runs/page.tsx
git commit -m "feat(web): /runs list page"
```

---

### Task F36: /runs/[id] page — heatmap dashboard with drill-in

**Files:**
- Create: `web/app/runs/[id]/page.tsx`

- [ ] **Step 1: Implement**

Create `web/app/runs/[id]/page.tsx`:
```tsx
"use client";
import { useParams } from "next/navigation";
import { useState } from "react";
import { TopNav } from "@/components/nav/TopNav";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { Banner } from "@/components/ui/Banner";
import { HeatmapViewer } from "@/components/heatmap/HeatmapViewer";
import { CellDrawer } from "@/components/heatmap/CellDrawer";
import { useHeatmap } from "@/lib/hooks/useHeatmap";
import { useRun } from "@/lib/hooks/useRuns";
import type { Strategy } from "@/lib/api/types";

export default function RunPage() {
  const { id } = useParams<{ id: string }>();
  const meta = useRun(id);
  const heat = useHeatmap(id);

  const [drillCombo, setDrill] = useState<{ combo_id: number; params: Record<string, number> } | null>(null);

  const snapshot = meta.data?.strategy_snapshot as Strategy | undefined;

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-7xl space-y-6 px-4 py-10">
        <header>
          <h1 className="text-2xl font-semibold">Run viewer</h1>
          <p className="font-mono text-sm text-text-muted">{id}</p>
        </header>

        <Banner tone="info">
          Universe uses current SET100 membership across all history. Results may overstate survivorship-biased returns.
        </Banner>

        {meta.isLoading && <p className="text-text-muted">Loading metadata…</p>}
        {heat.isLoading && <p className="text-text-muted">Loading heatmap…</p>}
        {heat.isError && <p className="text-sm text-danger">Failed to load heatmap.</p>}

        {heat.data && (
          <Card>
            <CardHeader><CardTitle>Heatmap</CardTitle></CardHeader>
            <HeatmapViewer
              rows={heat.data}
              onCellClick={(combo_id, params) => setDrill({ combo_id, params })}
            />
          </Card>
        )}

        {snapshot && drillCombo && (
          <CellDrawer
            open={!!drillCombo}
            onClose={() => setDrill(null)}
            strategy={snapshot}
            params={drillCombo.params}
            combo_id={drillCombo.combo_id}
          />
        )}

        {meta.data && (
          <Card>
            <CardHeader><CardTitle>Strategy snapshot (read-only)</CardTitle></CardHeader>
            <pre className="overflow-auto rounded bg-surface-2 p-3 text-xs">
              {JSON.stringify(meta.data.strategy_snapshot, null, 2)}
            </pre>
          </Card>
        )}
      </main>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/app/runs/[id]/page.tsx
git commit -m "feat(web): run viewer with heatmap + drill-in + snapshot"
```

---

## Theme 11 — Settings

### Task F37: /settings page

**Files:**
- Create: `web/app/settings/page.tsx`

- [ ] **Step 1: Implement**

Create `web/app/settings/page.tsx`:
```tsx
"use client";
import { TopNav } from "@/components/nav/TopNav";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle } from "@/components/ui/Card";
import { useDataStatus } from "@/lib/hooks/useDataStatus";
import { refreshData } from "@/lib/api/universe";
import { useToast } from "@/components/ui/Toast";
import { useState } from "react";

export default function SettingsPage() {
  const status = useDataStatus();
  const toast = useToast();
  const [pending, setPending] = useState(false);

  async function refresh() {
    setPending(true);
    try {
      await refreshData();
      toast({ tone: "success", title: "Data refresh started" });
      status.refetch();
    } catch (e) {
      toast({ tone: "error", title: "Refresh failed", description: String(e) });
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-3xl space-y-6 px-4 py-10">
        <h1 className="text-2xl font-semibold">Settings</h1>

        <Card>
          <CardHeader><CardTitle>Data freshness</CardTitle></CardHeader>
          {status.data ? (
            <ul className="space-y-1 text-sm">
              <li>Configured: <span className="font-mono">{status.data.configured}</span></li>
              <li>Loaded: <span className="font-mono">{status.data.loaded}</span></li>
              <li>Errored: <span className="font-mono">{status.data.errored}</span></li>
              <li>Unloaded: <span className="font-mono">{status.data.unloaded}</span></li>
            </ul>
          ) : (
            <p className="text-text-muted">Loading…</p>
          )}
          <Button className="mt-4" onClick={refresh} disabled={pending}>
            {pending ? "Refreshing…" : "Refresh all SET100"}
          </Button>
        </Card>

        <Card>
          <CardHeader><CardTitle>Backend</CardTitle></CardHeader>
          <p className="text-sm text-text-muted">
            UI proxies <span className="font-mono">/api/*</span> to <span className="font-mono">{process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://127.0.0.1:8000"}</span>.
            Change <span className="font-mono">NEXT_PUBLIC_BACKEND_URL</span> in your env and restart the dev server to point elsewhere.
          </p>
        </Card>
      </main>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd web && ./scripts/check.sh
cd /Users/btn/research_platform
git add web/app/settings/page.tsx
git commit -m "feat(web): /settings with data refresh"
```

---

## Theme 12 — E2E, visual regression, accessibility

### Task F38: Backend co-launcher for Playwright

**Files:**
- Modify: `web/playwright.config.ts`
- Create: `web/tests/fixtures/set100.py`

- [ ] **Step 1: Test fixture universe for the backend**

Create `web/tests/fixtures/set100.py`:
```python
TICKERS = ["PTT.BK", "CPALL.BK", "ADVANC.BK"]
SECTORS = None
```

- [ ] **Step 2: Extend Playwright config to spawn the backend**

Replace `web/playwright.config.ts` with:
```ts
import { defineConfig, devices } from "@playwright/test";
import path from "node:path";

const repoRoot = path.resolve(__dirname, "..");
const e2eWorkspace = path.join(__dirname, ".e2e-workspace");

export default defineConfig({
  testDir: "./tests",
  fullyParallel: false,
  retries: 0,
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL: "http://127.0.0.1:3000",
    trace: "on-first-retry",
    screenshot: "only-on-failure",
  },
  webServer: [
    {
      command: `mkdir -p ${e2eWorkspace} && cp web/tests/fixtures/set100.py ${e2eWorkspace}/set100.py && cd ${repoRoot} && RP_WORKSPACE=${e2eWorkspace} uv run python -m engine`,
      url: "http://127.0.0.1:8000/health",
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
    {
      command: "pnpm dev",
      url: "http://127.0.0.1:3000",
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
  ],
  projects: [{ name: "chromium", use: devices["Desktop Chrome"] }],
});
```

- [ ] **Step 3: Remove the placeholder smoke test (now obsolete)**

```bash
cd web
rm -f tests/e2e/smoke.spec.ts tests/visual/primitives.spec.ts
```

- [ ] **Step 4: Commit**

```bash
cd /Users/btn/research_platform
git add web/playwright.config.ts web/tests/fixtures/
git rm -f web/tests/e2e/smoke.spec.ts web/tests/visual/primitives.spec.ts 2>/dev/null || true
git commit -m "test(web): playwright co-launches backend with test workspace"
```

---

### Task F39: E2E golden path (strategy → backtest)

**Files:**
- Create: `web/tests/e2e/golden-path.spec.ts`

- [ ] **Step 1: Write the test**

Create `web/tests/e2e/golden-path.spec.ts`:
```ts
import { test, expect } from "@playwright/test";

test("create strategy, save, then run backtest", async ({ page }) => {
  await page.goto("/strategies");
  await page.getByRole("link", { name: /new strategy/i }).click();

  await expect(page.getByRole("heading", { name: /edit strategy/i })).toBeVisible();

  // Fill name
  const nameInput = page.locator('input[type="text"]').first();
  await nameInput.fill("E2E demo");

  // Add a parameter "fast" int default 5 range 5-10 step 1
  await page.getByRole("button", { name: /add parameter/i }).click();

  // Add an entry condition (default: close > 0)
  await page.locator('button:has-text("Add condition")').first().click();

  // Save
  await page.getByRole("button", { name: /^save$/i }).click();
  await expect(page.locator("text=Saved").first()).toBeVisible({ timeout: 5_000 });

  // Run backtest from the inline panel
  await page.getByRole("button", { name: /run backtest/i }).click();

  // KPI cards appear
  await expect(page.locator("text=Sharpe")).toBeVisible({ timeout: 60_000 });
});
```

- [ ] **Step 2: Run the test**

```bash
cd web && pnpm test:e2e tests/e2e/golden-path.spec.ts
```

Expected: 1 passed (may take ~30-60s on first run — vectorbt JIT + Monaco fetch).

- [ ] **Step 3: Commit**

```bash
cd /Users/btn/research_platform
git add web/tests/e2e/golden-path.spec.ts
git commit -m "test(web): E2E golden path strategy CRUD + backtest"
```

---

### Task F40: E2E Monaco indicator save

**Files:**
- Create: `web/tests/e2e/monaco.spec.ts`

- [ ] **Step 1: Write the test**

Create `web/tests/e2e/monaco.spec.ts`:
```ts
import { test, expect } from "@playwright/test";

test("save a custom indicator via Monaco", async ({ page }) => {
  const name = `E2E_DBL_${Date.now()}`;
  await page.goto(`/indicators/${name}`);

  await expect(page.getByRole("heading", { name })).toBeVisible();

  // Monaco renders a textarea inside .monaco-editor — we type the bare minimum to validate.
  // The template Python is already valid (it returns the series unchanged), so just hit Save.
  await page.getByRole("button", { name: /^save$/i }).click();

  // Toast appears with smoke test result
  await expect(page.locator(`text=Saved ${name}`)).toBeVisible({ timeout: 15_000 });

  // We should be redirected to /indicators and see the custom indicator in the Custom tab
  await expect(page).toHaveURL(/\/indicators$/);
  await page.getByRole("tab", { name: /custom/i }).click();
  await expect(page.locator(`td:has-text("${name}")`)).toBeVisible();
});
```

- [ ] **Step 2: Run**

```bash
cd web && pnpm test:e2e tests/e2e/monaco.spec.ts
```

Expected: 1 passed.

- [ ] **Step 3: Commit**

```bash
cd /Users/btn/research_platform
git add web/tests/e2e/monaco.spec.ts
git commit -m "test(web): E2E save custom indicator via Monaco"
```

---

### Task F41: E2E optimize → heatmap drill-in

**Files:**
- Create: `web/tests/e2e/optimize-flow.spec.ts`

- [ ] **Step 1: Test**

Create `web/tests/e2e/optimize-flow.spec.ts`:
```ts
import { test, expect } from "@playwright/test";

test("optimize → live progress → heatmap → drill-in", async ({ page }) => {
  // Seed: save a strategy via the API
  const setupRes = await page.request.put(
    `/api/strategies/e2e-opt-${Date.now()}`,
    {
      data: {
        name: "E2E opt",
        universe: "SET100",
        parameters: [{ name: "fast", type: "int", default: 5, range: [5, 7, 1] }],
        entry_rules: {
          op: "AND",
          conditions: [
            {
              lhs: { fn: "SMA", args: ["close", "$fast"] },
              op: ">",
              rhs: "close",
            },
          ],
        },
        exit_rules: { op: "OR", conditions: [{ type: "stop_loss", pct: -5 }] },
        execution: {
          commission_pct: 0.15,
          slippage_bps: 5,
          fill: "next_open",
          sizing: { type: "pct_equity", value: 10 },
        },
      },
    },
  );
  expect(setupRes.ok()).toBeTruthy();
  const setup = (await setupRes.json()) as { id: string };

  await page.goto("/optimize/new");

  await page.getByRole("combobox").first().click();
  await page.getByRole("option", { name: /E2E opt/i }).click();

  // Submit with the default axis derived from the parameter range
  await page.getByRole("button", { name: /submit optimization/i }).click();

  // Live job page
  await expect(page.locator("text=Live optimization")).toBeVisible({ timeout: 10_000 });

  // Wait until we're auto-redirected to /runs/<id>
  await page.waitForURL(/\/runs\//, { timeout: 120_000 });

  // Heatmap shows up
  await expect(page.locator("svg[role='img']")).toBeVisible({ timeout: 30_000 });

  // Drill-in: click a cell
  await page.locator("svg[role='img'] rect").first().click();
  await expect(page.locator("text=Combo #")).toBeVisible();

  void setup; // tag the var so tooling won't complain
});
```

- [ ] **Step 2: Run**

```bash
cd web && pnpm test:e2e tests/e2e/optimize-flow.spec.ts
```

Expected: 1 passed (slow, ~2 minutes).

- [ ] **Step 3: Commit**

```bash
cd /Users/btn/research_platform
git add web/tests/e2e/optimize-flow.spec.ts
git commit -m "test(web): E2E optimize -> live -> heatmap -> drill-in"
```

---

### Task F42: Accessibility scan + visual snapshots

**Files:**
- Create: `web/tests/visual/a11y.spec.ts`
- Create: `web/tests/visual/screens.spec.ts`

- [ ] **Step 1: a11y test**

Create `web/tests/visual/a11y.spec.ts`:
```ts
import { test, expect } from "@playwright/test";
import { injectAxe, checkA11y } from "axe-playwright";

const ROUTES = ["/", "/strategies", "/indicators", "/optimize/new", "/runs", "/settings"];

for (const route of ROUTES) {
  test(`a11y: ${route}`, async ({ page }) => {
    await page.goto(route);
    await injectAxe(page);
    await checkA11y(page, undefined, {
      detailedReport: true,
      detailedReportOptions: { html: true },
      axeOptions: {
        runOnly: { type: "tag", values: ["wcag2a", "wcag2aa"] },
      },
    });
    expect(true).toBe(true);
  });
}
```

- [ ] **Step 2: visual snapshots at 320 / 768 / 1440 breakpoints**

Create `web/tests/visual/screens.spec.ts`:
```ts
import { test, expect } from "@playwright/test";

const ROUTES = ["/", "/strategies", "/indicators", "/runs", "/settings"];
const WIDTHS = [320, 768, 1440];

for (const route of ROUTES) {
  for (const width of WIDTHS) {
    test(`snapshot ${route} @ ${width}`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto(route);
      await page.waitForLoadState("networkidle");
      await expect(page).toHaveScreenshot(`${route.replace(/\//g, "_") || "_"}-${width}.png`, {
        maxDiffPixelRatio: 0.02,
        fullPage: true,
      });
    });
  }
}
```

- [ ] **Step 3: Run (first run writes baseline screenshots)**

```bash
cd web && pnpm test:e2e tests/visual --update-snapshots
```

Expected: tests "pass" because the first run records baselines.

- [ ] **Step 4: Re-run to verify they match**

```bash
cd web && pnpm test:e2e tests/visual
```

Expected: all pass.

- [ ] **Step 5: Commit**

```bash
cd /Users/btn/research_platform
git add web/tests/visual/
git commit -m "test(web): a11y scans + visual baselines at 320/768/1440"
```

---

## Plan self-review

### Spec coverage (§10 of the design spec → owning tasks)

| Spec route | Task(s) | Notes |
|---|---|---|
| `/` Dashboard | F15 | Recent runs + freshness banner + CTAs |
| `/strategies` list | F16 | Cards + delete (archive) |
| `/strategies/[id]/edit` Strategy Builder | F17–F20 | State model, ConditionRow, RuleList, ParameterList, ExecutionPanel, BacktestForm inline |
| `/indicators` library | F21 | Built-in / Custom tabs |
| `/indicators/[name]` Monaco editor | F22, F23 | Editor + validate-on-save |
| `/optimize/new` | F27, F28 | GridAxisInput + OptimizerForm |
| `/jobs/[id]` live view | F29, F30 | LiveJobProgress + auto-redirect on done |
| `/runs` history | F35 | Cards |
| `/runs/[id]` heatmap dashboard | F31–F34, F36 | HeatmapViewer + CellDrawer + snapshot |
| `/settings` | F37 | Data refresh + backend URL |

### Spec §10 "load-bearing UX" coverage

- ✅ **KPI dropdown re-renders from already-loaded data** — `HeatmapViewer` keeps all rows in React state, the `kpi` and `window` selects only change derived state, no refetch.
- ✅ **Click-cell-to-drill** — `CellDrawer` issues a single `POST /backtest` for that combo (F34).
- ✅ **Strategy edits do not invalidate old runs** — runs viewer reads `meta.strategy_snapshot` (F36), not the live `/strategies/{id}`. (Note: "snapshot is N edits behind current" callout left for v1.1.)
- ✅ **Survivorship-bias banner** — shown on every `/runs/[id]` page (F36).

### Spec §12 frontend test coverage

| Spec requirement | Task |
|---|---|
| Visual regression at 320/768/1440 | F42 (`screens.spec.ts`) |
| axe-core a11y on every page | F42 (`a11y.spec.ts`) |
| Golden E2E path | F39 |
| Save custom indicator | F40 |
| Optimize → heatmap → drill-in | F41 |

### Known v1 deviations / accepted compromises

- **Snapshot reverse-compile** (F20) — the editor doesn't yet decompile a saved Strategy JSON back into the builder's local state model (`ConditionNode` tree). It restores `name` and `description` only. v1.1 task: add `decompileFromJson` mirror of `compileToJson`.
- **Strategy snapshot drift indicator** (spec §10 callout: "this snapshot is N edits behind") — not implemented in v1; the JSON viewer in F36 is read-only.
- **3–4 param heatmaps via facets** — `HeatmapGrid` renders a single x×y matrix; a `HeatmapFacets.tsx` for 3rd/4th param slicing was scoped in the file structure but not built as its own task (it would compose `HeatmapGrid` over `groupBy(rows, param3)`). v1.1 add-on.
- **`HeatmapFacets.tsx`** is listed in the file structure but has no dedicated task. The spec implies it but practical use will inform whether we need it before frontend ships. If your first 3-param run looks crowded, add F33b in v1.1.
- **`JobEventStream.tsx`** was over-decomposed in the planning file structure — the SSE consumer lives entirely in `useJobStream.ts` (F12). The `JobEventStream` filename in the structure block was a leftover from an earlier draft; ignore it.

### Placeholder scan

Searched the plan for `TBD`, `TODO`, `fill in`, `Similar to Task`, `appropriate error handling`, `XXX`, `FIXME`. None present (except in this self-review noting their absence). Every code block is complete.

### Type / name consistency check

Spot-checked across tasks:

- `Strategy`, `StoredStrategy`, `Kpis` from `lib/api/types.ts` (F9) used by `lib/api/strategies.ts` (F10), `lib/hooks/useStrategies.ts` (F11), `compileToJson` (F17), `BacktestForm` (F26), `CellDrawer` (F34) — consistent.
- `BuilderState`, `ConditionNode`, `ExprNode`, `BuilderParam` from `builder-state.ts` (F17) used by every strategy-builder component (F18–F20) — consistent.
- `HeatmapRow` from `lib/api/heatmap.ts` (F12) used by `HeatmapGrid` (F32), `HeatmapViewer` (F33), `RunPage` (F36) — consistent.
- `StreamState`, `Cell` from `useJobStream.ts` (F12) used by `LiveJobProgress` (F29), `JobPage` (F30) — consistent.
- `useToast()` (F8) consumed by F16, F20, F23, F28, F30, F37 — consistent signature `{ tone, title, description? }`.
- `apiFetch<T>(path, init?)` (F9) used by every resource module (F10) — consistent.

---

## Running the full plan when done

After all 42 tasks land:

```bash
# Terminal 1 — backend
cd /Users/btn/research_platform
uv run python -m engine

# Terminal 2 — frontend
cd web
pnpm dev

# Browser → http://127.0.0.1:3000
```

CI / pre-merge:

```bash
cd web && ./scripts/check.sh    # lint + type + format
cd web && pnpm test:e2e         # E2E + visual + a11y (slow — boots backend)
cd /Users/btn/research_platform && ./scripts/check.sh   # backend gates
```

---

## Conventions

- **Files ≤ 250 lines** — split components when they grow past this.
- **Server Components by default** (Next 15 RSC). Mark interactive components with `"use client"`.
- **No `any`** — TypeScript `strict: true`. Use `unknown` + narrow.
- **CSS custom properties** for design tokens; Tailwind utility classes for layout/spacing.
- **Filename → component name**: `RuleList.tsx` exports `RuleList`.
- **Tests live under `tests/`**, not co-located.
- **Atomic commits per task** — each F# = one feature commit (style/format fixups may add separate small commits, that's fine).

---
