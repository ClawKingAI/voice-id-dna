import Cocoa

@main
struct StudioMain {
    @MainActor static func main() {
        if CommandLine.arguments.contains("--self-test") {
            Task { @MainActor in
                do {
                    try await selfTest()
                    exit(0)
                } catch {
                    let failure = (error as? LaunchFailure) ?? .startup
                    FileHandle.standardError.write(Data((failure.rawValue + "\n").utf8))
                    exit(1)
                }
            }
            dispatchMain()
        }

        let app = NSApplication.shared
        let delegate = StudioApp()
        app.setActivationPolicy(.regular)
        app.delegate = delegate
        withExtendedLifetime(delegate) { app.run() }
    }
}
