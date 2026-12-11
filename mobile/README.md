# DIY Junkie Graphic Studio — Android wrapper

This folder contains a Capacitor Android shell for the existing hosted web app.

- App name: DIY Junkie Graphic Studio
- Android application ID: `com.diyjunkie.graphicstudio`
- Web app: https://diy-junkie-graphic-studio-html.onrender.com
- No database is added by this wrapper.
- The Android app requires an internet connection because it loads the hosted web app.

## Build a test APK

1. Open the repository on GitHub.
2. Select **Actions**.
3. Open **Build Android APK**.
4. Select **Run workflow**.
5. After the run completes, download the `diy-junkie-graphic-studio-debug-apk` artifact.

The debug APK is for testing only. Google Play production publishing requires a properly signed release AAB, a signing key that must be kept private, and a Google Play developer account.
