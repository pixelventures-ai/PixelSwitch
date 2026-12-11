#!/usr/bin/env python3
"""Read-only probe: what does /api/oauth/usage return for each saved PixelSwitch account?

Run on the founder's Mac only, from the repo root:  python3 -I docs/credits-on-cards/probe/probe-usage-shape.py
Writes docs/credits-on-cards/probe/results-<YYYY-MM-DD>.md and prints only that path and a one-line summary.

Rules (from docs/SESSION-HANDOVER.md 2.3/2.4, "you absolutly do not execute a reset"):
- GET only, to the one URL PixelSwitch already polls, with exactly PixelSwitch's two headers. No POST, no other
  header, no User-Agent change, nothing that can use a reset.
- At most two GETs per account (plain URL, then ?cedar_ember=1). Stops at the first 429 and writes what it has.
- Never prints, logs or writes a token. Grant ids are masked. Accounts are written by the part of the email
  before the @ plus the domain's first label (e.g. "beeco1@pixelventures").
- Does not refresh tokens; an expired token is reported and skipped.
"""
import datetime
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

URL = "https://api.anthropic.com/api/oauth/usage"
HEADERS = {"anthropic-beta": "oauth-2025-04-20"}  # plus Authorization, added per request
WANTED = ["cedar_ember", "promo_credits", "omelette_promotional", "amber_cistern", "amber_cistern_offer",
          "spend", "extra_usage", "limits", "seven_day", "five_hour", "juniper_tide", "starry_waterfall"]
PAUSE_SECONDS = 3


def saved_accounts():
    out = subprocess.run(["/usr/bin/security", "find-generic-password", "-s", "ai.pixelventures.pixelswitch.backups",
                          "-a", "all-accounts", "-w"], capture_output=True, text=True, check=True).stdout.strip()
    return json.loads(out)


def short_name(oauth_account, fallback):
    email = (oauth_account or {}).get("emailAddress") or ""
    if "@" not in email:
        return fallback
    local, domain = email.split("@", 1)
    return f"{local}@{domain.split('.')[0]}"


def access_token(entry):
    token = entry.get("token")
    creds = json.loads(token) if isinstance(token, str) else (token or {})
    oauth = creds.get("claudeAiOauth") or {}
    expires = oauth.get("expiresAt")
    if expires and expires / 1000 < time.time() + 60:
        return None, "expired"
    return oauth.get("accessToken"), None


def get(url, token):
    req = urllib.request.Request(url, headers={**HEADERS, "Authorization": f"Bearer {token}"}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, None


def shape(value):
    if isinstance(value, dict):
        return "object{" + ",".join(sorted(value)) + "}" if value else "object{}"
    if isinstance(value, list):
        return f"list[{len(value)}]"
    return type(value).__name__ if value is not None else "null"


def mask(value):
    if isinstance(value, dict):
        return {k: ("<masked>" if k in ("id", "next_grant_id", "grant_id") and v else mask(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [mask(v) for v in value]
    return value


def main():
    today = datetime.date.today().isoformat()
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"results-{today}.md")
    lines = [f"# Usage response probe, {today}", "",
             "Read-only, GET only, PixelSwitch's own two headers. Tokens never written; grant ids masked.", ""]
    stopped = False
    for account_id, entry in saved_accounts().items():
        name = short_name(entry.get("oauthAccount"), account_id[:8])
        token, why = access_token(entry)
        lines += [f"## {name}", ""]
        if not token:
            lines += [f"Skipped: {why or 'no token'}.", ""]
            continue
        for label, url in (("plain", URL), ("cedar_ember=1", URL + "?cedar_ember=1")):
            status, body = get(url, token)
            lines.append(f"### {label}: HTTP {status}")
            if status == 429:
                lines += ["", "Stopped: 429. Wait an hour before any more requests to this host.", ""]
                stopped = True
                break
            if body is not None:
                lines += ["", "Top-level keys and types:", ""]
                lines += [f"- `{k}`: {shape(v)}" for k, v in sorted(body.items())]
                lines += ["", "Blocks this feature needs (values):", "", "```json",
                          json.dumps({k: mask(body.get(k)) for k in WANTED if k in body}, indent=2, sort_keys=True),
                          "```", ""]
            time.sleep(PAUSE_SECONDS)
        if stopped:
            break
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(out_path)
    print("stopped on 429" if stopped else "done")


if __name__ == "__main__":
    sys.exit(main())
