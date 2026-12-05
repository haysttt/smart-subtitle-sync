import AppKit
import SwiftUI

struct MenuView: View {
    @EnvironmentObject var c: EngineController
    @State private var showHistory = false
    @State private var showPreview = false
    @State private var showInstallHelp = false

    private var lang: String { c.status?.languages.first ?? "fra" }

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            header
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
    }

    // MARK: En-tête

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
                .help(c.engineRunning ? "Smart Sync est actif" : "Smart Sync est en veille")
        }
    }

    private var headerSubtitle: String {
        if !c.engineRunning { return c.stremioRunning ? "Démarrage…" : "En veille · Stremio fermé" }
        if c.status?.streaming_server == false { return "Actif · serveur de Stremio injoignable" }
        return "Actif · Stremio ouvert"
    }

    // MARK: États

    private var sleepingCard: some View {
        Card {
            Text("Ouvre Stremio : Smart Sync démarre tout seul et s'arrête quand tu le fermes.")
                .font(.callout).foregroundStyle(.secondary)
            Button("Ouvrir Stremio") { c.openStremio() }
                .buttonStyle(.borderedProminent)
        }
    }

    private var waitingCard: some View {
        Card {
            Label("Lance un épisode dans Stremio", systemImage: "play.circle")
                .font(.callout.weight(.medium))
            Text("Choisis ensuite la piste « Smart Sync » dans les sous-titres.")
                .font(.caption).foregroundStyle(.secondary)
            Divider()
            Button {
                c.copyAddonURL()
                showInstallHelp = true
            } label: {
                Label("Première fois ? Installer l'add-on", systemImage: "plus.circle")
            }
            .buttonStyle(.link)
            if showInstallHelp {
                Text("Adresse copiée. Dans Stremio : Extensions › barre de recherche › Cmd+V › Installer.")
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
                    DisclosureGroup("Aperçu", isExpanded: $showPreview) {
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
                    Label("Relancer la synchro", systemImage: "arrow.triangle.2.circlepath")
                }
                .buttonStyle(.bordered)
                .controlSize(.small)
            }
        }
    }

    private func resultRow(_ t: Track) -> some View {
        let (title, icon, color): (String, String, Color) = {
            switch t.kind {
            case "déjà calé": return ("Déjà synchronisé", "checkmark.seal.fill", .green)
            case "A": return ("Décalage corrigé", "checkmark.circle.fill", .green)
            case "B": return ("Cadence corrigée", "checkmark.circle.fill", .green)
            default: return ("Non recalé", "exclamationmark.triangle.fill", .orange)
            }
        }()
        return VStack(alignment: .leading, spacing: 4) {
            Label(title, systemImage: icon).foregroundStyle(color).font(.callout.weight(.medium))
            Text(t.label).font(.caption).foregroundStyle(.secondary)
            if t.kind != nil {
                ProgressView(value: t.confidence) {
                    Text("Confiance \(Int(t.confidence * 100)) %").font(.caption2).foregroundStyle(.secondary)
                }
                .tint(color)
            }
        }
    }

    private func offsetRow(_ t: Track) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack {
                Text("Réglage fin").font(.caption)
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
                    .help("Remettre à zéro")
                }
            }
            .buttonStyle(.borderless)
            if t.manual_ms != 0 {
                Text("Re-sélectionne la piste Smart Sync dans Stremio pour appliquer.")
                    .font(.caption2).foregroundStyle(.secondary)
            }
        }
    }

    // MARK: Réglages

    private var settingsCard: some View {
        Card {
            Picker("Langue", selection: Binding(
                get: { lang },
                set: { code in Task { await c.setLanguage(code) } }
            )) {
                ForEach(EngineController.languages, id: \.code) { Text($0.name).tag($0.code) }
            }
            .disabled(!c.engineRunning)
            Toggle("Ouvrir à la connexion", isOn: Binding(
                get: { c.launchAtLogin },
                set: { c.toggleLaunchAtLogin($0) }
            ))
            Toggle("Actif seulement quand Stremio est ouvert", isOn: $c.onlyWithStremio)
            DisclosureGroup("Historique", isExpanded: $showHistory) {
                if c.history.isEmpty {
                    Text("Aucune correction pour l'instant.").font(.caption).foregroundStyle(.secondary)
                } else {
                    VStack(alignment: .leading, spacing: 5) {
                        ForEach(c.history.prefix(8)) { item in
                            HStack {
                                Text(cleanTitle(item.fichier ?? item.media)).font(.caption).lineLimit(1)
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
            Button("Adresse de l'add-on") { c.copyAddonURL() }
                .help(EngineController.manifestURL)
            Button("Journal") { c.openLogFolder() }
            Spacer()
            Text("v\(Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "")")
                .foregroundStyle(.tertiary)
            Button("Quitter") { NSApp.terminate(nil) }
        }
        .buttonStyle(.borderless)
        .font(.caption)
    }

    // MARK: Utilitaires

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
        switch i.type {
        case "déjà calé": return "déjà calé"
        case "B": return String(format: "%+.1f s · cadence", i.decalage_s)
        default: return String(format: "%+.1f s", i.decalage_s)
        }
    }
}

/// Carte en verre dépoli, style macOS.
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
