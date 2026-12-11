"""2.6, "Use accounts with a 5-hour limit first": the shared vectors in
Tests/conformance/session-first-vectors.json (the Mac runs the same file), a run of refreshes
that shows the rule never trades two accounts back and forth, and how an account's plan is read.
"""
from __future__ import annotations

import json
import os
import unittest

from pixelswitch import account_plan, engine
from pixelswitch.accounts import Account, sorted_by_priority
from pixelswitch.usage_model import UsageResponse, parse_iso8601

from .lb_support import Rig
from .mock_api import usage_body
from .test_conformance import build_usage
from .test_cycle import setting

VECTORS = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "Tests", "conformance", "session-first-vectors.json"))


def _account(raw: dict) -> Account:
    return Account(id=raw["id"], email=f"{raw['id'].lower()}@x.com", display_name=raw["id"],
                   switch_threshold=raw.get("switchThreshold"), session_threshold=raw.get("sessionThreshold"),
                   weekly_threshold=raw.get("weeklyThreshold"), priority=raw.get("priority"))


def run_vector(case: dict):
    """Plans one case the way the coordinator does, and returns the plan."""
    settings = case["settings"]
    now = parse_iso8601(case["now"])
    raws = case["accounts"]
    ordered = sorted_by_priority([_account(raw) for raw in raws])
    by_id = {raw["id"]: raw for raw in raws}
    usage = {raw["id"]: build_usage(raw["usage"]) for raw in raws if raw.get("usage") is not None}
    raw_defaults = settings.get("defaults") or {}
    defaults = engine.resolve_defaults(raw_defaults.get("base"), raw_defaults.get("session"), raw_defaults.get("weekly"))
    rules = {a.id: engine.resolve_rule(a.switch_threshold, a.session_threshold, a.weekly_threshold, defaults)
             for a in ordered}
    first = settings["sessionFirst"]
    active = next(a for a in ordered if a.id == case["active"])
    return engine.plan(
        active=active,
        candidates=[a for a in ordered if a.id != active.id],
        usage_by_account=usage,
        is_switchable=lambda a: by_id[a.id]["switchable"],
        is_unusable=lambda a: by_id[a.id]["unusable"],
        active_sampled_this_cycle=case["activeSampledThisCycle"],
        rule_of=lambda a: rules[a.id],
        defaults=defaults,
        watch_fable=settings["watchFable"],
        strategy=settings["strategy"],
        now=now,
        has_session_limit=lambda a: by_id[a.id]["hasSessionLimit"],
        session_first=None if first is None else engine.SessionFirst(first["maxSessionUse"]),
    )


class SessionFirstVectorTests(unittest.TestCase):
    def test_every_case(self):
        with open(VECTORS, encoding="utf-8") as handle:
            data = json.load(handle)
        self.assertEqual(data["hysteresisDefault"], engine.HYSTERESIS)
        names = [case["name"] for case in data["cases"]]
        self.assertEqual(len(names), len(set(names)), "case names are unique")
        self.assertGreaterEqual(len(names), 25)
        for case in data["cases"]:
            with self.subTest(case["name"]):
                result = run_vector(case)
                want = case["expect"]["plan"]
                if want is None:
                    self.assertIsNone(result, None if result is None else
                                      f"{result.trigger.value} {[a.id for a in result.targets]}")
                    continue
                self.assertIsNotNone(result, "expected a switch, got to stay put")
                self.assertEqual(result.limit.value, want["limit"])
                self.assertEqual(result.trigger.value, want["trigger"])
                self.assertIs(result.relaxed, want["relaxed"])
                self.assertEqual(result.window, want.get("window"))
                self.assertEqual([a.id for a in result.targets], want["targets"])


def _usage(session: float | None, weekly: float, session_resets: str = "2026-12-10T14:00:00Z") -> UsageResponse:
    body: dict = {"seven_day": {"utilization": weekly, "resets_at": "2026-12-15T00:00:00Z"}}
    if session is not None:
        body["five_hour"] = {"utilization": session, "resets_at": session_resets}
    return UsageResponse.from_json(body)


class NoTradingBackAndForthTests(unittest.TestCase):
    """The founder's set-up: one Ultra account and two Pro accounts, the setting on at 50%."""

    def setUp(self):
        self.ultra = Account(id="U", email="u@x.com")
        self.pro1 = Account(id="P1", email="p1@x.com")
        self.pro2 = Account(id="P2", email="p2@x.com")
        self.accounts = [self.ultra, self.pro1, self.pro2]
        self.defaults = engine.resolve_defaults(90)
        self.rule = engine.resolve_rule(None, None, None, self.defaults)
        self.now = parse_iso8601("2026-12-10T12:00:00Z")

    def plan(self, active: Account, usage: dict, session_first=engine.SessionFirst(50)):
        return engine.plan(
            active=active, candidates=[a for a in self.accounts if a.id != active.id], usage_by_account=usage,
            is_switchable=lambda a: True, active_sampled_this_cycle=True, rule_of=lambda a: self.rule,
            defaults=self.defaults, now=self.now, has_session_limit=lambda a: a.id != "U", session_first=session_first)

    def test_a_day_of_refreshes(self):
        # Both Pro accounts used up their 5-hour limits: the Ultra account stays.
        usage = {"U": _usage(None, 20), "P1": _usage(95, 30), "P2": _usage(92, 30)}
        self.assertIsNone(self.plan(self.ultra, usage))
        # P1's 5-hour window resets (its old reading is now in the past): move to it.
        usage["P1"] = _usage(95, 30, session_resets="2026-12-10T11:59:00Z")
        plan = self.plan(self.ultra, usage)
        self.assertEqual((plan.trigger, [a.id for a in plan.targets]), (engine.Trigger.SESSION_FIRST, ["P1"]))
        # On P1, still under its limit: nothing moves, not even to the untouched Ultra account.
        usage["P1"] = _usage(40, 35)
        self.assertIsNone(self.plan(self.pro1, usage))
        # P1 reaches its 5-hour limit; P2 is still past 50%: the Ultra account takes you, P2 last.
        usage["P1"] = _usage(91, 40)
        usage["P2"] = _usage(70, 30)
        plan = self.plan(self.pro1, usage)
        self.assertEqual((plan.trigger, [a.id for a in plan.targets]), (engine.Trigger.THRESHOLD, ["U", "P2"]))
        # Back on the Ultra account, neither Pro account qualifies, so it stays (no trading back).
        self.assertIsNone(self.plan(self.ultra, usage))
        # P2 comes down under 50% once its window resets: move to it.
        usage["P2"] = _usage(None, 30)
        plan = self.plan(self.ultra, usage)
        self.assertEqual([a.id for a in plan.targets], ["P2"])

    def test_the_setting_off_changes_nothing(self):
        usage = {"U": _usage(None, 20), "P1": _usage(0, 30), "P2": _usage(0, 30)}
        self.assertIsNone(self.plan(self.ultra, usage, session_first=None))

    def test_the_session_first_target_is_never_left_at_once(self):
        """Whatever the highest use, the account it moves you to sits under its own threshold, so the
        next refresh's threshold rule cannot fire on it."""
        for most in (0, 50, 88, 89, 100):
            usage = {"U": _usage(None, 20), "P1": _usage(most, 30), "P2": _usage(99, 30)}
            plan = self.plan(self.ultra, usage, session_first=engine.SessionFirst(most))
            if plan is None:
                continue
            target = plan.targets[0]
            self.assertIsNone(engine.fired_window(usage[target.id], engine.leave_at(self.rule, self.defaults), self.now, True),
                              f"highest use {most}")


def ultra_body(weekly: float, now: float) -> dict:
    """A usage response for an Ultra login: no 5-hour window, as the API sends it."""
    body = usage_body(0, weekly, now=now)
    del body["five_hour"]
    return body


class InTheCycleTests(unittest.TestCase):
    """The coordinator end to end, against the mock API: the plan comes from each login's tier."""

    def build(self, pro_session: float = 0):
        rig = Rig(self)
        now = rig.clock.now
        ultra = rig.seed_account("ultra@example.invalid", active=True, usage=ultra_body(20, now))
        pro = rig.seed_account("pro@example.invalid", subscription="pro", usage=usage_body(pro_session, 30, now=now))
        busy = rig.seed_account("busy@example.invalid", subscription="pro", usage=usage_body(80, 30, now=now))
        app = rig.build()
        app.fetch_all_account_usage()
        app.fetch_all_account_usage()
        app.fetch_all_account_usage()
        setting(app, "autoSwitch.enabled", True)
        return rig, app, ultra, pro, busy

    def test_the_tier_in_each_login_decides_who_has_a_5_hour_limit(self):
        rig, app, ultra, pro, busy = self.build()
        self.assertFalse(app.has_session_limit(app.account_by_id(ultra.id)), "a 20x tier with no 5-hour reading: Ultra")
        self.assertTrue(app.has_session_limit(app.account_by_id(pro.id)), "Pro always has the limit")

    def test_off_the_ultra_account_stays(self):
        rig, app, ultra, pro, busy = self.build()
        app.refresh()
        self.assertEqual(app.active_account().id, ultra.id)
        self.assertEqual(rig.events_of("autoSwitched"), [])

    def test_on_it_moves_to_the_pro_account_with_room_and_says_why(self):
        rig, app, ultra, pro, busy = self.build()
        setting(app, "autoSwitch.sessionFirst", True)
        app.refresh()
        self.assertEqual(app.active_account().id, pro.id, "the Pro account at 0%, never the one at 80%")
        event = rig.events_of("autoSwitched")[-1]
        self.assertEqual((event["from"], event["to"], event["trigger"]), (ultra.id, pro.id, "sessionFirst"))
        self.assertIn("has no 5-hour limit, and an account with one has room", rig.log_text())

    def test_on_a_pro_account_over_the_highest_use_waits(self):
        rig, app, ultra, pro, busy = self.build(pro_session=60)
        setting(app, "autoSwitch.sessionFirst", True)
        app.refresh()
        self.assertEqual(app.active_account().id, ultra.id)
        setting(app, "autoSwitch.sessionFirstMaxUse", 70)
        app.last_auto_switch_at = None
        app.refresh()
        self.assertEqual(app.active_account().id, pro.id, "at a highest use of 70, the account at 60% is taken")


class GroupTests(unittest.TestCase):
    def test_groups(self):
        first = engine.SessionFirst(50)
        self.assertEqual(engine.session_first_group(engine.Trigger.THRESHOLD, None, False, 99), 0)
        self.assertEqual(engine.session_first_group(engine.Trigger.THRESHOLD, first, True, None), 0)
        self.assertEqual(engine.session_first_group(engine.Trigger.THRESHOLD, first, True, 50), 0)
        self.assertEqual(engine.session_first_group(engine.Trigger.THRESHOLD, first, False, None), 1)
        self.assertEqual(engine.session_first_group(engine.Trigger.THRESHOLD, first, True, 51), 2)
        self.assertEqual(engine.session_first_group(engine.Trigger.DRAIN_EARLY, first, False, None), 0)


class AccountPlanTests(unittest.TestCase):
    """The same answers as PixelSwitch/Models/AccountPlan.swift's ``resolve`` for these inputs."""

    def test_ultra(self):
        self.assertFalse(account_plan.has_session_limit("max", "default_claude_max_20x"))
        self.assertFalse(account_plan.has_session_limit(None, "max_20x"))
        self.assertFalse(account_plan.has_session_limit("MAX", " Max_20x "))

    def test_everything_else_keeps_the_limit(self):
        self.assertTrue(account_plan.has_session_limit("pro", "default_claude_max_20x"))
        self.assertTrue(account_plan.has_session_limit("max", "default_claude_max_5x"))
        self.assertTrue(account_plan.has_session_limit("max", None))
        self.assertTrue(account_plan.has_session_limit("max", "max_other"))
        self.assertTrue(account_plan.has_session_limit("team", "max_20x"))
        self.assertTrue(account_plan.has_session_limit(None, None))

    def test_a_real_5_hour_reading_wins_over_the_tier(self):
        self.assertTrue(account_plan.has_session_limit("max", "max_20x", session_observed=True))

    def test_the_tier_from_a_login(self):
        credential = json.dumps({"claudeAiOauth": {"accessToken": "sk-ant-oat01-X", "rateLimitTier": "default_claude_max_20x"}})
        self.assertEqual(account_plan.tier_from_login(credential, None), "default_claude_max_20x")
        self.assertEqual(account_plan.tier_from_login('{"claudeAiOauth":{}}', {"organizationRateLimitTier": "max_5x"}), "max_5x")
        self.assertEqual(account_plan.tier_from_login(None, {"planDisplayName": "Ultra"}), "max_20x")
        self.assertIsNone(account_plan.tier_from_login("not json", None))
        self.assertIsNone(account_plan.tier_from_login(None, {"planDisplayName": "Pro"}))
        # Nothing but the tier text ever comes back out of a login.
        self.assertNotIn("sk-ant", account_plan.tier_from_login(credential, None))


class PriorityMenuTests(unittest.TestCase):
    """2.7: the Priority menu offers a number for every account (``AccountOrder.priorityMenuMaximum``)."""

    def test_the_menu(self):
        from pixelswitch.gui import model
        self.assertEqual(model.priority_menu(3), tuple(range(1, 10)))
        self.assertEqual(model.priority_menu(10)[-1], 10)
        self.assertEqual(model.priority_menu(14)[-1], 14)
        self.assertEqual(model.priority_menu(4, 23)[-1], 23)
        self.assertEqual(model.priority_menu(4, 120)[-1], 9)
        self.assertEqual(model.priority_menu(4, True)[-1], 9)
        self.assertEqual(model.priority_menu(150)[-1], 99)


if __name__ == "__main__":
    unittest.main()
