import AppKit
import SwiftUI

/// Shown on first launch and whenever the app is opened again while running:
/// a menu-bar app has no window, so without this nothing seems to happen.
struct WelcomeView: View {
    @EnvironmentObject var c: EngineController
    var close: () -> Void
    @State private var copied = false

    var body: some View {
        VStack(spacing: 16) {
            Image(nsImage: NSApp.applicationIconImage)
                .resizable()
                .frame(width: 84, height: 84)
                .padding(.top, 8)
            Text(L("Smart Subtitle Sync is running")).font(.title2.weight(.semibold))
            Text(L("It lives in the menu bar, top right of the screen. If you can't see its icon, your menu bar may be full: on Macs with a notch, icons can hide behind it."))
                .font(.callout)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
                .fixedSize(horizontal: false, vertical: true)

            VStack(alignment: .leading, spacing: 10) {
                step("1", L("Install the add-on in Stremio (once)"))
                Button {
                    c.copyAddonURL()
                    c.openStremio()
                    copied = true
                } label: {
                    Label(L("Copy the link and open Stremio"), systemImage: "doc.on.doc")
                }
                .buttonStyle(.borderedProminent)
                .padding(.leading, 28)
                if copied {
                    Text(L("Link copied.") + " " + L("In Stremio: Add-ons › Add add-on › paste the link (⌘V) › Install."))
                        .font(.caption)
                        .foregroundStyle(.secondary)
                        .padding(.leading, 28)
                }
                step("2", L("Start an episode and pick the Smart Sync subtitles."))
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(14)
            .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 12, style: .continuous))

            VStack(alignment: .leading, spacing: 4) {
                Toggle(L("Start Smart Sync when my Mac starts"), isOn: Binding(
                    get: { c.launchAtLogin },
                    set: { c.toggleLaunchAtLogin($0) }
                ))
                .toggleStyle(.switch)
                .controlSize(.small)
                Text(L("It then waits in the background and turns on by itself whenever you open Stremio."))
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .fixedSize(horizontal: false, vertical: true)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            HStack {
                Spacer()
                Button(L("Done")) { close() }
                    .keyboardShortcut(.defaultAction)
            }
        }
        .padding(24)
        .frame(width: 440)
    }

    private func step(_ number: String, _ text: String) -> some View {
        HStack(alignment: .firstTextBaseline, spacing: 10) {
            Text(number)
                .font(.caption.weight(.bold))
                .frame(width: 18, height: 18)
                .background(Circle().fill(Color.accentColor.opacity(0.2)))
            Text(text).font(.callout)
        }
    }
}
