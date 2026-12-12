package com.firefly.studio;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.Arrays;
import java.util.zip.CRC32;

/** Application-only UF2 + Bulk-Only Transport; independent of Android for tests. */
public final class Protocol {
    public interface Link { void write(byte[] bytes) throws IOException; byte[] read(int count) throws IOException; }
    private final Link link;
    private int tag;
    public Protocol(Link link) { this.link = link; }
    public static byte[] factoryCommand() {
        ByteBuffer b=ByteBuffer.allocate(512).order(ByteOrder.LITTLE_ENDIAN);
        b.putInt(0x0A324655).putInt(0x9E5D5157).putInt(0x2001).putInt(0).putInt(32).putInt(0).putInt(1).putInt(0x9CB1D728);
        b.put("FireFLY factory ISP request v1\r\n".getBytes(java.nio.charset.StandardCharsets.US_ASCII));
        b.putInt(508,0x0AB16F30); return b.array();
    }
    private static int u32(byte[] bytes, int offset) {
        return ByteBuffer.wrap(bytes, offset, 4).order(ByteOrder.LITTLE_ENDIAN).getInt();
    }
    public static void validate(byte[] data) throws IOException {
        if (data.length == 0 || data.length % 512 != 0 || data.length > 151 * 512)
            throw new IOException("Expected a FireFLY application UF2");
        int count = data.length / 512, crc = u32(data, 288);
        byte[] image = new byte[count * 256];
        for (int i = 0; i < count; i++) {
            int p = i * 512;
            if (u32(data,p) != 0x0A324655 || u32(data,p+4) != 0x9E5D5157 ||
                u32(data,p+8) != 0x2000 || u32(data,p+12) != 0x6000+i*256 ||
                u32(data,p+16) != 256 || u32(data,p+20) != i || u32(data,p+24) != count ||
                u32(data,p+28) != 0x9CB1D728 || u32(data,p+288) != crc ||
                u32(data,p+508) != 0x0AB16F30) throw new IOException("Wrong board, mixed image, or malformed UF2");
            System.arraycopy(data,p+32,image,i*256,256);
        }
        int size = u32(image,8);
        if (u32(image,0) != 0x31504146 || u32(image,4) != 1 || size < 64 || size > 38656 ||
            (size+255)/256 != count || u32(image,48) != crc)
            throw new IOException("Invalid Runtime SDK application header");
        Arrays.fill(image,48,52,(byte)0);
        CRC32 checksum = new CRC32(); checksum.update(image,0,size);
        if ((int)checksum.getValue() != crc) throw new IOException("Application CRC mismatch");
    }
    public byte[] command(byte[] cdb, byte[] payload, int readSize) throws IOException {
        int currentTag = ++tag;
        ByteBuffer cbw = ByteBuffer.allocate(31).order(ByteOrder.LITTLE_ENDIAN);
        cbw.putInt(0x43425355).putInt(currentTag).putInt(payload == null ? readSize : payload.length);
        cbw.put((byte)(payload == null ? 0x80 : 0)).put((byte)0).put((byte)cdb.length).put(cdb);
        link.write(cbw.array());
        byte[] result = new byte[0];
        if (payload != null) link.write(payload);
        else if (readSize > 0) {
            result = link.read(readSize);
            if (result.length != readSize) throw new IOException("Short USB read");
        }
        byte[] csw = link.read(13);
        if (csw.length != 13 || u32(csw,0) != 0x53425355 || u32(csw,4) != currentTag ||
            u32(csw,8) != 0 || csw[12] != 0) throw new IOException("USB command failed; reconnect the board before retrying");
        return result;
    }
    public void upload(byte[] data) throws IOException {
        validate(data);
        byte[] inquiry = command(new byte[]{0x12,0,0,0,36,0}, null,36);
        if (!Arrays.equals(Arrays.copyOfRange(inquiry,8,16), "FireFLY ".getBytes(java.nio.charset.StandardCharsets.US_ASCII)) ||
            !Arrays.equals(Arrays.copyOfRange(inquiry,16,32), "Resident UF2    ".getBytes(java.nio.charset.StandardCharsets.US_ASCII)))
            throw new IOException("Unexpected USB storage identity");
        byte[] capacity = command(new byte[]{0x25,0,0,0,0,0,0,0,0,0},null,8);
        ByteBuffer cap = ByteBuffer.wrap(capacity).order(ByteOrder.BIG_ENDIAN);
        if (cap.getInt() != 8191 || cap.getInt() != 512) throw new IOException("Unexpected disk capacity");
        for (int i=0; i<data.length; i+=512)
            command(new byte[]{0x2A,0,0,0,0,29,0,0,1,0}, Arrays.copyOfRange(data,i,i+512),0);
    }
}
