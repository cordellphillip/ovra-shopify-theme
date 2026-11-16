#!/bin/sh
# Build two zips from the theme folders:
#   dist/ovra-theme-<version>.zip         upload to a store (Online Store > Themes > Add theme > Upload zip file)
#   dist/ovra-theme-store-<version>.zip   Theme Store submission: same theme plus the listings/ preset folders
# Docs, tools, tests and the portfolio preview are never included.
set -e
cd "$(dirname "$0")/.."
VERSION=$(node -p "require('./config/settings_schema.json')[0].theme_version")
mkdir -p dist
OUT="dist/ovra-theme-$VERSION.zip"
STORE="dist/ovra-theme-store-$VERSION.zip"
rm -f "$OUT" "$STORE"
node tools/lint-theme.mjs .
python3 tools/liquid-strict-check.py
node tools/theme-store-check.mjs . > /dev/null || { node tools/theme-store-check.mjs . | grep '✗'; exit 1; }
zip -rq "$OUT" assets config layout locales sections snippets templates -x '*.DS_Store'
zip -rq "$STORE" assets config layout locales sections snippets templates listings -x '*.DS_Store'
echo "Packaged $OUT ($(du -h "$OUT" | cut -f1))"
echo "Packaged $STORE ($(du -h "$STORE" | cut -f1))"

# Private demo kit: licensed media for YOUR demo store only. Never sold or submitted.
DEMO="dist/ovra-demo-content-$VERSION.zip"
rm -f "$DEMO"
(cd docs && zip -rq "../$DEMO" sample-media DEMO-SETUP.md -x '*.DS_Store')
echo "Packaged $DEMO ($(du -h "$DEMO" | cut -f1)) (private demo kit, do not distribute)"
