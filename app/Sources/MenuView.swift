import AppKit
import SwiftUI

struct MenuView: View {
    @EnvironmentObject var c: EngineController
    @EnvironmentObject var updater: Updater
    @State private var showHistory = false
    @State private var showPreview = false
    @State private var showInstallHelp = false
    @AppStorage("uiLanguage") private var uiLanguage = ""

    private var lang: String { c.status?.languages.first ?? "fra" }

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            header
            updateBanner
            if !c.engineRunning {
                sleepingCard
            } else if let job = c.status?.current {
                jobCard(job)
            } else {
                waitingCard
            }
            settingsCard
            footer
        }
        .padding(16)
        .frame(width: 340)
        .onAppear { Task { await updater.checkIfStale() } }
    }

    // MARK: Header

    private var header: some View {
        HStack(spacing: 10) {
            Image(nsImage: NSApp.applicationIconImage)
                .resizable()
                .frame(width: 34, height: 34)
            VStack(alignment: .leading, spacing: 1) {
                Text("Smart Sync").font(.headline)
                Text(headerSubtitle).font(.caption).foregroundStyle(.secondary)
            }
            Spacer()
            Circle()
                .fill(c.engineRunning ? Color.green : Color.secondary.opacity(0.4))
                .frame(width: 9, height: 9)
                .help(c.engineRunning ? L("Smart Sync is active") : L("Smart Sync is idle"))
        }
    }

    private var headerSubtitle: String {
        if !c.engineRunning { return c.stremioRunning ? L("Starting…") : L("Idle · Stremio closed") }
        if c.status?.streaming_server == false { return L("Active · Stremio's server unreachable") }
        return L("Active · Stremio open")
    }

    // MARK: Update

    @ViewBuilder
    private var updateBanner: some View {
        switch updater.state {
        case .available(let version):
            Card {
                HStack {
                    Label(L("New version available") + " · v" + version, systemImage: "arrow.down.circle.fill")
                        .font(.callout.weight(.medium))
                        .foregroundStyle(Color.accentColor)
                    Spacer()
                    Button(L("Update")) { Task { await updater.install() } }
                        .buttonStyle(.borderedProminent)
                        .controlSize(.small)
                }
            }
        case .downloading, .installing:
            Card {
                HStack(spacing: 8) {
                    ProgressView().controlSize(.small)
                    Text(updater.state == .downloading ? L("Downloading the update…") : L("Installing, Smart Sync will reopen…"))
                        .font(.callout)
                }
            }
        default:
            EmptyView()
        }
    }

    private var updateStatus: String {
        switch updater.state {
        case .checking: return L("Checking…")
        case .upToDate: return L("Up to date")
        case .failed: return L("Update check failed")
        default: return ""
        }
    }

    // MARK: States

    private var sleepingCard: some View {
        Card {
            Text(L("Open Stremio: Smart Sync starts by itself and stops when you quit it."))
                .font(.callout).foregroundStyle(.secondary)
            Button(L("Open Stremio")) { c.openStremio() }
                .buttonStyle(.borderedProminent)
        }
    }

    private var waitingCard: some View {
        Card {
            Label(L("Start an episode in Stremio"), systemImage: "play.circle")
                .font(.callout.weight(.medium))
            Text(L("Then pick the “Smart Sync” track in the subtitles."))
                .font(.caption).foregroundStyle(.secondary)
            Divider()
            Button {
                c.copyAddonURL()
                showInstallHelp = true
            } label: {
                Label(L("First time? Install the add-on"), systemImage: "plus.circle")
            }
            .buttonStyle(.link)
            if showInstallHelp {
                Text(L("Link copied.") + " " + L("In Stremio: Add-ons › Add add-on › paste the link (⌘V) › Install."))
                    .font(.caption).foregroundStyle(.secondary)
                    .fixedSize(horizontal: false, vertical: true)
            }
        }
    }

    private func jobCard(_ job: CurrentJob) -> some View {
        let track = job.tracks[lang] ?? job.tracks.values.first
        return Card {
            Text(cleanTitle(job.title))
                .font(.callout.weight(.semibold))
                .lineLimit(2)

            if !job.done {
                HStack(spacing: 8) {
                    ProgressView().controlSize(.small)
                    Text(job.status.capitalizedFirst).font(.caption).foregroundStyle(.secondary)
                }
            } else if let t = track {
                resultRow(t)
            } else {
                Label(job.status.capitalizedFirst, systemImage: "exclamationmark.triangle")
                    .font(.caption).foregroundStyle(.orange)
            }

            if let t = track, job.done {
                Divider()
                offsetRow(t)
                if !t.preview.isEmpty {
                    DisclosureGroup(L("Preview"), isExpanded: $showPreview) {
                        VStack(alignment: .leading, spacing: 4) {
                            ForEach(t.preview) { line in
                                HStack(alignment: .firstTextBaseline, spacing: 6) {
                                    Text("\(clock(line.before)) → \(clock(line.after))")
                                        .font(.caption.monospacedDigit()).foregroundStyle(.secondary)
                                    Text(line.text).font(.caption).lineLimit(1)
                                }
                            }
                        }
                        .padding(.top, 4)
                    }
                    .font(.caption)
                }
                Button {
                    Task { await c.resync() }
                } label: {
                    Label(L("Re-sync"), systemImage: "arrow.triangle.2.circlepath")
                }
                .buttonStyle(.bordered)
                .controlSize(.small)
            }
        }
    }

    private func resultRow(_ t: Track) -> some View {
        let (title, icon, color): (String, String, Color) = {
            switch t.kind {
            case "synced": return (L("Already in sync"), "checkmark.seal.fill", .green)
            case "A": return (L("Offset fixed"), "checkmark.circle.fill", .green)
            case "B": return (L("Frame rate fixed"), "checkmark.circle.fill", .green)
            case "C" where t.fixed == true: return (L("Different release fixed"), "checkmark.circle.fill", .green)
            default: return (L("Not re-timed"), "exclamationmark.triangle.fill", .orange)
            }
        }()
        return VStack(alignment: .leading, spacing: 4) {
            Label(title, systemImage: icon).foregroundStyle(color).font(.callout.weight(.medium))
            Text(t.label).font(.caption).foregroundStyle(.secondary)
            if t.kind != nil {
                ProgressView(value: t.confidence) {
                    Text("\(L("Confidence")) \(Int(t.confidence * 100)) %").font(.caption2).foregroundStyle(.secondary)
                }
                .tint(color)
            }
        }
    }

    private func offsetRow(_ t: Track) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack {
                Text(L("Fine-tune")).font(.caption)
                Spacer()
                Button { Task { await c.setOffset(t.manual_ms - 100, lang: lang) } } label: {
                    Image(systemName: "minus")
                }
                Text(t.manual_ms == 0 ? "0 ms" : String(format: "%+ld ms", t.manual_ms))
                    .font(.caption.monospacedDigit())
                    .frame(width: 64)
                Button { Task { await c.setOffset(t.manual_ms + 100, lang: lang) } } label: {
                    Image(systemName: "plus")
                }
                if t.manual_ms != 0 {
                    Button { Task { await c.setOffset(0, lang: lang) } } label: {
                        Image(systemName: "arrow.uturn.backward")
                    }
                    .help(L("Reset"))
                }
            }
            .buttonStyle(.borderless)
            if t.manual_ms != 0 {
                Text(L("Re-select the Smart Sync track in Stremio to apply."))
                    .font(.caption2).foregroundStyle(.secondary)
            }
        }
    }

    // MARK: Settings

    private var settingsCard: some View {
        Card {
            Picker(L("Subtitles"), selection: Binding(
                get: { lang },
                set: { code in Task { await c.setLanguage(code) } }
            )) {
                ForEach(EngineController.languages, id: \.code) { Text($0.name).tag($0.code) }
            }
            .disabled(!c.engineRunning)
            Toggle(L("Hide sound descriptions"), isOn: Binding(
                get: { c.status?.remove_sdh ?? true },
                set: { on in Task { await c.setRemoveSDH(on) } }
            ))
            .disabled(!c.engineRunning)
            .help(L("Removes [dog barking], ♪ music ♪ and speaker names from hearing-impaired subtitles. Applies from the next episode."))
            Picker(L("Interface"), selection: Binding(
                get: { uiLanguage },
                set: { code in
                    uiLanguage = code
                    Task { await c.setInterfaceLanguage() }
                }
            )) {
                Text(L("System")).tag("")
                ForEach(L10n.names, id: \.code) { Text($0.name).tag($0.code) }
            }
            Toggle(L("Start Smart Sync when my Mac starts"), isOn: Binding(
                get: { c.launchAtLogin },
                set: { c.toggleLaunchAtLogin($0) }
            ))
            .help(L("It then waits in the background and turns on by itself whenever you open Stremio."))
            Toggle(L("Only active while Stremio is open"), isOn: $c.onlyWithStremio)
            DisclosureGroup(L("History"), isExpanded: $showHistory) {
                if c.history.isEmpty {
                    Text(L("No corrections yet.")).font(.caption).foregroundStyle(.secondary)
                } else {
                    VStack(alignment: .leading, spacing: 5) {
                        ForEach(c.history.prefix(8)) { item in
                            HStack {
                                Text(cleanTitle(item.file ?? item.media)).font(.caption).lineLimit(1)
                                Spacer()
                                Text(historyLabel(item)).font(.caption.monospacedDigit()).foregroundStyle(.secondary)
                            }
                        }
                    }
                    .padding(.top, 4)
                }
            }
            .onChange(of: showHistory) { open in
                if open { Task { await c.loadHistory() } }
            }
        }
        .toggleStyle(.switch)
        .controlSize(.small)
        .font(.callout)
    }

    private var footer: some View {
        HStack {
            Button(L("Add-on address")) { c.copyAddonURL() }
                .help(EngineController.manifestURL)
            Button(L("Log")) { c.openLogFolder() }
            Button(updateStatus.isEmpty ? L("Check for updates") : updateStatus) {
                Task { await updater.check() }
            }
            Spacer()
            Text("v\(Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "")")
                .foregroundStyle(.tertiary)
            Button(L("Quit")) { NSApp.terminate(nil) }
        }
        .buttonStyle(.borderless)
        .font(.caption)
    }

    // MARK: Helpers

    private func cleanTitle(_ s: String) -> String {
        var t = s
        for ext in [".mkv", ".mp4", ".avi", ".m4v", ".mov", ".webm", ".ts"] where t.lowercased().hasSuffix(ext) {
            t = String(t.dropLast(ext.count))
        }
        return t
    }

    private func clock(_ ms: Int) -> String {
        let s = max(ms, 0) / 1000
        return s >= 3600
            ? String(format: "%ld:%02ld:%02ld", s / 3600, s / 60 % 60, s % 60)
            : String(format: "%02ld:%02ld", s / 60, s % 60)
    }

    private func historyLabel(_ i: HistoryItem) -> String {
        switch i.kind {
        case "synced": return L("already in sync")
        case "B": return String(format: "%+.1f s · ", i.offset_s) + L("frame rate")
        case "C": return L("different release")
        default: return String(format: "%+.1f s", i.offset_s)
        }
    }
}

/// Frosted-glass card, macOS style.
struct Card<Content: View>: View {
    @ViewBuilder var content: Content

    var body: some View {
        VStack(alignment: .leading, spacing: 8) { content }
            .padding(12)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 14, style: .continuous))
            .overlay(
                RoundedRectangle(cornerRadius: 14, style: .continuous)
                    .strokeBorder(.white.opacity(0.12))
            )
    }
}

extension String {
    var capitalizedFirst: String { prefix(1).uppercased() + dropFirst() }
}
