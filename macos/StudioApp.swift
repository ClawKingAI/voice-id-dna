import Cocoa
import WebKit

@MainActor
final class StudioApp: NSObject, NSApplicationDelegate {
    private(set) var window: NSWindow!
    private var browser: WKWebView!
    private var studio: LocalStudio?
    private(set) var endpoint: Endpoint?
    private var session: Task<Void, Never>?
    private var stopping = false
    let exports = Exports()

    func applicationDidFinishLaunching(_ notification: Notification) {
        setupMenus()
        let bounds = NSScreen.main?.visibleFrame.size ?? NSSize(width: 1200, height: 840)
        let size = NSSize(width: min(bounds.width * 0.94, 1340), height: min(bounds.height * 0.9, 920))
        window = NSWindow(contentRect: NSRect(origin: .zero, size: size),
                          styleMask: [.titled, .resizable, .closable, .miniaturizable],
                          backing: .buffered, defer: false)
        window.title = "Voice ID DNA"
        window.minSize = NSSize(width: 430, height: 450)
        window.isReleasedWhenClosed = false
        window.center()
        window.setFrameAutosaveName("Studio")
        showStartup()
        window.makeKeyAndOrderFront(nil)
        session = Task { await runStudio() }
    }

    private func showStartup() {
        let icon = NSImageView(image: NSApp.applicationIconImage)
        icon.imageScaling = .scaleProportionallyUpOrDown
        let label = NSTextField(labelWithString: "Opening your writing studio…")
        label.font = NSFont.systemFont(ofSize: 17, weight: .medium)
        label.textColor = NSColor(srgbRed: 243 / 255, green: 241 / 255, blue: 231 / 255, alpha: 1)
        let stack = NSStackView(views: [icon, label])
        stack.orientation = .vertical
        stack.spacing = 12
        stack.translatesAutoresizingMaskIntoConstraints = false
        window.backgroundColor = NSColor(srgbRed: 16 / 255, green: 18 / 255, blue: 27 / 255, alpha: 1)
        guard let content = window.contentView else { return }
        content.addSubview(stack)
        NSLayoutConstraint.activate([
            icon.widthAnchor.constraint(equalToConstant: 96), icon.heightAnchor.constraint(equalToConstant: 96),
            stack.centerXAnchor.constraint(equalTo: content.centerXAnchor),
            stack.centerYAnchor.constraint(equalTo: content.centerYAnchor)
        ])
    }

    private func runStudio() async {
        do {
            let local = try LocalStudio()
            studio = local
            let address = try await local.start()
            try Task.checkCancellation()
            endpoint = address
            let configuration = WKWebViewConfiguration()
            configuration.websiteDataStore = .nonPersistent()
            configuration.preferences.javaScriptCanOpenWindowsAutomatically = false
            browser = WKWebView(frame: .zero, configuration: configuration)
            browser.navigationDelegate = self
            browser.uiDelegate = self
            browser.load(URLRequest(url: address.launch))
            while local.running { try await Task.sleep(nanoseconds: 500_000_000) }
            fail(.connection)
        } catch is CancellationError {
            return
        } catch {
            fail((error as? LaunchFailure) ?? .startup)
        }
    }

    func didOpenStudio() {
        guard window.contentView !== browser else { return }
        browser.frame = window.contentView?.bounds ?? .zero
        window.contentView = browser
        window.makeFirstResponder(browser)
    }

    func fail(_ failure: LaunchFailure) {
        guard !stopping else { return }
        stopping = true
        studio?.stop()
        let alert = NSAlert()
        alert.messageText = "Voice ID DNA couldn’t open the studio"
        alert.informativeText = failure.rawValue
        alert.addButton(withTitle: "Quit")
        alert.beginSheetModal(for: window) { _ in NSApp.terminate(nil) }
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }

    func applicationWillTerminate(_ notification: Notification) {
        stopping = true
        session?.cancel()
        browser?.stopLoading()
        exports.cancelAll()
        studio?.stop()
    }

    private func setupMenus() {
        let bar = NSMenu()
        let app = NSMenu()
        bar.addItem(withTitle: "", action: nil, keyEquivalent: "").submenu = app
        app.addItem(withTitle: "About Voice ID DNA", action: #selector(NSApp.orderFrontStandardAboutPanel(_:)), keyEquivalent: "")
        app.addItem(.separator())
        app.addItem(withTitle: "Hide Voice ID DNA", action: #selector(NSApp.hide(_:)), keyEquivalent: "h")
        app.addItem(withTitle: "Quit Voice ID DNA", action: #selector(NSApp.terminate(_:)), keyEquivalent: "q")
        let file = NSMenu(title: "File")
        bar.addItem(withTitle: "", action: nil, keyEquivalent: "").submenu = file
        file.addItem(withTitle: "Copy Local Studio Address", action: #selector(copyAddress), keyEquivalent: "").target = self
        file.addItem(withTitle: "Close", action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w")
        let edit = NSMenu(title: "Edit")
        bar.addItem(withTitle: "", action: nil, keyEquivalent: "").submenu = edit
        let items = [("Undo", "undo:", "z"), ("Redo", "redo:", "Z"), ("Cut", "cut:", "x"),
                     ("Copy", "copy:", "c"), ("Paste", "paste:", "v"), ("Select All", "selectAll:", "a")]
        for (title, action, key) in items {
            edit.addItem(withTitle: title, action: Selector(action), keyEquivalent: key)
        }
        let view = NSMenu(title: "View")
        bar.addItem(withTitle: "", action: nil, keyEquivalent: "").submenu = view
        for (title, key) in [("Zoom In", "="), ("Zoom Out", "-"), ("Actual Size", "0")] {
            view.addItem(withTitle: title, action: #selector(zoom(_:)), keyEquivalent: key).target = self
        }
        NSApp.mainMenu = bar
    }

    @objc private func zoom(_ item: NSMenuItem) {
        guard let browser else { return }
        switch item.keyEquivalent {
        case "=": browser.pageZoom = min(3, browser.pageZoom + 0.1)
        case "-": browser.pageZoom = max(0.5, browser.pageZoom - 0.1)
        default: browser.pageZoom = 1
        }
    }

    @objc private func copyAddress() {
        guard let address = endpoint?.base else { NSSound.beep(); return }
        NSPasteboard.general.clearContents()
        NSPasteboard.general.setString(address.absoluteString + "/", forType: .string)
    }
}
