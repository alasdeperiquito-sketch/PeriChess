plugins {
    id("com.android.application")
}

android {
    namespace = "org.perichess.oex"
    compileSdk = 35

    defaultConfig {
        applicationId = "org.perichess.oex"
        minSdk = 24
        targetSdk = 28
        versionCode = 4
        versionName = "0.4.0"
    }

    packaging {
        jniLibs {
            useLegacyPackaging = true
            keepDebugSymbols += setOf("**/libperichess.so")
        }
    }

    lint {
        abortOnError = true
    }
}
