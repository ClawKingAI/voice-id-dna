import Foundation

// This path never creates a window or opens the owner's writing folder.
private final class NoRedirects: NSObject, URLSessionTaskDelegate {
    func urlSession(_ session: URLSession, task: URLSessionTask,
                    willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil)
    }
}

private struct Probe {
    let endpoint: Endpoint
    let session = URLSession(configuration: .ephemeral, delegate: NoRedirects(), delegateQueue: nil)

    func check(_ path: String, body: [String: Any]? = nil, key: String? = nil) async throws -> Data {
        var request = URLRequest(url: endpoint.base.appendingPathComponent(path), timeoutInterval: 10)
        if let body {
            request.httpMethod = "POST"
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            request.setValue(endpoint.base.absoluteString, forHTTPHeaderField: "Origin")
            request.setValue(key, forHTTPHeaderField: "X-Studio")
            request.httpBody = try JSONSerialization.data(withJSONObject: body)
        }
        let (bytes, response) = try await session.data(for: request)
        guard (response as? HTTPURLResponse)?.statusCode == 200, !bytes.isEmpty
        else { throw LaunchFailure.connection }
        return bytes
    }

    func verify() async throws {
        defer { session.invalidateAndCancel() }
        let html = try await check("/")
        guard String(decoding: html, as: UTF8.self).contains("Voice ID DNA") else { throw LaunchFailure.loading }
        _ = try await check("media/mark.svg")
        guard let source = Bundle.main.resourceURL?.appendingPathComponent("Runtime/studio") else {
            throw LaunchFailure.runtime
        }
        let assets = try FileManager.default.contentsOfDirectory(at: source, includingPropertiesForKeys: nil)
        let client = assets.filter { ["js", "css"].contains($0.pathExtension) }
        for file in client {
            let bytes = try await check("studio/" + file.lastPathComponent)
            guard bytes == (try Data(contentsOf: file)) else { throw LaunchFailure.loading }
        }
        print("Studio page, mark and \(client.count) scripts and styles served on loopback.")
        let login = try await check("api/login", body: ["token": endpoint.launch.fragment ?? ""])
        guard let receipt = try JSONSerialization.jsonObject(with: login) as? [String: Any],
              let key = receipt["session"] as? String else { throw LaunchFailure.privacy }
        let state = try await check("api/state", body: ["register": "customer", "demo": true], key: key)
        guard let data = try JSONSerialization.jsonObject(with: state) as? [String: Any],
              let user = data["user"] as? [String: Any], user["role"] as? String == "owner",
              data["demo"] as? Bool == true, data["register"] as? String == "customer",
              let contexts = data["contexts"] as? [Any], contexts.count == 4
        else { throw LaunchFailure.loading }
        print("Owner sign-in and four demo contexts verified.")
    }
}

@MainActor
func selfTest() async throws {
    let server = try LocalStudio(disposable: true)
    defer { server.stop() }
    let endpoint = try await server.start()
    try await Probe(endpoint: endpoint).verify()
    server.stop()
    guard !server.running else { throw LaunchFailure.connection }
    print("Temporary server stopped.")
}
