import Foundation

/// Reads the two sign-in links out of what `claude auth login` produces.
///
/// Claude Code 2.1.280 printed, in order: `Opening browser to sign in…`, then
/// `If the browser didn't open, visit: <manual link>`, then the prompt
/// `Paste code here if prompted > ` with no newline. That manual link sends the
/// browser back to `https://platform.claude.com/oauth/code/callback`, where the
/// page shows a code to paste back.
///
/// Claude Code 2.1.337 (seen 2026-12-06) prints the link on the line AFTER
/// `visit:`, and compact: `https://claude.ai/oauth/authorize?<packed>`, with no
/// `redirect_uri` (the query is two characters packing the client and scopes,
/// then the code_challenge; claude.ai fills in the code-callback redirect). Its
/// `CLAUDE_CODE_FULL_SIGN_IN_LINK` setting brings back the full link, still on
/// its own line. Both shapes are read.
///
/// The automatic link, which Claude Code hands to `$BROWSER` in full, sends the
/// browser back to `http://localhost:<port>/callback`, served by the CLI itself.
/// The URL is formatted by a terminal-hyperlink helper, so OSC-8 wrapping and
/// colour codes are tolerated.
///
/// Pure: no state, no I/O. Never log what these functions return; log
/// `redacted(_:)` instead, because the query carries `state` and `code_challenge`.
enum SignInOutputParser {

    /// The manual (code-callback) link, from output that may still be arriving.
    /// Only a link already ended (by a newline, a space or a closed hyperlink) is
    /// taken, so a link split across two reads is never shown cut short. First
    /// the sign-in link after `visit:`, on that line or else the next line that
    /// has text: a full link whose `redirect_uri` is not localhost, or a compact
    /// one. Failing that, the first such link anywhere whose `redirect_uri` is a
    /// `/oauth/code/callback` URL, or that is compact.
    static func manualLink(in output: String) -> URL? {
        let visible = stripTerminalEscapes(output)
        // Only lines already ended by a newline; the last, unfinished one may still grow.
        let settled = visible.lastIndex(where: \.isNewline).map { visible[...$0] } ?? ""
        let lines = settled.split(whereSeparator: \.isNewline).map(String.init)
        for (index, line) in lines.enumerated() {
            guard let marker = line.range(of: "visit:", options: .caseInsensitive) else { continue }
            var nearby = httpsURLs(in: String(line[marker.upperBound...]))
            if nearby.isEmpty,
               let next = lines[(index + 1)...].first(where: { !$0.trimmingCharacters(in: .whitespaces).isEmpty }) {
                nearby = httpsURLs(in: next)
            }
            if let url = nearby.first(where: { isCompactSignInLink($0) || (redirectURI(of: $0) != nil && !redirectsToLocalhost($0)) }) {
                return url
            }
        }
        let candidates = hyperlinkTargets(in: output).compactMap(httpsURL) + httpsURLs(in: visible, endedOnly: true)
        return candidates.first(where: { redirectsToCodeCallback($0) || isCompactSignInLink($0) })
    }

    /// The automatic (localhost) link from the capture file the `$BROWSER`
    /// helper appends to: the first URL, in file order, whose `redirect_uri` is
    /// a localhost URL.
    static func automaticLink(inCaptureFile contents: String) -> URL? {
        let visible = stripTerminalEscapes(contents)
        for line in visible.split(whereSeparator: \.isNewline) {
            if let url = httpsURLs(in: String(line)).first(where: redirectsToLocalhost) {
                return url
            }
        }
        return nil
    }

    /// `text` without terminal escape sequences: OSC (ended by BEL or ESC \),
    /// CSI (parameters, then one final byte) and two-character escapes. A lone
    /// carriage return becomes a newline; other control characters are dropped.
    static func stripTerminalEscapes(_ text: String) -> String {
        let scalars = Array(text.unicodeScalars)
        var out = String.UnicodeScalarView()
        var i = 0
        while i < scalars.count {
            let c = scalars[i]
            if c == "\u{1B}" {
                guard i + 1 < scalars.count else { break }
                let next = scalars[i + 1]
                if next == "]" {
                    i += 2
                    while i < scalars.count {
                        if scalars[i] == "\u{07}" { i += 1; break }
                        if scalars[i] == "\u{1B}", i + 1 < scalars.count, scalars[i + 1] == "\\" { i += 2; break }
                        i += 1
                    }
                } else if next == "[" {
                    i += 2
                    while i < scalars.count, !(0x40...0x7E).contains(scalars[i].value) { i += 1 }
                    i += 1
                } else {
                    i += 2
                }
                continue
            }
            if c == "\r" {
                out.append("\n")
            } else if c == "\n" || c == "\t" || c.properties.generalCategory != .control {
                out.append(c)
            }
            i += 1
        }
        return String(out)
    }

    /// The targets of OSC-8 hyperlinks (`ESC ] 8 ; params ; URI ST`), in order.
    /// A sequence not yet closed (its target may be cut short) is left out.
    static func hyperlinkTargets(in text: String) -> [String] {
        let scalars = Array(text.unicodeScalars)
        var targets: [String] = []
        var i = 0
        while i + 1 < scalars.count {
            guard scalars[i] == "\u{1B}", scalars[i + 1] == "]" else { i += 1; continue }
            var j = i + 2
            var body = String.UnicodeScalarView()
            var closed = false
            while j < scalars.count {
                if scalars[j] == "\u{07}" { j += 1; closed = true; break }
                if scalars[j] == "\u{1B}", j + 1 < scalars.count, scalars[j + 1] == "\\" { j += 2; closed = true; break }
                body.append(scalars[j])
                j += 1
            }
            let parts = String(body).split(separator: ";", maxSplits: 2, omittingEmptySubsequences: false)
            if closed, parts.count == 3, parts[0] == "8", !parts[2].isEmpty {
                targets.append(String(parts[2]))
            }
            i = j
        }
        return targets
    }

    /// Every https URL in `text`, in order. A URL ends at whitespace, a control
    /// character or a quote or angle bracket; trailing punctuation is dropped.
    /// With `endedOnly`, a URL running to the very end of `text` is left out,
    /// because more of it may still be on its way.
    static func httpsURLs(in text: String, endedOnly: Bool = false) -> [URL] {
        var urls: [URL] = []
        var rest = Substring(text)
        while let start = rest.range(of: "https://", options: .caseInsensitive) {
            let tail = rest[start.lowerBound...]
            let end = tail.firstIndex { ch in
                ch.isWhitespace || ch.unicodeScalars.contains { $0.properties.generalCategory == .control } || "\"'<>`".contains(ch)
            } ?? tail.endIndex
            if endedOnly, end == tail.endIndex { break }
            var token = String(tail[..<end])
            while let last = token.last, ".,;:!?)]}".contains(last) { token.removeLast() }
            if let url = httpsURL(token) { urls.append(url) }
            rest = tail[end...]
        }
        return urls
    }

    /// Where the sign-in page sends the browser back to, percent-decoded.
    static func redirectURI(of url: URL) -> URL? {
        guard let value = URLComponents(url: url, resolvingAgainstBaseURL: false)?
            .queryItems?.first(where: { $0.name == "redirect_uri" })?.value else { return nil }
        return URL(string: value)
    }

    /// True when the link finishes through Claude Code's own listener on this Mac.
    static func redirectsToLocalhost(_ url: URL) -> Bool {
        guard let redirect = redirectURI(of: url), let scheme = redirect.scheme?.lowercased(),
              scheme == "http" || scheme == "https", let host = redirect.host?.lowercased() else { return false }
        return host == "localhost" || host == "127.0.0.1" || host == "::1" || host == "[::1]"
    }

    /// True when the link ends on the page that shows a code to paste back.
    static func redirectsToCodeCallback(_ url: URL) -> Bool {
        guard let redirect = redirectURI(of: url), redirect.scheme?.lowercased() == "https" else { return false }
        return redirect.path.hasSuffix("/oauth/code/callback")
    }

    /// True for the compact sign-in link Claude Code 2.1.337 prints for another
    /// device: an https `/oauth/authorize` address with a query but no
    /// `redirect_uri` (the page fills in the code-callback redirect itself).
    static func isCompactSignInLink(_ url: URL) -> Bool {
        guard url.scheme?.lowercased() == "https", url.host != nil, url.path.hasSuffix("/oauth/authorize"),
              let query = url.query, !query.isEmpty else { return false }
        let names = URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems?.map(\.name) ?? []
        return !names.contains("redirect_uri")
    }

    /// A form of `url` that is safe to log: scheme, host and path, and where it
    /// sends the browser back to. No query value (`state`, `code_challenge`,
    /// `code`) ever appears in it.
    static func redacted(_ url: URL) -> String {
        var text = "\(url.scheme ?? "?")://\(url.host ?? "?")\(url.path)"
        if let redirect = redirectURI(of: url) {
            let port = redirect.port.map { ":\($0)" } ?? ""
            text += " (returns to \(redirect.host ?? "?")\(port)\(redirect.path))"
        }
        return text
    }

    private static func httpsURL(_ string: String) -> URL? {
        guard let url = URL(string: string), url.scheme?.lowercased() == "https", url.host != nil else { return nil }
        return url
    }
}
