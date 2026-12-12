import com.firefly.studio.MountedDrive;
import java.nio.file.*;
import java.util.*;

public class MountedDriveTest {
    static final byte[] identity=("UF2 Bootloader FireFLY Runtime 0.2.0\r\nModel: FireFLY CH32X035F8U6\r\nBoard-ID: CH32X035-FireFLY-castellated-v1\r\n").getBytes(java.nio.charset.StandardCharsets.UTF_8);
    interface Action{void run() throws Exception;}
    static void reject(Action action) throws Exception{try{action.run();}catch(java.io.IOException expected){return;}throw new AssertionError("Unexpected acceptance");}
    public static void main(String[] args) throws Exception {
        byte[] sketch=Files.readAllBytes(Path.of(args[0])),factory=Files.readAllBytes(Path.of(args[1]));
        Path root=Files.createTempDirectory("firefly-drive-test-");
        try {
            reject(()->MountedDrive.write(root.toFile(),sketch,false));
            Files.write(root.resolve("INFO_UF2.TXT"),identity);
            MountedDrive.write(root.toFile(),sketch,false);
            if(!Arrays.equals(Files.readAllBytes(root.resolve("Sketch.uf2")),sketch))throw new AssertionError("UF2 mismatch");
            MountedDrive.write(root.toFile(),factory,true);
            if(!Arrays.equals(Files.readAllBytes(root.resolve("FACTORY.UF2")),factory))throw new AssertionError("Factory mismatch");
            byte[] corrupt=sketch.clone();corrupt[32]^=1;
            reject(()->MountedDrive.write(root.toFile(),corrupt,false));
            reject(()->MountedDrive.write(root.toFile(),sketch,true));
            if(!Arrays.equals(Files.readAllBytes(root.resolve("Sketch.uf2")),sketch))throw new AssertionError("Rejected image modified drive");
            Files.writeString(root.resolve("INFO_UF2.TXT"),new String(identity).replace("Board-ID: CH32X035", "Board-ID: OTHER"));
            reject(()->MountedDrive.write(root.toFile(),sketch,false));
            Files.write(root.resolve("INFO_UF2.TXT"),identity);
            Files.delete(root.resolve("Sketch.uf2"));Files.createSymbolicLink(root.resolve("Sketch.uf2"),root.resolve("INFO_UF2.TXT"));
            reject(()->MountedDrive.write(root.toFile(),sketch,false));
            if(Files.list(root).count()!=3)throw new AssertionError("Temporary files left on drive");
            MountedDrive.validateIdentity(identity);
            reject(()->MountedDrive.validateIdentity(new byte[4097]));
            System.out.println("Android mounted drive: exact sketch/factory writes, identity validation, corrupt image rejection, symlink rejection");
        }finally{try(var paths=Files.walk(root)){for(Path path:paths.sorted(Comparator.reverseOrder()).toList())Files.deleteIfExists(path);}}
    }
}
