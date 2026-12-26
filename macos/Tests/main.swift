import Foundation

let origin = "http://127.0.0.1:41312"
let fragment = "#" + UUID().uuidString
let endpoint = try Endpoint(origin + "/" + fragment)
let others = [
    "https://127.0.0.1:41312/", "http://127.0.0.1/", "http://127.0.0.2:41312/",
    "http://127.0.0.1:0/", "http://127.0.0.1:99999/", "http://localhost:41312/",
    "file:///tmp/", "http://user@127.0.0.1:41312/"
]
for address in others {
    precondition((try? Endpoint(address + fragment)) == nil)
    precondition(!endpoint.allows(URL(string: address)))
}
for invalid in [origin + "/", origin + "/?leak=token" + fragment, origin + "/app" + fragment] {
    precondition((try? Endpoint(invalid)) == nil)
}
precondition(!endpoint.allows(URL(string: "http://127.0.0.1:40000/")))
precondition(!endpoint.allows(URL(string: "blob:" + origin + "/file")))
precondition(!endpoint.allows(URL(string: "blob:http://127.0.0.1:41211/file"), download: true))
precondition(endpoint.allows(URL(string: "blob:" + origin + "/file"), download: true))
precondition(endpoint.allows(URL(string: origin + "/api/state")))
precondition(endpoint.base.absoluteString == origin)
print("Local address and download policy passed.")

let files = FileManager.default
let testDir = files.temporaryDirectory.appendingPathComponent(UUID().uuidString)
try files.createDirectory(at: testDir, withIntermediateDirectories: false)
defer { try? files.removeItem(at: testDir) }
let output = testDir.appendingPathComponent("guide.md")
let content = Data("First guide".utf8)
let transfer = try ExportFile(output: output)
precondition(!files.fileExists(atPath: transfer.staging.path))
try content.write(to: transfer.staging)
try transfer.commit()
transfer.clean()
let result = try Data(contentsOf: output)
precondition(result == content)
let canceled = try ExportFile(output: output)
try Data("partial".utf8).write(to: canceled.staging)
canceled.clean()
let afterCancel = try Data(contentsOf: output)
precondition(afterCancel == content)
let replacement = try ExportFile(output: output)
let next = Data("Replacement".utf8)
try next.write(to: replacement.staging)
try replacement.commit()
replacement.clean()
let afterReplace = try Data(contentsOf: output)
precondition(afterReplace == next)
print("New export, cancellation and file replacement passed.")
