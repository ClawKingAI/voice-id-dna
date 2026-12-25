#!/bin/sh
set -eu
cd "$(dirname "$0")/../media"
for name in writing-signature learning-from-edits; do
    ffmpeg -loglevel error -y -i "$name.mp4" -filter_complex \
        "fps=12,scale=760:-2:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" \
        -loop 0 "$name.gif"
done
