# Two short films

[Writing signature](../media/writing-signature.mp4) follows the first four sentences of the fictional studio post. Seven, eight, three and five words transform into the two strands of the mark. [Learning from edits](../media/learning-from-edits.mp4) follows three cuts through an editor’s review and into the next draft.

Both Remotion compositions are silent, 1440 by 810, 30 frames per second and 12 seconds long. The README uses animated GIF previews linked to H.264 MP4s. The original SVG mark and PNG cover are in the media folder.

## Reproduce locally

From this folder, with Node 22 and FFmpeg including libx264 available, run the following. Rendering replaces the generated assets in the adjacent media directory.

```bash
npm ci --ignore-scripts
npm test
npm run render
node brand.mjs
sh previews.sh
```

The Remotion entry is `index.jsx`. The offline exporter uses the same React frame components, Remotion interpolation and timing, resvg rasterization and FFmpeg encoding. The two entry points share the art and timeline. Font metrics depend on local availability of Arial, Georgia and Menlo. Check your renders at reading size if those fonts differ.
