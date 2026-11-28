---
name: "TaxVoice AI Design System"
description: "Apple-inspired minimal fintech design system with deep navy, crisp white surfaces, electric blue voice accents, and frosted glass depth."
---

## Overview

TaxVoice AI is a voice-first, AI-powered Indian tax preparation platform designed with the calm precision of Apple's Human Interface Guidelines and the authority of modern private wealth fintech. The interface prioritizes clarity, generous whitespace, large legible typography, and an ambient, trustworthy presence that turns complex Indian Income Tax filing (ITR-1/2, Old vs. New Regime, Section 80C/80D/HRA) into a natural, stress-free conversation.

The visual language pairs a **Minimalist** white and deep navy foundation with subtle **Glassmorphism** for floating voice controls and navigation chrome. Electric blue is reserved exclusively for voice activity, primary actions, and interactive focus, ensuring users always know when the assistant is listening, processing, or speaking.

## Colors

The palette anchors on crisp white surfaces (`#FBF9FB` and `#FFFFFF`) and Deep Navy (`#0D1C32`) for primary authority, punctuated by Electric Blue (`#0050CC` / `#0066FF`) for voice-first interactions and active states.

- **Primary (Deep Navy):** Establishes institutional trust, primary headings, and high-contrast navigation surfaces.
- **Secondary / Accent (Electric Blue):** Signals voice activity, waveforms, primary CTAs, and active selection states.
- **Semantic Status:** Emerald green (`success`), amber (`warning`), and crimson (`error`) are strictly reserved for document verification, pending reviews, and validation alerts.

```yaml
colors:
  accent: "#0066FF"
  accent-soft: "#EEF0FF"
  navy-deep: "#0A192F"
  success: "#0D7A47"
  on-success: "#FFFFFF"
  success-container: "#E6F5ED"
  on-success-container: "#064E2C"
  warning: "#B45309"
  on-warning: "#FFFFFF"
  warning-container: "#FEF3C7"
  on-warning-container: "#78350F"
  light:
    primary: "#0D1C32"
    on-primary: "#FFFFFF"
    primary-container: "#162A47"
    on-primary-container: "#D6E3FF"
    secondary: "#0050CC"
    on-secondary: "#FFFFFF"
    secondary-container: "#DAE1FF"
    on-secondary-container: "#001849"
    tertiary: "#5D4124"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#FFDCBD"
    on-tertiary-container: "#2B1701"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000A"
    background: "#F8FAFC"
    on-background: "#0D1C32"
    surface: "#FFFFFF"
    surface-dim: "#E2E8F0"
    surface-bright: "#FFFFFF"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F4F6FA"
    surface-container: "#EEF2F7"
    surface-container-high: "#E4E9F2"
    surface-container-highest: "#D8E0EC"
    on-surface: "#0D1C32"
    surface-variant: "#E1E2EA"
    on-surface-variant: "#44474D"
    outline: "#64748B"
    outline-variant: "#CBD5E1"
    inverse-surface: "#0D1C32"
    inverse-on-surface: "#F8FAFC"
    inverse-primary: "#B9C7E4"
    shadow: "#0A192F"
    scrim: "#0A192F"
  dark:
    primary: "#B9C7E4"
    on-primary: "#0D1C32"
    primary-container: "#0A192F"
    on-primary-container: "#D6E3FF"
    secondary: "#B3C5FF"
    on-secondary: "#002B75"
    secondary-container: "#003FA4"
    on-secondary-container: "#EEF0FF"
    tertiary: "#E7BF99"
    on-tertiary: "#432B10"
    tertiary-container: "#281400"
    on-tertiary-container: "#FFDCBD"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#93000A"
    on-error-container: "#FFDAD6"
    background: "#0B1120"
    on-background: "#F1F5F9"
    surface: "#111827"
    surface-dim: "#0B1120"
    surface-bright: "#1E293B"
    surface-container-lowest: "#090D16"
    surface-container-low: "#151E30"
    surface-container: "#1A253A"
    surface-container-high: "#22304A"
    surface-container-highest: "#2A3B5B"
    on-surface: "#F1F5F9"
    surface-variant: "#334155"
    on-surface-variant: "#CBD5E1"
    outline: "#94A3B8"
    outline-variant: "#334155"
    inverse-surface: "#F1F5F9"
    inverse-on-surface: "#0D1C32"
    inverse-primary: "#39475F"
    shadow: "#000000"
    scrim: "#000000"
```

## Typography

TaxVoice AI uses **Red Hat Text** for architectural, confident headlines and **Instrument Sans** for crisp, highly legible body copy and interface controls. **Red Hat Mono** is used for all Indian Rupee (`₹`) currency figures, PAN/TAN identifiers, and tax calculation breakdowns with `tabular-nums` alignment.

```yaml
typography:
  display-lg:
    fontFamily: "Red Hat Text"
    fontSize: 56px
    fontWeight: 700
    lineHeight: 64px
    letterSpacing: -1.2px
  display-lg-mobile:
    fontFamily: "Red Hat Text"
    fontSize: 32px
    fontWeight: 700
    lineHeight: 38px
    letterSpacing: -0.6px
  display-md:
    fontFamily: "Red Hat Text"
    fontSize: 40px
    fontWeight: 600
    lineHeight: 48px
    letterSpacing: -0.8px
  display-md-mobile:
    fontFamily: "Red Hat Text"
    fontSize: 28px
    fontWeight: 600
    lineHeight: 34px
    letterSpacing: -0.4px
  headline-lg:
    fontFamily: "Red Hat Text"
    fontSize: 32px
    fontWeight: 600
    lineHeight: 40px
    letterSpacing: -0.5px
  headline-md:
    fontFamily: "Red Hat Text"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 32px
    letterSpacing: -0.3px
  headline-sm:
    fontFamily: "Red Hat Text"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.2px
  title-lg:
    fontFamily: "Instrument Sans"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 26px
    letterSpacing: -0.1px
  title-md:
    fontFamily: "Instrument Sans"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Instrument Sans"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 26px
    letterSpacing: 0px
  body-md:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Instrument Sans"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0.1px
  label-lg:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0.1px
  label-md:
    fontFamily: "Instrument Sans"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.2px
  label-sm:
    fontFamily: "Instrument Sans"
    fontSize: 11px
    fontWeight: 500
    lineHeight: 14px
    letterSpacing: 0.3px
  mono-lg:
    fontFamily: "Red Hat Mono"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.2px
  mono-md:
    fontFamily: "Red Hat Mono"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
```

## Layout & Spacing

The application uses a **12-column Fluid-Max-Width Grid** (max `1280px` for marketing/landing, and a persistent `260px` sidebar + fluid main workspace for the authenticated SaaS shell). All spacing follows a strict `4px` / `8px` modular grid. On mobile viewports (`< 768px`), the sidebar collapses into a clean bottom navigation bar or slide-over drawer, and multi-column metric grids stack to single columns.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 64px
  page-margin: 32px
```

## Elevation & Depth

Hierarchy is established primarily through **tonal surface layering** (`background` `#F8FAFC` beneath `surface` `#FFFFFF` cards and `surface-container-low` `#F4F6FA` inset panels) paired with **hairline borders** (`1px solid outline-variant` at low opacity). Floating voice docks, sticky top headers, and modal overlays use **frosted glassmorphism** (`backdrop-blur-xl` with `bg-light-surface/80`) and soft, diffused navy-tinted ambient shadows (`0 12px 32px -8px rgba(10, 25, 47, 0.08)`).

## Shapes

Generous, approachable Apple-like corner radii soften financial data without feeling playful. Cards and panels use `16px` (`lg`), interactive buttons and inputs use `12px` (`md`), and voice controls, pills, and status badges use `full` (`9999px`).

```yaml
rounded:
  sm: 6px
  DEFAULT: 10px
  md: 12px
  lg: 16px
  xl: 24px
  full: 9999px
```

## Motion & Micro-interaction

Motion is fluid, responsive, and purposeful. Micro-interactions (button presses, tab switches, toggles) complete within `150ms` using `cubic-bezier(0.2, 0, 0, 1)`. Voice waveform bars and microphone state rings animate smoothly via `transform` and `opacity` only, respecting `prefers-reduced-motion`.

```yaml
motion:
  state-change:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-enter:
    duration: 280ms
    delay: 0ms
    timingFunction: cubic-bezier(0.16, 1, 0.3, 1)
  surface-exit:
    duration: 180ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

- **Tone of voice:** Calm, transparent, and reassuring. Never alarmist about tax liabilities, and never overly casual with financial data. Explain *why* a deduction applies in plain Indian English.
- **Capitalisation:** Sentence case for all headings, navigation items, buttons, and form labels. Proper nouns and statutory terms (`Form 16`, `Section 80C`, `FY 2025-26`, `AY 2026-27`, `PAN`) retain standard capitalisation.
- **Terminology:** Always use `Financial Year (FY)` and `Assessment Year (AY)`, `New Tax Regime` vs. `Old Tax Regime`, and `₹` with Indian numbering format (`₹18,50,000` lakhs/crores).
- **Button and action labels:** Action-oriented verb phrases (`Start with voice`, `Compare tax regimes`, `Download tax summary`, `Upload Form 16`).
- **States:** Every data view explicitly supports loading skeletons, clear empty states with a single primary action, inline validation/error recovery, and verified success confirmations.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`
