import Foundation

enum LaunchFailure: String, Error {
    case runtime = "This copy is missing part of the studio. Rebuild it from the full project folder."
    case python = "Voice ID DNA needs Python 3.10 or newer. Install it for this Mac, then try again."
    case connection = "The local studio stopped responding. Quit and reopen Voice ID DNA to start a new session."
    case privacy = "The local sign-in could not be verified. Close this window and try again."
    case startup = "Close any other copy of Voice ID DNA. Check that your home folder is writable, then try again."
    case loading = "The studio page could not open. Quit and reopen Voice ID DNA to try again."
}

struct Endpoint {
    let launch: URL
    let base: URL

    init(_ value: String) throws {
        guard let url = URL(string: value),
              let port = url.port, (1...65535).contains(port),
              let origin = URL(string: "http://127.0.0.1:\(port)"),
              let token = url.fragment, !token.isEmpty,
              token.range(of: "^[a-zA-Z0-9_-]+$", options: .regularExpression) != nil,
              value == origin.absoluteString + "/#" + token
        else { throw LaunchFailure.privacy }
        launch = url
        base = origin
    }

    func allows(_ url: URL?, download: Bool = false) -> Bool {
        guard let url else { return false }
        if download && url.scheme == "blob" {
            return url.absoluteString.hasPrefix("blob:" + base.absoluteString + "/")
        }
        return url.scheme == "http" && url.host == "127.0.0.1" &&
            url.port == base.port && url.user == nil && url.password == nil
    }
}

@MainActor
final class LocalStudio {
    private let files = FileManager.default
    private let bundleLock: FileHandle
    private let runtime: URL
    private let scratch: URL
    private let home: URL
    private var child: Process?
    private var signInFile: URL { scratch.appendingPathComponent("launch") }
    var running: Bool { child?.isRunning == true }

    init(disposable: Bool = false) throws {
        guard let root = Bundle.main.resourceURL?.appendingPathComponent("Runtime"),
              FileManager.default.isReadableFile(atPath: root.appendingPathComponent("voiceid/server.py").path)
        else { throw LaunchFailure.runtime }
        let info = Bundle.main.bundleURL.appendingPathComponent("Contents/Info.plist")
        bundleLock = try FileHandle(forReadingFrom: info)
        guard flock(bundleLock.fileDescriptor, LOCK_SH | LOCK_NB) == 0 else { throw LaunchFailure.startup }
        runtime = root
        scratch = files.temporaryDirectory.appendingPathComponent("VoiceID-" + UUID().uuidString)
        home = disposable ? scratch : files.homeDirectoryForCurrentUser
        try files.createDirectory(at: scratch, withIntermediateDirectories: false,
                                  attributes: [.posixPermissions: 0o700])
    }

    private func process(_ path: String, _ arguments: [String]) -> Process {
        let job = Process()
        job.executableURL = URL(fileURLWithPath: path)
        job.arguments = arguments
        job.currentDirectoryURL = runtime
        job.environment = [
            "HOME": home.path, "TMPDIR": scratch.path, "LANG": "en_US.UTF-8",
            "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
        ]
        job.standardOutput = FileHandle.nullDevice
        job.standardError = FileHandle.nullDevice
        job.standardInput = FileHandle.nullDevice
        return job
    }

    private func findPython() async throws -> String {
        let options = ["/opt/homebrew/bin/python3", "/usr/local/bin/python3",
                       "/Library/Frameworks/Python.framework/Versions/Current/bin/python3",
                       "/usr/bin/python3"]
        for path in options where files.isExecutableFile(atPath: path) {
            let job = process(path, ["-ISB", "-c", "import sys; sys.exit(sys.version_info < (3, 10))"])
            child = job
            do { try job.run() } catch { continue }
            for _ in 0..<150 where job.isRunning {
                try await Task.sleep(nanoseconds: 20_000_000)
            }
            if job.isRunning { job.terminate(); continue }
            if job.terminationStatus == 0 { return path }
        }
        throw LaunchFailure.python
    }

    func start() async throws -> Endpoint {
        let python = try await findPython()
        try Task.checkCancellation()
        let job = process(python, [
            "-E", "-s", "-S", "-B", "-m", "voiceid.server", "--port", "0",
            "--url-file", signInFile.path, "--parent-pid", String(getpid())
        ])
        child = job
        try job.run()
        for _ in 0..<300 {
            try await Task.sleep(nanoseconds: 50_000_000)
            guard job.isRunning else { throw LaunchFailure.startup }
            if files.fileExists(atPath: signInFile.path) {
                let attrs = try files.attributesOfItem(atPath: signInFile.path)
                guard attrs[.type] as? FileAttributeType == .typeRegular,
                      attrs[.posixPermissions] as? Int == 0o600 else { throw LaunchFailure.privacy }
                let line = try String(contentsOf: signInFile, encoding: .utf8)
                guard !line.isEmpty else { continue }
                try files.removeItem(at: signInFile)
                return try Endpoint(line.trimmingCharacters(in: .whitespacesAndNewlines))
            }
        }
        throw LaunchFailure.connection
    }

    func stop() {
        if let job = child, job.isRunning {
            job.terminate()
            for _ in 0..<40 where job.isRunning { usleep(10_000) }
            if job.isRunning { kill(job.processIdentifier, SIGKILL) }
            job.waitUntilExit()
        }
        if files.fileExists(atPath: scratch.path) {
            do { try files.removeItem(at: scratch) }
            catch { NSLog("Could not remove the temporary Voice ID DNA folder.") }
        }
    }
}
