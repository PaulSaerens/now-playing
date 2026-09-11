#!/bin/bash
set -e
cd "$(dirname "$0")/.."

ADAPTER_DIR="vendor/mediaremote-adapter"
if [ ! -d "$ADAPTER_DIR/build" ]; then
  echo "Building MediaRemoteAdapter.framework..."
  mkdir -p "$ADAPTER_DIR/build"
  (cd "$ADAPTER_DIR/build" && cmake .. && cmake --build .)
fi
rm -rf NowPlaying/Resources/MediaRemoteAdapter.framework
cp -R "$ADAPTER_DIR/build/MediaRemoteAdapter.framework" NowPlaying/Resources/

rm -rf build dist
mkdir -p dist/dmg-staging

xcodegen generate

xcodebuild -project NowPlaying.xcodeproj -scheme NowPlaying -configuration Release \
  -derivedDataPath build clean build \
  CODE_SIGN_IDENTITY="-" CODE_SIGNING_REQUIRED=NO CODE_SIGNING_ALLOWED=NO

cp -R "build/Build/Products/Release/Now Playing.app" "dist/dmg-staging/Now Playing.app"
ln -s /Applications "dist/dmg-staging/Applications"
hdiutil create -volname "Now Playing" -srcfolder dist/dmg-staging -ov -format UDZO "dist/Now Playing.dmg"
rm -rf dist/dmg-staging

echo "Built: dist/Now Playing.dmg"
