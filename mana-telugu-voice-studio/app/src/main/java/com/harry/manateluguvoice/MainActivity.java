package com.harry.manateluguvoice;
import android.app.Activity;
import android.os.Bundle;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.JavascriptInterface;
import android.speech.tts.TextToSpeech;
import android.speech.tts.Voice;
import android.speech.tts.UtteranceProgressListener;
import org.json.JSONArray;
import org.json.JSONObject;
import java.util.Locale;
import java.util.Set;

public class MainActivity extends Activity {
    private WebView web;
    private TextToSpeech tts;
    private boolean ready = false;
    @Override public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        web = new WebView(this);
        web.setWebViewClient(new WebViewClient());
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(true);
        web.addJavascriptInterface(new TtsBridge(), "AndroidTTS");
        setContentView(web);
        tts = new TextToSpeech(this, status -> {
            ready = status == TextToSpeech.SUCCESS;
            if (ready) tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                @Override public void onStart(String id) {}
                @Override public void onDone(String id) { runJs("window.nativeSpeechDone && window.nativeSpeechDone();"); }
                @Override public void onError(String id) { runJs("window.nativeSpeechDone && window.nativeSpeechDone();"); }
            });
            runJs("window.nativeTtsReady && window.nativeTtsReady();");
        });
        web.loadUrl("file:///android_asset/index.html");
    }
    private void runJs(String script) { runOnUiThread(() -> { if (web != null) web.evaluateJavascript(script, null); }); }
    private class TtsBridge {
        @JavascriptInterface public String getVoicesJson() {
            JSONArray arr = new JSONArray();
            if (!ready || tts == null) return arr.toString();
            Set<Voice> available = tts.getVoices();
            if (available != null) for (Voice v : available) try {
                JSONObject o = new JSONObject();
                o.put("name", v.getName());
                o.put("lang", v.getLocale().toLanguageTag());
                o.put("quality", v.getQuality());
                arr.put(o);
            } catch (Exception ignored) {}
            return arr.toString();
        }
        @JavascriptInterface public boolean speak(String text, String lang, String voiceName, float rate, float pitch) {
            if (!ready || tts == null || text == null || text.trim().isEmpty()) return false;
            runOnUiThread(() -> {
                try {
                    boolean selected = false;
                    if (voiceName != null && !voiceName.isEmpty() && tts.getVoices() != null)
                        for (Voice v : tts.getVoices()) if (voiceName.equals(v.getName())) { tts.setVoice(v); selected = true; break; }
                    if (!selected) tts.setLanguage("te".equals(lang) ? new Locale("te", "IN") : new Locale("en", "IN"));
                    tts.setSpeechRate(Math.max(0.5f, Math.min(2.0f, rate)));
                    tts.setPitch(Math.max(0.5f, Math.min(2.0f, pitch)));
                    tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "mana-" + System.currentTimeMillis());
                } catch (Exception e) { runJs("window.nativeSpeechDone && window.nativeSpeechDone();"); }
            });
            return true;
        }
        @JavascriptInterface public void stop() { if (tts != null) runOnUiThread(() -> tts.stop()); }
    }
    @Override protected void onDestroy() {
        if (tts != null) { tts.stop(); tts.shutdown(); }
        if (web != null) web.destroy();
        super.onDestroy();
    }
}