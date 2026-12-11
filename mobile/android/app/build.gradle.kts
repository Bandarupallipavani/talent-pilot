// TalentPilot Focus: plain Java, platform APIs only (no AndroidX, no third-party libraries).
plugins {
    id("com.android.application")
}

android {
    namespace = "com.talentpilot.focus"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.talentpilot.focus"
        minSdk = 26 // java.time
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    testImplementation("junit:junit:4.13.2")
}
