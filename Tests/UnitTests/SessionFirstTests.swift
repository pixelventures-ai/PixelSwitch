// 2.6, "Use accounts with a 5-hour limit first": the shared vectors in
// Tests/conformance/session-first-vectors.json (the Linux engine runs the same
// file, linux/tests/test_session_first.py), a run of refreshes that shows the
// rule never trades two accounts back and forth, the settings and the source
// pins that wire it into AppState. Uses the global `check(_:_:_:)` from main.swift.
import Foundation

@MainActor func runSessionFirstTests() {
    runSessionFirstVectorTests()
    runSessionFirstSequenceTests()
    runSessionFirstSettingsTests()
    runSessionFirstSourcePins()
    runPriorityMenuTests()
}

// MARK: - 2.7: a Priority number for every account

@MainActor private func runPriorityMenuTests() {
    typealias O = AccountOrder
    check(O.priorityMenuMaximum(accountCount: 3) == 9 && O.priorityMenuMaximum(accountCount: 9) == 9,
          "priority menu: nine accounts or fewer still get P1 to P9")
    check(O.priorityMenuMaximum(accountCount: 10) == 10 && O.priorityMenuMaximum(accountCount: 14) == 14,
          "priority menu: a tenth account and on get their own number (founder, 2026-12-10)")
    check(O.priorityMenuMaximum(accountCount: 4, current: 23) == 23 && O.priorityMenuMaximum(accountCount: 4, current: 120) == 9,
          "priority menu: an account's own number is always in the menu; one past 99 is not a number")
    check(O.priorityMenuMaximum(accountCount: 150) == 99, "priority menu: never past 99")
    guard let row = try? String(contentsOfFile: "PixelSwitch/Views/SettingsAccountRow.swift", encoding: .utf8),
          let tab = try? String(contentsOfFile: "PixelSwitch/Views/SettingsAccountsTab.swift", encoding: .utf8) else {
        check(false, "priority menu: the Settings row and tab are readable")
        return
    }
    check(row.contains("ForEach(1...AccountOrder.priorityMenuMaximum(accountCount: accountCount, current: shownPriority)")
          && !row.contains("ForEach(1...9,") && tab.contains("accountCount: appState.accounts.count,"),
          "priority menu: Settings → Accounts offers one number per account")
}

// MARK: - The shared vectors

@MainActor private func runSessionFirstVectorTests() {
    let path = "Tests/conformance/session-first-vectors.json"
    guard let data = FileManager.default.contents(atPath: path),
          let root = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any],
          let cases = root["cases"] as? [[String: Any]] else {
        check(false, "session first: the vectors file is found and parses", path)
        return
    }
    check((root["hysteresisDefault"] as? Double) == AutoSwitchEngine.hysteresis, "session first: the file's room is the engine's")
    var names = Set<String>()
    var agreed = 0
    for vector in cases {
        let name = vector["name"] as? String ?? "(unnamed)"
        var problems = sessionFirstProblems(vector)
        if !names.insert(name).inserted { problems.append("duplicate case name") }
        if problems.isEmpty { agreed += 1 }
        check(problems.isEmpty, "session first: \(name)", problems.joined(separator: "; "))
    }
    check(agreed == cases.count && cases.count >= 25, "session first: every case passes (\(agreed)/\(cases.count))")
}

/// What is wrong with the engine's plan for one case; empty when it agrees.
private func sessionFirstProblems(_ vector: [String: Any]) -> [String] {
    typealias N = ConformanceCase
    guard let nowText = vector["now"] as? String, let now = ISO8601DateFormatter().date(from: nowText),
          let settings = vector["settings"] as? [String: Any],
          let specs = vector["accounts"] as? [[String: Any]],
          let activeId = vector["active"] as? String,
          let sampled = vector["activeSampledThisCycle"] as? Bool,
          let strategyName = settings["strategy"] as? String, let strategy = AutoSwitchStrategy(rawValue: strategyName),
          let watchFable = settings["watchFable"] as? Bool,
          let expect = vector["expect"] as? [String: Any] else { return ["the case is malformed"] }

    var uuidById: [String: UUID] = [:]
    var idByUuid: [UUID: String] = [:]
    var usage: [UUID: UsageAPIResponse] = [:]
    var switchable: [UUID: Bool] = [:]
    var unusable: [UUID: Bool] = [:]
    var sessionLimit: [UUID: Bool] = [:]
    var stored: [Account] = []
    for (index, spec) in specs.enumerated() {
        guard let id = spec["id"] as? String, let canSwitch = spec["switchable"] as? Bool,
              let cannotUse = spec["unusable"] as? Bool, let hasLimit = spec["hasSessionLimit"] as? Bool else {
            return ["an account needs id, switchable, unusable and hasSessionLimit"]
        }
        let uuid = UUID(uuidString: String(format: "00000000-0000-0000-0000-%012d", index + 1))!
        uuidById[id] = uuid
        idByUuid[uuid] = id
        stored.append(Account(id: uuid, email: "\(id)@example.com", displayName: id,
                              switchThreshold: N.number(spec["switchThreshold"]),
                              sessionThreshold: N.number(spec["sessionThreshold"]),
                              weeklyThreshold: N.number(spec["weeklyThreshold"]),
                              priority: N.number(spec["priority"]).map { Int($0) }))
        if let reading = N.usage(from: spec["usage"] as? [String: Any]) { usage[uuid] = reading }
        switchable[uuid] = canSwitch
        unusable[uuid] = cannotUse
        sessionLimit[uuid] = hasLimit
    }
    let sorted = AccountOrder.sortedByPriority(stored, lastSet: { _ in nil })
    let raw = settings["defaults"] as? [String: Any] ?? [:]
    let defaults = AutoSwitchSettings.windowDefaults(base: N.number(raw["base"]), session: N.number(raw["session"]),
                                                     weekly: N.number(raw["weekly"]))
    var rules: [UUID: AutoSwitchEngine.WindowRule] = [:]
    for account in sorted { rules[account.id] = AutoSwitchSettings.rule(for: account, defaults: defaults) }
    guard let activeUuid = uuidById[activeId], let active = sorted.first(where: { $0.id == activeUuid }) else {
        return ["the active account is not on the list"]
    }
    let first = (settings["sessionFirst"] as? [String: Any]).flatMap { N.number($0["maxSessionUse"]) }
        .map { AutoSwitchEngine.SessionFirst(maxSessionUse: $0) }
    let plan = AutoSwitchEngine.planWindowed(
        active: active, candidates: sorted.filter { $0.id != activeUuid }, usageByAccount: usage,
        isSwitchable: { switchable[$0.id] ?? false }, isUnusable: { unusable[$0.id] ?? false },
        activeSampledThisCycle: sampled, rule: { rules[$0.id] ?? .manualOnlyRule }, defaults: defaults,
        hysteresisPct: AutoSwitchEngine.hysteresis, watchFable: watchFable, strategy: strategy,
        hasSessionLimit: { sessionLimit[$0.id] ?? true }, sessionFirst: first, asOf: now)

    var problems: [String] = []
    let want = expect["plan"]
    if want is NSNull {
        if let plan { problems.append("should stay put, got \(plan.trigger.rawValue) \(plan.targets.compactMap { idByUuid[$0.id] })") }
    } else if let want = want as? [String: Any] {
        guard let plan else { return ["expected \(want["trigger"] ?? "?") but the engine stays put"] }
        if (want["limit"] as? String) != plan.limit.rawValue { problems.append("limit \(plan.limit.rawValue)") }
        if (want["trigger"] as? String) != plan.trigger.rawValue { problems.append("trigger \(plan.trigger.rawValue)") }
        if (want["relaxed"] as? Bool) != plan.relaxed { problems.append("relaxed \(plan.relaxed)") }
        if (want["window"] as? String) != plan.window?.rawValue { problems.append("window \(plan.window?.rawValue ?? "none")") }
        let targets = plan.targets.compactMap { idByUuid[$0.id] }
        if (want["targets"] as? [String]) != targets { problems.append("targets \(targets) expected \(want["targets"] ?? "?")") }
    } else {
        problems.append("expect.plan must be null or an object")
    }
    return problems
}

// MARK: - A day of refreshes

@MainActor private func runSessionFirstSequenceTests() {
    let now = ISO8601DateFormatter().date(from: "2026-12-10T12:00:00Z")!
    func usage(_ session: Double?, _ weekly: Double, sessionResets: String = "2026-12-10T14:00:00Z") -> UsageAPIResponse? {
        var spec: [String: Any] = ["seven_day": ["utilization": weekly, "resets_at": "2026-12-15T00:00:00Z"]]
        if let session { spec["five_hour"] = ["utilization": session, "resets_at": sessionResets] }
        return ConformanceCase.usage(from: spec)
    }
    let ultra = Account(id: UUID(), email: "u@example.com", displayName: "U")
    let pro1 = Account(id: UUID(), email: "p1@example.com", displayName: "P1")
    let pro2 = Account(id: UUID(), email: "p2@example.com", displayName: "P2")
    let all = [ultra, pro1, pro2]
    let defaults = AutoSwitchEngine.WindowPair(both: 90)
    let rule = AutoSwitchEngine.WindowRule.both(90)
    func plan(_ active: Account, _ readings: [UUID: UsageAPIResponse?],
              first: AutoSwitchEngine.SessionFirst? = AutoSwitchEngine.SessionFirst(maxSessionUse: 50)) -> AutoSwitchEngine.WindowedPlan? {
        AutoSwitchEngine.planWindowed(
            active: active, candidates: all.filter { $0.id != active.id }, usageByAccount: readings.compactMapValues { $0 },
            isSwitchable: { _ in true }, activeSampledThisCycle: true, rule: { _ in rule }, defaults: defaults,
            hysteresisPct: AutoSwitchEngine.hysteresis, hasSessionLimit: { $0.id != ultra.id }, sessionFirst: first, asOf: now)
    }
    func names(_ plan: AutoSwitchEngine.WindowedPlan?) -> String {
        guard let plan else { return "stay" }
        return "\(plan.trigger.rawValue): " + plan.targets.map(\.displayName).joined(separator: ",")
    }

    var readings: [UUID: UsageAPIResponse?] = [ultra.id: usage(nil, 20), pro1.id: usage(95, 30), pro2.id: usage(92, 30)]
    check(names(plan(ultra, readings)) == "stay", "session first: both Pro accounts used up, the Ultra account stays")
    readings[pro1.id] = usage(95, 30, sessionResets: "2026-12-10T11:59:00Z")
    check(names(plan(ultra, readings)) == "sessionFirst: P1", "session first: P1's 5-hour window reset, so it takes you", names(plan(ultra, readings)))
    readings[pro1.id] = usage(40, 35)
    check(names(plan(pro1, readings)) == "stay", "session first: on P1 under its limit nothing moves")
    readings[pro1.id] = usage(91, 40)
    readings[pro2.id] = usage(70, 30)
    check(names(plan(pro1, readings)) == "threshold: U,P2", "session first: P1 full, P2 past 50%: the Ultra account first, P2 last",
          names(plan(pro1, readings)))
    check(names(plan(ultra, readings)) == "stay", "session first: back on the Ultra account nothing trades back")
    readings[pro2.id] = usage(nil, 30)
    check(names(plan(ultra, readings)) == "sessionFirst: P2", "session first: P2's window resets, so it takes you")
    check(names(plan(ultra, [ultra.id: usage(nil, 20), pro1.id: usage(0, 30), pro2.id: usage(0, 30)], first: nil)) == "stay",
          "session first: with the setting off nothing changes")

    // Whatever the highest use, the account it moves you to is under its own threshold.
    for most in [0.0, 50, 88, 89, 100] {
        let some: [UUID: UsageAPIResponse?] = [ultra.id: usage(nil, 20), pro1.id: usage(most, 30), pro2.id: usage(99, 30)]
        guard let chosen = plan(ultra, some, first: AutoSwitchEngine.SessionFirst(maxSessionUse: most))?.targets.first else { continue }
        let fired = AutoSwitchEngine.firedWindow(some[chosen.id] ?? nil, leaveAt: defaults, asOf: now)
        check(fired == nil, "session first: at a highest use of \(Int(most)) the chosen account is not left at the next refresh")
    }

    typealias E = AutoSwitchEngine
    let first = E.SessionFirst(maxSessionUse: 50)
    check(E.sessionFirstGroup(trigger: .threshold, sessionFirst: nil, hasSessionLimit: false, sessionUse: 99) == 0
          && E.sessionFirstGroup(trigger: .threshold, sessionFirst: first, hasSessionLimit: true, sessionUse: nil) == 0
          && E.sessionFirstGroup(trigger: .threshold, sessionFirst: first, hasSessionLimit: true, sessionUse: 50) == 0
          && E.sessionFirstGroup(trigger: .threshold, sessionFirst: first, hasSessionLimit: false, sessionUse: nil) == 1
          && E.sessionFirstGroup(trigger: .threshold, sessionFirst: first, hasSessionLimit: true, sessionUse: 51) == 2
          && E.sessionFirstGroup(trigger: .drainEarly, sessionFirst: first, hasSessionLimit: false, sessionUse: nil) == 0,
          "session first: the groups (Pro under the number, Ultra, Pro over it; nothing for early drain or with the setting off)")
}

// MARK: - The settings

@MainActor private func runSessionFirstSettingsTests() {
    let suite = "ai.pixelventures.pixelswitch.tests.sessionfirst.\(UUID().uuidString)"
    guard let defaults = UserDefaults(suiteName: suite) else { check(false, "session first: a throwaway defaults suite"); return }
    defer { defaults.removePersistentDomain(forName: suite) }
    check(AutoSwitchSettings.sessionFirstKey == "autoSwitchSessionFirst"
          && AutoSwitchSettings.sessionFirstMaxUseKey == "autoSwitchSessionFirstMaxUse",
          "session first: the stored keys are the ones Linux's settings.json uses")
    check(!AutoSwitchSettings.sessionFirstOn(in: defaults) && AutoSwitchSettings.sessionFirst(in: defaults) == nil
          && AutoSwitchSettings.sessionFirstMaxUse(in: defaults) == 50, "session first: off by default, 50% when unset")
    defaults.set(true, forKey: AutoSwitchSettings.sessionFirstKey)
    defaults.set(70.0, forKey: AutoSwitchSettings.sessionFirstMaxUseKey)
    check(AutoSwitchSettings.sessionFirst(in: defaults) == AutoSwitchEngine.SessionFirst(maxSessionUse: 70), "session first: on at 70%")
    defaults.set(250.0, forKey: AutoSwitchSettings.sessionFirstMaxUseKey)
    check(AutoSwitchSettings.sessionFirstMaxUse(in: defaults) == 100, "session first: a stored number above 100 reads as 100")
    defaults.set(-3.0, forKey: AutoSwitchSettings.sessionFirstMaxUseKey)
    check(AutoSwitchSettings.sessionFirstMaxUse(in: defaults) == 0, "session first: a stored number below 0 reads as 0")

    let maxUse = SettingKey.autoSwitchSessionFirstMaxUse
    check((try? maxUse.normalize(.string("70"))) == .number(70) && (try? maxUse.normalize(.number(69.5))) == .number(70)
          && (try? maxUse.normalize(.number(0))) == .number(0)
          && (try? maxUse.normalize(.number(101))) == nil && (try? maxUse.normalize(.number(-1))) == nil,
          "session first: autoSwitch.sessionFirstMaxUse takes whole numbers from 0 to 100")
    check((try? SettingKey.autoSwitchSessionFirst.normalize(.string("on"))) == .bool(true),
          "session first: autoSwitch.sessionFirst is a true or false setting")
    let names = SettingKey.allCases.map(\.rawValue)
    if let at = names.firstIndex(of: "autoSwitch.drainWithinHours") {
        check(Array(names[(at + 1)...(at + 2)]) == ["autoSwitch.sessionFirst", "autoSwitch.sessionFirstMaxUse"],
              "session first: the two keys follow autoSwitch.drainWithinHours, as on Linux")
    } else {
        check(false, "session first: autoSwitch.drainWithinHours is a key")
    }
}

// MARK: - Wired into AppState (pinned by source text: AppState is not in the harness)

@MainActor private func runSessionFirstSourcePins() {
    guard let app = try? String(contentsOfFile: "PixelSwitch/AppState.swift", encoding: .utf8),
          let view = try? String(contentsOfFile: "PixelSwitch/Views/SettingsView.swift", encoding: .utf8) else {
        check(false, "session first: AppState.swift and SettingsView.swift are readable")
        return
    }
    check(app.contains("let sessionFirst = AutoSwitchSettings.sessionFirst()")
          && app.contains("hasSessionLimit: { [unowned self] in self.hasSessionLimit($0) },\n            sessionFirst: sessionFirst")
          && app.contains("sessionFirst: sessionFirst, candidateHasSessionLimit: hasSessionLimit(target)"),
          "session first: AppState plans with the setting and verifies the chosen account by the same rule")
    check(view.contains("Toggle(\"Use accounts with a 5-hour limit first\", isOn: $autoSwitchSessionFirst)")
          && view.contains("@AppStorage(AutoSwitchSettings.sessionFirstKey)")
          && view.contains("@AppStorage(AutoSwitchSettings.sessionFirstMaxUseKey)")
          && view.contains("Slider(value: $autoSwitchSessionFirstMaxUse, in: AutoSwitchSettings.sessionFirstMaxUseRange, step: 1)")
          && !view.contains("Stepper(value: $autoSwitchSessionFirstMaxUse"),
          "session first: Settings → General has the switch and its number on a slider, like the Session and Weekly defaults (2.7)")
}
