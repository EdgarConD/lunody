import SwiftUI

/// What the window shows and what can be done from it.
final class Session: ObservableObject {
    enum Screen {
        case opening, running(String), already(String), lost(folder: String, usual: String), trouble(() -> String)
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
    @Published var shelf: Shelf?
    @Published var plan: Plan?
    @Published var copying: Double?
    @Published var notCopied = false
    private var ending: String? // what the app said before it ended

    func open() {
        server?.stop()
        (screen, devices, shelf, plan, copying, notCopied) = (.opening, nil, nil, nil, nil, false)
        ending = nil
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
        case .open(let url): screen = .running(url)
        case .devices(let now):
            devices = now
            if !now.problem.isEmpty { log(now.problem) }
        case .shelf(let now): (shelf, plan, copying, notCopied) = (now, nil, nil, false)
        case .plan(let found): plan = found
        case .copying(let share): copying = share
        case .notCopied(let why):
            log(why)
            (copying, notCopied) = (nil, true)
        case .lost(let folder, let usual): screen = .lost(folder: folder, usual: usual)
        case .taken(let url):
            server = nil // it ends on its own
            DispatchQueue.global().async {
                let known = Server.isHarmoscope(url)
                DispatchQueue.main.async {
                    self.screen = known ? .already(url) : .trouble { T("Otro programa ya usa su dirección, {0}. Ciérralo y vuelve a intentarlo.", url) }
                }
            }
        case .failed(let why): ending = why
        case .line(let text): log(text)
        case .ended:
            server = nil
            let why = ending
            screen = .trouble { why ?? T("Harmoscope se detuvo sin avisar.") }
        }
    }

    private func log(_ line: String) { details = String((details + line + "\n").suffix(100_000)) }
}

/// Asks for a folder. The clouds of the person are at the side, and choosing one there gives the app permission to use it.
func askForFolder(_ then: (String) -> Void) {
    let panel = NSOpenPanel()
    (panel.canChooseDirectories, panel.canChooseFiles, panel.canCreateDirectories) = (true, false, true)
    panel.message = T("Elige dónde guardar tus canciones")
    panel.prompt = T("Usar esta carpeta")
    if panel.runModal() == .OK, let folder = panel.url { then(folder.path) }
}

func go(_ address: String) {
    if let url = URL(string: address) { NSWorkspace.shared.open(url) }
}

func copy(_ text: String) {
    NSPasteboard.general.clearContents()
    NSPasteboard.general.setString(text, forType: .string)
}

/// Opens the page of GitHub to write a report, already filled in, without the name of the person, which is in the path of their folders. They publish it there, or not.
func report(_ why: String, _ details: String) {
    let ask = NSAlert()
    ask.messageText = T("Reportar un problema")
    ask.informativeText = T("Se abre GitHub con la versión de Harmoscope, la de macOS y el final de los detalles. Nadie lo ve hasta que lo publiques ahí, con una cuenta gratuita. Los detalles completos se copian, por si los quieres pegar.")
    ask.addButton(withTitle: T("Continuar"))
    ask.addButton(withTitle: T("Cancelar"))
    guard ask.runModal() == .alertFirstButtonReturn else { return }
    let said = details.replacingOccurrences(of: NSHomeDirectory(), with: "~").trimmingCharacters(in: .whitespacesAndNewlines)
    copy(said)
    let system = ProcessInfo.processInfo.operatingSystemVersionString
    var address = URLComponents(string: Inside.repository + "/issues/new")!
    address.queryItems = [
        URLQueryItem(name: "title", value: why),
        URLQueryItem(name: "body", value: "```\nHarmoscope \(Inside.version)\nmacOS \(system)\n\(why)\n\n\(said.suffix(1500))\n```"),
    ]
    address.percentEncodedQuery = address.percentEncodedQuery?.replacingOccurrences(of: "+", with: "%2B") // or it would be read as a space
    if let url = address.url { NSWorkspace.shared.open(url) }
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
            Explained(T("Harmoscope está abierto"), [T("Al cerrar esta ventana, Harmoscope se apaga.")]) { Title(T("Harmoscope está abierto")).padding(.bottom, -10) }.padding(.bottom, 10)
            HStack(spacing: 12) {
                Button(T("Abrir en el navegador")) { go(url) }.buttonStyle(Push(kind: .main)).keyboardShortcut(.defaultAction)
                Address(url)
            }
            Rule()
            if let shelf = state.shelf {
                Songs(state: state, shelf: shelf)
                Rule()
            }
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
        case .lost(let folder, let usual):
            Title(T("No se encuentra la carpeta de tus canciones"))
            Words(folder, Look.accent)
            Words(T("Comprueba que el disco esté conectado o que el programa de tu nube esté abierto. Harmoscope no ha borrado nada.")).padding(.top, 6)
            HStack(spacing: 8) {
                Button(T("Volver a intentarlo")) { state.open() }.buttonStyle(Push(kind: .main))
                Button(T("Elegir otra carpeta")) { askForFolder { state.server?.useFolder($0) } }.buttonStyle(Push(kind: .plain))
            }.padding(.top, 12)
            Button(T("Volver a la de siempre")) { state.server?.useFolder(usual) }.buttonStyle(LinkStyle()).padding(.top, 10)
            Foot(state: state)
        case .trouble(let why):
            Title(T("No se pudo abrir Harmoscope"))
            Words(why(), Look.berry)
            HStack(spacing: 8) {
                Button(T("Volver a intentarlo")) { state.open() }.buttonStyle(Push(kind: .main))
                Button(T("Copiar detalles")) { copy(state.details) }.buttonStyle(Push(kind: .plain))
            }.padding(.top, 12)
            Details(text: state.details)
            Button(T("Reportar un problema")) { report(why(), state.details) }.buttonStyle(LinkStyle()).padding(.top, 8)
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

/// A heading with a (?) after its words, that shows below what it explains or hides it again. Without anything to explain, only the heading.
struct Explained<Heading: View, End: View>: View {
    let about: String, said: [String], heading: Heading, end: End
    @State private var open = false

    /// The end is what goes at the other side of the window.
    init(_ about: String, _ said: [String], @ViewBuilder heading: () -> Heading, @ViewBuilder end: () -> End = { EmptyView() }) {
        (self.about, self.said, self.heading, self.end) = (about, said, heading(), end())
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack(spacing: 7) {
                heading
                if !said.isEmpty {
                    Button { open.toggle() } label: { Text(verbatim: "?") }.buttonStyle(AskStyle(open: open))
                        .accessibilityLabel(Text(verbatim: T("Explicación") + ": " + about))
                }
                Spacer(minLength: 0)
                end
            }
            if open, !said.isEmpty {
                ForEach(said, id: \.self) { Words($0, Look.soft) }
            }
        }
    }
}

struct Rule: View {
    var body: some View { Rectangle().fill(Look.line).frame(height: 1).padding(.vertical, 14) }
}

/// Where the songs are, and the way to take them to another folder.
struct Songs: View {
    @ObservedObject var state: Session
    let shelf: Shelf

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Explained(T("Tus canciones"), explanation) { Words(T("Tus canciones")).fontWeight(.bold) }
            if let share = state.copying {
                Words(T("Se están copiando. Puedes seguir usando Harmoscope."))
                ProgressView(value: share).tint(Look.rose)
            } else if state.notCopied {
                Words(T("No se pudieron copiar. Siguen donde estaban, en:"), Look.berry)
                path(shelf.folder)
                another
            } else if let plan = state.plan, !plan.problem.isEmpty {
                Words(problem(plan), Look.berry)
                path(plan.look)
                another
            } else if let plan = state.plan {
                Words(T("Se guardarán en:"))
                path(plan.look)
                if plan.songs > 0 { Words(T("Se copian las que tienes ahora: {0}, con {1} MB.", plan.songs, size(plan.bytes))) }
                if plan.there > 0 { Words(T("Ahí ya hay canciones de Harmoscope: {0}. Se juntan con las tuyas.", plan.there)) }
                HStack(spacing: 8) {
                    Button(T("Usar esta carpeta")) {
                        (state.plan, state.copying) = (nil, 0)
                        state.server?.takeSongs(to: plan.look)
                    }.buttonStyle(Push(kind: .main))
                    cancel
                }
            } else { usual }
        }
    }

    var explanation: [String] {
        let cloud = T("Si es una carpeta de tu nube, elige la misma en tu otra computadora cuando termine de sincronizar.")
        if state.copying != nil || state.notCopied { return [] }
        if let plan = state.plan { return !plan.problem.isEmpty ? [] : plan.songs > 0 ? [T("Tus canciones se quedan también donde están ahora."), cloud] : [cloud] }
        if shelf.fixed { return [] }
        return shelf.folder != shelf.usual ? [cloud] : [T("Si eliges una carpeta de iCloud, Google Drive u OneDrive, las tendrás también en tus otras computadoras.")]
    }

    @ViewBuilder var usual: some View {
        path(shelf.folder)
        HStack(spacing: 8) {
            Button(T("Abrir carpeta")) { NSWorkspace.shared.open(URL(filePath: shelf.folder)) }.buttonStyle(Push(kind: .plain))
            if !shelf.fixed { Button(T("Cambiar carpeta"), action: choose).buttonStyle(Push(kind: .plain)) }
            if shelf.folder != shelf.usual { Button(T("Volver a la de siempre")) { state.server?.look(at: shelf.usual) }.buttonStyle(LinkStyle()) }
        }
        if shelf.before > 0 {
            Button(T("Borrar la copia anterior ({0} MB)", size(shelf.before)), action: forgetCopy).buttonStyle(LinkStyle())
        }
    }

    var another: some View {
        HStack(spacing: 8) {
            Button(T("Elegir otra carpeta"), action: choose).buttonStyle(Push(kind: .plain))
            cancel
        }
    }

    var cancel: some View { Button(T("Cancelar")) { (state.plan, state.notCopied) = (nil, false) }.buttonStyle(Push(kind: .plain)) }

    func path(_ folder: String) -> some View { Words(folder, Look.accent).textSelection(.enabled) }

    func size(_ bytes: Int) -> Int { max(1, bytes / 1_000_000) }

    func problem(_ plan: Plan) -> String {
        switch plan.problem {
        case "same": return T("Tus canciones ya están en esa carpeta:")
        case "inside": return T("Esa carpeta es de Harmoscope o está dentro de la de tus canciones:")
        case "space": return T("No hay espacio ahí para copiar tus canciones, que ocupan {0} MB:", size(plan.bytes))
        default: return T("No se puede escribir en esa carpeta:")
        }
    }

    func choose() {
        askForFolder {
            state.notCopied = false
            state.server?.look(at: $0)
        }
    }

    func forgetCopy() {
        let ask = NSAlert()
        ask.alertStyle = .warning
        ask.messageText = "Harmoscope"
        ask.informativeText = T("Se borra la copia anterior para siempre. Tus canciones siguen en {0}. ¿Borrar la copia?", shelf.folder)
        ask.addButton(withTitle: T("Cancelar"))
        ask.addButton(withTitle: T("Borrar la copia anterior ({0} MB)", size(shelf.before)))
        if ask.runModal() == .alertSecondButtonReturn { state.server?.forgetCopy() }
    }
}

struct OtherDevices: View {
    @ObservedObject var state: Session
    @State private var more = false

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Explained(T("Permitir otros dispositivos de mi wifi"), [
                T("Tu iPad o tu teléfono abren Harmoscope en su navegador, con las mismas canciones."),
                T("Si el Mac pregunta si aceptas conexiones entrantes, permítelas."),
            ]) { Words(T("Permitir otros dispositivos de mi wifi")).fontWeight(.bold) } end: {
                Toggle(isOn: $state.letDevicesIn) { Text(verbatim: T("Permitir otros dispositivos de mi wifi")) }
                    .labelsHidden().toggleStyle(.switch).tint(Look.accent)
            }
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
