import AppKit
import SwiftUI

/// The tool rail scrolls when it overflows without showing or reserving space
/// for a macOS scroller, even when the system setting always shows scroll bars.
///
/// Not generic, on purpose. This project's Intel build took `swift-frontend` down
/// with a SIGSEGV on this file, twice, in `SILGen`: first with the container class
/// nested in a generic struct, then with the class hoisted out but still generic.
/// A generic subclass of an AppKit class is the shape it cannot handle here — it
/// passes its content to `NSHostingView` as `AnyView` instead, which costs one
/// layer of boxed views and nothing else at this size.
struct IndicatorlessScrollView: NSViewRepresentable {
    let content: () -> AnyView

    init<Content: View>(@ViewBuilder content: @escaping () -> Content) {
        self.content = { AnyView(content()) }
    }

    func makeNSView(context: Context) -> IndicatorlessScrollContainer {
        IndicatorlessScrollContainer(rootView: content())
    }

    func updateNSView(_ view: IndicatorlessScrollContainer, context: Context) {
        view.update(rootView: content())
    }
}

/// A scroll view sized to its content, with no scrollers and no reserved space.
final class IndicatorlessScrollContainer: NSScrollView {
    private let host = NSHostingView(rootView: AnyView(EmptyView()))

    init(rootView: AnyView) {
        super.init(frame: .zero)
        drawsBackground = false
        borderType = .noBorder
        hasVerticalScroller = false
        hasHorizontalScroller = false
        horizontalScrollElasticity = .none
        documentView = host
        host.rootView = rootView
        updateDocumentSize()
    }

    required init?(coder: NSCoder) { nil }

    override func layout() {
        super.layout()
        updateDocumentSize()
    }

    func update(rootView: AnyView) {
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
