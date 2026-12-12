import Foundation

@main struct MountedDriveTest {
    static func require(_ condition: Bool) { precondition(condition) }
    static func reject(_ action: () throws -> Void) throws {
        do { try action() } catch { return }
        fatalError("Unexpected acceptance")
    }
    static func main() throws {
        let sketch = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))
        let factory = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[2]))
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        defer { try? FileManager.default.removeItem(at: root) }
        let info = root.appendingPathComponent("INFO_UF2.TXT"), target = root.appendingPathComponent("Sketch.uf2")
        let identity = Data("UF2 Bootloader FireFLY Runtime 0.2.0\r\nModel: FireFLY CH32X035F8U6\r\nBoard-ID: CH32X035-FireFLY-castellated-v1\r\n".utf8)
        try reject { try MountedDrive.write(root, data: sketch, factory: false) }
        try identity.write(to: info)
        try MountedDrive.write(root, data: sketch, factory: false)
        require(try Data(contentsOf: target) == sketch)
        try MountedDrive.write(root, data: factory, factory: true)
        require(try Data(contentsOf: root.appendingPathComponent("FACTORY.UF2")) == factory)
        var corrupt = sketch; corrupt[32] ^= 1
        try reject { try MountedDrive.write(root, data: corrupt, factory: false) }
        try reject { try MountedDrive.write(root, data: sketch, factory: true) }
        require(try Data(contentsOf: target) == sketch)
        try Data("UF2 Bootloader unrelated board".utf8).write(to: info)
        try reject { try MountedDrive.write(root, data: sketch, factory: false) }
        try identity.write(to: info)
        try FileManager.default.removeItem(at: target)
        try FileManager.default.createSymbolicLink(at: target, withDestinationURL: info)
        try reject { try MountedDrive.write(root, data: sketch, factory: false) }
        require(try FileManager.default.contentsOfDirectory(atPath: root.path).count == 3)
        try reject { try MountedDrive.validateIdentity(Data(repeating: 0, count: 4097)) }
        print("iOS mounted drive: exact sketch/factory writes, identity validation, corrupt image rejection, symlink rejection")
    }
}
