package org.artcommonstv.android;

import android.app.Activity;
import android.os.Bundle;
import android.view.View;
import android.webkit.WebView;

public final class GalleryActivity extends Activity {
    private WebView gallery;

    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        GalleryWebViewHost.applyImmersiveUi(getWindow().getDecorView());

        gallery = GalleryWebViewHost.createWebView(this, this::finish);
        setContentView(gallery);
        gallery.requestFocus();
        gallery.loadUrl(GalleryWebViewHost.GALLERY_URL);
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        GalleryWebViewHost.dispatchBack(gallery, this::finish);
    }

    @Override
    protected void onPause() {
        if (gallery != null) {
            gallery.onPause();
        }
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (gallery != null) {
            gallery.onResume();
        }
    }

    @Override
    protected void onDestroy() {
        setContentView(new View(this));
        GalleryWebViewHost.destroyWebView(gallery);
        gallery = null;
        super.onDestroy();
    }
}
