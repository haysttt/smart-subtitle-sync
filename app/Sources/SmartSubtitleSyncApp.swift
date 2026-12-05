import AppKit
import SwiftUI

@MainActor
final class AppDelegate: NSObject, NSApplicationDelegate {
    let controller = EngineController()
    let updater = Updater()
    private var welcome: NSWindow?

    func applicationDidFinishLaunching(_ notification: Notification) {
        // Opened by hand (not at login), or first launch ever: show the welcome window,
        // otherwise a menu-bar app looks like it did nothing.
        let firstLaunch = !UserDefaults.standard.bool(forKey: "welcomeShown")
        if firstLaunch || !controller.launchAtLogin {
            showWelcome()
        }
    }

    /// Double-clicking the app while it is already running.
    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        showWelcome()
        return false
    }

    func applicationWillTerminate(_ notification: Notification) {
        controller.stopEngine()
    }

    func showWelcome() {
        if welcome == nil {
            let window = NSWindow(
                contentRect: NSRect(x: 0, y: 0, width: 440, height: 420),
                styleMask: [.titled, .closable, .fullSizeContentView],
                backing: .buffered, defer: false)
            window.titlebarAppearsTransparent = true
            window.titleVisibility = .hidden
            window.isReleasedWhenClosed = false
            window.contentView = NSHostingView(rootView:
                WelcomeView(close: { [weak window] in window?.close() })
                    .environmentObject(controller))
            window.center()
            welcome = window
        }
        UserDefaults.standard.set(true, forKey: "welcomeShown")
        NSApp.activate(ignoringOtherApps: true)
        welcome?.makeKeyAndOrderFront(nil)
    }
}

@main
struct SmartSubtitleSyncApp: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) private var delegate

    var body: some Scene {
        MenuBarExtra {
            MenuView()
                .environmentObject(delegate.controller)
                .environmentObject(delegate.updater)
        } label: {
            MenuBarIcon(controller: delegate.controller)
        }
        .menuBarExtraStyle(.window)
    }
}

struct MenuBarIcon: View {
    @ObservedObject var controller: EngineController

    var body: some View {
        Image(systemName: controller.engineRunning ? "captions.bubble.fill" : "captions.bubble")
    }
}
