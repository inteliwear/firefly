import Foundation

@main struct UF2Test {
    static func main() throws {
        let data = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))
        try UF2.validate(data)
        for offset in [0,8,12,24,28,32,80,288,508] {
            var damaged = data; damaged[offset] ^= 1
            do { try UF2.validate(damaged); fatalError("Accepted corrupt UF2") } catch {}
        }
        do { try UF2.validate(UF2.factoryCommand()); fatalError("Accepted recovery as app") } catch {}
        let canonical = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[2]))
        guard UF2.factoryCommand() == canonical else { fatalError("Factory command differs") }
        print("iOS protocol: valid image, corrupt images, and exact factory command checked")
    }
}
