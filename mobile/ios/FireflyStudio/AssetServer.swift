import Foundation
import Network

// An on-device, loopback-only static asset origin for Web Workers and Wasm.
// This never compiles remotely and is not reachable from another machine.
final class AssetServer {
    private var listener: NWListener?
    private let queue = DispatchQueue(label: "com.firefly.studio.assets")
    private let root: URL
    private(set) var port: UInt16?
    init(root: URL) { self.root = root.standardizedFileURL }
    func start(_ ready: @escaping (Result<URL, Error>) -> Void) {
        do {
            let parameters = NWParameters.tcp
            parameters.requiredLocalEndpoint = .hostPort(host: "127.0.0.1", port: .any)
            let listener = try NWListener(using: parameters)
            self.listener = listener
            listener.stateUpdateHandler = { [weak self] state in
                switch state {
                case .ready:
                    guard let port = listener.port?.rawValue else { return }
                    self?.port = port
                    DispatchQueue.main.async { ready(.success(URL(string: "http://127.0.0.1:\(port)/index.html")!)) }
                case let .failed(error):
                    DispatchQueue.main.async { ready(.failure(error)) }
                default: break
                }
            }
            listener.newConnectionHandler = { [weak self] connection in
                connection.start(queue: self?.queue ?? .global())
                self?.receive(connection, accumulated: Data())
            }
            listener.start(queue: queue)
        } catch { ready(.failure(error)) }
    }
    private func receive(_ connection: NWConnection, accumulated: Data) {
        connection.receive(minimumIncompleteLength: 1, maximumLength: 8192) { [weak self] data, _, complete, error in
            guard let self else { connection.cancel(); return }
            var request = accumulated
            if let data { request.append(data) }
            guard request.count <= 8192, error == nil else { connection.cancel(); return }
            if request.range(of: Data("\r\n\r\n".utf8)) == nil {
                if complete { connection.cancel() } else { self.receive(connection, accumulated: request) }
                return
            }
            let line = String(data: request, encoding: .utf8)?.components(separatedBy: "\r\n").first ?? ""
            let parts = line.split(separator: " ")
            guard parts.count == 3, parts[0] == "GET", let path = URLComponents(string: "http://127.0.0.1" + String(parts[1]))?.path else {
                self.send(connection, status: "405 Method Not Allowed", data: Data(), mime: "text/plain"); return
            }
            let file = self.root.appendingPathComponent(path == "/" ? "index.html" : String(path.dropFirst())).standardizedFileURL
            guard file.path.hasPrefix(self.root.path + "/"), let bytes = try? Data(contentsOf: file, options: .mappedIfSafe) else {
                self.send(connection, status: "404 Not Found", data: Data(), mime: "text/plain"); return
            }
            let types = ["html":"text/html", "js":"application/javascript", "mjs":"application/javascript", "css":"text/css", "json":"application/json", "wasm":"application/wasm", "png":"image/png", "svg":"image/svg+xml", "webmanifest":"application/manifest+json"]
            self.send(connection, status: "200 OK", data: bytes, mime: types[file.pathExtension] ?? "application/octet-stream")
        }
    }
    private func send(_ connection: NWConnection, status: String, data: Data, mime: String) {
        let header = "HTTP/1.1 \(status)\r\nContent-Type: \(mime)\r\nContent-Length: \(data.count)\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\nConnection: close\r\n\r\n"
        connection.send(content: Data(header.utf8), completion: .contentProcessed { error in
            if error != nil { connection.cancel(); return }
            connection.send(content: data, completion: .contentProcessed { _ in connection.cancel() })
        })
    }
    deinit { listener?.cancel() }
}
