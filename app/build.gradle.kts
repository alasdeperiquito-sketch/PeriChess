plugins {
    id("com.android.application")
}

android {
    namespace = "com.perichess.engine"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.perichess.engine"
        minSdk = 24
        targetSdk = 35
        versionCode = 4
        versionName = "0.4.0"

        ndk {
            abiFilters += listOf("arm64-v8a", "x86_64")
        }
    }

    buildTypes {
        debug {
            isMinifyEnabled = false
        }
        release {
            isMinifyEnabled = false
        }
    }

    packaging {
        jniLibs {
            // OEX host apps execute the native engine from nativeLibraryDir.
            useLegacyPackaging = true
        }
    }
}
