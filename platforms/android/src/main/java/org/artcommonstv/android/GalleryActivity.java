package org.artcommonstv.android;

import android.app.Activity;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.View;
import android.webkit.MimeTypeMap;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.Collections;
import java.util.HashMap;
import java.util.Map;

public final class GalleryActivity extends Activity {
    private static final String ASSET_HOST = "appassets.androidplatform.net";
    private static final String ASSET_BASE = "https://" + ASSET_HOST + "/gallery/";
    private static final String GALLERY_URL = ASSET_BASE + "index.html";
    private static final String EXIT_URL = ASSET_BASE + "_native/exit";
    private static final String CONTENT_SECURITY_POLICY = "default-src 'none'; "
            + "script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; "
            + "img-src 'self' https: data:; connect-src 'self' https://media.artcommonstv.rabblelabs.com; "
            + "frame-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'";

    private WebView gallery;

    @Override
    @SuppressWarnings("deprecation")
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);

        gallery = new WebView(this);
        gallery.setBackgroundColor(Color.rgb(18, 18, 20));
        gallery.setFocusableInTouchMode(true);
        WebSettings settings = gallery.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowContentAccess(false);
        settings.setAllowFileAccess(false);
        settings.setAllowFileAccessFromFileURLs(false);
        settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);

        gallery.setWebViewClient(new GalleryClient());
        setContentView(gallery);
        gallery.requestFocus();
        gallery.loadUrl(GALLERY_URL);
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        gallery.evaluateJavascript(
                "window.CommonsTVPlatform && window.CommonsTVPlatform.dispatchBack()",
                handled -> {
                    if (!"true".equals(handled)) {
                        finish();
                    }
                });
    }

    @Override
    protected void onPause() {
        gallery.onPause();
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        gallery.onResume();
    }

    @Override
    protected void onDestroy() {
        setContentView(new View(this));
        gallery.destroy();
        super.onDestroy();
    }

    private final class GalleryClient extends WebViewClient {
        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            String url = request.getUrl().toString();
            if (request.isForMainFrame() && EXIT_URL.equals(url)
                    && GALLERY_URL.equals(view.getUrl())) {
                finish();
            }
            return !request.isForMainFrame() || !GALLERY_URL.equals(url);
        }

        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            Uri url = request.getUrl();
            if (request.isForMainFrame() && !GALLERY_URL.equals(url.toString())) {
                return blocked(403, "Forbidden");
            }
            if (!"https".equals(url.getScheme()) || !ASSET_HOST.equals(url.getAuthority())) {
                return null;
            }

            String path = url.getEncodedPath();
            if (!"GET".equals(request.getMethod()) || path == null
                    || !path.matches("/gallery/(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_.-]+")
                    || path.endsWith("/.") || path.endsWith("/..")) {
                return blocked(404, "Not Found");
            }
            try {
                InputStream data = getAssets().open(path.substring(1));
                String extension = MimeTypeMap.getFileExtensionFromUrl(path);
                String mime = "js".equals(extension) ? "text/javascript"
                        : MimeTypeMap.getSingleton().getMimeTypeFromExtension(extension);
                Map<String, String> headers = new HashMap<>();
                headers.put("X-Content-Type-Options", "nosniff");
                if (request.isForMainFrame()) {
                    headers.put("Content-Security-Policy", CONTENT_SECURITY_POLICY);
                }
                return new WebResourceResponse(mime == null ? "application/octet-stream" : mime,
                        "UTF-8", 200, "OK", headers, data);
            } catch (IOException missingAsset) {
                return blocked(404, "Not Found");
            }
        }
    }

    private static WebResourceResponse blocked(int status, String reason) {
        return new WebResourceResponse("text/plain", "UTF-8", status, reason,
                Collections.emptyMap(), new ByteArrayInputStream(new byte[0]));
    }
}
