import Cocoa

final class AppDelegate: NSObject, NSApplicationDelegate {
    private enum DisplayState: Equatable {
        case idle
        case playing(String)
    }

    private let statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
    private let displayCharacterCount = 15

    private let stream = NowPlayingStream()
    private var displayState: DisplayState = .idle
    private var marqueeView: MarqueeView!
    private var playingWidth: CGFloat = 0
    private var idleImage: NSImage!
    private var launchAtLoginItem: NSMenuItem?

    func applicationDidFinishLaunching(_ notification: Notification) {
        let font = NSFont.monospacedSystemFont(ofSize: 13, weight: .regular)
        let charWidth = "0".size(withAttributes: [.font: font]).width
        playingWidth = (charWidth * CGFloat(displayCharacterCount)).rounded(.up)
        let height = NSStatusBar.system.thickness

        idleImage = makeIdleImage()

        let button = statusItem.button!
        marqueeView = MarqueeView(font: font, width: playingWidth, height: height)
        button.addSubview(marqueeView)
        showIdle()

        let menu = NSMenu()
        let launchItem = NSMenuItem(
            title: "Launch at Login",
            action: #selector(toggleLaunchAtLogin(_:)),
            keyEquivalent: ""
        )
        launchItem.target = self
        launchItem.state = LaunchAtLogin.isEnabled ? .on : .off
        menu.addItem(launchItem)
        launchAtLoginItem = launchItem

        menu.addItem(NSMenuItem.separator())

        let quitItem = NSMenuItem(title: "Quit", action: #selector(quit), keyEquivalent: "q")
        quitItem.target = self
        menu.addItem(quitItem)

        statusItem.menu = menu

        stream.onUpdate = { [weak self] info in
            self?.render(info)
        }
        stream.onStopped = { [weak self] in
            self?.setDisplayState(.idle)
        }
        stream.start()
    }

    private func render(_ info: NowPlayingInfo) {
        guard info.playing == true, let title = info.title, !title.isEmpty else {
            setDisplayState(.idle)
            return
        }
        var text = title
        if let artist = info.artist, !artist.isEmpty {
            text = "\(artist) – \(title)"
        }
        setDisplayState(.playing(text))
    }

    private func setDisplayState(_ state: DisplayState) {
        guard state != displayState else { return }
        displayState = state
        switch state {
        case .idle:
            showIdle()
        case .playing(let text):
            showPlaying(text)
        }
    }

    private func showIdle() {
        marqueeView.isHidden = true
        statusItem.button?.image = idleImage
        statusItem.button?.imagePosition = .imageOnly
        statusItem.length = NSStatusItem.squareLength
    }

    private func showPlaying(_ text: String) {
        statusItem.button?.image = nil
        statusItem.length = playingWidth
        marqueeView.isHidden = false
        marqueeView.setText(text)
    }

    // A music note with a diagonal "slash" bar drawn over it, since SF Symbols
    // has no built-in "music.note.slash". Rendered as a template image so
    // AppKit tints it correctly for light/dark menu bars automatically.
    private func makeIdleImage() -> NSImage {
        let size = NSSize(width: 18, height: 18)
        let image = NSImage(size: size)
        image.lockFocus()

        if let note = NSImage(systemSymbolName: "music.note", accessibilityDescription: nil) {
            let config = NSImage.SymbolConfiguration(pointSize: 13, weight: .regular)
            let configured = note.withSymbolConfiguration(config) ?? note
            let rect = NSRect(
                x: (size.width - configured.size.width) / 2,
                y: (size.height - configured.size.height) / 2,
                width: configured.size.width,
                height: configured.size.height
            )
            configured.draw(in: rect, from: .zero, operation: .sourceOver, fraction: 1.0)
        }

        let slash = NSBezierPath()
        slash.lineWidth = 1.6
        slash.lineCapStyle = .round
        slash.move(to: NSPoint(x: 3, y: 2.5))
        slash.line(to: NSPoint(x: size.width - 3, y: size.height - 2.5))
        NSColor.black.set()
        slash.stroke()

        image.unlockFocus()
        image.isTemplate = true
        return image
    }

    @objc private func toggleLaunchAtLogin(_ sender: NSMenuItem) {
        LaunchAtLogin.isEnabled.toggle()
        sender.state = LaunchAtLogin.isEnabled ? .on : .off
    }

    @objc private func quit() {
        stream.stop()
        NSApp.terminate(nil)
    }
}
