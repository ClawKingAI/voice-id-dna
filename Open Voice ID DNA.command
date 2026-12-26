#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
folder="$HOME/Library/Application Support/Voice ID DNA"
echo "Building the local studio. This may take a moment…"
/bin/bash "$here/macos/build.sh" "$folder"
echo "Opening Voice ID DNA…"
/usr/bin/open "$folder/Voice ID DNA.app"
