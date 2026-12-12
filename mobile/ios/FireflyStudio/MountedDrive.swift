import Foundation

/// The virtual UF2 disk consumes writes; avoid atomic writes through temporary files.
enum MountedDrive {
    static func failure(_ text: String) -> NSError {
        NSError(domain: "FireFLY.Drive", code: 1, userInfo: [NSLocalizedDescriptionKey: text])
    }
    static func validateIdentity(_ data: Data) throws {
        guard data.count <= 4096, let text = String(data: data, encoding: .utf8) else { throw failure("Invalid board information") }
        let lines = text.replacingOccurrences(of: "\r", with: "").components(separatedBy: "\n")
        guard lines.contains(where: { $0.hasPrefix("UF2 Bootloader FireFLY Runtime ") }),
              lines.contains("Model: FireFLY CH32X035F8U6"),
              lines.contains("Board-ID: CH32X035-FireFLY-castellated-v1") else {
            throw failure("Choose the FIREFLY drive folder containing INFO_UF2.TXT")
        }
    }
    static func identify(_ root: URL) throws {
        guard try root.resourceValues(forKeys: [.isDirectoryKey]).isDirectory == true else { throw failure("Drive folder is unavailable") }
        let info = root.appendingPathComponent("INFO_UF2.TXT")
        guard try info.resourceValues(forKeys: [.isSymbolicLinkKey]).isSymbolicLink != true else { throw failure("Invalid board information file") }
        let handle = try FileHandle(forReadingFrom: info)
        defer { try? handle.close() }
        try validateIdentity(try handle.read(upToCount: 4097) ?? Data())
    }
    static func write(_ root: URL, data: Data, factory: Bool) throws {
        if factory {
            guard data == UF2.factoryCommand() else { throw failure("Invalid factory command") }
        } else { try UF2.validate(data) }
        try identify(root)
        let target = root.appendingPathComponent(factory ? "FACTORY.UF2" : "Sketch.uf2")
        if (try? target.resourceValues(forKeys: [.isSymbolicLinkKey]))?.isSymbolicLink == true { throw failure("Invalid destination") }
        // No .atomic: the drive must receive only the intended UF2 file.
        try data.write(to: target, options: [])
        let handle = try FileHandle(forWritingTo: target)
        defer { try? handle.close() }
        try handle.synchronize()
    }
}
