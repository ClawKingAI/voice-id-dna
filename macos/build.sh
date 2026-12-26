#!/bin/bash
# Build only. No downloads, GUI launch or access to the owner's workspace.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
here=$(cd "$(dirname "$0")" && pwd)
destination=${1:-"$HOME/Library/Application Support/Voice ID DNA"}
if [[ "$(uname -s)" != Darwin ]] || ! xcode-select -p >/dev/null 2>&1; then
  echo "Building the Mac app requires macOS and Apple's Command Line Tools." >&2
  exit 1
fi
for py in /opt/homebrew/bin/python3 /usr/local/bin/python3 \
          /Library/Frameworks/Python.framework/Versions/Current/bin/python3 /usr/bin/python3; do
  if [[ -x "$py" ]] && "$py" -ISB -c 'import sys; sys.exit(sys.version_info < (3,10))'; then
    exec "$py" -ISB "$here/package.py" "$destination"
  fi
done
echo "Voice ID DNA needs Python 3.10 or newer. Install Python for this Mac and try again." >&2
exit 1
