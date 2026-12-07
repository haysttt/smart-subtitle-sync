import AppKit
import Foundation
import ServiceManagement

// MARK: - Data returned by the engine (local API http://127.0.0.1:47810/api/…)

struct PreviewLine: Decodable, Identifiable {
    let before: Int
    let after: Int
    let text: String
    var id: Int { before }
}

struct Track: Decodable {
    let label: String
    let manual_ms: Int
    let kind: String?
    let fixed: Bool?
    let offset: Double
    let ratio: String?
    let confidence: Double
    let preview: [PreviewLine]
}

struct CurrentJob: Decodable {
    let token: String
    let media: String
    let title: String
    let status: String
    let done: Bool
    let elapsed: Double
    let tracks: [String: Track]
}

struct EngineStatus: Decodable {
    let version: String
    let streaming_server: Bool
    let languages: [String]
    let remove_sdh: Bool?
    let current: CurrentJob?
}

struct HistoryItem: Decodable, Identifiable {
    let date: String
    let media: String
    let file: String?
    let language: String
    let kind: String
    let offset_s: Double
    let ratio: String
    let confidence: Double
    var id: String { date + media + language }
}

// MARK: - Controller: watches Stremio, starts / stops the engine, talks to its API

@MainActor
final class EngineController: ObservableObject {
    static let port = 47810
    static let manifestURL = "http://127.0.0.1:\(port)/manifest.json"
    static let languages: [(code: String, name: String)] = [
        ("eng", "English"), ("fra", "Français"), ("spa", "Español"), ("por", "Português"),
        ("pob", "Português (Brasil)"), ("deu", "Deutsch"), ("ita", "Italiano"), ("nld", "Nederlands"),
        ("pol", "Polski"), ("tur", "Türkçe"), ("rus", "Русский"), ("ara", "العربية"),
    ]

    @Published var stremioRunning = false
    @Published var engineRunning = false
    @Published var status: EngineStatus?
    @Published var history: [HistoryItem] = []
    @Published var launchAtLogin = SMAppService.mainApp.status == .enabled
    @Published var onlyWithStremio = UserDefaults.standard.object(forKey: "onlyWithStremio") as? Bool ?? true {
        didSet {
            UserDefaults.standard.set(onlyWithStremio, forKey: "onlyWithStremio")
            updateEngine()
        }
    }

    private var engine: Process?
    private var timer: Timer?
    private let api = URL(string: "http://127.0.0.1:\(port)/api/")!

    init() {
        removeLegacyLaunchAgent()
        let center = NSWorkspace.shared.notificationCenter
        center.addObserver(forName: NSWorkspace.didLaunchApplicationNotification, object: nil, queue: .main) { [weak self] _ in
            Task { @MainActor in self?.checkStremio() }
        }
        center.addObserver(forName: NSWorkspace.didTerminateApplicationNotification, object: nil, queue: .main) { [weak self] _ in
            Task { @MainActor in self?.checkStremio() }
        }
        checkStremio()
        timer = Timer.scheduledTimer(withTimeInterval: 2, repeats: true) { [weak self] _ in
            Task { @MainActor in await self?.refresh() }
        }
    }

    // MARK: Stremio and engine

    private func checkStremio() {
        stremioRunning = NSWorkspace.shared.runningApplications.contains { app in
            (app.localizedName ?? "").localizedCaseInsensitiveContains("stremio")
                || (app.bundleIdentifier ?? "").localizedCaseInsensitiveContains("stremio")
        }
        updateEngine()
    }

    private func updateEngine() {
        let shouldRun = stremioRunning || !onlyWithStremio
        if shouldRun && engine == nil { startEngine() }
        if !shouldRun && engine != nil { stopEngine() }
    }

    private func startEngine() {
        guard let resources = Bundle.main.resourceURL else { return }
        let python = resources.appendingPathComponent("python/bin/python3")
        let engineDir = resources.appendingPathComponent("engine")
        let binDir = resources.appendingPathComponent("bin")
        guard FileManager.default.fileExists(atPath: python.path) else {
            NSLog("Smart Sync: bundled Python not found (\(python.path))")
            return
        }
        freePort()
        let p = Process()
        p.executableURL = python
        p.arguments = ["-m", "smartsync", "serve"]
        p.currentDirectoryURL = engineDir
        var env = ProcessInfo.processInfo.environment
        env["PATH"] = "\(binDir.path):/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["SMARTSYNC_LANG"] = L10n.lang
        p.environment = env
        p.standardOutput = FileHandle.nullDevice
        p.standardError = FileHandle.nullDevice
        p.terminationHandler = { [weak self] _ in
            Task { @MainActor in
                self?.engine = nil
                self?.engineRunning = false
            }
        }
        do {
            try p.run()
            engine = p
            engineRunning = true
        } catch {
            NSLog("Smart Sync: could not start the engine: \(error)")
        }
    }

    func stopEngine() {
        engine?.terminate()
        engine = nil
        engineRunning = false
        status = nil
    }

    /// Frees the port if an older version (started by hand) still holds it.
    private func freePort() {
        run("/bin/sh", ["-c", "lsof -ti tcp:\(Self.port) | xargs kill 2>/dev/null"])
    }

    /// Removes the auto-start installed by early versions (.command scripts).
    private func removeLegacyLaunchAgent() {
        let label = "community.smartsubtitlesync"
        let plist = FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent("Library/LaunchAgents/\(label).plist")
        guard FileManager.default.fileExists(atPath: plist.path) else { return }
        run("/bin/launchctl", ["bootout", "gui/\(getuid())/\(label)"])
        try? FileManager.default.removeItem(at: plist)
    }

    @discardableResult
    private func run(_ tool: String, _ args: [String]) -> Int32 {
        let p = Process()
        p.executableURL = URL(fileURLWithPath: tool)
        p.arguments = args
        p.standardOutput = FileHandle.nullDevice
        p.standardError = FileHandle.nullDevice
        try? p.run()
        p.waitUntilExit()
        return p.terminationStatus
    }

    // MARK: Engine API

    func refresh() async {
        guard engineRunning else { return }
        if let data = try? await get("status"), let s = try? JSONDecoder().decode(EngineStatus.self, from: data) {
            status = s
        }
    }

    func loadHistory() async {
        if let data = try? await get("history"), let h = try? JSONDecoder().decode([HistoryItem].self, from: data) {
            history = h
        }
    }

    func setOffset(_ ms: Int, lang: String) async {
        guard let token = status?.current?.token else { return }
        _ = try? await post("offset", ["token": token, "lang": lang, "ms": ms])
        await refresh()
    }

    func resync() async {
        guard let token = status?.current?.token else { return }
        _ = try? await post("resync", ["token": token])
        await refresh()
    }

    func setLanguage(_ code: String) async {
        _ = try? await post("settings", ["languages": [code]])
        await refresh()
    }

    func setRemoveSDH(_ on: Bool) async {
        _ = try? await post("settings", ["remove_sdh": on])
        await refresh()
    }

    /// Tells the engine which language to use for the texts it produces (track labels, statuses).
    func setInterfaceLanguage() async {
        _ = try? await post("settings", ["ui_language": L10n.lang])
        await refresh()
    }

    func toggleLaunchAtLogin(_ on: Bool) {
        do {
            if on { try SMAppService.mainApp.register() } else { try SMAppService.mainApp.unregister() }
        } catch {
            NSLog("Smart Sync: launch at login: \(error)")
        }
        launchAtLogin = SMAppService.mainApp.status == .enabled
    }

    func copyAddonURL() {
        NSPasteboard.general.clearContents()
        NSPasteboard.general.setString(Self.manifestURL, forType: .string)
    }

    func openStremio() {
        if let url = NSWorkspace.shared.urlForApplication(withBundleIdentifier: "com.stremio.stremio")
            ?? NSWorkspace.shared.runningApplications.first(where: {
                ($0.localizedName ?? "").localizedCaseInsensitiveContains("stremio") })?.bundleURL {
            NSWorkspace.shared.openApplication(at: url, configuration: .init(), completionHandler: nil)
        } else {
            NSWorkspace.shared.open(URL(fileURLWithPath: "/Applications/Stremio.app"))
        }
    }

    func openLogFolder() {
        let dir = FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent("Library/Application Support/SmartSubtitleSync")
        NSWorkspace.shared.open(dir)
    }

    private func get(_ path: String) async throws -> Data {
        var req = URLRequest(url: api.appendingPathComponent(path))
        req.timeoutInterval = 2
        return try await URLSession.shared.data(for: req).0
    }

    private func post(_ path: String, _ body: [String: Any]) async throws -> Data {
        var req = URLRequest(url: api.appendingPathComponent(path))
        req.httpMethod = "POST"
        req.timeoutInterval = 3
        req.setValue("1", forHTTPHeaderField: "X-SmartSync")
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try JSONSerialization.data(withJSONObject: body)
        return try await URLSession.shared.data(for: req).0
    }
}
