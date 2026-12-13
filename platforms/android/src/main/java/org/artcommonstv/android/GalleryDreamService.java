package org.artcommonstv.android;

import android.service.dreams.DreamService;
import android.view.KeyEvent;
import android.view.Window;
import android.webkit.WebView;

/**
 * Android TV / Google TV / Fire TV screensaver backed by the bundled Art Commons TV gallery.
 * Runs interactively in fullscreen with gentle ambient brightness, preserves background TV audio,
 * and tears down its WebView cleanly when detached.
 */
public final class GalleryDreamService extends DreamService {
    private WebView gallery;
    private boolean detached;

    @Override
    public void onAttachedToWindow() {
        super.onAttachedToWindow();
        detached = false;
        setInteractive(true);
        setFullscreen(true);
        setScreenBright(false);

        Window window = getWindow();
        if (window != null) {
            GalleryWebViewHost.applyImmersiveUi(window.getDecorView());
        }

        gallery = GalleryWebViewHost.createWebView(this, this::finishSafely);
        setContentView(gallery);
        gallery.requestFocus();
        gallery.loadUrl(GalleryWebViewHost.SCREENSAVER_URL);
    }

    @Override
    public void onDreamingStarted() {
        super.onDreamingStarted();
        if (gallery != null) {
            gallery.onResume();
            gallery.requestFocus();
        }
    }

    @Override
    public void onDreamingStopped() {
        if (gallery != null) {
            gallery.onPause();
        }
        super.onDreamingStopped();
    }

    @Override
    public void onDetachedFromWindow() {
        detached = true;
        GalleryWebViewHost.destroyWebView(gallery);
        gallery = null;
        super.onDetachedFromWindow();
    }

    @Override
    public boolean dispatchKeyEvent(KeyEvent event) {
        if (event != null && event.getKeyCode() == KeyEvent.KEYCODE_BACK) {
            if (event.getAction() == KeyEvent.ACTION_DOWN) {
                return true;
            }
            if (event.getAction() == KeyEvent.ACTION_UP && !event.isCanceled()) {
                GalleryWebViewHost.dispatchBack(gallery, this::finishSafely);
                return true;
            }
        }
        return super.dispatchKeyEvent(event);
    }

    private void finishSafely() {
        if (!detached) {
            finish();
        }
    }
}
