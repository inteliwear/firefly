package com.firefly.studio.test;

import android.app.*;
import android.content.Intent;
import android.os.Bundle;
import android.webkit.WebView;
import android.util.Base64;
import com.firefly.studio.MainActivity;
import com.firefly.studio.Protocol;
import org.json.*;
import java.lang.reflect.Field;
import java.security.MessageDigest;
import java.util.concurrent.*;

/** Integration test of the shipped WebView/worker/assets on real Android hardware.
 * Computes a fixed sketch only; never invokes USB, an AI endpoint, or editor writes.
 */
public class LocalCompilerTest extends Instrumentation {
    @Override public void onCreate(Bundle args) { super.onCreate(args);start(); }
    private String evaluate(WebView web,String expression) throws Exception {
        CountDownLatch latch=new CountDownLatch(1);String[] result={null};
        runOnMainSync(()->web.evaluateJavascript(expression,value->{result[0]=value;latch.countDown();}));
        if(!latch.await(10,TimeUnit.SECONDS))throw new Exception("WebView evaluation timed out");
        return result[0];
    }
    @Override public void onStart() {
        Bundle report=new Bundle();
        try {
            Intent intent=new Intent(getTargetContext(),MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            Activity activity=startActivitySync(intent);waitForIdleSync();
            Field field=MainActivity.class.getDeclaredField("web");field.setAccessible(true);
            WebView web=(WebView)field.get(activity);
            long deadline=System.currentTimeMillis()+90000;
            while(!"true".equals(evaluate(web,"typeof FireflyBuild !== 'undefined'"))) {
                if(System.currentTimeMillis()>deadline)throw new Exception("Bundled app did not initialize");
                Thread.sleep(100);
            }
            String source="#include <Arduino.h>\nstatic uint32_t next;static bool high;void setup(){pinMode(REFERENCE_LED_PB12,OUTPUT);next=millis()+750;}void loop(){if((int32_t)(millis()-next)>=0){high=!high;digitalWrite(REFERENCE_LED_PB12,high);next+=750;}FireFLY.sleepFor(1);}";
            evaluate(web,"window.__compilerIntegrationResult=null;FireflyBuild.build("+JSONObject.quote(source)+",'reference-3v3').then(r=>window.__compilerIntegrationResult=r).catch(e=>window.__compilerIntegrationResult={error:e.message});void 0");
            JSONObject result=null;
            while(result==null) {
                String raw=evaluate(web,"JSON.stringify(window.__compilerIntegrationResult)");
                Object value=new JSONTokener(raw).nextValue();
                if(value instanceof String && !value.equals("null"))result=new JSONObject((String)value);
                if(System.currentTimeMillis()>deadline)throw new Exception("On-device compiler timed out");
                if(result==null)Thread.sleep(100);
            }
            if(!result.optBoolean("ok"))throw new Exception(result.optString("error",result.optString("log")));
            byte[] uf2=Base64.decode(result.getString("uf2"),Base64.DEFAULT);Protocol.validate(uf2);
            byte[] digest=MessageDigest.getInstance("SHA-256").digest(uf2);StringBuilder hash=new StringBuilder();
            for(byte b:digest)hash.append(String.format("%02x",b&255));
            if(!hash.toString().equals(result.getString("sha256")))throw new Exception("Artifact SHA mismatch");
            JSONObject evidence=new JSONObject().put("ok",true).put("compiler",result.getString("compiler"))
                .put("applicationBytes",result.getInt("applicationBytes")).put("uf2Bytes",uf2.length)
                .put("sha256",hash.toString()).put("peakLinearMemory",result.getLong("peakLinearMemory"));
            report.putString("stream","LOCAL_COMPILER_PASS "+evidence);finish(Activity.RESULT_OK,report);
        } catch(Throwable error) {
            report.putString("stream","LOCAL_COMPILER_FAIL "+error);finish(Activity.RESULT_CANCELED,report);
        }
    }
}
