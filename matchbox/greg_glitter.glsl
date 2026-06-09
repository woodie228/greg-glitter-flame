#version 120

uniform sampler2D input1;
uniform sampler2D track_input;
uniform sampler2D matte_input;

uniform float adsk_result_w;
uniform float adsk_result_h;

uniform int output_mode;
uniform int glitter_style;
uniform int track_channel;
uniform int matte_channel;
uniform int blend_mode;
uniform int color_mode;
uniform float threshold;
uniform float softness;
uniform float density;
uniform float cell_size;
uniform float sparkle_size;
uniform float streak_length;
uniform float glint_amount;
uniform float intensity;
uniform float twinkle;
uniform float twinkle_phase;
uniform float twinkle_pop;
uniform float tracking_strength;
uniform float shape_tracking;
uniform float matte_strength;
uniform float color_amount;
uniform float tint_r;
uniform float tint_g;
uniform float tint_b;
uniform float mix_amount;
uniform bool preserve_alpha;
uniform bool invert_matte;

float saturate(float value)
{
    return clamp(value, 0.0, 1.0);
}

vec3 saturate(vec3 value)
{
    return clamp(value, vec3(0.0), vec3(1.0));
}

vec2 saturate(vec2 value)
{
    return clamp(value, vec2(0.0), vec2(1.0));
}

vec4 sample_input(vec2 uv)
{
    return texture2D(input1, clamp(uv, vec2(0.0), vec2(1.0)));
}

float luminance(vec3 color)
{
    return dot(color, vec3(0.2126, 0.7152, 0.0722));
}

vec2 track_coordinates(vec2 uv)
{
    vec4 track = texture2D(track_input, clamp(uv, vec2(0.0), vec2(1.0)));
    if (track_channel == 1) {
        return track.bg;
    }
    if (track_channel == 2) {
        return track.gb;
    }
    return track.rg;
}

float matte_value(vec2 uv)
{
    vec4 matte = texture2D(matte_input, clamp(uv, vec2(0.0), vec2(1.0)));
    float value = matte.a;
    if (matte_channel == 1) {
        value = matte.r;
    } else if (matte_channel == 2) {
        value = matte.g;
    } else if (matte_channel == 3) {
        value = matte.b;
    } else if (matte_channel == 4) {
        value = luminance(matte.rgb);
    }
    if (invert_matte) {
        value = 1.0 - value;
    }
    return saturate(value);
}

float hash12(vec2 p)
{
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

vec2 hash22(vec2 p)
{
    float n = hash12(p);
    return vec2(n, hash12(p + n + 19.19));
}

float sparkle_shape(vec2 offset_px, float size_px, float length_px)
{
    float core_radius = length(offset_px) / max(size_px, 0.001);
    float core = exp(-core_radius * core_radius * 3.0);

    float horizontal = exp(-abs(offset_px.y) / max(size_px * 0.25, 0.001)) *
        exp(-abs(offset_px.x) / max(length_px, 0.001));
    float vertical = exp(-abs(offset_px.x) / max(size_px * 0.25, 0.001)) *
        exp(-abs(offset_px.y) / max(length_px, 0.001));

    vec2 diagonal_a = vec2(offset_px.x + offset_px.y, offset_px.x - offset_px.y) * 0.70710678;
    vec2 diagonal_b = vec2(offset_px.x - offset_px.y, offset_px.x + offset_px.y) * 0.70710678;
    float diag_1 = exp(-abs(diagonal_a.y) / max(size_px * 0.18, 0.001)) *
        exp(-abs(diagonal_a.x) / max(length_px * 0.65, 0.001));
    float diag_2 = exp(-abs(diagonal_b.y) / max(size_px * 0.18, 0.001)) *
        exp(-abs(diagonal_b.x) / max(length_px * 0.65, 0.001));

    return saturate(core + (horizontal + vertical) * 0.50 + (diag_1 + diag_2) * 0.22);
}

float flake_shape(vec2 offset_px, float size_px, float angle, float sides_mix)
{
    float c = cos(angle);
    float s = sin(angle);
    vec2 p = vec2(c * offset_px.x - s * offset_px.y, s * offset_px.x + c * offset_px.y);

    vec2 diamond_scale = vec2(1.0 + sides_mix * 0.75, 1.0 - sides_mix * 0.25);
    float diamond = (abs(p.x) / max(size_px * diamond_scale.x, 0.001)) +
        (abs(p.y) / max(size_px * diamond_scale.y, 0.001));

    vec2 square_scale = vec2(1.0 - sides_mix * 0.35, 0.65 + sides_mix * 0.75);
    float square = max(
        abs(p.x) / max(size_px * square_scale.x, 0.001),
        abs(p.y) / max(size_px * square_scale.y, 0.001)
    );

    float flake = min(diamond, square);
    float edge = fwidth(flake) * 1.5;
    return 1.0 - smoothstep(1.0 - edge, 1.0 + edge, flake);
}

vec3 iridescent_tint(vec2 seed, vec3 base_tint)
{
    float hue_pick = hash12(seed + 71.13);
    vec3 cool = vec3(0.45, 0.72, 1.25);
    vec3 pink = vec3(1.25, 0.42, 0.95);
    vec3 gold = vec3(1.20, 0.82, 0.35);
    vec3 dark = vec3(0.10, 0.06, 0.12);
    vec3 rainbow = mix(cool, pink, smoothstep(0.0, 0.65, hue_pick));
    rainbow = mix(rainbow, gold, smoothstep(0.55, 1.0, hue_pick));
    rainbow = mix(dark, rainbow, step(0.16, hue_pick));
    return mix(base_tint, rainbow, 0.40);
}

vec3 overlay_blend(vec3 base, vec3 blend)
{
    vec3 low = 2.0 * base * blend;
    vec3 high = 1.0 - 2.0 * (1.0 - base) * (1.0 - blend);
    return mix(low, high, step(vec3(0.5), base));
}

vec3 soft_light_blend(vec3 base, vec3 blend)
{
    return (1.0 - 2.0 * blend) * base * base + 2.0 * blend * base;
}

vec3 color_choice(vec2 seed, vec3 plate_color, vec3 current_color)
{
    vec3 tint = vec3(tint_r, tint_g, tint_b);
    if (color_mode == 1) {
        return plate_color;
    }
    if (color_mode == 2) {
        return tint;
    }
    if (color_mode == 3) {
        return iridescent_tint(seed, plate_color);
    }
    return current_color;
}

void main()
{
    vec2 resolution = vec2(max(adsk_result_w, 1.0), max(adsk_result_h, 1.0));
    vec2 uv = gl_FragCoord.xy / resolution;
    vec4 source = sample_input(uv);

    float cell_px = max(cell_size, 2.0);
    vec2 pixel_pos = gl_FragCoord.xy;
    vec2 track_sample = track_coordinates(uv);
    vec2 tracked_pos = track_sample * resolution;
    vec2 screen_cell = floor(pixel_pos / cell_px);
    float glitter = 0.0;
    vec3 glitter_color = vec3(0.0);

    float star_weight = glitter_style == 1 ? 0.0 : 1.0;
    float flake_weight = glitter_style == 0 ? 0.0 : 1.0;
    if (glitter_style == 2) {
        star_weight = 0.35;
        flake_weight = 0.85;
    }
    if (glitter_style != 0) {
        star_weight *= saturate(glint_amount);
    }

    if (star_weight > 0.0) {
        for (int y = -1; y <= 1; ++y) {
            for (int x = -1; x <= 1; ++x) {
                vec2 screen_candidate_cell = screen_cell + vec2(float(x), float(y));

                vec2 cell_center_px = (screen_candidate_cell + vec2(0.5)) * cell_px;
                vec2 cell_center_uv = cell_center_px / resolution;
                vec2 seed_stable_pos = track_coordinates(cell_center_uv) * resolution;
                vec2 stable_pos = seed_stable_pos;
                vec2 stable_cell = floor(stable_pos / cell_px);
                vec2 hash_cell = mix(screen_candidate_cell, stable_cell, saturate(tracking_strength));
                vec2 random_pair = hash22(hash_cell);

                vec2 screen_sparkle_pos = (screen_candidate_cell + random_pair) * cell_px;
                stable_pos = track_coordinates(screen_sparkle_pos / resolution) * resolution;
                vec2 motion_offset = screen_sparkle_pos - stable_pos;
                vec2 tracked_sparkle_pos = (stable_cell + random_pair) * cell_px + motion_offset;
                vec2 sparkle_pos = mix(screen_sparkle_pos, tracked_sparkle_pos, saturate(tracking_strength));
                vec2 sparkle_uv = clamp(screen_sparkle_pos / resolution, vec2(0.0), vec2(1.0));
                vec4 sparkle_source = sample_input(sparkle_uv);

                float bright = smoothstep(threshold, threshold + max(softness, 0.0001), luminance(sparkle_source.rgb));
                float pick = step(hash12(hash_cell + 5.37), saturate(density));
                float phase = twinkle_phase * 6.28318531 + hash12(hash_cell + 11.71) * 6.28318531;
                float pulse = pow(0.5 + 0.5 * sin(phase), mix(2.0, 12.0, saturate(twinkle_pop)));
                float flash = smoothstep(0.78 - saturate(twinkle_pop) * 0.35, 1.0, pulse);
                float shimmer = mix(1.0, mix(0.02, 1.0, pulse) + flash * twinkle_pop * 1.35, saturate(twinkle));
                float size_jitter = mix(0.75, 1.35, hash12(hash_cell + 23.41));

                float shape = sparkle_shape(
                    pixel_pos - sparkle_pos,
                    sparkle_size * size_jitter,
                    streak_length * size_jitter
                );

                float sparkle = shape * bright * pick * shimmer * star_weight;
                vec3 current_color = mix(sparkle_source.rgb, vec3(tint_r, tint_g, tint_b), saturate(color_amount));
                vec3 local_color = color_choice(hash_cell, sparkle_source.rgb, current_color);

                glitter += sparkle;
                glitter_color += local_color * sparkle;
            }
        }
    }

    if (flake_weight > 0.0) {
        for (int y = -1; y <= 1; ++y) {
            for (int x = -1; x <= 1; ++x) {
                vec2 screen_candidate_cell = screen_cell + vec2(float(x), float(y));
                vec2 cell_center_px = (screen_candidate_cell + vec2(0.5)) * cell_px;
                vec2 cell_center_uv = cell_center_px / resolution;
                vec2 seed_stable_pos = track_coordinates(cell_center_uv) * resolution;
                vec2 stable_pos = seed_stable_pos;
                vec2 stable_cell = floor(stable_pos / cell_px);
                vec2 hash_cell = mix(screen_candidate_cell, stable_cell, saturate(tracking_strength));

                vec2 random_pair = hash22(hash_cell + 101.7);
                vec2 screen_flake_center = (screen_candidate_cell + random_pair) * cell_px;
                stable_pos = track_coordinates(screen_flake_center / resolution) * resolution;
                vec2 motion_offset = screen_flake_center - stable_pos;
                vec2 tracked_flake_center = (stable_cell + random_pair) * cell_px + motion_offset;
                vec2 flake_center = mix(screen_flake_center, tracked_flake_center, saturate(tracking_strength));
                vec2 flake_uv = clamp(screen_flake_center / resolution, vec2(0.0), vec2(1.0));
                vec4 flake_source = sample_input(flake_uv);

                float bright = smoothstep(threshold, threshold + max(softness, 0.0001), luminance(flake_source.rgb));
                float pick = step(hash12(hash_cell + 17.61), saturate(density));
                float angle = hash12(hash_cell + 33.77) * 6.28318531;
                float sides_mix = hash12(hash_cell + 45.29);
                float size_jitter = mix(0.45, 2.60, pow(hash12(hash_cell + 59.43), 1.85));
                float tiny = mix(0.65, 1.0, step(0.18, hash12(hash_cell + 63.02)));
                float phase = twinkle_phase * 6.28318531 + hash12(hash_cell + 88.2) * 6.28318531;
                float pulse = 0.72 + 0.28 * sin(phase);
                float shimmer = mix(1.0, pulse + pow(max(pulse, 0.0), 8.0) * twinkle_pop, saturate(twinkle));

                float shape = flake_shape(
                    pixel_pos - flake_center,
                    sparkle_size * size_jitter * tiny,
                    angle,
                    sides_mix
                );

                float sparkle = shape * bright * pick * shimmer * flake_weight;
                float shade = mix(0.18, 1.35, hash12(hash_cell + 92.31));
                vec3 plate_color = max(flake_source.rgb, source.rgb * 0.55);
                vec3 pigment = mix(plate_color * plate_color, plate_color, 0.45);
                vec3 base_tint = mix(pigment, vec3(tint_r, tint_g, tint_b), saturate(color_amount) * 0.55);
                vec3 local_color = color_choice(hash_cell, pigment, iridescent_tint(hash_cell, base_tint));
                local_color *= shade;

                glitter += sparkle;
                glitter_color += local_color * sparkle;
            }
        }
    }

    float matte_mask = mix(1.0, matte_value(uv), saturate(matte_strength));
    glitter = saturate(glitter * intensity) * matte_mask;
    glitter_color = glitter_color / max(glitter / max(intensity, 0.0001), 0.0001);
    glitter_color = saturate(glitter_color * intensity);

    vec3 glitter_contrib = glitter_color * glitter;
    vec3 screened = vec3(1.0) - (vec3(1.0) - source.rgb) * (vec3(1.0) - glitter_contrib);
    vec3 colored_flakes = mix(source.rgb, glitter_color, saturate(glitter * 0.85));
    vec3 filtered = mix(screened, colored_flakes, saturate(flake_weight * 0.45));
    if (blend_mode == 1) {
        filtered = screened;
    } else if (blend_mode == 2) {
        filtered = saturate(source.rgb + glitter_contrib);
    } else if (blend_mode == 3) {
        filtered = colored_flakes;
    } else if (blend_mode == 4) {
        filtered = mix(source.rgb, overlay_blend(source.rgb, glitter_color), glitter);
    } else if (blend_mode == 5) {
        filtered = mix(source.rgb, soft_light_blend(source.rgb, glitter_color), glitter);
    }
    vec3 result_rgb = mix(source.rgb, filtered, saturate(mix_amount));
    float result_alpha = preserve_alpha ? source.a : saturate(source.a + glitter * mix_amount);
    vec4 result = vec4(result_rgb, result_alpha);

    if (output_mode == 1) {
        result = vec4(glitter_color * glitter, preserve_alpha ? source.a : glitter);
    } else if (output_mode == 2) {
        result = vec4(vec3(glitter), 1.0);
    } else if (output_mode == 3) {
        float bright_preview = smoothstep(threshold, threshold + max(softness, 0.0001), luminance(source.rgb));
        result = vec4(vec3(bright_preview), 1.0);
    } else if (output_mode == 4) {
        result = vec4(saturate(track_sample), 0.0, 1.0);
    }

    gl_FragColor = result;
}
