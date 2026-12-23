#!/bin/bash
# Make a local, ad hoc signed development app from the SwiftPM release build.
set -euo pipefail
cd "$(dirname "$0")/.."
app="${APP_PATH:-work/Nematomorpha.app}"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
cp .build/release/KitchenPreview "$app/Contents/MacOS/"
ditto .build/release/Nematomorpha_Kitchen.bundle "$app/Contents/Resources/Nematomorpha_Kitchen.bundle"
cat > "$app/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleExecutable</key><string>KitchenPreview</string>
  <key>CFBundleIdentifier</key><string>com.subside.nematomorpha.kitchen</string>
  <key>CFBundleName</key><string>Nematomorpha</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>0.1</string>
  <key>CFBundleVersion</key><string>1</string>
  <key>LSMinimumSystemVersion</key><string>14.0</string>
  <key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST
codesign --force --sign - "$app"
codesign --verify --strict "$app"
