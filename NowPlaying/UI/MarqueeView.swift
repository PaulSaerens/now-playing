import Cocoa

// A fixed-width, clipped label that smoothly scrolls its text horizontally
// (pixel by pixel) when the text is wider than the view, looping seamlessly.
final class MarqueeView: NSView {
    private let font: NSFont
    private let label = NSTextField(labelWithString: "")
    private let pixelsPerSecond: CGFloat = 40
    private let frameInterval: TimeInterval = 1.0 / 60.0
    private var scrollTimer: Timer?
    private var offset: CGFloat = 0
    private var loopWidth: CGFloat = 0

    init(font: NSFont, width: CGFloat, height: CGFloat) {
        self.font = font
        super.init(frame: NSRect(x: 0, y: 0, width: width, height: height))
        wantsLayer = true
        layer?.masksToBounds = true

        label.font = font
        label.textColor = .labelColor
        label.drawsBackground = false
        label.isBezeled = false
        label.isEditable = false
        label.isSelectable = false
        label.lineBreakMode = .byClipping
        addSubview(label)
    }

    required init?(coder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    // Let clicks pass through to the status bar button underneath.
    override func hitTest(_ point: NSPoint) -> NSView? { nil }

    func setText(_ text: String) {
        scrollTimer?.invalidate()
        scrollTimer = nil
        offset = 0

        let plainWidth = text.size(withAttributes: [.font: font]).width
        if plainWidth <= bounds.width {
            label.stringValue = text
            label.sizeToFit()
            label.frame.origin = NSPoint(x: (bounds.width - label.frame.width) / 2, y: labelY())
            return
        }

        let separator = "     "
        let loopedText = text + separator
        loopWidth = loopedText.size(withAttributes: [.font: font]).width
        label.stringValue = loopedText + loopedText
        label.sizeToFit()
        label.frame = NSRect(x: 0, y: labelY(), width: label.frame.width, height: label.frame.height)

        scrollTimer = Timer.scheduledTimer(withTimeInterval: frameInterval, repeats: true) { [weak self] _ in
            self?.tick()
        }
    }

    private func labelY() -> CGFloat {
        (bounds.height - label.frame.height) / 2
    }

    private func tick() {
        offset += pixelsPerSecond * CGFloat(frameInterval)
        if offset >= loopWidth { offset -= loopWidth }
        label.frame.origin.x = -offset
    }
}
