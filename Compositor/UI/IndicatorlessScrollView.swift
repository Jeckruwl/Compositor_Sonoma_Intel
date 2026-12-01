import AppKit
import SwiftUI

/// The tool rail scrolls when it overflows without showing or reserving space
/// for a macOS scroller, even when the system setting always shows scroll bars.
struct IndicatorlessScrollView<Content: View>: NSViewRepresentable {
    @ViewBuilder let content: () -> Content

    func makeNSView(context: Context) -> IndicatorlessScrollContainer<Content> {
        IndicatorlessScrollContainer(rootView: content())
    }

    func updateNSView(_ view: IndicatorlessScrollContainer<Content>, context: Context) {
        view.update(rootView: content())
    }
}

/// A scroll view sized to its content, with no scrollers and no reserved space.
///
/// Its own top-level type rather than a class nested in `IndicatorlessScrollView`:
/// a class nested in a generic struct, borrowing that struct's `Content` to hold an
/// `NSHostingView<Content>`, is the shape this project's Intel build took the
/// compiler down on — a SIGSEGV inside `swift-frontend` with no error printed, on
/// this file. Hoisted out, every type it uses states its own constraint.
final class IndicatorlessScrollContainer<Content: View>: NSScrollView {
    private let host: NSHostingView<Content>

    init(rootView: Content) {
        host = NSHostingView(rootView: rootView)
        super.init(frame: .zero)
        drawsBackground = false
        borderType = .noBorder
        hasVerticalScroller = false
        hasHorizontalScroller = false
        horizontalScrollElasticity = .none
        documentView = host
        updateDocumentSize()
    }

    required init?(coder: NSCoder) { nil }

    override func layout() {
        super.layout()
        updateDocumentSize()
    }

    func update(rootView: Content) {
        host.rootView = rootView
        host.invalidateIntrinsicContentSize()
        updateDocumentSize()
    }

    private func updateDocumentSize() {
        let height = host.fittingSize.height
        // As wide as the scroll view, so contents of any width (one column of tools or two) fit it.
        let size = NSSize(width: contentView.bounds.width, height: height)
        if host.frame.size != size { host.setFrameSize(size) }
        verticalScrollElasticity = height > contentView.bounds.height + 1 ? .allowed : .none
    }
}
