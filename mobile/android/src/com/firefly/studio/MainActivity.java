package com.firefly.studio;

import android.app.Activity;
import android.app.PendingIntent;
import android.content.*;
import android.hardware.usb.*;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.os.storage.StorageManager;
import android.os.storage.StorageVolume;
import android.provider.DocumentsContract;
import android.provider.Settings;
import android.database.Cursor;
import android.webkit.*;
import android.util.Base64;
import org.json.*;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.*;

public class MainActivity extends Activity {
    private WebView web;
    private UsbManager manager;
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private static final String PERMISSION = "com.firefly.studio.USB_PERMISSION";
    private int exportId;
    private byte[] exportData;
    private int drivePickerId;
    private StorageManager storageManager;
    private StorageManager.StorageVolumeCallback storageCallback;
    private final BroadcastReceiver receiver = new BroadcastReceiver() {
        @Override public void onReceive(Context context, Intent intent) {
            if (web != null) web.evaluateJavascript("window.ffUsbChanged && window.ffUsbChanged()",null);
        }
    };
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(0xff101116); getWindow().setNavigationBarColor(0xff101116);
        manager = (UsbManager)getSystemService(USB_SERVICE);
        storageManager = (StorageManager)getSystemService(STORAGE_SERVICE);
        if(android.os.Build.VERSION.SDK_INT>=30) {
            storageCallback=new StorageManager.StorageVolumeCallback() {
                @Override public void onStateChanged(StorageVolume volume) { notifyStorageChanged(); }
            };
            storageManager.registerStorageVolumeCallback(getMainExecutor(),storageCallback);
        }
        web = new WebView(this); web.setBackgroundColor(0xff101116);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true); settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false); settings.setAllowContentAccess(false);
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) { return true; }
            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                Uri uri=request.getUrl();
                if (!"https".equals(uri.getScheme()) || !"studio.firefly.local".equals(uri.getHost()))
                    return new WebResourceResponse("text/plain","UTF-8",new ByteArrayInputStream(new byte[0]));
                String path=uri.getPath();
                if(path==null || !path.matches("/[a-zA-Z0-9._/-]+") || path.contains(".."))
                    return new WebResourceResponse("text/plain","UTF-8",new ByteArrayInputStream(new byte[0]));
                try {
                    String type=path.endsWith(".js")||path.endsWith(".mjs")?"application/javascript":path.endsWith(".wasm")?"application/wasm":path.endsWith(".json")?"application/json":path.endsWith(".css")?"text/css":path.endsWith(".html")?"text/html":"application/octet-stream";
                    return new WebResourceResponse(type,"UTF-8",getAssets().open(path.substring(1)));
                } catch(IOException e) { return new WebResourceResponse("text/plain","UTF-8",404,"Not Found",null,new ByteArrayInputStream(new byte[0])); }

            }
        });
        web.addJavascriptInterface(new Object() {
            @JavascriptInterface public void postMessage(String message) { worker.submit(() -> dispatch(message)); }
        }, "FireflyNative");
        android.widget.FrameLayout root=new android.widget.FrameLayout(this);
        root.setBackgroundColor(0xff101116);
        root.addView(web,new android.widget.FrameLayout.LayoutParams(-1,-1));
        root.setOnApplyWindowInsetsListener((view,insets) -> {
            if(android.os.Build.VERSION.SDK_INT>=30) {
                android.graphics.Insets safe=insets.getInsets(android.view.WindowInsets.Type.systemBars() | android.view.WindowInsets.Type.displayCutout());
                android.graphics.Insets ime=insets.getInsets(android.view.WindowInsets.Type.ime());
                view.setPadding(safe.left,safe.top,safe.right,Math.max(safe.bottom,ime.bottom));
            } else view.setPadding(insets.getSystemWindowInsetLeft(),insets.getSystemWindowInsetTop(),insets.getSystemWindowInsetRight(),insets.getSystemWindowInsetBottom());
            return insets;
        });
        setContentView(root);
        IntentFilter filter = new IntentFilter(PERMISSION);
        filter.addAction(UsbManager.ACTION_USB_DEVICE_ATTACHED); filter.addAction(UsbManager.ACTION_USB_DEVICE_DETACHED);
        if (android.os.Build.VERSION.SDK_INT >= 33) registerReceiver(receiver,filter,Context.RECEIVER_NOT_EXPORTED);
        else registerReceiver(receiver,filter);
        web.loadUrl("https://studio.firefly.local/index.html");
    }
    private void notifyStorageChanged() {
        if(web!=null)web.evaluateJavascript("window.ffUsbChanged && window.ffUsbChanged()",null);
    }
    @Override protected void onResume() { super.onResume();notifyStorageChanged(); }
    private void resolve(int id, Object result, String error) {
        try {
            JSONObject response = new JSONObject();
            if(error != null) response.put("error",error); else response.put("result",result);
            String script="window.ffResolve("+id+","+response+")";
            runOnUiThread(() -> { if(web != null) web.evaluateJavascript(script,null); });
        } catch(JSONException ignored) {}
    }
    private boolean matches(UsbDevice d) { return d.getVendorId()==0x1209 && d.getProductId()==1; }
    private UsbDevice find(String serial) throws Exception {
        if (!serial.matches("[0-9A-F]{24}")) throw new IOException("Select a full runtime serial number");
        UsbDevice found=null;
        for(UsbDevice d:manager.getDeviceList().values()) if(matches(d) && manager.hasPermission(d) && serial.equals(d.getSerialNumber())) {
            if(found!=null) throw new IOException("Multiple matching boards"); found=d;
        }
        if(found==null || !"FireFLY".equals(found.getManufacturerName()) || !"FireFLY Runtime".equals(found.getProductName()))
            throw new IOException("Selected FireFLY runtime is disconnected or USB access is missing");
        return found;
    }
    private void dispatch(String message) {
        int id=0;
        try {
            JSONObject request=new JSONObject(message); id=request.getInt("id");
            JSONObject args=request.getJSONObject("args"); String method=request.getString("method"); Object result;
            switch(method) {
                case "info": {
                    String saved=getPreferences(MODE_PRIVATE).getString("workspace",null);
                    result=new JSONObject().put("platform","android").put("directUsb",true).put("mountedDrive",true).put("automaticDrive",android.os.Build.VERSION.SDK_INT>=30).put("workspace",saved==null?JSONObject.NULL:new JSONObject(saved)); break;
                }
                case "driveStatus": result=driveStatus();break;
                case "drivePermission": {
                    if(android.os.Build.VERSION.SDK_INT<30)throw new IOException("Choose the USB folder on this Android version");
                    runOnUiThread(()->startActivity(new Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,Uri.parse("package:"+getPackageName()))));
                    result=new JSONObject().put("status","requested");break;
                }
                case "driveChoose": {
                    final int requestId=id;
                    runOnUiThread(()->{
                        if(drivePickerId!=0||exportData!=null){resolve(requestId,null,"A file picker is already open");return;}
                        drivePickerId=requestId;
                        startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE)
                            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION|Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION),43);
                    });return;
                }
                case "driveUpload":
                case "driveFactory": {
                    boolean factory=method.equals("driveFactory");
                    byte[] bytes=factory?Protocol.factoryCommand():Base64.decode(args.getString("base64"),Base64.DEFAULT);
                    if(!factory)Protocol.validate(bytes);
                    Drive selected=null;
                    for(Drive drive:mountedDrives())if(drive.id.equals(args.getString("drive")))selected=drive;
                    if(selected==null)throw new IOException("Selected USB drive is disconnected or access is missing. Find the drive again.");
                    if(selected.root!=null)MountedDrive.write(selected.root,bytes,factory);
                    else writeTree(selected.tree,bytes,factory);
                    result=new JSONObject().put("status","transferred").put("verified",false)
                        .put("detail",factory?"FACTORY.UF2 written to the USB drive. The board may disconnect for WCH recovery.":"Sketch.uf2 written and flushed to the USB drive. Check the running sketch; installation was not read back.");break;
                }
                case "saveWorkspace": {
                    if(args.toString().length()>65000)throw new IOException("Workspace too large");
                    JSONObject saved=new JSONObject();
                    for(String key:new String[]{"source","profile","aiEndpoint","aiModel"})saved.put(key,args.optString(key));
                    getPreferences(MODE_PRIVATE).edit().putString("workspace",saved.toString()).apply();
                    result=new JSONObject().put("saved",true); break;
                }
                case "agentHttp": result=http(args,true); break;
                case "usbList": {
                    JSONArray list=new JSONArray();
                    for(UsbDevice d:manager.getDeviceList().values()) if(matches(d)) {
                        boolean allowed=manager.hasPermission(d);
                        list.put(new JSONObject().put("id",d.getDeviceName()).put("name","FireFLY Runtime")
                            .put("serial",allowed?d.getSerialNumber():JSONObject.NULL));
                    }
                    result=new JSONObject().put("devices",list); break;
                }
                case "usbPermission": {
                    UsbDevice device=manager.getDeviceList().get(args.getString("device"));
                    if(device==null || !matches(device)) throw new IOException("Board disconnected");
                    Intent permission=new Intent(PERMISSION).setPackage(getPackageName());
                    PendingIntent pending=PendingIntent.getBroadcast(this,0,permission,PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
                    manager.requestPermission(device,pending); result=new JSONObject().put("status","requested"); break;
                }
                case "usbUpload": {
                    byte[] data=Base64.decode(args.getString("base64"),Base64.DEFAULT); Protocol.validate(data);
                    UsbDevice device=find(args.getString("serial"));
                    UsbInterface storage=null; UsbEndpoint in=null,out=null;
                    for(int i=0;i<device.getInterfaceCount();i++) {
                        UsbInterface candidate=device.getInterface(i);
                        if(candidate.getId()==2 && candidate.getInterfaceClass()==8 && candidate.getInterfaceSubclass()==6 && candidate.getInterfaceProtocol()==80) storage=candidate;
                    }
                    if(storage==null) throw new IOException("Unexpected USB storage interface");
                    for(int i=0;i<storage.getEndpointCount();i++) {
                        UsbEndpoint endpoint=storage.getEndpoint(i);
                        if(endpoint.getType()==UsbConstants.USB_ENDPOINT_XFER_BULK) {
                            if(endpoint.getAddress()==0x83) in=endpoint;
                            if(endpoint.getAddress()==0x03) out=endpoint;
                        }
                    }
                    if(in==null || out==null) throw new IOException("Unexpected USB endpoints");
                    UsbDeviceConnection connection=manager.openDevice(device);
                    if(connection==null) throw new IOException("Could not open board");
                    final UsbEndpoint input=in, output=out; boolean claimed=false;
                    try {
                        // Only the selected MSC interface is claimed. CDC remains available.
                        if(!connection.claimInterface(storage,true)) throw new IOException("USB storage interface is busy");
                        claimed=true;
                        new Protocol(new Protocol.Link() {
                            public void write(byte[] bytes) throws IOException {
                                if(connection.bulkTransfer(output,bytes,bytes.length,5000)!=bytes.length) throw new IOException("USB write failed; reconnect before retrying");
                            }
                            public byte[] read(int count) throws IOException {
                                byte[] bytes=new byte[count];
                                int length=connection.bulkTransfer(input,bytes,count,5000);
                                if(length!=count) throw new IOException("USB read failed; reconnect before retrying"); return bytes;
                            }
                        }).upload(data);
                    } finally { if(claimed) connection.releaseInterface(storage); connection.close(); }
                    result=new JSONObject().put("status","transferred").put("verified",false)
                        .put("detail","All USB writes acknowledged. Check the running app; flash readback was not performed."); break;
                }
                case "usbFactory": {
                    UsbDevice device=find(args.getString("serial")); UsbDeviceConnection connection=manager.openDevice(device);
                    if(connection==null) throw new IOException("Could not open board");
                    try { if(connection.controlTransfer(0x40,0x44,0,0,null,0,1500)!=0) throw new IOException("Recovery request failed"); }
                    finally { connection.close(); }
                    result=new JSONObject().put("status","requested"); break;
                }
                case "exportFactory":
                case "export": {
                    boolean factory=method.equals("exportFactory");
                    byte[] data=factory?Protocol.factoryCommand():Base64.decode(args.getString("base64"),Base64.DEFAULT);
                    if(!factory) Protocol.validate(data);
                    final int requestId=id;
                    runOnUiThread(() -> {
                        if(exportData!=null||drivePickerId!=0) { resolve(requestId,null,"A file picker is already open"); return; }
                        exportId=requestId; exportData=data;
                        Intent save=new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/octet-stream").putExtra(Intent.EXTRA_TITLE,factory?"FACTORY.UF2":"Sketch.uf2");
                        startActivityForResult(save,42);
                    }); return;
                }
                default: throw new IOException("Unknown native method");
            }
            resolve(id,result,null);
        } catch(Exception e) { resolve(id,null,e.getMessage()==null?e.getClass().getSimpleName():e.getMessage()); }
    }
    private static final class Drive {
        final String id,name;final File root;final Uri tree;
        Drive(File root,String name){this.root=root;this.tree=null;this.id=root.getAbsolutePath();this.name=name;}
        Drive(Uri tree){this.tree=tree;this.root=null;this.id=tree.toString();this.name="FIREFLY · selected USB folder";}
        JSONObject json() throws JSONException{return new JSONObject().put("id",id).put("name",name);}
    }
    private java.util.List<Drive> mountedDrives() {
        java.util.List<Drive> drives=new java.util.ArrayList<>();
        if(android.os.Build.VERSION.SDK_INT>=30&&Environment.isExternalStorageManager()) {
            for(StorageVolume volume:storageManager.getStorageVolumes()) {
                if(!volume.isRemovable()||volume.isEmulated()||!Environment.MEDIA_MOUNTED.equals(volume.getState()))continue;
                File root=volume.getDirectory();if(root==null)continue;
                try { MountedDrive.identify(root);drives.add(new Drive(root,"FIREFLY · "+volume.getDescription(this))); }
                catch(Exception ignored) {} // Unrelated volumes are never offered as upload destinations.
            }
            return drives;
        }
        String saved=getPreferences(MODE_PRIVATE).getString("usbFolder",null);
        if(saved!=null)try{Uri tree=Uri.parse(saved);identifyTree(tree);drives.add(new Drive(tree));}catch(Exception ignored){}
        return drives;
    }
    private JSONObject driveStatus() throws JSONException {
        JSONArray drives=new JSONArray();for(Drive drive:mountedDrives())drives.put(drive.json());
        boolean needsAccess=android.os.Build.VERSION.SDK_INT>=30&&!Environment.isExternalStorageManager()&&drives.length()==0;
        return new JSONObject().put("drives",drives).put("needsAccess",needsAccess).put("detail",drives.length()>0?
            "FireFLY USB drive found. Ready to write UF2 files.":needsAccess?
            "Enable drive access once to find mounted USB drives automatically. You can also choose only the USB folder.":
            "No supported FireFLY drive is mounted. Connect the board, then refresh.");
    }
    private Uri treeFile(Uri tree,String name) throws IOException {
        Uri children=DocumentsContract.buildChildDocumentsUriUsingTree(tree,DocumentsContract.getTreeDocumentId(tree));
        try(Cursor cursor=getContentResolver().query(children,new String[]{DocumentsContract.Document.COLUMN_DOCUMENT_ID,DocumentsContract.Document.COLUMN_DISPLAY_NAME},null,null,null)) {
            if(cursor==null)throw new IOException("USB folder is unavailable");
            int count=0;Uri found=null;
            while(cursor.moveToNext()) {
                if(++count>256)throw new IOException("Unexpected USB drive contents");
                if(name.equalsIgnoreCase(cursor.getString(1))) {
                    if(found!=null)throw new IOException("Ambiguous USB file name");
                    found=DocumentsContract.buildDocumentUriUsingTree(tree,cursor.getString(0));
                }
            }
            return found;
        }
    }
    private void identifyTree(Uri tree) throws IOException {
        Uri info=treeFile(tree,"INFO_UF2.TXT");if(info==null)throw new IOException("Choose the FIREFLY drive folder containing INFO_UF2.TXT");
        try(InputStream input=getContentResolver().openInputStream(info)) {
            if(input==null)throw new IOException("Could not read board information");MountedDrive.readIdentity(input);
        }
    }
    private void writeTree(Uri tree,byte[] bytes,boolean factory) throws IOException {
        if(!factory)Protocol.validate(bytes);
        else if(!java.util.Arrays.equals(bytes,Protocol.factoryCommand()))throw new IOException("Invalid factory command");
        identifyTree(tree);String name=factory?"FACTORY.UF2":"Sketch.uf2";
        Uri target=treeFile(tree,name);
        if(target==null)target=DocumentsContract.createDocument(getContentResolver(),DocumentsContract.buildDocumentUriUsingTree(tree,DocumentsContract.getTreeDocumentId(tree)),"application/octet-stream",name);
        if(target==null)throw new IOException("Could not create UF2 on the USB drive");
        android.os.ParcelFileDescriptor descriptor=getContentResolver().openFileDescriptor(target,"rwt");
        if(descriptor==null)throw new IOException("Could not open USB file");
        try(android.os.ParcelFileDescriptor.AutoCloseOutputStream output=new android.os.ParcelFileDescriptor.AutoCloseOutputStream(descriptor)) {
            output.write(bytes);output.flush();output.getFD().sync();
        }
    }
    private JSONObject http(JSONObject args,boolean agent) throws Exception {
        URL url=new URL(agent?args.getString("endpoint"):args.getString("base")+args.getString("path"));
        String host=url.getHost();
        String[] parts=host.split("\\."); boolean ipv4=parts.length==4;
        for(String part:parts) {
            if(!part.matches("[0-9]{1,3}")) { ipv4=false; break; }
            if(Integer.parseInt(part)>255) { ipv4=false; break; }
        }
        boolean local=host.equals("localhost") || host.equals("127.0.0.1") || host.equals("::1") || host.equals("[::1]") || host.endsWith(".local") ||
            (ipv4 && (parts[0].equals("10") || (parts[0].equals("192")&&parts[1].equals("168")) || (parts[0].equals("172")&&Integer.parseInt(parts[1])>=16&&Integer.parseInt(parts[1])<=31)));
        if(!(url.getProtocol().equals("https") || (url.getProtocol().equals("http")&&local)) || url.getUserInfo()!=null || url.getQuery()!=null || url.getRef()!=null)
            throw new IOException("Use HTTPS or an HTTP address on your trusted private network");
        if(!agent && !args.getString("path").matches("/v1/(health|sdk|build|agent|devices|upload|factory)")) throw new IOException("Invalid bridge method");
        HttpURLConnection connection=(HttpURLConnection)url.openConnection();
        connection.setInstanceFollowRedirects(false); connection.setConnectTimeout(10000); connection.setReadTimeout(850000);
        connection.setRequestMethod("POST"); connection.setDoOutput(true);
        connection.setRequestProperty("Content-Type","application/json");
        String key=args.getString(agent?"apiKey":"token");
        if(!key.isEmpty()) connection.setRequestProperty("Authorization","Bearer "+key);
        try {
            byte[] body=args.getJSONObject("body").toString().getBytes(StandardCharsets.UTF_8);
            try(OutputStream stream=connection.getOutputStream()) { stream.write(body); }
            int status=connection.getResponseCode();
            if(status<200 || status>=300) throw new IOException("HTTP "+status+" from "+(agent?"AI endpoint":"bridge")+". Check the address, credentials, and server.");
            try(InputStream stream=connection.getInputStream(); ByteArrayOutputStream bytes=new ByteArrayOutputStream()) {
                byte[] buffer=new byte[8192]; int count;
                while((count=stream.read(buffer))!=-1) { bytes.write(buffer,0,count); if(bytes.size()>1000000) throw new IOException("Response too large"); }
                return new JSONObject(bytes.toString("UTF-8"));
            }
        } finally { connection.disconnect(); }
    }
    @Override protected void onActivityResult(int request,int result,Intent intent) {
        super.onActivityResult(request,result,intent);
        if(request==43&&drivePickerId!=0) {
            final int id=drivePickerId;drivePickerId=0;
            if(result!=RESULT_OK||intent==null||intent.getData()==null){try{resolve(id,new JSONObject().put("status","cancelled"),null);}catch(Exception ignored){}return;}
            final Uri tree=intent.getData();final int flags=intent.getFlags()&(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
            worker.submit(()->{
                try {
                    identifyTree(tree);
                    getContentResolver().takePersistableUriPermission(tree,flags);
                    getPreferences(MODE_PRIVATE).edit().putString("usbFolder",tree.toString()).apply();
                    resolve(id,new JSONObject().put("status","selected").put("detail","USB folder remembered. Future uploads write straight to this drive."),null);
                }catch(Exception error){resolve(id,null,error.getMessage());}
            });return;
        }
        if(request!=42 || exportData==null) return;
        byte[] bytes=exportData; int id=exportId; exportData=null;
        if(result!=RESULT_OK || intent==null || intent.getData()==null) { try { resolve(id,new JSONObject().put("status","cancelled"),null); } catch(Exception ignored){} return; }
        Uri uri=intent.getData();
        worker.submit(() -> {
            try(OutputStream output=getContentResolver().openOutputStream(uri,"wt")) {
                if(output==null) throw new IOException("Could not open export destination"); output.write(bytes); output.flush();
                resolve(id,new JSONObject().put("status","exported").put("detail","UF2 saved. Export does not verify that the board installed it."),null);
            } catch(Exception error) { resolve(id,null,error.getMessage()); }
        });
    }
    @Override protected void onDestroy() {
        unregisterReceiver(receiver); worker.shutdownNow();
        if(android.os.Build.VERSION.SDK_INT>=30&&storageCallback!=null)storageManager.unregisterStorageVolumeCallback(storageCallback);
        if(web!=null) { web.removeJavascriptInterface("FireflyNative"); web.destroy(); web=null; }
        super.onDestroy();
    }
}
