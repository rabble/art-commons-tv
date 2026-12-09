package org.artcommonstv.android;

import android.content.Context;
import android.content.res.AssetManager;
import android.graphics.Color;
import android.net.Uri;
import android.view.View;
import android.view.ViewGroup;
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

/**
 * Shared secure WebView host used by both {@link GalleryActivity} and {@link GalleryDreamService}.
 * Serves bundled gallery assets strictly over HTTPS from {@code appassets.androidplatform.net},
 * enforces a strict Content Security Policy, rejects arbitrary URLs and path traversal, and
 * preserves background TV audio by requiring user gesture for media and never requesting audio focus.
 */
final class GalleryWebViewHost {
    static final String ASSET_HOST = "appassets.androidplatform.net";
    static final String ASSET_BASE = "https://" + ASSET_HOST + "/gallery/";
    static final String GALLERY_URL = ASSET_BASE + "index.html";
    static final String SCREENSAVER_URL = GALLERY_URL + "?mode=screensaver";
    static final String EXIT_URL = ASSET_BASE + "_native/exit";

    static final String CONTENT_SECURITY_POLICY = "default-src 'none'; "
            + "script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; "
            + "img-src 'self' https: data:; "
            + "connect-src 'self' https://media.artcommonstv.rabblelabs.com https://artcommonstv.rabblelabs.com; "
            + "frame-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'";

    private static final String ASSET_PATH_PATTERN = "/gallery/(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_.-]+";

    private GalleryWebViewHost() {
    }

    @SuppressWarnings("deprecation")
    static WebView createWebView(Context context, Runnable onExit) {
        WebView gallery = new WebView(context);
        gallery.setBackgroundColor(Color.rgb(18, 18, 20));
        gallery.setFocusable(true);
        gallery.setFocusableInTouchMode(true);

        WebSettings settings = gallery.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowContentAccess(false);
        settings.setAllowFileAccess(false);
        settings.setAllowFileAccessFromFileURLs(false);
        settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        // Never hijack Spotify / Cast / AirPlay background TV audio.
        settings.setMediaPlaybackRequiresUserGesture(true);

        gallery.setWebViewClient(new GalleryClient(context.getAssets(), onExit));
        return gallery;
    }

    @SuppressWarnings("deprecation")
    static void applyImmersiveUi(View decorView) {
        if (decorView == null) {
            return;
        }
        decorView.setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }

    static void dispatchBack(WebView gallery, Runnable onUnhandled) {
        if (gallery == null) {
            if (onUnhandled != null) {
                onUnhandled.run();
            }
            return;
        }
        gallery.evaluateJavascript(
                "window.CommonsTVPlatform && window.CommonsTVPlatform.dispatchBack()",
                handled -> {
                    if (!"true".equals(handled) && onUnhandled != null) {
                        onUnhandled.run();
                    }
                });
    }

    static void destroyWebView(WebView gallery) {
        if (gallery == null) {
            return;
        }
        if (gallery.getParent() instanceof ViewGroup) {
            ((ViewGroup) gallery.getParent()).removeView(gallery);
        }
        gallery.stopLoading();
        gallery.onPause();
        gallery.destroy();
    }

    static boolean isAllowedMainFrameUrl(String url) {
        return GALLERY_URL.equals(url) || SCREENSAVER_URL.equals(url);
    }

    static boolean isValidAssetPath(String path) {
        if (path == null || !path.matches(ASSET_PATH_PATTERN)) {
            return false;
        }
        return !path.contains("..") && !path.endsWith("/.") && !path.endsWith("/..");
    }

    private static final class GalleryClient extends WebViewClient {
        private final AssetManager assets;
        private final Runnable onExit;

        GalleryClient(AssetManager assets, Runnable onExit) {
            this.assets = assets;
            this.onExit = onExit;
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            String url = request.getUrl().toString();
            if (request.isForMainFrame() && EXIT_URL.equals(url)
                    && isAllowedMainFrameUrl(view.getUrl())) {
                if (onExit != null) {
                    onExit.run();
                }
                return true;
            }
            return !request.isForMainFrame() || !isAllowedMainFrameUrl(url);
        }

        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            Uri url = request.getUrl();
            String rawUrl = url.toString();
            if (request.isForMainFrame() && !isAllowedMainFrameUrl(rawUrl)) {
                return blocked(403, "Forbidden");
            }
            if (!"https".equals(url.getScheme()) || !ASSET_HOST.equals(url.getAuthority())) {
                return null;
            }

            String path = url.getEncodedPath();
            if (!"GET".equals(request.getMethod()) || !isValidAssetPath(path)) {
                return blocked(404, "Not Found");
            }
            try {
                InputStream data = assets.open(path.substring(1));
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
