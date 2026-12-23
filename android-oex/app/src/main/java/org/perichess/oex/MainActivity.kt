package org.perichess.oex

import android.app.Activity
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

class MainActivity : Activity() {
    private val prefs by lazy { getSharedPreferences("perichess-settings", MODE_PRIVATE) }
    private var selectedEngine = "0.3.0"
    private var selectedDifficulty = "Intermedio"
    private lateinit var engineContainer: LinearLayout
    private lateinit var difficultyContainer: LinearLayout
    private lateinit var saveButton: Button

    private val engines = listOf(
        Engine("0.3.0", "Búsqueda iterativa + quiescence", "ÚLTIMA VERSIÓN"),
        Engine("0.2.0", "Primer motor con juego legal", "ARCHIVO HISTÓRICO"),
        Engine("0.1.0", "Prototipo inicial UCI", "ARCHIVO HISTÓRICO")
    )
    private val difficulties = listOf("Principiante", "Fácil", "Intermedio", "Difícil", "Experto", "Maestro", "Máxima")

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        selectedEngine = prefs.getString("engine", "0.3.0") ?: "0.3.0"
        selectedDifficulty = prefs.getString("difficulty", "Intermedio") ?: "Intermedio"
        if (engines.none { it.version == selectedEngine }) selectedEngine = "0.3.0"
        if (selectedDifficulty !in difficulties) selectedDifficulty = "Intermedio"
        render()
    }

    private fun render() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(18), dp(24), dp(18), dp(24))
            setBackgroundColor(Color.rgb(9, 11, 20))
        }
        val scroll = ScrollView(this).apply { isFillViewport = true }
        val content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(0, 0, 0, dp(18))
        }
        val header = TextView(this).apply {
            text = "♟  PERICHESS"
            textSize = 25f
            setTextColor(Color.WHITE)
            typeface = Typeface.create("sans-serif", Typeface.BOLD)
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(8), 0, dp(22))
        }
        content.addView(header)
        content.addView(text("TU BIBLIOTECA DE MOTORES", 22f, true, Color.WHITE, 0, 4))
        content.addView(text("Selecciona una generación de PeriChess y configura su dificultad.", 14f, false, 0xFF9BA8C4.toInt(), 0, 18))
        content.addView(sectionTitle("VERSIONES DEL MOTOR"))
        engineContainer = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
        }
        content.addView(engineContainer)
        content.addView(sectionTitle("DIFICULTAD"))
        difficultyContainer = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
        }
        content.addView(difficultyContainer)
        saveButton = Button(this).apply {
            text = "GUARDAR SELECCIÓN"
            isAllCaps = false
            textSize = 15f
            setTextColor(Color.WHITE)
            background = rounded(0xFF7188FF.toInt(), 14)
            setOnClickListener {
                prefs.edit().putString("engine", selectedEngine).putString("difficulty", selectedDifficulty).apply()
                text = "✓ SELECCIÓN GUARDADA"
                postDelayed({ text = "GUARDAR SELECCIÓN" }, 1600)
            }
        }
        val saveParams = LinearLayout.LayoutParams(-1, dp(54)).apply { topMargin = dp(18) }
        content.addView(saveButton, saveParams)
        val note = text(
            "ARCHIVO HISTÓRICO\nCada versión conserva su propio código fuente. La 0.1.0 es un prototipo inicial y todavía no puede jugar una partida legal. El tablero y las partidas desde la app se incorporarán en la siguiente fase.",
            12f, false, 0xFFB9C5E1.toInt(), 0, 18
        )
        note.setPadding(dp(14), dp(14), dp(14), dp(14))
        note.background = rounded(0xFF171D30.toInt(), 14, 0xFF3B4260.toInt())
        content.addView(note)
        content.addView(text("PERICHESS · MOTOR DE AJEDREZ", 11f, true, 0xFF687693.toInt(), 0, 0).apply { gravity = Gravity.CENTER })
        scroll.addView(content)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        setContentView(root)
        refreshChoices()
    }

    private fun refreshChoices() {
        engineContainer.removeAllViews()
        engines.forEach { engine ->
            val selected = selectedEngine == engine.version
            val card = LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                setPadding(dp(14), dp(13), dp(14), dp(13))
                background = rounded(if (selected) 0xFF26335B.toInt() else 0xFF101625.toInt(), 14, if (selected) 0xFF7188FF.toInt() else 0xFF29334A.toInt())
                isClickable = true
                isFocusable = true
                setOnClickListener {
                    selectedEngine = engine.version
                    refreshChoices()
                }
            }
            card.addView(text("PeriChess ${engine.version}" + if (selected) "   ✓" else "", 16f, true, Color.WHITE, 0, 3))
            card.addView(text(engine.description, 12f, false, 0xFF9BA8C4.toInt(), 0, 4))
            card.addView(text(engine.status, 10f, true, if (engine.version == "0.3.0") 0xFF69DDB1.toInt() else 0xFF9BA8C4.toInt(), 0, 0))
            val params = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(9) }
            engineContainer.addView(card, params)
        }

        difficultyContainer.removeAllViews()
        difficulties.chunked(2).forEach { rowItems ->
            val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
            rowItems.forEach { level ->
                val selected = selectedDifficulty == level
                val button = Button(this).apply {
                    text = level
                    isAllCaps = false
                    textSize = 12f
                    setTextColor(if (selected) Color.WHITE else 0xFFB9C5E1.toInt())
                    background = rounded(if (selected) 0xFF49366E.toInt() else 0xFF101625.toInt(), 12, if (selected) 0xFFA58BFF.toInt() else 0xFF29334A.toInt())
                    setOnClickListener {
                        selectedDifficulty = level
                        refreshChoices()
                    }
                }
                val params = LinearLayout.LayoutParams(0, dp(48), 1f).apply {
                    marginEnd = dp(6)
                    bottomMargin = dp(7)
                }
                row.addView(button, params)
            }
            if (rowItems.size == 1) row.addView(View(this), LinearLayout.LayoutParams(0, dp(48), 1f))
            difficultyContainer.addView(row)
        }
    }

    private fun sectionTitle(value: String) = text(value, 13f, true, 0xFF9BA8C4.toInt(), 0, 10)

    private fun text(value: String, size: Float, bold: Boolean, color: Int, top: Int, bottom: Int) =
        TextView(this).apply {
            text = value
            textSize = size
            setTextColor(color)
            if (bold) typeface = Typeface.create("sans-serif", Typeface.BOLD)
            setPadding(0, dp(top), 0, dp(bottom))
        }

    private fun rounded(color: Int, radius: Int, stroke: Int? = null) = GradientDrawable().apply {
        setColor(color)
        cornerRadius = dp(radius).toFloat()
        if (stroke != null) setStroke(dp(1), stroke)
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    private data class Engine(val version: String, val description: String, val status: String)
}
