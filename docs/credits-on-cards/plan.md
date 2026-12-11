# Plan: credits and resets on the account cards

Status: design proposed, waiting for the founder's approval of `mockup/cards-proposed.png`. Nothing in the app is
changed yet. Read `research.md` first.

## Design (what the mockup shows)

The worry: every new kind of credit adds a 50 pt tile, so cards grow without end. The redesign puts a ceiling on that.

1. **Header unchanged** (glyph, P-number, email, plan chip).
2. **One tile of meters, one line each.** Session, Weekly, Fable and Claude Duet credit share one grey tile. Each
   meter is a single 24 pt line: icon, name, "N% left" or "$N left", a thin bar, a short countdown ("15h 47m",
   "Tue 3 PM"). A new kind of limit costs one line, not a tile. A nested limit (the Duet credit's 24-hour limit) is
   a thinner indented sub-line under its parent, only when the account has one.
3. **One row of offer chips, only for what is available.** Fable reset ×N, Full reset ×N, usage credits $N. No
   chip when the count is 0 or the balance is $0. Past three chips the row ends in "+N". A reset that is held but
   cannot be used right now (example: no Fable usage to give back) is a grey chip with the reason on hover.
   Clicking a reset chip does what "Limit resets" does today: opens the account's claude.ai usage page in its own
   Chrome profile. PixelSwitch never uses a reset (standing decision, pinned by `NoResetPinTests`).
4. **Footer absorbs "Extra usage"**: "10 min ago · Extra off · Limit resets" on one line. Saves a row per card.
5. **Detail on hover, not on the card**: the Duet line's hover shows dollars used and left, its weekly reset, and
   the 24-hour limit's figures and reset time; a chip's hover shows the count, what it clears and its expiry.
   Uses the app's own hover labels (`HoverLabel.swift`), since system tooltips are unreliable in the popover.
6. Result in the mockup: three accounts with Duet credit, resets and credits take 522 pt; the same three cards in
   2.7 with none of that take 582 pt. A card with nothing extra (P8) is shorter than today.

Alternatives not drawn (can be offered if he dislikes the above): keep today's tiles and add a Duet tile (simplest,
biggest); a Settings switch "Card detail: Compact / Full"; collapse every card but the active one to one line.

## Data (depends on the probe in `research.md` section 4)

- Decode new optional blocks leniently in `UsageAPIResponse` (same pattern as `limits`): `cedar_ember` (known
  schema) and whichever key holds the Duet credit (unknown until the probe). A bad block must never cost the
  Session/Weekly/Fable readings.
- Pure, unit-tested rules in a new `Models/AccountOffers.swift`: `availableOffers(from:) -> [Offer]` (kind, count,
  usableNow, reason, expiry) and `promoCredit(from:) -> PromoCredit?` (used, limit, resetsAt, optional daily
  sub-limit). "Available" = count > 0 / balance > 0; unusable-but-held is kept with `usableNow = false`.
- Only change the URL to add `?cedar_ember=1` if the probe shows the plain URL lacks the block. Never add headers.
- Widget (`Shared/WidgetData.swift`) and menu bar modules: out of scope for the first cut.
- Linux: same decoding and rules in `linux/pixelswitch/usage_model.py`, shared test vectors in
  `Tests/conformance/credits-vectors.json` run by both test suites; GTK tray layout after the Mac one ships.

## Build steps (after approval)

1. Run the probe on the Mac; record results; adjust this plan to the real field names.
2. Test-first: vectors for decoding and "available" rules (Swift + Python).
3. `UsageLimitRow` gains a compact single-line style; `UsageDashboardView.accountUsageCard` uses one meter tile,
   the offers row and the new footer. Localize every new string in the five `.lproj` tables.
4. `xcodegen generate`, real `xcodebuild` (per AGENTS.md), unit harness, Linux tests.
5. Hand-check page for the founder; release as the next two-part version per AGENTS.md.

## Open questions for the founder

1. Approve the layout, or say what to change.
2. A reset he holds but cannot use right now: show it as a grey chip (proposed), or hide it?
3. If Anthropic still hides the reset list from PixelSwitch (the "surface" answer of 2026-11-19), which fallback:
   keep only "Limit resets", a count he types in per account, or a yes/no for the active account read from
   Claude Code's own cache?
4. OK for a session on his Mac to run the read-only probe (one or two GETs per account, same request the app
   already makes every few minutes)?
