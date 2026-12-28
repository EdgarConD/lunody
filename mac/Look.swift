import SwiftUI

/// The colors of frontend/src/style.css, light or dark as the Mac is, and the pieces the window is made of.
enum Look {
    static let paper = pick(0xffffff, 0x191918), ink = pick(0x161616, 0xfdfcfa), soft = pick(0x595856, 0xb0afad), accent = pick(0x161616, 0xf4f2ea)
    static let line = pick(0xc8c6c0, 0x434241), edge = pick(0xadaca6, 0x676765), hover = pick(0xe4e3db, 0x2d2d2c), berry = pick(0xb3223a, 0xff8d97)
    static let header = pick(0x161616, 0x1d1d1c), headerSoft = pick(0xb3b1a8, 0xaeaca3)
    static let lime = pick(0xd8f53a, 0xd8f53a), limeHover = pick(0xc6e026, 0xe6ff63), onLime = pick(0x161a00, 0x161a00)
    static let give = pick(0x161616, 0x3a3a38), giveHover = pick(0x3a3a38, 0x4c4c49)

    /// The letters of the name of the app. If they cannot be read, the Mac puts its own.
    static let name: Font = {
        CTFontManagerRegisterFontsForURL(Inside.resources.appending(path: "app/chordmaker/fonts/Fredoka-SemiBold.ttf") as CFURL, .process, nil)
        return .custom("Fredoka-SemiBold", fixedSize: 25)
    }()

    private static func pick(_ light: Int, _ dark: Int) -> Color {
        Color(nsColor: NSColor(name: nil) { $0.bestMatch(from: [.aqua, .darkAqua]) == .darkAqua ? plain(dark) : plain(light) })
    }

    private static func plain(_ rgb: Int) -> NSColor {
        let part = { (shift: Int) in CGFloat(rgb >> shift & 0xff) / 255 }
        return NSColor(srgbRed: part(16), green: part(8), blue: part(0), alpha: 1)
    }
}

struct Title: View {
    let text: String
    init(_ text: String) { self.text = text }
    var body: some View { Text(verbatim: text).font(.system(size: 19, weight: .bold)).padding(.bottom, 10) }
}

struct Words: View {
    let text: String, color: Color
    init(_ text: String, _ color: Color = Look.ink) { (self.text, self.color) = (text, color) }
    var body: some View { Text(verbatim: text).foregroundStyle(color).fixedSize(horizontal: false, vertical: true) }
}

/// A button of the app.
struct Push: ButtonStyle {
    enum Kind {
        /// The main action, in lime.
        case main
        /// With an outline.
        case plain
        /// For what is seldom needed.
        case mini
        /// To give something to whoever makes the app: as wide as the window, with a heart.
        case give
    }

    let kind: Kind

    func makeBody(configuration: Configuration) -> some View { Face(kind: kind, configuration: configuration) }

    struct Face: View {
        let kind: Kind, configuration: Configuration
        @State private var over = false

        var body: some View {
            let shape = RoundedRectangle(cornerRadius: kind == .give ? 8 : 6)
            configuration.label
                .font(.system(size: kind == .mini ? 12 : kind == .give ? 14 : 13, weight: kind == .main || kind == .give ? .bold : .regular))
                .foregroundStyle(kind == .main ? Look.onLime : kind == .give ? .white : Look.ink)
                .lineLimit(1)
                .padding(.horizontal, kind == .mini ? 8 : 14)
                .frame(height: kind == .give ? 46 : kind == .main ? 38 : kind == .plain ? 34 : 26)
                .background(fill, in: shape)
                .overlay { if kind == .plain { shape.stroke(Look.edge) } }
                .contentShape(shape)
                .opacity(configuration.isPressed ? 0.8 : 1)
                .onHover { over = $0 }
        }

        var fill: Color {
            switch kind {
            case .main: return over ? Look.limeHover : Look.lime
            case .give: return over ? Look.giveHover : Look.give
            case .mini: return over ? Look.line : Look.hover
            case .plain: return over ? Look.hover : Look.paper
            }
        }
    }
}

/// The (?) beside what it explains, filled while that is on screen.
struct AskStyle: ButtonStyle {
    let open: Bool

    func makeBody(configuration: Configuration) -> some View { Face(open: open, configuration: configuration) }

    struct Face: View {
        let open: Bool, configuration: Configuration
        @State private var over = false

        var body: some View {
            configuration.label
                .font(.system(size: 11, weight: .bold))
                .foregroundStyle(open ? Look.paper : Look.accent)
                .frame(width: 18, height: 18)
                .background(open ? Look.accent : over ? Look.line : Look.hover, in: Circle())
                .padding(3).contentShape(Circle())
                .opacity(configuration.isPressed ? 0.8 : 1)
                .onHover { over = $0 }
        }
    }
}

struct LinkStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.system(size: 12)).underline().foregroundStyle(Look.accent).contentShape(Rectangle())
    }
}

/// What is drawn by hand goes in a picture and not in a Canvas, which needs the graphics card: the virtual Macs with Intel of GitHub have none that serves, and there the window broke.
func picture(_ side: CGFloat, _ draw: @escaping () -> Void) -> Image {
    Image(nsImage: NSImage(size: NSSize(width: side, height: side), flipped: true) { _ in
        draw()
        return true
    })
}

/// The rabbit of Brand.tsx, in a box of 64 by 64.
struct Mark: View {
    var body: some View {
        picture(36) {
            let scale = NSAffineTransform()
            scale.scale(by: 36 / 64)
            scale.concat()
            for side: CGFloat in [-1, 1] {
                NSGraphicsContext.saveGraphicsState()
                let lean = NSAffineTransform()
                lean.translateX(by: 32 + 10 * side, yBy: 40)
                lean.rotate(byDegrees: 9 * side)
                lean.concat()
                stroke(.white, 14) { $0.move(to: NSPoint(x: -side / 2, y: -29)); $0.line(to: NSPoint(x: -side / 2, y: -5)) }
                stroke(NSColor(Look.lime), 5.8) { $0.move(to: NSPoint(x: -side / 2, y: -27.1)); $0.line(to: NSPoint(x: -side / 2, y: -8.9)) }
                NSGraphicsContext.restoreGraphicsState()
            }
            NSColor.white.setFill()
            NSBezierPath(ovalIn: NSRect(x: 14, y: 30, width: 36, height: 30)).fill()
            NSColor(Look.header).setFill()
            for left: CGFloat in [23, 36] { NSBezierPath(ovalIn: NSRect(x: left, y: 40.5, width: 5, height: 5)).fill() }
            stroke(NSColor(Look.header), 2.2) {
                $0.move(to: NSPoint(x: 29.5, y: 49.5))
                $0.curve(to: NSPoint(x: 34.5, y: 49.5), controlPoint1: NSPoint(x: 31.17, y: 51.17), controlPoint2: NSPoint(x: 32.83, y: 51.17))
            }
        }.accessibilityHidden(true)
    }

    private func stroke(_ color: NSColor, _ width: CGFloat, _ draw: (NSBezierPath) -> Void) {
        let path = NSBezierPath()
        path.lineWidth = width
        path.lineCapStyle = .round
        draw(path)
        color.setStroke()
        path.stroke()
    }
}

/// A QR code, always dark on white: many cameras do not read it the other way.
struct Code: View {
    let rows: [String]
    @Environment(\.colorScheme) private var scheme

    var body: some View {
        let edge = scheme == .dark ? 4 : 1 // the white around it, in squares. On the white of the window there is already more
        let square: CGFloat = 5, side = square * CGFloat(rows.count + 2 * edge)
        picture(side) {
            NSColor.white.setFill()
            NSRect(x: 0, y: 0, width: side, height: side).fill()
            NSColor.black.setFill()
            for (y, row) in rows.enumerated() {
                for (x, one) in row.enumerated() where one == "1" {
                    NSRect(x: CGFloat(x + edge) * square, y: CGFloat(y + edge) * square, width: square, height: square).fill()
                }
            }
        }
    }
}
