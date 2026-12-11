# DIY Junkie Graphic Studio — Android wrapper

This folder contains a Capacitor Android shell for the existing hosted web app.

- App name: DIY Junkie Graphic Studio
- Android application ID: `com.diyjunkie.graphicstudio`
- Web app: https://diy-junkie-graphic-studio-html.onrender.com
- No database is added by this wrapper.
- The Android app requires an internet connection because it loads the hosted web app.

## Build a test APK

The GitHub Actions workflow builds a debug APK automatically when files under `mobile/` change, or when manually started from the Actions tab.

After a successful run, download the `diy-junkie-graphic-studio-debug-apk` artifact and extract `app-debug.apk` from the ZIP.

The debug APK is for personal testing. Google Play production publishing requires a properly signed release build and a Google Play developer account.
