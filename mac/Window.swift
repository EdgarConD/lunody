import SwiftUI

/// What the window shows and what can be done from it.
final class Session: ObservableObject {
    enum Screen {
        case opening, running(String), already(String), trouble(() -> String)
    }

    @Published var screen = Screen.opening
    @Published var devices: Devices?
    @Published var details = ""
    @Published var language = Texts.language {
        didSet {
            Texts.language = language
            languageChanged()
        }
    }
    @Published var letDevicesIn = UserDefaults.standard.bool(forKey: "devices") {
        didSet {
            UserDefaults.standard.set(letDevicesIn, forKey: "devices")
            server?.letDevicesIn(letDevicesIn)
        }
    }
    var languageChanged: () -> Void = {}
    var server: Server?
    var library: String?

    func open() {
        server?.stop()
        (screen, devices, library) = (.opening, nil, nil)
        let mine = Server()
        server = mine
        do {
            try mine.start(devices: letDevicesIn) { [weak self] said in
                if let self, self.server === mine { self.hear(said) }
            }
        } catch {
            screen = .trouble { error.localizedDescription }
        }
    }

    private func hear(_ said: Server.Said) {
        switch said {
        case .open(let url, let library): (self.library, screen) = (library, .running(url))
        case .devices(let now):
            devices = now
            if !now.problem.isEmpty { log(now.problem) }
        case .taken(let url):
            server = nil // it ends on its own
            DispatchQueue.global().async {
                let known = Server.isHarmoscope(url)
                DispatchQueue.main.async {
                    self.screen = known ? .already(url) : .trouble { T("Otro programa ya usa su dirección, {0}. Ciérralo y vuelve a intentarlo.", url) }
                }
            }
        case .line(let text): log(text)
        case .ended:
            server = nil
            screen = .trouble { T("Harmoscope se detuvo sin avisar.") }
        }
    }

    private func log(_ line: String) { details = String((details + line + "\n").suffix(100_000)) }
}

func go(_ address: String) {
    if let url = URL(string: address) { NSWorkspace.shared.open(url) }
}

func copy(_ text: String) {
    NSPasteboard.general.clearContents()
    NSPasteboard.general.setString(text, forType: .string)
}

/// It shows one thing at a time, one below another, and is as tall as that needs.
struct Content: View {
    static let width: CGFloat = 430
    @ObservedObject var state: Session
    let measured: (CGSize) -> Void

    var body: some View {
        VStack(spacing: 0) {
            Header(state: state)
            VStack(alignment: .leading, spacing: 0) { page }
                .frame(width: Self.width, alignment: .leading)
                .padding(EdgeInsets(top: 22, leading: 24, bottom: 22, trailing: 24))
        }
        .font(.system(size: 13))
        .foregroundStyle(Look.ink)
        .background(Look.paper)
        .fixedSize()
        .id(state.language) // every text again
        .background(GeometryReader { box in Color.clear.onAppear { measured(box.size) }.onChange(of: box.size) { measured($0) } })
    }

    @ViewBuilder var page: some View {
        switch state.screen {
        case .opening:
            Title(T("Abriendo Harmoscope"))
            ProgressView().progressViewStyle(.linear).tint(Look.rose)
            Words(T("La primera vez puede tardar un minuto."), Look.soft).padding(.top, 8)
        case .running(let url):
            Title(T("Harmoscope está abierto"))
            HStack(spacing: 12) {
                Button(T("Abrir en el navegador")) { go(url) }.buttonStyle(Push(kind: .main)).keyboardShortcut(.defaultAction)
                Address(url)
            }
            Words(T("Al cerrar esta ventana, Harmoscope se apaga."), Look.soft).padding(.top, 8)
            Rectangle().fill(Look.line).frame(height: 1).padding(.vertical, 14)
            OtherDevices(state: state)
            Foot(state: state, url: url)
        case .already(let url):
            Title(T("Harmoscope ya estaba abierto"))
            Words(T("Puedes usarlo así. Para manejarlo desde aquí, cierra la otra ventana de Harmoscope y pulsa \"Volver a intentarlo\"."))
            HStack(spacing: 8) {
                Button(T("Abrir en el navegador")) { go(url) }.buttonStyle(Push(kind: .main))
                Button(T("Volver a intentarlo")) { state.open() }.buttonStyle(Push(kind: .plain))
            }.padding(.top, 12)
            Foot(state: state)
        case .trouble(let why):
            Title(T("No se pudo abrir Harmoscope"))
            Words(why(), Look.berry)
            HStack(spacing: 8) {
                Button(T("Volver a intentarlo")) { state.open() }.buttonStyle(Push(kind: .main))
                Button(T("Copiar detalles")) { copy(state.details) }.buttonStyle(Push(kind: .plain))
            }.padding(.top, 12)
            Details(text: state.details)
            Foot(state: state)
        }
    }
}

struct Header: View {
    @ObservedObject var state: Session

    var body: some View {
        HStack(spacing: 10) {
            Mark()
            HStack(alignment: .firstTextBaseline, spacing: 10) {
                Text(verbatim: "harmoscope").font(.system(size: 19, weight: .bold))
                Text(verbatim: Inside.version).font(.system(size: 12)).foregroundStyle(Look.headerSoft)
            }
            Spacer()
            Picker(T("Idioma"), selection: $state.language) {
                ForEach(Texts.languages, id: \.0) { code, name in Text(verbatim: name).tag(code) }
            }
            .labelsHidden().fixedSize()
        }
        .foregroundStyle(.white)
        .padding(.horizontal, 24)
        .frame(width: Content.width + 48, height: 64)
        .background(Look.header)
        .environment(\.colorScheme, .dark)
    }
}

struct OtherDevices: View {
    @ObservedObject var state: Session
    @State private var more = false

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Words(T("En el iPad u otro dispositivo")).fontWeight(.bold)
            Toggle(isOn: $state.letDevicesIn) { Text(verbatim: T("Permitir otros dispositivos de mi wifi")).frame(maxWidth: .infinity, alignment: .leading) }
                .toggleStyle(.switch).tint(Look.accent)
            if state.letDevicesIn, let now = state.devices, now.devices || now.address == nil {
                if let address = now.address { shown(now, address) } else if !now.devices {
                    Words(T("No se encontró ninguna red. Conecta la computadora al wifi y vuelve a activarlo."), Look.berry)
                }
            }
        }
    }

    @ViewBuilder func shown(_ now: Devices, _ address: String) -> some View {
        HStack(alignment: .top, spacing: 16) {
            Code(rows: now.qr).accessibilityLabel(Text(verbatim: "QR " + address))
            VStack(alignment: .leading, spacing: 6) {
                Words(T("Con el mismo wifi, apunta la cámara al código o escribe en el navegador:"))
                Address(address, below: true)
                if !now.others.isEmpty {
                    if more {
                        Words(T("Tu computadora está en más de una red. Prueba con:") + "\n" + now.others.joined(separator: "\n"), Look.soft).textSelection(.enabled)
                    } else {
                        Button(T("¿No abre?")) { more = true }.buttonStyle(LinkStyle())
                    }
                }
            }
        }.padding(.vertical, 8)
        Words(T("Si el Mac pregunta si aceptas conexiones entrantes, permítelas."), Look.soft)
        Words(T("Mientras esté activado, cualquiera en tu wifi puede ver y cambiar tus canciones."), Look.soft)
        if !now.problem.isEmpty { Words(T("No hay conexión segura, así que el micrófono no funcionará en otros dispositivos. Lo demás sí."), Look.berry) }
    }
}

/// What is always there: how to help, and small buttons for what is seldom needed.
struct Foot: View {
    @ObservedObject var state: Session
    var url: String?

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Button { go(Inside.donations) } label: {
                HStack(spacing: 9) {
                    Image(systemName: "heart.fill").foregroundStyle(Look.rose)
                    Text(verbatim: T("Apoyar Harmoscope en Ko-fi"))
                }.frame(maxWidth: .infinity)
            }.buttonStyle(Push(kind: .give))
            HStack(spacing: 4) {
                if let library = state.library, FileManager.default.fileExists(atPath: library) {
                    small("Canciones") { NSWorkspace.shared.open(URL(filePath: library)) }
                }
                if let url { small("Modelos y créditos") { go(url + "/#models") } }
                small("Licencias") { NSWorkspace.shared.open(Inside.licenses) }
                small("Código") { go(Inside.repository) }
            }
        }.padding(.top, 18)
    }

    func small(_ text: String, _ press: @escaping () -> Void) -> some View { Button(T(text), action: press).buttonStyle(Push(kind: .mini)) }
}

/// What the app has said, for whoever has to ask for help.
struct Details: View {
    let text: String
    @State private var open = false

    var body: some View {
        Button(T(open ? "Ocultar detalles" : "Ver detalles")) { open.toggle() }.buttonStyle(LinkStyle()).padding(.top, 8)
        if open {
            ScrollView { Text(verbatim: text).font(.system(size: 11, design: .monospaced)).textSelection(.enabled).frame(maxWidth: .infinity, alignment: .leading).padding(8) }
                .frame(width: Content.width, height: 150).background(Look.hover).padding(.top, 6)
        }
    }
}

/// An address to read or copy.
struct Address: View {
    let address: String, below: Bool
    @State private var copied = false

    init(_ address: String, below: Bool = false) { (self.address, self.below) = (address, below) }

    var body: some View {
        let both = below ? AnyLayout(VStackLayout(alignment: .leading, spacing: 4)) : AnyLayout(HStackLayout(spacing: 8))
        both {
            Text(verbatim: address.replacingOccurrences(of: "http://", with: ""))
                .font(.system(size: below ? 14 : 13, weight: below ? .bold : .regular)).foregroundStyle(Look.accent).textSelection(.enabled)
            Button(T(copied ? "Copiado" : "Copiar")) {
                copy(address)
                copied = true
            }.buttonStyle(LinkStyle())
        }
    }
}
