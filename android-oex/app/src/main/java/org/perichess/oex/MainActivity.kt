package org.perichess.oex

import android.app.Activity
import android.graphics.Color
import android.graphics.Typeface
import android.os.Bundle
import android.view.Gravity
import android.widget.TextView

/**
 * Minimal, dependency-free launcher.
 * Keep startup deliberately simple while stabilizing the Android app.
 * OEX discovery/provider remain independent in the manifest.
 */
class MainActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val screen = TextView(this).apply {
            text = "♟  PERICHESS\n\nBiblioteca de motores\n\nPeriChess 0.3.0\nPeriChess 0.2.0\nPeriChess 0.1.0\n\nLa aplicación se ha iniciado correctamente.\n\nPróximamente: selector de versión, dificultad y tablero."
            textSize = 20f
            setTextColor(Color.WHITE)
            setBackgroundColor(Color.rgb(9, 11, 20))
            gravity = Gravity.CENTER
            setPadding(32, 48, 32, 48)
            typeface = Typeface.create("sans-serif", Typeface.NORMAL)
        }

        setContentView(screen)
    }
}
