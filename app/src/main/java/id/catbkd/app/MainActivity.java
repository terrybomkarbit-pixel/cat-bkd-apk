package id.catbkd.app;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.SharedPreferences;
import android.content.res.AssetManager;
import android.os.Bundle;
import android.view.Gravity;
import android.view.WindowManager;
import android.webkit.JsResult;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.TextView;

import com.chaquo.python.Python;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;

public class MainActivity extends Activity {
    private static final int PORT = 5000;
    private WebView web;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        TextView loading = new TextView(this);
        loading.setText("Memuat CAT BKD…");
        loading.setGravity(Gravity.CENTER);
        loading.setTextSize(18);
        setContentView(loading);

        new Thread(() -> {
            try {
                File appDir = prepareFiles();
                File db = new File(getFilesDir(), "data/cat_bkd.db");
                Python.getInstance().getModule("launcher")
                        .callAttr("start", appDir.getAbsolutePath(), db.getAbsolutePath(), PORT);
                runOnUiThread(this::showWeb);
            } catch (Throwable e) {
                runOnUiThread(() -> loading.setText("Gagal memulai:\n" + e));
            }
        }).start();
    }

    @SuppressWarnings("deprecation")
    private File prepareFiles() throws Exception {
        File root = getFilesDir();
        File appDir = new File(root, "appsrc");
        int version = getPackageManager().getPackageInfo(getPackageName(), 0).versionCode;

        SharedPreferences prefs = getSharedPreferences("catbkd", MODE_PRIVATE);
        if (!appDir.exists() || prefs.getInt("appsrc_version", -1) != version) {
            deleteRecursive(appDir);
            copyAsset("appsrc", appDir);
            prefs.edit().putInt("appsrc_version", version).apply();
        }

        // Database: disalin sekali saja agar riwayat ujian tidak tertimpa saat update.
        File db = new File(root, "data/cat_bkd.db");
        if (!db.exists()) {
            copyAsset("seed/cat_bkd.db", db);
        }
        return appDir;
    }

    private void copyAsset(String assetPath, File dest) throws IOException {
        AssetManager am = getAssets();
        String[] children = am.list(assetPath);
        if (children != null && children.length > 0) {
            dest.mkdirs();
            for (String c : children) {
                copyAsset(assetPath + "/" + c, new File(dest, c));
            }
        } else {
            File parent = dest.getParentFile();
            if (parent != null) parent.mkdirs();
            try (InputStream in = am.open(assetPath);
                 OutputStream out = new FileOutputStream(dest)) {
                byte[] buf = new byte[16384];
                int n;
                while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            }
        }
    }

    private void deleteRecursive(File f) {
        if (f.isDirectory()) {
            File[] kids = f.listFiles();
            if (kids != null) for (File k : kids) deleteRecursive(k);
        }
        f.delete();
    }

    private void showWeb() {
        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        web.setWebViewClient(new WebViewClient());
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onJsConfirm(WebView v, String url, String msg, JsResult r) {
                new AlertDialog.Builder(MainActivity.this)
                        .setMessage(msg)
                        .setPositiveButton("OK", (d, w) -> r.confirm())
                        .setNegativeButton("Batal", (d, w) -> r.cancel())
                        .setOnCancelListener(d -> r.cancel())
                        .show();
                return true;
            }

            @Override
            public boolean onJsAlert(WebView v, String url, String msg, JsResult r) {
                new AlertDialog.Builder(MainActivity.this)
                        .setMessage(msg)
                        .setPositiveButton("OK", (d, w) -> r.confirm())
                        .setOnCancelListener(d -> r.confirm())
                        .show();
                return true;
            }
        });
        setContentView(web);
        web.loadUrl("http://127.0.0.1:" + PORT + "/");
    }

    @Override
    public void onBackPressed() {
        if (web != null && web.canGoBack()) {
            web.goBack();
        } else {
            super.onBackPressed();
        }
    }
}
