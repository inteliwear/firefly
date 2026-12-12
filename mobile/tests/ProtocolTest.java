import com.firefly.studio.Protocol;
import java.nio.file.*;
import java.nio.*;
import java.util.*;
import java.io.*;

public class ProtocolTest {
    static void expectFailure(byte[] data) throws Exception {
        try { Protocol.validate(data); throw new AssertionError("Accepted corrupt UF2"); } catch(IOException expected) {}
    }
    public static void main(String[] args) throws Exception {
        byte[] data=Files.readAllBytes(Path.of(args[0]));
        Protocol.validate(data);
        for(int offset:new int[]{0,8,12,24,28,32,80,288,508}) {
            byte[] bad=data.clone(); bad[offset]^=1; expectFailure(bad);
        }
        expectFailure(Arrays.copyOf(data,data.length-1)); expectFailure(Protocol.factoryCommand());
        if(!Arrays.equals(Protocol.factoryCommand(),Files.readAllBytes(Path.of(args[1])))) throw new AssertionError("Factory command differs from resident protocol");
        List<Integer> opcodes=new ArrayList<>();
        new Protocol(new Protocol.Link() {
            int tag; byte[] response;
            public void write(byte[] bytes) {
                if(bytes.length!=31)return;
                tag=ByteBuffer.wrap(bytes,4,4).order(ByteOrder.LITTLE_ENDIAN).getInt();
                int op=bytes[15]&255; opcodes.add(op);
                if(op==0x12) {
                    response=new byte[36]; System.arraycopy("FireFLY ".getBytes(),0,response,8,8); System.arraycopy("Resident UF2    ".getBytes(),0,response,16,16);
                } else if(op==0x25) response=ByteBuffer.allocate(8).putInt(8191).putInt(512).array();
            }
            public byte[] read(int count) { return count==13?ByteBuffer.allocate(13).order(ByteOrder.LITTLE_ENDIAN).putInt(0x53425355).putInt(tag).putInt(0).put((byte)0).array():response; }
        }).upload(data);
        if(!opcodes.equals(List.of(0x12,0x25,0x2A,0x2A))) throw new AssertionError("Unexpected command sequence: "+opcodes);
        try {
            new Protocol(new Protocol.Link() { public void write(byte[] b) {} public byte[] read(int n) { return new byte[n]; }}).upload(data);
            throw new AssertionError("Accepted invalid BOT status");
        } catch(IOException expected) {}
        System.out.println("Android protocol: valid image, corrupt images, factory command, ordered MSC upload, and bad status checked");
    }
}
