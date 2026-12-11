# RESUME: account credits and resets on PixelSwitch cards

Branch: `feature/account-credits` (pushed to `origin`). Everything for this feature lives on this branch,
in this file and in `docs/credits-on-cards/`. Read this file first.

## If you were told "go ahead and resume"

1. `git fetch origin feature/account-credits && git switch feature/account-credits` (or make a worktree:
   `git worktree add .claude/worktrees/account-credits feature/account-credits`).
2. Read this file top to bottom, then the files under `docs/credits-on-cards/` that "Current phase" names.
3. Do the first unchecked item under "Next". Commit and push after every meaningful step
   (`git push origin feature/account-credits`), and update this file in the same commit.
4. Do NOT build the feature in the app until the founder has approved the mockup (see "Gate").
5. Repo rules still apply: read `AGENTS.md` and `docs/SESSION-HANDOVER.md` (decisions a session must not undo,
   especially: PixelSwitch never executes a reset, never calls a reset endpoint, never changes its User-Agent).

## The goal, in the founder's words (2026-12-11, verbatim)

> I want you to update pixelswitch (you should have access to the repo) to make it so when Claude is offering
> credits in an account, they show up within the app under the card for that specific account. So for example,
> in the screen you can see that I have a Fable reset that's available. It should show "Fable reset available,
> something like that," right, and a number of them. Full account resets: if there's one available, it would
> show it, right? If it's not available, it doesn't show it, so it only shows what's available. You understand?
>
> I currently have a Claude Duet credit, so it should show that I have a Claude Duet credit. It resets for the
> whole week on a certain day, which lines up with the account. I don't know if you really need to define that
> because the weekly reset lines up with the account reset, but it would show you how many credits you have
> available to use and how much you have consumed, and then your 24-hour limit, if there is one. Not all
> accounts have a 24-hour limit, right?
>
> This would work very similarly to how Fable limits are set up in the app right now. Here's a screenshot
> showing you how it looks right now, and it would be great if the cards showed that information.
>
> Now, we need to probably reimagine how we display this information because now we're getting to have a lot
> more information. My concern is this is going to get bigger and bigger, and it's going to get out of control.
> I want you to think that through and present back to me, before you implement it, a screenshot of what it
> would look like, so that I can approve it or I can say what changes I want. Consistently log everything into
> a new work tree within the pixelswitch repo because you may run out of credits. [...]
>
> All this needs to be documented into that work tree, and you need to make it so that any other session, when
> I say, "Go ahead and resume," it knows where to go and resume.

His two screenshots (described, the images are not in the repo):
- Claude Duet Settings > Usage (Ultra account): "This week" 0%, resets Dec 18 8:00 AM. "Usage we're covering for
  you" (promotional credits, don't count toward plan limits): "Claude Duet credit" $9.87 / $500 USD used, resets
  Dec 18 8:00 AM; nested "24-hour limit" $67.49 / $75 USD used, resets at 10:24 PM. Fine print: $500 promotional
  credit each week until January 8, 2027; unused credit expires weekly. "Limit resets": "Fable reset", expires
  Mar 8, 2027, button "Reset for free" (disabled: no Fable usage to reset). "Usage credits" $0.
- PixelSwitch 2.7 popover, Usage tab: one card per account (P6 ahmed@..., P7 claude@..., P8 claude1@...), each
  with a plan chip, Weekly / Fable / Session bars ("N% left", "Resets in ..."), "Extra usage Off", footer
  "Updated N min ago" and a "Limit resets" link.

## Gate

The founder approves the mockup (or asks for changes) before any app code is written. Record his answer verbatim
in `docs/credits-on-cards/decisions.md`.

## Current phase

Phase 4: waiting on the founder. The mockup `docs/credits-on-cards/mockup/cards-proposed.png` was sent to him on
2026-12-11 with four questions (end of `docs/credits-on-cards/plan.md`). Do not write app code until he answers.
When he answers: record it verbatim in `docs/credits-on-cards/decisions.md`, change the mockup if asked
(`render_mockup.py`, needs `pip install cairosvg`; cloud sessions cannot download Playwright browsers), then
follow "Build steps" in `plan.md`.

## Done

- [x] Worktree `.claude/worktrees/account-credits`, branch `feature/account-credits`, this file.
- [x] Research -> `docs/credits-on-cards/research.md`. Key facts: usage comes from `GET /api/oauth/usage`;
      Fable/full resets are its `cedar_ember` block, but on 2026-11-19 the server hid them from PixelSwitch
      ("surface"); the Duet credit's field is unknown (likely `promo_credits` or similar, null when last seen).
- [x] Read-only probe script for the Mac -> `docs/credits-on-cards/probe/probe-usage-shape.py` (not run yet).
- [x] Plan and card redesign -> `docs/credits-on-cards/plan.md`.
- [x] Mockup -> `docs/credits-on-cards/mockup/cards-proposed.png` (+ `.svg`, `render_mockup.py`).

## Next

- [ ] Founder approves the layout or asks for changes (record verbatim in `decisions.md`).
- [ ] On his Mac, with his OK: run the probe, commit `probe/results-<date>.md`, update `research.md` and `plan.md`
      with the real field names and whether resets are visible to PixelSwitch.
- [ ] Build per `plan.md` "Build steps" (test-first; Mac then Linux), hand-check page, release per AGENTS.md.

## Open questions

See the end of `docs/credits-on-cards/plan.md` (layout approval, grey chip for held-but-unusable resets,
fallback if resets stay hidden, OK to run the probe).
