package com.firefly.studio;

import java.io.*;
import java.nio.charset.StandardCharsets;

/** Fixed-name writes to an identified FireFLY drive; never creates temporary UF2 files. */
public final class MountedDrive {
    public static void validateIdentity(byte[] data) throws IOException {
        if(data.length>4096)throw new IOException("Board information is too large");
        String text=new String(data,StandardCharsets.UTF_8).replace("\r","");
        boolean runtime=false, model=false, board=false;
        for(String line:text.split("\n")) {
            runtime|=line.startsWith("UF2 Bootloader FireFLY Runtime ");
            model|=line.equals("Model: FireFLY CH32X035F8U6");
            board|=line.equals("Board-ID: CH32X035-FireFLY-castellated-v1");
        }
        if(!runtime||!model||!board)throw new IOException("This folder is not a supported FireFLY runtime drive");
    }
    public static byte[] readIdentity(InputStream input) throws IOException {
        ByteArrayOutputStream bytes=new ByteArrayOutputStream();byte[] buffer=new byte[512];int count;
        while((count=input.read(buffer))!=-1) {
            bytes.write(buffer,0,count);if(bytes.size()>4096)throw new IOException("Board information is too large");
        }
        byte[] result=bytes.toByteArray();validateIdentity(result);return result;
    }
    public static void identify(File root) throws IOException {
        File info=new File(root,"INFO_UF2.TXT");
        if(!root.isDirectory()||!info.getCanonicalFile().getParentFile().equals(root.getCanonicalFile()))
            throw new IOException("Invalid drive folder");
        try(InputStream input=new FileInputStream(info)){readIdentity(input);}
    }
    public static void write(File root,byte[] data,boolean factory) throws IOException {
        if(factory) {
            if(!java.util.Arrays.equals(data,Protocol.factoryCommand()))throw new IOException("Invalid factory command");
        } else Protocol.validate(data);
        identify(root);
        File destination=new File(root,factory?"FACTORY.UF2":"Sketch.uf2");
        if(!destination.getCanonicalFile().equals(new File(root.getCanonicalFile(),destination.getName())))throw new IOException("Invalid destination");
        try(FileOutputStream output=new FileOutputStream(destination,false)) {
            output.write(data);output.flush();output.getFD().sync();
        }
    }
}
