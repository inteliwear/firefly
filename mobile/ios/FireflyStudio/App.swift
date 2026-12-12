import UIKit
import WebKit
import UniformTypeIdentifiers

@main
class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?
    func application(_ application: UIApplication, didFinishLaunchingWithOptions options: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        let window = UIWindow(frame: UIScreen.main.bounds)
        window.rootViewController = StudioController()
        window.overrideUserInterfaceStyle = .dark
        window.makeKeyAndVisible()
        self.window = window
        return true
    }
}

enum StudioError: LocalizedError {
    case message(String)
    var errorDescription: String? { if case let .message(text) = self { return text }; return nil }
}

// No redirect can forward a pairing token or AI key to a different origin.
final class NoRedirect: NSObject, URLSessionTaskDelegate {
    func urlSession(_ session: URLSession, task: URLSessionTask,
                    willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil)
    }
}

class StudioController: UIViewController, WKScriptMessageHandler, WKNavigationDelegate, UIDocumentPickerDelegate {
    private var web: WKWebView!
    private var assets: AssetServer!
    private var exportRequest: Int?
    private var exportFolder: URL?
    private var driveRequest: Int?
    private let redirectDelegate = NoRedirect()
    private lazy var session: URLSession = {
        let config = URLSessionConfiguration.ephemeral
        config.timeoutIntervalForRequest = 850
        config.timeoutIntervalForResource = 880
        config.httpCookieStorage = nil
        config.urlCache = nil
        return URLSession(configuration: config, delegate: redirectDelegate, delegateQueue: nil)
    }()
    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = UIColor(red: 16/255, green: 17/255, blue: 22/255, alpha: 1)
        let config = WKWebViewConfiguration()
        config.userContentController.add(self, name: "firefly")
        web = WKWebView(frame: .zero, configuration: config)
        web.navigationDelegate = self
        web.isOpaque = false
        web.backgroundColor = view.backgroundColor
        web.scrollView.backgroundColor = view.backgroundColor
        web.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(web)
        NSLayoutConstraint.activate([
            web.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            web.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor),
            web.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            web.trailingAnchor.constraint(equalTo: view.trailingAnchor)
        ])
        let root = Bundle.main.resourceURL!.appendingPathComponent("shared")
        assets = AssetServer(root: root)
        assets.start { [weak self] result in
            switch result {
            case let .success(url): self?.web.load(URLRequest(url: url))
            case let .failure(error):
                let label = UILabel(); label.text = "Could not open bundled tools: " + error.localizedDescription
                label.textColor = .white; label.numberOfLines = 0; label.frame = self?.view.bounds ?? .zero
                self?.view.addSubview(label)
            }
        }
    }
    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = navigationAction.request.url,
              url.scheme == "http", url.host == "127.0.0.1", url.port == Int(assets.port ?? 0), url.path == "/index.html"
        else { decisionHandler(.cancel); return }
        decisionHandler(.allow)
    }
    private func resolve(_ id: Int, result: [String: Any]? = nil, error: String? = nil) {
        let value: [String: Any] = error.map { ["error": $0] } ?? ["result": result ?? [:]]
        guard let data = try? JSONSerialization.data(withJSONObject: value), let json = String(data: data, encoding: .utf8) else { return }
        web.evaluateJavaScript("window.ffResolve(\(id),\(json))", completionHandler: nil)
    }
    func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
        guard message.frameInfo.isMainFrame,
              let text = message.body as? String, let data = text.data(using: .utf8),
              let request = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let id = request["id"] as? Int, let method = request["method"] as? String,
              let args = request["args"] as? [String: Any] else { return }
        Task { @MainActor in
            do {
                switch method {
                case "info":
                    resolve(id, result: ["platform": "ios", "directUsb": false, "filesUsb": true, "mountedDrive": true, "workspace": UserDefaults.standard.dictionary(forKey: "studio.workspace") ?? [:]])
                case "driveChoose":
                    guard exportRequest == nil, driveRequest == nil else { throw StudioError.message("A file picker is already open") }
                    driveRequest = id
                    let picker = UIDocumentPickerViewController(forOpeningContentTypes: [.folder], asCopy: false)
                    picker.allowsMultipleSelection = false
                    picker.delegate = self
                    present(picker, animated: true)
                case "driveStatus":
                    guard let root = try? savedDrive() else {
                        resolve(id, result: ["drives": [], "detail": "Choose the FIREFLY USB drive folder once."]); break
                    }
                    do {
                        try await accessDrive(root)
                        resolve(id, result: ["drives": [["id": "selected", "name": "FIREFLY · " + root.lastPathComponent]], "detail": "USB folder connected. Ready to write UF2 files."])
                    } catch {
                        resolve(id, result: ["drives": [], "detail": "Saved USB folder is unavailable. Reconnect the drive or choose its folder again."])
                    }
                case "driveUpload", "driveFactory":
                    let factory = method == "driveFactory"
                    let bytes: Data
                    if factory { bytes = UF2.factoryCommand() }
                    else {
                        guard let encoded = args["base64"] as? String, let decoded = Data(base64Encoded: encoded) else { throw StudioError.message("Missing UF2") }
                        try UF2.validate(decoded); bytes = decoded
                    }
                    let root = try savedDrive()
                    try await accessDrive(root, data: bytes, factory: factory)
                    resolve(id, result: ["status": "transferred", "verified": false, "detail": factory ? "FACTORY.UF2 written to the USB drive. The board may disconnect for WCH recovery." : "Sketch.uf2 written and flushed to the USB drive. Check the board's running sketch; installation was not read back."])
                case "saveWorkspace":
                    let allowed = args.filter { ["source", "profile", "aiEndpoint", "aiModel"].contains($0.key) && $0.value is String }
                    guard (allowed["source"] as? String ?? "").utf8.count <= 49152 else { throw StudioError.message("Workspace too large") }
                    UserDefaults.standard.set(allowed, forKey: "studio.workspace")
                    resolve(id, result: ["saved": true])
                case "agentHttp":
                    let result = try await http(args, agent: method == "agentHttp")
                    resolve(id, result: result)
                case "export", "exportFactory":
                    guard exportRequest == nil, driveRequest == nil else { throw StudioError.message("A file picker is already open") }
                    let factory = method == "exportFactory"
                    let bytes: Data
                    if factory { bytes = UF2.factoryCommand() }
                    else {
                        guard let encoded = args["base64"] as? String, let decoded = Data(base64Encoded: encoded) else { throw StudioError.message("Missing UF2") }
                        try UF2.validate(decoded)
                        bytes = decoded
                    }
                    let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
                    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
                    let url = folder.appendingPathComponent(factory ? "FACTORY.UF2" : "Sketch.uf2")
                    try bytes.write(to: url, options: .atomic)
                    exportFolder = folder; exportRequest = id
                    let picker = UIDocumentPickerViewController(forExporting: [url], asCopy: true)
                    picker.delegate = self
                    present(picker, animated: true)
                default: throw StudioError.message("Unknown native method")
                }
            } catch { resolve(id, error: error.localizedDescription) }
        }
    }
    private func savedDrive() throws -> URL {
        guard let bookmark = UserDefaults.standard.data(forKey: "studio.usbFolder") else { throw StudioError.message("Choose the FIREFLY USB drive folder first") }
        var stale = false
        return try URL(resolvingBookmarkData: bookmark, options: [.withoutUI], relativeTo: nil, bookmarkDataIsStale: &stale)
    }
    private func accessDrive(_ root: URL, data: Data? = nil, factory: Bool = false) async throws {
        try await withCheckedThrowingContinuation { (continuation: CheckedContinuation<Void, Error>) in
            DispatchQueue.global(qos: .userInitiated).async {
                let access = root.startAccessingSecurityScopedResource()
                defer { if access { root.stopAccessingSecurityScopedResource() } }
                let coordinator = NSFileCoordinator()
                var coordinationError: NSError?, operationError: Error?
                if let data = data {
                    let target = root.appendingPathComponent(factory ? "FACTORY.UF2" : "Sketch.uf2")
                    coordinator.coordinate(writingItemAt: target, options: .forReplacing, error: &coordinationError) { _ in
                        do { try MountedDrive.write(root, data: data, factory: factory) } catch { operationError = error }
                    }
                } else {
                    coordinator.coordinate(readingItemAt: root, options: [], error: &coordinationError) { url in
                        do { try MountedDrive.identify(url) } catch { operationError = error }
                    }
                }
                if let error = operationError ?? coordinationError { continuation.resume(throwing: error) }
                else { continuation.resume() }
            }
        }
    }
    private func http(_ args: [String: Any], agent: Bool) async throws -> [String: Any] {
        let address: String
        if agent { address = args["endpoint"] as? String ?? "" }
        else {
            let path = args["path"] as? String ?? ""
            guard ["health", "sdk", "build", "agent", "devices", "upload", "factory"].map({"/v1/" + $0}).contains(path) else { throw StudioError.message("Invalid bridge method") }
            address = (args["base"] as? String ?? "") + path
        }
        guard let url = URL(string: address), let host = url.host?.lowercased() else { throw StudioError.message("Invalid server address") }
        let parts = host.split(separator: ".").compactMap { Int($0) }
        let ipv4 = parts.count == 4 && parts.allSatisfy { 0...255 ~= $0 }
        let local = ["localhost", "127.0.0.1", "::1", "[::1]"].contains(host) || host.hasSuffix(".local") ||
            (ipv4 && (parts[0] == 10 || (parts[0] == 192 && parts[1] == 168) || (parts[0] == 172 && (16...31).contains(parts[1]))))
        guard (url.scheme == "https" || (url.scheme == "http" && local)), url.user == nil, url.password == nil, url.query == nil, url.fragment == nil else {
            throw StudioError.message("Use HTTPS or an HTTP address on your trusted private network")
        }
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        if let key = args[agent ? "apiKey" : "token"] as? String, !key.isEmpty {
            request.setValue("Bearer " + key, forHTTPHeaderField: "Authorization")
        }
        request.httpBody = try JSONSerialization.data(withJSONObject: args["body"] as? [String: Any] ?? [:])
        let (data, response) = try await session.data(for: request)
        guard let http = response as? HTTPURLResponse, (200...299).contains(http.statusCode) else {
            throw StudioError.message("HTTP \((response as? HTTPURLResponse)?.statusCode ?? 0) from \(agent ? "AI endpoint" : "bridge"). Check the address, credentials, and server.")
        }
        guard data.count <= 1_000_000, let result = try JSONSerialization.jsonObject(with: data) as? [String: Any] else { throw StudioError.message("Invalid server response") }
        return result
    }
    private func finishExport(_ result: [String: Any]) {
        if let id = exportRequest { resolve(id, result: result) }
        if let folder = exportFolder { try? FileManager.default.removeItem(at: folder) }
        exportFolder = nil; exportRequest = nil
    }
    func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
        if let id = driveRequest {
            driveRequest = nil
            guard let root = urls.first else { resolve(id, result: ["status": "cancelled"]); return }
            Task { @MainActor in
                do {
                    try await accessDrive(root)
                    let access = root.startAccessingSecurityScopedResource()
                    defer { if access { root.stopAccessingSecurityScopedResource() } }
                    let bookmark = try root.bookmarkData(options: [], includingResourceValuesForKeys: nil, relativeTo: nil)
                    UserDefaults.standard.set(bookmark, forKey: "studio.usbFolder")
                    resolve(id, result: ["status": "selected", "detail": "USB folder remembered. Future uploads write straight to this drive."])
                } catch { resolve(id, error: error.localizedDescription) }
            }
            return
        }
        finishExport(["status": "exported", "detail": "UF2 saved through Files. If you chose FIREFLY, the board received the file over USB. Installation is not verified by export."])
    }
    func documentPickerWasCancelled(_ controller: UIDocumentPickerViewController) {
        if let id = driveRequest { driveRequest = nil; resolve(id, result: ["status": "cancelled"]); return }
        finishExport(["status": "cancelled"])
    }
}
