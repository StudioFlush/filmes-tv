plugins {
    id("com.android.application")
}

// Versão sobe sozinha a cada compilação no GitHub (BUILD_NUMBER = número da execução).
val buildNumber = (System.getenv("BUILD_NUMBER") ?: "1").toInt()

android {
    namespace = "br.studioflush.filmestv"
    compileSdk = 34

    defaultConfig {
        applicationId = "br.studioflush.filmestv"
        minSdk = 22
        targetSdk = 34
        versionCode = buildNumber
        versionName = "1.0.$buildNumber"
    }

    // A chave fica nos "secrets" do GitHub; sem ela (compilação local) usa a chave de debug.
    val ksPath = System.getenv("KS_PATH")
    signingConfigs {
        if (ksPath != null) {
            create("release") {
                storeFile = file(ksPath)
                storePassword = System.getenv("KS_PASS")
                keyAlias = System.getenv("KEY_ALIAS")
                keyPassword = System.getenv("KS_PASS")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = if (ksPath != null) signingConfigs.getByName("release")
                            else signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}
