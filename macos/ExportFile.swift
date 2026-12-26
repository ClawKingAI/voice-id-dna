import Foundation

/// WebKit requires a fresh URL. Stage the bytes on the target volume so a
/// canceled export never overwrites a file chosen in the native Save panel.
struct ExportFile {
    private let scratch: URL
    private let output: URL
    private let replace: Bool
    var staging: URL { scratch.appendingPathComponent("export") }

    init(output: URL) throws {
        let files = FileManager.default
        self.output = output
        replace = files.fileExists(atPath: output.path)
        scratch = try files.url(for: .itemReplacementDirectory, in: .userDomainMask,
                                appropriateFor: output, create: true)
    }

    func commit() throws {
        try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: staging.path)
        if replace {
            _ = try FileManager.default.replaceItemAt(output, withItemAt: staging,
                                                      options: .usingNewMetadataOnly)
        } else {
            try FileManager.default.moveItem(at: staging, to: output)
        }
    }

    func clean() {
        do { try FileManager.default.removeItem(at: scratch) }
        catch { NSLog("Could not remove a temporary export folder.") }
    }
}
