package org.perichess.oex

import android.annotation.SuppressLint
import android.app.Activity
import android.os.Bundle
import android.webkit.JavascriptInterface
import android.webkit.WebView
import android.webkit.WebViewClient

class MainActivity : Activity() {
    private val preferences by lazy { getSharedPreferences("perichess-settings", MODE_PRIVATE) }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val webView = WebView(this)
        webView.settings.javaScriptEnabled = true
        webView.settings.domStorageEnabled = true
        webView.webViewClient = WebViewClient()
        webView.addJavascriptInterface(SettingsBridge(), "PeriChessNative")
        setContentView(webView)
        webView.loadUrl("file:///android_asset/index.html")
    }

    private inner class SettingsBridge {
        @JavascriptInterface
        fun getEngine(): String = preferences.getString("engine", "0.3.0") ?: "0.3.0"

        @JavascriptInterface
        fun getDifficulty(): String = preferences.getString("difficulty", "Intermedio") ?: "Intermedio"

        @JavascriptInterface
        fun saveSelection(engine: String, difficulty: String) {
            val allowedEngines = setOf("0.1.0", "0.2.0", "0.3.0")
            val allowedDifficulties = setOf("Principiante", "Fácil", "Intermedio", "Difícil", "Experto", "Maestro", "Máxima")
            if (engine !in allowedEngines || difficulty !in allowedDifficulties) return
            preferences.edit()
                .putString("engine", engine)
                .putString("difficulty", difficulty)
                .apply()
        }
    }
}
