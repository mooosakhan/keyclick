#!/usr/bin/env bash
# Render every frame of kit.html to PNG with headless Chrome.
#   launch/render.sh            -> launch/assets/*.png, plus the OG image and icons in public/
set -euo pipefail
cd "$(dirname "$0")"
CHROME=${CHROME:-$(command -v google-chrome || command -v chromium || command -v chromium-browser)}
mkdir -p assets

shot() { # name width height
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
    --default-background-color=00000000 --virtual-time-budget=4000 \
    --window-size="$2,$3" --screenshot="$PWD/assets/$1.png" "file://$PWD/kit.html?a=$1" 2>/dev/null
  echo "assets/$1.png"
}

shot x-header 1500 500
shot gallery-1 1270 760
shot gallery-2 1270 760
shot gallery-3 1270 760
shot square 1080 1080
shot icon 1024 1024

# the social image has its own page; the site and the kit share it
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --virtual-time-budget=4000 \
  --window-size=1200,630 --screenshot="$PWD/../public/og.png" "file://$PWD/og.html" 2>/dev/null
cp ../public/og.png assets/og.png
convert assets/icon.png -resize 512x512 ../public/icon-512.png
convert assets/icon.png -resize 192x192 ../public/icon-192.png
convert assets/icon.png -resize 180x180 ../public/apple-touch-icon.png
convert assets/icon.png -define icon:auto-resize=48,32,16 ../public/favicon.ico
echo "public/og.png, icons, favicon.ico"
