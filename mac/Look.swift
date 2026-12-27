import SwiftUI

/// The colors of frontend/src/style.css, light or dark as the Mac is, and the pieces the window is made of.
enum Look {
    static let paper = pick(0xffffff, 0x171a30), ink = pick(0x151936, 0xe9ebf7), soft = pick(0x555a7b, 0xa5abcb), accent = pick(0x2b3373, 0xb3bcff)
    static let line = pick(0xc6cae0, 0x323860), edge = pick(0xaab0d0, 0x565e8f), hover = pick(0xe0e3f2, 0x232848), berry = pick(0x8a5000, 0xffc56b)
    static let header = pick(0x252c66, 0x1f2558), headerSoft = pick(0xaeb6e4, 0xa5aede), under = pick(0x5963b0, 0x5963b0)
    static let rose = pick(0xff93a0, 0xff93a0), roseHover = pick(0xffa9b3, 0xffa9b3), onRose = pick(0x1b1130, 0x1b1130)
    static let give = pick(0x252c66, 0x3d478f), giveHover = pick(0x353e85, 0x4c57a6)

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
        /// The main action, in rose.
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
                .foregroundStyle(kind == .main ? Look.onRose : kind == .give ? .white : Look.ink)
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
            case .main: return over ? Look.roseHover : Look.rose
            case .give: return over ? Look.giveHover : Look.give
            case .mini: return over ? Look.line : Look.hover
            case .plain: return over ? Look.hover : Look.paper
            }
        }
    }
}

struct LinkStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.system(size: 12)).underline().foregroundStyle(Look.accent).contentShape(Rectangle())
    }
}

/// The mark of Brand.tsx: a lens over a chord progression, in a box of 64 by 64.
struct Mark: View {
    var body: some View {
        Canvas { context, size in
            context.scaleBy(x: size.width / 64, y: size.height / 64)
            let tops: [CGFloat] = [37, 29, 21, 33, 25]
            context.drawLayer { lens in
                lens.clip(to: Path(ellipseIn: CGRect(x: 10, y: 10, width: 44, height: 44)))
                for (i, top) in tops.enumerated() { lens.fill(Path(CGRect(x: 12 + CGFloat(i) * 8, y: top, width: 8.2, height: 40)), with: .color(Look.under)) }
            }
            for (i, top) in tops.enumerated() { context.fill(Path(CGRect(x: 12 + CGFloat(i) * 8, y: top, width: 8, height: 7)), with: .color(i == 2 ? Look.rose : .white)) }
            context.stroke(Path(ellipseIn: CGRect(x: 9, y: 9, width: 46, height: 46)), with: .color(.white), lineWidth: 5)
        }.accessibilityHidden(true)
    }
}

/// A QR code, always dark on white: many cameras do not read it the other way.
struct Code: View {
    let rows: [String]

    var body: some View {
        Canvas { context, size in
            context.fill(Path(CGRect(origin: .zero, size: size)), with: .color(.white))
            let square = (size.width / CGFloat(rows.count + 8)).rounded(.down), edge = (size.width - square * CGFloat(rows.count)) / 2
            for (y, row) in rows.enumerated() {
                for (x, one) in row.enumerated() where one == "1" {
                    context.fill(Path(CGRect(x: edge + CGFloat(x) * square, y: edge + CGFloat(y) * square, width: square, height: square)), with: .color(.black))
                }
            }
        }
    }
}
