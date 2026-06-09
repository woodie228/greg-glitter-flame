# Greg Glitter for Autodesk Flame

Greg Glitter is a Matchbox shader for Autodesk Flame that adds controllable glitter, flake sparkle, and star-glint texture to footage.

It is built for finishing workflows where you want glitter to sit on highlights, glossy surfaces, product details, fabric, print, beauty shots, or stylized commercial plates without leaving Flame.

## Preview

### Batch Connections

Source plate, generated track map, and optional matte connected into Greg Glitter:

![Greg Glitter Batch connections](docs/greg_glitter_batch_connections.png)

### Glitter Flakes Result

Tracked glitter flakes on the magazine plate:

![Greg Glitter flakes result](docs/greg_glitter_flakes_result.png)

### Star Glints Controls

Star glint style with controls visible in Flame:

![Greg Glitter star glints controls](docs/greg_glitter_star_glints_controls.png)

## Download

Use the compiled Matchbox:

- `matchbox/greg_glitter.mx`

Optional installer package:

- `installer/GregGlitterFlame-0.1.0.pkg`

Source files are included too:

- `matchbox/greg_glitter.glsl`
- `matchbox/greg_glitter.xml`

## What It Does

- Generates procedural glitter flakes, star glints, or a mixed look.
- Supports optional tracking using a generated RG track map / STMap-style pass.
- Supports optional alpha/luminance matte input to limit where glitter appears.
- Includes color modes for source color, tint color, and iridescent variation.
- Includes blend modes such as Current, Screen, Add, Normal, Overlay, and Soft Light.
- Can output glitter-only, glitter matte, threshold preview, and track-map preview views for tuning.

## Inputs

- `Front`: source plate.
- `Track Map`: optional RG coordinate pass for stabilizing glitter against motion.
- `Matte`: optional matte to limit where glitter appears.

## Install

Copy `greg_glitter.mx` into a Flame Matchbox shader folder.

Suggested folder:

```text
/opt/Autodesk/user/<user_version>/matchbox/shaders/FILTERS
```

Restart Flame or rescan Matchbox shaders if needed.

The installer package can also install the Matchbox and the optional Python track-map generator.

## Basic Flame Workflow

1. Add `Greg Glitter` as a Matchbox shader.
2. Connect your plate to `Front`.
3. Start with `Output Mode` set to `Threshold Preview` or `Glitter Matte`.
4. Tune `Threshold`, `Softness`, `Density`, `Cell Size`, and `Sparkle Size`.
5. Switch `Output Mode` to `Composite`.
6. Choose `Style`: `Glitter Flakes`, `Star Glints`, or `Mixed`.

## Optional Tracking Workflow

The repository includes a Flame Python hook and OpenCV helper for generating track maps:

- `matchbox/greg_glitter_trackmap_roundtrip.py`
- `matchbox/greg_glitter_trackmap.py`

The installer places the hook in Flame and creates a private Python environment. In Flame:

1. Right-click a clip or segment.
2. Choose `Greg Glitter / Generate Track Map`.
3. Connect the imported `GregGlitter_TrackMap` clip to the `Track Map` input.
4. Raise `Tracking` toward `1.0`.
5. Use `Track Map Preview` if you need to diagnose channel order.

If using older track maps generated before the channel-order fix, use `Track Channels: BG Legacy`.

## Optional Matte Workflow

1. Connect a matte clip to the `Matte` input.
2. Raise `Matte Strength` above `0.0`.
3. Choose `Matte Channel`: Alpha, Red, Green, Blue, or Luminance.
4. Enable `Invert Matte` if needed.

`Matte Strength` defaults to `0.0`, so the matte input is ignored unless you turn it on.

## Controls

- `Output Mode`: Composite, Glitter Only, Glitter Matte, Threshold Preview, Track Map Preview.
- `Style`: Star Glints, Glitter Flakes, Mixed.
- `Threshold` / `Softness`: controls which source highlights seed glitter.
- `Density`: probability of glitter in each procedural cell.
- `Cell Size`: average spacing of glitter cells.
- `Sparkle Size`: core glitter flake/glint size.
- `Streak Length`: star-glint streak length.
- `Glint Amount`: how much star-glint geometry is mixed in.
- `Intensity`: glitter brightness.
- `Twinkle`, `Twinkle Phase`, `Twinkle Pop`: shimmer controls.
- `Tint Amount`, `Tint Red`, `Tint Green`, `Tint Blue`: color tinting.
- `Blend Mode`: Current, Screen, Add, Normal, Overlay, Soft Light.
- `Color Mode`: Current, Source Color, Tint Color, Iridescent.
- `Tracking`: uses the optional Track Map to stabilize glitter.
- `Track Channels`: RG, BG Legacy, GB.
- `Shape Tracking`: optional deformation of the visible glitter shape.
- `Matte Strength`, `Matte Channel`, `Invert Matte`: optional placement matte.
- `Mix`: blends between source and result.
- `Preserve Alpha`: keeps source alpha unchanged.

## Starting Points

### Glitter Flake Texture

- `Style`: `Glitter Flakes`
- `Threshold`: `0.75` to `0.88`
- `Softness`: `0.08`
- `Density`: `0.45` to `0.75`
- `Cell Size`: `5` to `10`
- `Sparkle Size`: `0.8` to `2.0`
- `Glint Amount`: `0.0`
- `Color Mode`: `Iridescent` or `Source Color`
- `Blend Mode`: `Current`, `Screen`, or `Soft Light`

### Star Glints

- `Style`: `Star Glints`
- `Threshold`: `0.78`
- `Density`: `0.15` to `0.35`
- `Sparkle Size`: `1.0` to `2.0`
- `Streak Length`: `18` to `35`
- `Glint Amount`: `1.0`
- `Twinkle`: `0.6` to `1.0`

## Notes

- Written for GLSL 120 for broad Flame compatibility.
- The Python track-map workflow uses image-based optical flow. It can reduce sliding but is not a replacement for a true renderer UV pass or a manually tracked planar setup.
- Commercial use is permitted.
