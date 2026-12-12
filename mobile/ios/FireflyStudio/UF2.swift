import Foundation

enum UF2 {
    static func word(_ data: Data, _ offset: Int) -> UInt32 {
        (0..<4).reduce(0) { $0 | UInt32(data[offset + $1]) << ($1 * 8) }
    }
    static func factoryCommand() -> Data {
        var data = Data(repeating: 0, count: 512)
        let words: [UInt32] = [0x0A324655, 0x9E5D5157, 0x2001, 0, 32, 0, 1, 0x9CB1D728]
        for (i, word) in words.enumerated() {
            for j in 0..<4 { data[i * 4 + j] = UInt8(truncatingIfNeeded: word >> (j * 8)) }
        }
        let token = Data("FireFLY factory ISP request v1\r\n".utf8)
        data.replaceSubrange(32..<(32 + token.count), with: token)
        for j in 0..<4 { data[508+j] = UInt8(truncatingIfNeeded: UInt32(0x0AB16F30) >> (j*8)) }
        return data
    }
    static func validate(_ data: Data) throws {
        func fail() -> NSError { NSError(domain: "FireFLY", code: 1, userInfo: [NSLocalizedDescriptionKey: "Invalid FireFLY application UF2"] ) }
        guard !data.isEmpty, data.count % 512 == 0, data.count <= 151 * 512 else { throw fail() }
        let count = data.count / 512, tag = word(data, 288)
        var image = Data()
        for i in 0..<count {
            let p = i * 512
            let expected: [UInt32] = [0x0A324655, 0x9E5D5157, 0x2000, UInt32(0x6000+i*256), 256, UInt32(i), UInt32(count), 0x9CB1D728]
            guard expected.enumerated().allSatisfy({ word(data, p + $0.offset * 4) == $0.element }), word(data,p+288) == tag, word(data,p+508) == 0x0AB16F30 else { throw fail() }
            image.append(data.subdata(in: (p+32)..<(p+288)))
        }
        let size = Int(word(image,8))
        guard word(image,0) == 0x31504146, word(image,4) == 1, (64...38656).contains(size), (size+255)/256 == count, word(image,48) == tag else { throw fail() }
        image.replaceSubrange(48..<52, with: [0,0,0,0])
        var crc: UInt32 = 0xFFFFFFFF
        for byte in image.prefix(size) {
            crc ^= UInt32(byte)
            for _ in 0..<8 { crc = (crc >> 1) ^ ((crc & 1) == 1 ? 0xEDB88320 : 0) }
        }
        guard crc ^ 0xFFFFFFFF == tag else { throw fail() }
    }
}
