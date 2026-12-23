package com.perichess.engine;

import android.app.Activity;
import android.os.Bundle;

/**
 * OEX discovery marker activity. It intentionally displays no UI.
 * Chess GUIs query the intent action declared in AndroidManifest.xml.
 */
public final class EngineDiscoveryActivity extends Activity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        finish();
    }
}
