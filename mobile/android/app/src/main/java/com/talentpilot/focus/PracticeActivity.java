package com.talentpilot.focus;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.CookieManager;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/**
 * TalentPilot's practice area inside this app, so prep is always reachable during a window without allowing a
 * general-purpose browser. Only pages on the paired TalentPilot server load here. The student signs in themselves.
 */
public class PracticeActivity extends Activity {
    private WebView web;

    @Override
    @SuppressLint("SetJavaScriptEnabled")
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        Store s = new Store(this);
        final Uri home = Uri.parse(s.server());
        web = new WebView(this);
        WebSettings ws = web.getSettings();
        ws.setJavaScriptEnabled(true); // the practice area is a JavaScript app (code runner, mock interviews)
        ws.setDomStorageEnabled(true);
        ws.setAllowFileAccess(false);
        ws.setAllowContentAccess(false);
        CookieManager.getInstance().setAcceptCookie(true);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                Uri u = req.getUrl();
                boolean same = home.getScheme() != null && home.getScheme().equals(u.getScheme())
                        && home.getHost() != null && home.getHost().equals(u.getHost()) && home.getPort() == u.getPort();
                if (!same) Ui.toast(PracticeActivity.this, "Only TalentPilot pages open here during prep.");
                return !same;
            }
        });
        setContentView(web);
        if (b == null) web.loadUrl(s.server() + "/student/interview-prep");
        else web.restoreState(b);
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    @Override
    protected void onPause() {
        super.onPause();
        Sync.async(this, null); // pick up finished tasks promptly
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }
}
