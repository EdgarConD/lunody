import AppKit
import SwiftUI

/// Opens Harmoscope on a Mac: starts it and says where it is. Everything it needs is inside Harmoscope.app, so nothing is installed.
let program = Program()
NSApplication.shared.delegate = program
NSApplication.shared.run()

final class Program: NSObject, NSApplicationDelegate, NSWindowDelegate {
    let state = Session()
    lazy var window = NSWindow(contentViewController: Sized(rootView: Content(state: state)))

    func applicationDidFinishLaunching(_: Notification) {
        window.title = "Harmoscope"
        window.styleMask = [.titled, .closable, .miniaturizable]
        window.delegate = self
        state.languageChanged = { NSApp.mainMenu = menu() }
        NSApp.mainMenu = menu()
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        state.open()
    }

    /// Closing the window is leaving, and it may ask first.
    func windowShouldClose(_: NSWindow) -> Bool {
        NSApp.terminate(nil)
        return false
    }

    func applicationShouldTerminate(_: NSApplication) -> NSApplication.TerminateReply { mayStop() ? .terminateNow : .terminateCancel }

    func applicationWillTerminate(_: Notification) { state.server?.stop() }

    func applicationShouldHandleReopen(_: NSApplication, hasVisibleWindows _: Bool) -> Bool {
        window.deminiaturize(nil)
        window.makeKeyAndOrderFront(nil)
        return false
    }

    /// Asks before losing a song that is being listened to.
    func mayStop() -> Bool {
        guard let songs = state.server?.busy(), songs > 0 else { return true }
        let ask = NSAlert()
        ask.alertStyle = .warning
        ask.messageText = "Harmoscope"
        ask.informativeText = songs == 1 ? T("Hay una canción en proceso. Si cierras, se detiene. ¿Cerrar Harmoscope?")
            : T("Hay {0} canciones en proceso. Si cierras, se detienen. ¿Cerrar Harmoscope?", songs)
        ask.addButton(withTitle: T("Cancelar"))
        ask.addButton(withTitle: T("Cerrar"))
        return ask.runModal() == .alertSecondButtonReturn
    }
}

/// The window is as tall as what it shows, and grows downwards.
final class Sized: NSHostingController<Content> {
    override func viewDidLayout() {
        super.viewDidLayout()
        guard let window = view.window else { return }
        let size = view.fittingSize
        guard size.height > 0, size != window.contentLayoutRect.size else { return }
        let top = window.frame.maxY
        window.setContentSize(size)
        window.setFrameTopLeftPoint(NSPoint(x: window.frame.minX, y: top))
    }
}

func menu() -> NSMenu {
    let bar = NSMenu()
    func add(_ title: String, _ items: [NSMenuItem]) {
        let one = NSMenuItem(), inside = NSMenu(title: title)
        inside.items = items
        one.submenu = inside
        bar.addItem(one)
    }
    add("Harmoscope", [
        NSMenuItem(title: T("Acerca de Harmoscope"), action: #selector(NSApplication.orderFrontStandardAboutPanel(_:)), keyEquivalent: ""),
        .separator(),
        NSMenuItem(title: T("Ocultar Harmoscope"), action: #selector(NSApplication.hide(_:)), keyEquivalent: "h"),
        .separator(),
        NSMenuItem(title: T("Salir de Harmoscope"), action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q"),
    ])
    add(T("Ventana"), [
        NSMenuItem(title: T("Minimizar"), action: #selector(NSWindow.performMiniaturize(_:)), keyEquivalent: "m"),
        NSMenuItem(title: T("Cerrar"), action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w"),
    ])
    return bar
}
