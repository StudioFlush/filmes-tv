package br.studioflush.filmestv;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/**
 * Landing page de filmes para Fire TV: mostra a página (assets/index.html) numa WebView
 * e, ao escolher um filme, abre o link dele no app do streaming.
 */
public class MainActivity extends Activity {

    private WebView web;

    /** Apelido do streaming (usado no filmes.json) -> pacotes do app no Fire TV / Android TV, em ordem de tentativa. */
    private static final Map<String, String[]> APPS = new HashMap<>();
    static {
        APPS.put("netflix",   new String[]{"com.netflix.ninja", "com.netflix.mediaclient"});
        APPS.put("prime",     new String[]{"com.amazon.firebat", "com.amazon.avod", "com.amazon.amazonvideo.livingroom", "com.amazon.avod.thirdpartyclient"});
        APPS.put("disney",    new String[]{"com.disney.disneyplus"});
        APPS.put("max",       new String[]{"com.wbd.stream", "com.hbo.hbonow"});
        APPS.put("hbomax",    new String[]{"com.wbd.stream", "com.hbo.hbonow"});
        APPS.put("globoplay", new String[]{"com.globo.globotv"});
        APPS.put("youtube",   new String[]{"com.amazon.firetv.youtube", "com.google.android.youtube.tv", "com.google.android.youtube"});
        APPS.put("paramount", new String[]{"com.cbs.ott", "com.cbs.app"});
        APPS.put("apple",     new String[]{"com.apple.atve.amazon.appletv", "com.apple.atve.androidtv.appletv"});
        APPS.put("telecine",  new String[]{"com.globo.telecine"});
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        web = new WebView(this);
        web.setBackgroundColor(Color.BLACK);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        web.setWebViewClient(new WebViewClient());
        web.setWebChromeClient(new WebChromeClient());
        web.addJavascriptInterface(new Ponte(), "Android");
        web.setFocusable(true);
        web.setFocusableInTouchMode(true);
        setContentView(web);
        // Quando a área da tela muda (abrindo em tela cheia), a página recalcula a escala.
        web.addOnLayoutChangeListener((v, l, t, r, b, ol, ot, or, ob) -> {
            if (r - l != or - ol || b - t != ob - ot)
                web.evaluateJavascript("window.reescalar && window.reescalar()", null);
        });
        esconderBarras();
        web.loadUrl("file:///android_asset/index.html");
        web.requestFocus();
    }

    @Override
    protected void onResume() {
        super.onResume();
        esconderBarras();
        if (web != null) {
            web.requestFocus();
            // Ao voltar do streaming, a página recarrega a lista (pega troca de filmes sem reabrir o app).
            web.evaluateJavascript("window.aoVoltar && window.aoVoltar()", null);
        }
    }

    private void esconderBarras() {
        getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }

    private boolean instalado(String pacote) {
        try {
            getPackageManager().getPackageInfo(pacote, 0);
            return true;
        } catch (PackageManager.NameNotFoundException e) {
            return false;
        }
    }

    /** Tenta abrir o link no app; se não der, abre só o app; se não houver app, tenta o link em qualquer app. */
    private String abrirFilme(String streaming, String appExtra, String link) {
        String[] pacotes;
        if (appExtra != null && !appExtra.trim().isEmpty()) {
            pacotes = appExtra.split("[,; ]+");
        } else {
            String chave = streaming == null ? "" : streaming.trim().toLowerCase();
            pacotes = APPS.containsKey(chave) ? APPS.get(chave) : new String[0];
        }
        boolean temLink = link != null && !link.trim().isEmpty();

        for (String p : pacotes) {
            if (!instalado(p)) continue;
            if (temLink) {
                try {
                    Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse(link.trim()));
                    i.setPackage(p);
                    i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                    if (p.startsWith("com.netflix")) i.putExtra("source", "30");
                    startActivity(i);
                    return "ok";
                } catch (ActivityNotFoundException | SecurityException ignored) { }
            }
            Intent abrir = getPackageManager().getLeanbackLaunchIntentForPackage(p);
            if (abrir == null) abrir = getPackageManager().getLaunchIntentForPackage(p);
            if (abrir != null) {
                abrir.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(abrir);
                return temLink ? "so_app" : "ok";
            }
        }
        if (temLink) {
            try {
                Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse(link.trim()));
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(i);
                return "ok";
            } catch (ActivityNotFoundException ignored) { }
        }
        return "nao_instalado";
    }

    /** Funções que a página (JavaScript) pode chamar: Android.abrir(...), Android.filmesLocal() etc. */
    private class Ponte {
        @JavascriptInterface
        public String abrir(String streaming, String app, String link) {
            final String[] r = {"erro"};
            final CountDownLatch pronto = new CountDownLatch(1);
            runOnUiThread(() -> {
                try { r[0] = abrirFilme(streaming, app, link); } catch (Exception e) { r[0] = "erro"; }
                pronto.countDown();
            });
            try { pronto.await(3, TimeUnit.SECONDS); } catch (InterruptedException ignored) { }
            return r[0];
        }

        @JavascriptInterface
        public String filmesLocal() {
            try (InputStream in = getAssets().open("filmes.json")) {
                ByteArrayOutputStream out = new ByteArrayOutputStream();
                byte[] b = new byte[8192];
                int n;
                while ((n = in.read(b)) > 0) out.write(b, 0, n);
                return out.toString(StandardCharsets.UTF_8.name());
            } catch (Exception e) {
                return "";
            }
        }

        /** Tamanho real da área do app, em pixels: "largura x altura". */
        @JavascriptInterface
        public String tela() {
            return web.getWidth() + "x" + web.getHeight();
        }

        @JavascriptInterface
        public String versao() {
            try {
                return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
            } catch (Exception e) {
                return "";
            }
        }
    }
}
