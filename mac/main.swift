import AppKit
import SwiftUI

/// Opens Lunody on a Mac: starts it and says where it is. Everything it needs is inside Lunody.app, so nothing is installed.
UserDefaults.standard.addSuite(named: "io.github.edgarcond.harmoscope") // what the person chose when the app had that name, until version 0.47
let program = Program()
NSApplication.shared.delegate = program
NSApplication.shared.run()

final class Program: NSObject, NSApplicationDelegate, NSWindowDelegate {
    let state = Session()
    lazy var window = NSWindow() // once there is an application
    var placed = false

    func applicationDidFinishLaunching(_: Notification) {
        window.title = "Lunody"
        window.styleMask = [.titled, .closable, .miniaturizable]
        window.delegate = self
        window.isReleasedWhenClosed = false
        let inside = NSHostingView(rootView: Content(state: state) { [weak self] size in
            DispatchQueue.main.async { self?.fit(size) } // not while it is still being laid out
        })
        inside.sizingOptions = []
        window.contentView = inside
        window.setContentSize(NSSize(width: Content.width + 48, height: 300)) // until it is known
        state.languageChanged = { NSApp.mainMenu = menu() }
        NSApp.mainMenu = menu()
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        state.open()
    }

    /// The window is as tall as what it shows, and grows downwards while there is room.
    func fit(_ size: CGSize) {
        let top = window.frame.maxY
        window.setContentSize(size)
        if !placed { window.center() } else if let screen = window.screen?.visibleFrame {
            window.setFrameTopLeftPoint(NSPoint(x: window.frame.minX, y: min(max(top, screen.minY + window.frame.height), screen.maxY)))
        }
        placed = true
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
        ask.messageText = "Lunody"
        ask.informativeText = songs == 1 ? T("Hay una canción en proceso. Si cierras, se detiene. ¿Cerrar Lunody?")
            : T("Hay {0} canciones en proceso. Si cierras, se detienen. ¿Cerrar Lunody?", songs)
        ask.addButton(withTitle: T("Cancelar"))
        ask.addButton(withTitle: T("Cerrar"))
        return ask.runModal() == .alertSecondButtonReturn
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
    add("Lunody", [
        NSMenuItem(title: T("Acerca de Lunody"), action: #selector(NSApplication.orderFrontStandardAboutPanel(_:)), keyEquivalent: ""),
        .separator(),
        NSMenuItem(title: T("Ocultar Lunody"), action: #selector(NSApplication.hide(_:)), keyEquivalent: "h"),
        .separator(),
        NSMenuItem(title: T("Salir de Lunody"), action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q"),
    ])
    add(T("Edición"), [NSMenuItem(title: T("Copiar"), action: #selector(NSText.copy(_:)), keyEquivalent: "c")])
    add(T("Ventana"), [
        NSMenuItem(title: T("Minimizar"), action: #selector(NSWindow.performMiniaturize(_:)), keyEquivalent: "m"),
        NSMenuItem(title: T("Cerrar"), action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w"),
    ])
    return bar
}
