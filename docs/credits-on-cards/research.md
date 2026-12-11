# Research: credits and resets on the account cards (2026-12-11)

Cloud session, no Mac, no tokens. Everything here comes from reading this repo (the app, the Linux port and the
earlier investigations in `docs/investigations/`) and the founder's two screenshots. Nothing was sent to Anthropic.

## 1. How PixelSwitch reads usage today

- One request per account: `GET https://api.anthropic.com/api/oauth/usage`, headers `Authorization: Bearer <token>`
  and `anthropic-beta: oauth-2025-04-20`, nothing else (`PixelSwitch/Services/ClaudeService.swift` ~269; Linux
  `linux/pixelswitch/claude_service.py`, `api.py`). Accounts are polled round-robin; `UsageRequestGuard` backs off on
  429 (`Retry-After: 3600` on this host).
- Decoded (`PixelSwitch/Models/UsageData.swift`, Linux `usage_model.py`): `five_hour` (Session), `seven_day` (Weekly),
  the per-model weekly entries of the `limits` list (Fable: `kind: weekly_scoped`, `scope.model.display_name`,
  `percent`, `resets_at`), and `extra_usage` (`is_enabled`, `monthly_limit`, `used_credits`, `utilization`). `limits`
  is decoded leniently (`LenientList`): an odd entry is skipped and never costs the other readings. Any new block
  must be decoded the same way.
- Everything else in the response is ignored. The 2026-11-19 recon saw about 25 more top-level keys, all null for
  the account it read: `cedar_ember`, `juniper_tide`, `promo_credits`, `omelette_promotional`, `starry_waterfall`,
  `amber_cistern`, `amber_cistern_offer`, `spend`, `pace`, `indicator`, `weekly_scoped_shares`,
  `seven_day_breakdown`, `tangelo`, `nimbus_quill`, `cinder_cove`, `copper_kite`, `brass_thimble`, `harbor_lantern`,
  `maple_sundial`, `wattle_ember`, `amber_ladder`, `granite_teacup`, `amber_gauge`, `seven_day_omelette`
  (`docs/investigations/2026-11-19-main-window-reauth-and-plan-chips-recon.md` line 89).
- The card (`PixelSwitch/Views/UsageDashboardView.swift` `accountUsageCard`, rows in
  `Views/Components/UsageLimitRow.swift`): header (glyph, P-number, email, plan chip), one tile per limit (Session
  for plans with a 5-hour limit, Weekly, then each model weekly limit), an "Extra usage On/Off" row, an error line
  when a request failed, and a footer ("Updated N min ago", "Limit resets" link that opens the account's
  claude.ai usage page in its own Chrome profile). Popover is 360 pt wide. Each limit tile is about 44 pt tall
  (chip + two lines + padding); a card with three tiles is about 230 pt.

## 2. What the founder wants on a card (from his message and screenshot)

| Item | Seen on claude.ai | Show when | What to show |
|---|---|---|---|
| Claude Duet credit (promotional) | "$9.87 / $500 USD used", resets Dec 18 8:00 AM (same as the weekly reset) | the account has the credit | used and left in dollars, a bar; reset only if it differs from Weekly |
| Duet 24-hour limit | nested "$67.49 / $75 USD used", resets at 10:24 PM | the credit has a 24-hour limit (not every account) | used and left, a bar, its own countdown |
| Fable reset | "Fable reset", expires Mar 8 2027, "Reset for free" (greyed: no Fable usage to reset) | at least one is held | "Fable reset" and a count; expiry on hover |
| Full account reset | (none on this account) | at least one is held | "Full reset" and a count |
| Usage credits | "$0" | balance above zero (his rule: only what's available) | the balance |

His rule, verbatim: "If it's not available, it doesn't show it, so it only shows what's available."
Open: does a held-but-unusable reset count as available? On his screenshot the Fable reset is held but its button
is greyed because there is no Fable usage to clear. Plan: show it (it is his), styled quieter, with the reason on
hover. Asked in the report.

## 3. Where the data can come from

### 3a. Limit resets (Fable reset, full reset): known shape, but hidden from PixelSwitch's request

- They are the `cedar_ember` block of the same usage response (Claude Code's codename; hidden `/limit-reset`
  command). Schema, from the Claude Code 2.1.327 bundle
  (`docs/investigations/2026-11-19-limit-reset-endpoint-research.md`):
  `cedar_ember: {eligible, ineligible_reason, at_limit, exhausted[], grants[], next_grant_id, weekly_resets_at,
  cooldown_until, event_props}`; each grant `{id, label, resets_total, resets_left, starts_at, ends_at, clears[],
  paused, usable_now, use_requires_limit, percent_used{}, blocking[], type: session|weekly|full, gives_back_weekly,
  unavailable_reason}`.
- Fable reset = `clears` contains `seven_day_overage_included` and `gives_back_weekly: true`. Full reset =
  `type: "full"` or `clears` contains `seven_day`. Count = `resets_left`. Expiry = `ends_at`. "Can be used now" =
  `usable_now && !paused && resets_left > 0`, and `unavailable_reason` says why not (`cannot_clear`, `needs_limit`,
  `cooldown`, ...).
- **Blocker, as of 2026-11-19:** for PixelSwitch's request every readable account answered `eligible: false,
  ineligible_reason: "surface", grants: []`, even beeco1, which the founder said held a reset
  (`2026-11-19-limit-reset-grants-per-account.md`). The server decides by which client is asking; it lists grants to
  claude.ai and (maybe) Claude Code, not to a plain OAuth caller. Claude Code's own cached response for the active
  account had `cedar_ember: null` too (`2026-11-20-genuine-cli-limit-reset-route.md`).
- **Standing decisions that rule out the shortcuts** (`docs/SESSION-HANDOVER.md`, 2.3 and 2.4; pinned by
  `Tests/UnitTests/NoResetPinTests.swift`): no reset call, no User-Agent or client-header change to look like
  claude.ai or Claude Code, no in-app claude.ai window, no driving of Claude Code's `/limit-reset`. So PixelSwitch
  may read `cedar_ember` only if the server hands it to PixelSwitch's own honest request. Showing a count is
  read-only and allowed; anything that uses a reset is not.
- Re-check needed: the server may have changed since 2026-11-19 (the Duet credit and the "Limit resets" section on
  the claude.ai page are newer). One read-only GET per account, with PixelSwitch's own headers, settles it. See
  section 4.

### 3b. Claude Duet credit and its 24-hour limit: shape unknown

- The claude.ai page calls it "Usage we're covering for you ... promotional credits". Likely candidates in the same
  response: `promo_credits`, `omelette_promotional`, `amber_cistern` / `amber_cistern_offer`, or `spend`. All were
  null on 2026-11-19, before this credit existed for him (it runs until January 8, 2027). Nobody has seen a
  populated sample, so field names, units (dollars vs cents) and whether it is also gated by "surface" are unknown.
- It may be served only to the claude.ai page (cookie session, a different endpoint such as an organization usage
  path). If so, PixelSwitch cannot read it honestly and the card cannot show it. The probe answers this too.

### 3c. Usage credits ($0 on his page)

- Probably the prepaid / extra-usage balance. `extra_usage` (already decoded) has `monthly_limit` and `used_credits`
  but no balance; `spend` may hold it. Unknown until the probe. Low priority: his balance is $0, so by his rule it
  would be hidden anyway.

## 4. The decisive next step: one read-only probe per account (needs his Mac)

A session on the founder's Mac (Claude Code, which he says has plenty of usage) runs
`docs/credits-on-cards/probe/probe-usage-shape.py`. For each saved account it sends ONE
`GET /api/oauth/usage` with exactly PixelSwitch's two headers (plain URL, then once with `?cedar_ember=1`),
never a POST, never another header, never a printed token. It writes, per account, the names and JSON types of every
top-level key and the full values of only the blocks this feature needs (`cedar_ember`, `promo_credits`,
`omelette_promotional`, `amber_cistern`, `amber_cistern_offer`, `spend`, `extra_usage`, `limits`), with grant ids
masked, into `docs/credits-on-cards/probe/results-<date>.md` (account shown by short name). Rules from 2.3/2.4 still
apply; the script refuses to run if PixelSwitch has hit a 429 in the last hour (it reads nothing it cannot see,
so the session should check `~/Library/Logs/PixelSwitch-app.log` for `429` first).

What each answer means for the build:

| Probe shows | Build |
|---|---|
| Duet credit block populated | Duet row, with the 24-hour sub-bar when present |
| Duet credit null for PixelSwitch but shown on claude.ai | No Duet row; say so on the card's hover help; revisit |
| `cedar_ember` eligible with grants | Fable / full reset chips with counts |
| `cedar_ember` still "surface" | Reset chips cannot be shown from our own request. Options to put to him: (a) keep only the existing "Limit resets" link; (b) a manual "I have N resets" note per account that he types (no data from Anthropic); (c) read Claude Code's own `~/.claude.json` cache for the ACTIVE account only (`unusedLimitResetStatusCache.holdsUnusedReset`, yes/no, written by the genuine CLI; no count) |

## 5. Linux

The Linux port has its own tray and settings window (`linux/pixelswitch/gui/tray.py`, `settings_accounts.py`,
`usage_model.py`). The spec says both platforms behave the same on shared rules; the decoding and the
"what is available" rule should be shared vectors (`Tests/conformance/`), the visual layout ported after the Mac
design is approved.
