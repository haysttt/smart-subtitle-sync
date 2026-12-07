import AppKit
import Foundation

/// One-click updates from the GitHub releases.
/// Checks the latest release, downloads its .dmg, replaces the app and relaunches it.
@MainActor
final class Updater: ObservableObject {
    enum State: Equatable {
        case idle, checking, upToDate, available(String), downloading, installing, failed
    }

    static let repo = "haysttt/smart-subtitle-sync"
    @Published var state: State = .idle
    private var dmgURL: URL?
    private var timer: Timer?
    private var lastCheck = Date.distantPast

    var current: String {
        Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "0"
    }

    init() {
        Task { await check(quiet: true) }
        // Check again every hour while the app stays open.
        timer = Timer.scheduledTimer(withTimeInterval: 3600, repeats: true) { [weak self] _ in
            Task { @MainActor in await self?.check(quiet: true) }
        }
    }

    /// Called each time the menu opens: checks again if the last check is over 5 minutes old.
    func checkIfStale() async {
        if Date().timeIntervalSince(lastCheck) > 300 { await check(quiet: true) }
    }

    func check(quiet: Bool = false) async {
        if case .downloading = state { return }
        if case .installing = state { return }
        lastCheck = Date()
        if !quiet { state = .checking }
        do {
            var req = URLRequest(url: URL(string: "https://api.github.com/repos/\(Self.repo)/releases/latest")!)
            req.setValue("application/vnd.github+json", forHTTPHeaderField: "Accept")
            req.timeoutInterval = 15
            let (data, _) = try await URLSession.shared.data(for: req)
            guard let json = try JSONSerialization.jsonObject(with: data) as? [String: Any],
                  let tag = json["tag_name"] as? String,
                  let assets = json["assets"] as? [[String: Any]] else { throw URLError(.badServerResponse) }
            let latest = tag.hasPrefix("v") ? String(tag.dropFirst()) : tag
            let dmg = assets.compactMap { $0["browser_download_url"] as? String }
                .first { $0.hasSuffix("-macOS.dmg") }
            if Self.isNewer(latest, than: current), let dmg, let url = URL(string: dmg) {
                dmgURL = url
                state = .available(latest)
            } else {
                state = quiet ? .idle : .upToDate
            }
        } catch {
            // A quiet check that fails (no network) keeps showing an update already found.
            if quiet, case .available = state { return }
            state = quiet ? .idle : .failed
        }
    }

    /// Downloads the new .dmg, then a small script waits for this app to quit,
    /// copies the new version over it and opens it again.
    func install() async {
        guard let dmgURL else { return }
        state = .downloading
        do {
            let (tmp, _) = try await URLSession.shared.download(from: dmgURL)
            let dmg = FileManager.default.temporaryDirectory.appendingPathComponent("SmartSubtitleSync-update.dmg")
            try? FileManager.default.removeItem(at: dmg)
            try FileManager.default.moveItem(at: tmp, to: dmg)
            state = .installing

            let appPath = Bundle.main.bundlePath
            let pid = ProcessInfo.processInfo.processIdentifier
            let script = """
            while kill -0 \(pid) 2>/dev/null; do sleep 0.3; done
            MNT=$(hdiutil attach -nobrowse -noautoopen "\(dmg.path)" | grep -o '/Volumes/.*' | head -1)
            SRC=$(ls -d "$MNT"/*.app | head -1)
            if [ -d "$SRC" ]; then
              rm -rf "\(appPath).old" && mv "\(appPath)" "\(appPath).old" \
                && ditto "$SRC" "\(appPath)" && rm -rf "\(appPath).old" \
                || { rm -rf "\(appPath)"; mv "\(appPath).old" "\(appPath)"; }
            fi
            hdiutil detach "$MNT" -quiet || hdiutil detach "$MNT" -force -quiet
            rm -f "\(dmg.path)"
            xattr -dr com.apple.quarantine "\(appPath)" 2>/dev/null
            open "\(appPath)"
            """
            let p = Process()
            p.executableURL = URL(fileURLWithPath: "/bin/sh")
            p.arguments = ["-c", script]
            p.standardOutput = FileHandle.nullDevice
            p.standardError = FileHandle.nullDevice
            try p.run()
            NSApp.terminate(nil)
        } catch {
            NSLog("Smart Sync: update failed: \(error)")
            state = .failed
        }
    }

    /// "0.12.10" > "0.12.9"
    static func isNewer(_ a: String, than b: String) -> Bool {
        let pa = a.split(separator: ".").map { Int($0) ?? 0 }
        let pb = b.split(separator: ".").map { Int($0) ?? 0 }
        for i in 0..<max(pa.count, pb.count) {
            let x = i < pa.count ? pa[i] : 0, y = i < pb.count ? pb[i] : 0
            if x != y { return x > y }
        }
        return false
    }
}
