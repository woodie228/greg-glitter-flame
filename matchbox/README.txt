Greg Glitter Matchbox

Files
- greg_glitter.glsl
- greg_glitter.xml
- greg_glitter.mx, when compiled with Autodesk shader_builder

What it does
- Adds procedural star-shaped glitter to bright parts of the image.
- Uses the source plate itself to seed the effect, so highlights, jewelry, sequins, product edges, water, and metal catch the sparkle first.
- Twinkle Phase can be animated to create shimmer.
- Twinkle Pop makes the sparkle flash more sharply.
- An optional Track Map input can anchor glitter seeds to normalized RG coordinates instead of screen space.
- An optional Matte input can limit where glitter appears when Matte Strength is raised above 0.
- Output Mode includes Composite, Glitter Only, Glitter Matte, and Threshold Preview for fast tuning.

Install
1. Copy `greg_glitter.glsl`, `greg_glitter.xml`, and `greg_glitter.mx` if present into the same Flame Matchbox shader folder.
2. Autodesk's docs show the stock shader location as:
   `/opt/Autodesk/presets/<application version>/matchbox/shaders/`
3. Load it in Flame as a Matchbox shader.

Suggested starting points
- Tasteful beauty/product glints:
  - Threshold: 0.78
  - Softness: 0.08
  - Density: 0.25
  - Cell Size: 28
  - Sparkle Size: 1.5
  - Streak Length: 18
  - Intensity: 1.5
  - Tint Amount: 0.15
  - Mix: 0.65
- Big stylized glitter:
  - Threshold: 0.62
  - Softness: 0.12
  - Density: 0.55
  - Cell Size: 18
  - Sparkle Size: 2.5
  - Streak Length: 42
  - Intensity: 3.0
  - Tint Amount: 0.35
  - Mix: 1.0

Notes
- This is written to GLSL 120 for broad Flame compatibility.
- Animate Twinkle Phase rather than relying on a host time uniform, which keeps the shader predictable in Flame setups.
- Tracking is practical when you can feed an STMap/UV-style pass where red is X and green is Y. It is not true temporal point tracking by itself; it makes the procedural seed pattern follow the coordinates you provide.
- The latest tracking pass samples the Track Map at the actual flake/glint center to reduce small sliding.
- Matte Strength defaults to 0, so a disconnected Matte input does not change the existing look.
- Use Threshold Preview first, then Glitter Matte, then Composite.
