package top.fangtuo.app;

import android.content.ContentValues;
import android.content.Context;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.provider.MediaStore;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.util.Base64;
import android.webkit.WebView;
import android.widget.Toast;

import androidx.webkit.JavaScriptReplyProxy;
import androidx.webkit.WebMessageCompat;
import androidx.webkit.WebViewCompat;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/**
 * 页面和原生之间的桥（对端是 assets/bridge.js）。
 * 朗读走系统 TextToSpeech；下载把 base64 写进系统「下载」目录。
 * 所有 WebMessage 回调都在主线程，TTS 的进度回调在 binder 线程，统一 post 回主线程。
 */
final class Bridge implements WebViewCompat.WebMessageListener, TextToSpeech.OnInitListener {
    private final Context ctx;
    private final Handler main = new Handler(Looper.getMainLooper());
    private final TextToSpeech tts;
    private int state = 0;                         // 0 初始化中，1 可用，-1 不可用
    private final List<JavaScriptReplyProxy> waitingVoices = new ArrayList<>();
    private final List<Runnable> waitingSpeak = new ArrayList<>();
    private final Map<String, JavaScriptReplyProxy> owners = new HashMap<>();
    private final Map<String, Integer> lastChunk = new HashMap<>();

    Bridge(Context ctx) {
        this.ctx = ctx.getApplicationContext();
        tts = new TextToSpeech(this.ctx, this);
    }

    @Override
    public void onInit(int status) {
        main.post(() -> {
            state = status == TextToSpeech.SUCCESS ? 1 : -1;
            if (state == 1) tts.setOnUtteranceProgressListener(progress);
            String voices = voicesJson();
            for (JavaScriptReplyProxy p : waitingVoices) reply(p, voices);
            waitingVoices.clear();
            for (Runnable r : waitingSpeak) r.run();
            waitingSpeak.clear();
        });
    }

    @Override
    public void onPostMessage(WebView view, WebMessageCompat message, Uri sourceOrigin,
                              boolean isMainFrame, JavaScriptReplyProxy proxy) {
        JSONObject m;
        try { m = new JSONObject(message.getData()); } catch (Exception e) { return; }
        switch (m.optString("t")) {
            case "init":
                if (state == 0) waitingVoices.add(proxy); else reply(proxy, voicesJson());
                break;
            case "speak":
                if (state == 0) waitingSpeak.add(() -> speak(m, proxy)); else speak(m, proxy);
                break;
            case "stop":
                stop();
                break;
            case "save":
                save(m, proxy);
                break;
        }
    }

    void stop() {
        owners.clear();
        lastChunk.clear();
        waitingSpeak.clear();
        if (state == 1) tts.stop();
    }

    void shutdown() {
        stop();
        tts.shutdown();
    }

    // ---------------------------------------------------------------- 朗读

    private void speak(JSONObject m, JavaScriptReplyProxy proxy) {
        String id = m.optString("id");
        if (state != 1) { event(proxy, "error", id, "synthesis-unavailable"); return; }

        Voice voice = findVoice(m.optString("voice"));
        String lang = m.optString("lang");
        if (voice != null) {
            tts.setVoice(voice);
        } else {
            Locale loc = lang.isEmpty() ? Locale.getDefault() : Locale.forLanguageTag(lang.replace('_', '-'));
            int r = tts.setLanguage(loc);
            if (r < TextToSpeech.LANG_AVAILABLE) { event(proxy, "error", id, "language-unavailable"); return; }
        }
        tts.setSpeechRate(clamp((float) m.optDouble("rate", 1), 0.1f, 4f));
        tts.setPitch(clamp((float) m.optDouble("pitch", 1), 0.1f, 2f));
        Bundle params = new Bundle();
        params.putFloat(TextToSpeech.Engine.KEY_PARAM_VOLUME, clamp((float) m.optDouble("volume", 1), 0f, 1f));

        // 引擎单次输入有上限，长文按空白切开，第一段开读算 start，最后一段读完算 end
        List<String> parts = split(m.optString("text"), TextToSpeech.getMaxSpeechInputLength() - 1);
        owners.clear();
        lastChunk.clear();
        owners.put(id, proxy);
        lastChunk.put(id, parts.size() - 1);
        for (int i = 0; i < parts.size(); i++) {
            int r = tts.speak(parts.get(i), i == 0 ? TextToSpeech.QUEUE_FLUSH : TextToSpeech.QUEUE_ADD,
                    params, id + "#" + i);
            if (r != TextToSpeech.SUCCESS) {
                owners.remove(id);
                event(proxy, "error", id, "synthesis-failed");
                return;
            }
        }
    }

    private final UtteranceProgressListener progress = new UtteranceProgressListener() {
        @Override public void onStart(String uid) { main.post(() -> chunkEvent(uid, "start")); }
        @Override public void onDone(String uid) { main.post(() -> chunkEvent(uid, "end")); }
        @Override public void onError(String uid) { main.post(() -> chunkEvent(uid, "error")); }
        @Override public void onError(String uid, int code) { main.post(() -> chunkEvent(uid, "error")); }
        @Override public void onStop(String uid, boolean interrupted) { /* 停止由页面发起，页面自己发事件 */ }
    };

    private void chunkEvent(String uid, String kind) {
        int hash = uid.lastIndexOf('#');
        if (hash < 0) return;
        String id = uid.substring(0, hash);
        int n = Integer.parseInt(uid.substring(hash + 1));
        JavaScriptReplyProxy p = owners.get(id);
        if (p == null) return;
        Integer last = lastChunk.get(id);
        if (kind.equals("start")) {
            if (n == 0) event(p, "start", id, null);
        } else if (kind.equals("end")) {
            if (last != null && n == last) { owners.remove(id); event(p, "end", id, null); }
        } else {
            owners.remove(id);
            event(p, "error", id, "synthesis-failed");
        }
    }

    private Voice findVoice(String name) {
        if (name.isEmpty() || state != 1) return null;
        try {
            Set<Voice> all = tts.getVoices();
            if (all == null) return null;
            for (Voice v : all) if (v.getName().equals(name)) return v;
        } catch (Exception ignored) { }
        return null;
    }

    private String voicesJson() {
        JSONArray list = new JSONArray();
        if (state == 1) {
            try {
                Set<Voice> all = tts.getVoices();
                Voice def = tts.getDefaultVoice();
                if (all != null) for (Voice v : all) {
                    if (v.getFeatures() != null
                            && v.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED)) continue;
                    JSONObject o = new JSONObject();
                    o.put("name", v.getName());
                    o.put("lang", v.getLocale().toLanguageTag());
                    o.put("local", !v.isNetworkConnectionRequired());
                    o.put("default", def != null && def.getName().equals(v.getName()));
                    list.put(o);
                }
            } catch (Exception ignored) { }
        }
        JSONObject o = new JSONObject();
        try { o.put("t", "voices"); o.put("list", list); } catch (Exception ignored) { }
        return o.toString();
    }

    private void event(JavaScriptReplyProxy p, String t, String id, String error) {
        JSONObject o = new JSONObject();
        try {
            o.put("t", t);
            o.put("id", id);
            if (error != null) o.put("error", error);
        } catch (Exception ignored) { }
        reply(p, o.toString());
    }

    private static void reply(JavaScriptReplyProxy p, String s) {
        try { p.postMessage(s); } catch (Exception ignored) { }   // 页面已经跳走
    }

    private static float clamp(float v, float lo, float hi) {
        if (Float.isNaN(v)) return 1f;
        return Math.max(lo, Math.min(hi, v));
    }

    private static List<String> split(String text, int max) {
        List<String> out = new ArrayList<>();
        while (text.length() > max) {
            int cut = text.lastIndexOf(' ', max);
            if (cut <= max / 2) cut = max;
            out.add(text.substring(0, cut));
            text = text.substring(cut).trim();
        }
        out.add(text);
        return out;
    }

    // ---------------------------------------------------------------- 下载

    private void save(JSONObject m, JavaScriptReplyProxy proxy) {
        String name = m.optString("name", "download").replaceAll("[\\\\/:*?\"<>|]", "_");
        if (name.isEmpty()) name = "download";
        String mime = m.optString("mime", "application/octet-stream");
        try {
            byte[] data = Base64.decode(m.optString("data"), Base64.DEFAULT);
            if (Build.VERSION.SDK_INT >= 29) {
                ContentValues cv = new ContentValues();
                cv.put(MediaStore.Downloads.DISPLAY_NAME, name);
                cv.put(MediaStore.Downloads.MIME_TYPE, mime);
                cv.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
                Uri uri = ctx.getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, cv);
                if (uri == null) throw new IllegalStateException();
                try (OutputStream os = ctx.getContentResolver().openOutputStream(uri)) { os.write(data); }
                toast("已保存到「下载」：" + name);
            } else {
                File dir = ctx.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
                File f = new File(dir, name);
                try (OutputStream os = new FileOutputStream(f)) { os.write(data); }
                toast("已保存：" + f.getAbsolutePath());
            }
            reply(proxy, "{\"t\":\"saved\"}");
        } catch (Exception e) {
            toast("保存失败");
            reply(proxy, "{\"t\":\"save-failed\"}");
        }
    }

    private void toast(String s) { Toast.makeText(ctx, s, Toast.LENGTH_LONG).show(); }
}
