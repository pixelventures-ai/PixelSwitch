"""Which accounts have a 5-hour limit: a small port of PixelSwitch/Models/AccountPlan.swift (2.6).

Anthropic took the 5-hour limit away from Max 20x, now called Claude Ultra. "Use accounts with a
5-hour limit first" (2.6) needs to tell those accounts apart. The Mac decides it in
``AccountPlan.resolve``; this is the same rule over what Linux has: the stored subscription type,
the tier in the account's login (``claudeAiOauth.rateLimitTier``, else the ``oauthAccount``
block's ``organizationRateLimitTier`` or ``planDisplayName``), and whether the usage API is
sending a real 5-hour reading for the account.

Anything that cannot be told is NOT Ultra and keeps its 5-hour limit: a missing or unrecognised
tier, a subscription that is not Max. A 5x tier wins over a display name that says Ultra. And the
API's own data wins over the tier: an account the tier calls Ultra whose usage still carries a
5-hour reading has a 5-hour limit.

Pure: reads only the tier and name fields, and never returns anything else out of a login, so no
token can leave through it.
"""
from __future__ import annotations

import json
from typing import Any

#: ``planTier`` from ``claude auth status`` and ``rateLimitTier`` in a saved login.
ULTRA_TIERS = frozenset({"max_20x", "default_claude_max_20x"})
MAX_5X_TIERS = frozenset({"max_5x", "default_claude_max_5x"})
ULTRA_TIER = "max_20x"


def _normalized(text: Any) -> str | None:
    if not isinstance(text, str):
        return None
    trimmed = text.strip().lower()
    return trimmed or None


def tier_from_login(credential: str | None, oauth_account: Any = None) -> str | None:
    """``AccountPlan.tier(fromCredential:oauthAccount:)``: the credential's
    ``claudeAiOauth.rateLimitTier``, else the account block's ``organizationRateLimitTier``, else
    the canonical 20x tier when its ``planDisplayName`` is "Ultra". None when none says anything."""
    if credential:
        try:
            value = json.loads(credential)
        except (ValueError, RecursionError):
            value = None
        oauth = value.get("claudeAiOauth") if isinstance(value, dict) else None
        tier = oauth.get("rateLimitTier") if isinstance(oauth, dict) else None
        if isinstance(tier, str) and tier.strip():
            return tier.strip()
    if isinstance(oauth_account, dict):
        tier = oauth_account.get("organizationRateLimitTier")
        if isinstance(tier, str) and tier.strip():
            return tier.strip()
        if _normalized(oauth_account.get("planDisplayName")) == "ultra":
            return ULTRA_TIER
    return None


def is_ultra(subscription_type: str | None, tier: str | None, session_observed: bool = False) -> bool:
    """``AccountPlan.resolve(...) == .ultra``: the subscription is Max (or not known) and the tier is
    a 20x one, and the usage API is not sending a real 5-hour reading for the account."""
    kind = _normalized(subscription_type)
    if kind not in (None, "max"):
        return False
    level = _normalized(tier)
    if level is None or level in MAX_5X_TIERS or session_observed:
        return False
    return level in ULTRA_TIERS


def has_session_limit(subscription_type: str | None, tier: str | None, session_observed: bool = False) -> bool:
    """False only for Ultra. Unknown keeps the limit."""
    return not is_ultra(subscription_type, tier, session_observed)
