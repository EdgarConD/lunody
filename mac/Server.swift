import Foundation

/// Where another device opens the app. Without an address, there is no network.
struct Devices: Decodable {
    let devices: Bool, address: String?, others: [String], qr: [String], problem: String
}

/// Where the songs are and where they usually would be, and the bytes of the copy that stayed there. It is fixed when who started the app chose the folder.
struct Shelf: Decodable {
    let folder: String, usual: String, fixed: Bool, before: Int
}

/// What would happen with a folder the person chose: the songs that go there and the ones it already has. The problem is one word, or nothing.
struct Plan: Decodable {
    let look: String, songs: Int, bytes: Int, there: Int, problem: String
}

/// What is inside Harmoscope.app, and what the app says about itself.
enum Inside {
    static let resources = Bundle.main.resourceURL!
    #if arch(arm64)
    static let python = resources.appending(path: "python-arm64/bin/python3")
    #else
    static let python = resources.appending(path: "python-x86_64/bin/python3")
    #endif
    static let ffmpeg = resources.appending(path: "ffmpeg")
    static let licenses = resources.appending(path: "licenses")
    static let about = (try? String(contentsOf: resources.appending(path: "app/chordmaker/__init__.py"), encoding: .utf8)) ?? ""

    static let version = said("__version__")
    static let repository = "https://" + said("REPOSITORY")
    static let donations = "https://" + said("DONATIONS")

    static func said(_ name: String) -> String {
        let line = about.split(separator: "\n").first { $0.hasPrefix(name + " = ") }
        return line?.split(separator: "\"").dropFirst().first.map(String.init) ?? ""
    }
}

/// The app while it runs. window.py has the other end of the conversation.
final class Server {
    enum Said {
        case open(url: String)
        case devices(Devices)
        case shelf(Shelf)
        case plan(Plan)
        /// How much of the songs is copied, from 0 to 1.
        case copying(Double)
        /// They could not be copied, and why.
        case notCopied(String)
        /// The folder of the songs is not there. The app waits for `useFolder`.
        case lost(folder: String, usual: String)
        /// Something else already answers at that address.
        case taken(String)
        /// Why it is about to end on its own, if it can say it.
        case failed(String)
        case line(String)
        case ended
    }

    private let process = Process(), requests = Pipe()
    private(set) var url: String?

    /// `hear` is called on the main thread.
    func start(devices: Bool, hear: @escaping (Said) -> Void) throws {
        let answers = Pipe(), errors = Pipe()
        process.executableURL = Inside.python
        // Alone, without what the person may have for another Python, and without writing inside the app: that would break its signature.
        process.arguments = ["-I", "-B", "-u", "-X", "utf8", "-m", "chordmaker", "--window", "--no-browser"] + (devices ? ["--lan"] : [])
        var environment = ProcessInfo.processInfo.environment
        environment["IMAGEIO_FFMPEG_EXE"] = Inside.ffmpeg.path
        environment["NUMBA_CACHE_DIR"] = URL.cachesDirectory.appending(path: "Harmoscope").path
        environment["LC_ALL"] = Texts.language // the Finder does not say it
        process.environment = environment
        process.qualityOfService = .userInitiated
        (process.standardInput, process.standardOutput, process.standardError) = (requests, answers, errors)
        try process.run()
        Self.read(errors) { hear(.line($0)) }
        Self.read(answers, then: { hear(.ended) }) { [weak self] line in
            let said = Self.understand(line)
            if case .open(let url) = said { self?.url = url }
            hear(said)
        }
    }

    private static func read(_ pipe: Pipe, then end: @escaping () -> Void = {}, line: @escaping (String) -> Void) {
        Thread.detachNewThread {
            var rest = Data()
            while case let piece = pipe.fileHandleForReading.availableData, !piece.isEmpty {
                rest += piece
                while let stop = rest.firstIndex(of: 10) {
                    let text = String(decoding: rest[rest.startIndex..<stop], as: UTF8.self)
                    rest = Data(rest[rest.index(after: stop)...])
                    DispatchQueue.main.async { line(text) }
                }
            }
            DispatchQueue.main.async(execute: end)
        }
    }

    private static func understand(_ line: String) -> Said {
        guard line.hasPrefix("{"), let said = try? JSONSerialization.jsonObject(with: Data(line.utf8)) as? [String: Any] else { return .line(line) }
        if let why = said["failed"] as? String { return .failed(why) }
        if let url = said["taken"] as? String { return .taken(url) }
        if let url = said["url"] as? String { return .open(url: url) }
        if let share = said["moving"] as? Int { return .copying(Double(share) / 100) }
        if let why = said["unmoved"] as? String { return .notCopied(why) }
        if let folder = said["lost"] as? String { return .lost(folder: folder, usual: said["usual"] as? String ?? "") }
        if let shelf = try? JSONDecoder().decode(Shelf.self, from: Data(line.utf8)) { return .shelf(shelf) }
        if let plan = try? JSONDecoder().decode(Plan.self, from: Data(line.utf8)) { return .plan(plan) }
        if let now = try? JSONDecoder().decode(Devices.self, from: Data(line.utf8)) { return .devices(now) }
        return .line(line)
    }

    func letDevicesIn(_ yes: Bool) { tell(yes ? "devices on" : "devices off") }
    func look(at folder: String) { tell("songs look " + folder) }
    func takeSongs(to folder: String) { tell("songs take " + folder) }
    func useFolder(_ folder: String) { tell("songs use " + folder) }
    func forgetCopy() { tell("songs clear") }

    private func tell(_ request: String) {
        try? requests.fileHandleForWriting.write(contentsOf: Data((request + "\n").utf8)) // if it has just ended, that is known apart
    }

    /// How many things it is listening to for the person, which would be lost.
    func busy() -> Int {
        guard let url, let tasks = Self.ask(url + "/api/work") else { return 0 }
        return (try? JSONSerialization.jsonObject(with: tasks) as? [Any])?.count ?? 0
    }

    static func isHarmoscope(_ url: String) -> Bool { ask(url + "/api/version")?.starts(with: Data("{\"version\":".utf8)) == true }

    private static func ask(_ address: String) -> Data? {
        guard let url = URL(string: address) else { return nil }
        let how = URLSessionConfiguration.ephemeral
        how.connectionProxyDictionary = [:]
        how.timeoutIntervalForResource = 3
        let done = DispatchSemaphore(value: 0)
        var answer: Data?
        URLSession(configuration: how).dataTask(with: url) { data, _, _ in
            answer = data
            done.signal()
        }.resume()
        done.wait()
        return answer
    }

    /// When its requests end, so does the app. It is the same if this program disappears.
    func stop() { try? requests.fileHandleForWriting.close() }
}
