package org.perichess.oex

import android.app.Activity
import android.os.Bundle

/**
 * OEX discovery marker queried by compatible chess GUIs.
 * PeriChess deliberately provides no chessboard or game UI.
 */
class OexDiscoveryActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        finish()
    }
}
