import AppKit
import SwiftUI

@MainActor
final class AppDelegate: NSObject, NSApplicationDelegate {
    let controller = EngineController()

    func applicationWillTerminate(_ notification: Notification) {
        controller.stopEngine()
    }
}

@main
struct SmartSubtitleSyncApp: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) private var delegate

    var body: some Scene {
        MenuBarExtra {
            MenuView()
                .environmentObject(delegate.controller)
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
