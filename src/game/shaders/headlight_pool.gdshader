shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled;

uniform float day_blend : hint_range(0.0, 1.0) = 1.0;
uniform float blizzard_factor : hint_range(0.0, 1.0) = 0.0;

varying vec2 v_uv;
varying vec4 v_custom;

void vertex() {
	v_uv = UV;
	v_custom = INSTANCE_CUSTOM;
}

void fragment() {
	// Twin overlapping warm-cream-to-golden headlight beams cast forward along +X (UV.x 0->1).
	float dx = clamp(v_uv.x, 0.0, 1.0);
	float half_w = mix(0.11, 0.56, dx);
	float dy1 = abs(v_uv.y - 0.34);
	float dy2 = abs(v_uv.y - 0.66);
	float beam1 = smoothstep(half_w, 0.03, dy1);
	float beam2 = smoothstep(half_w, 0.03, dy2);
	float cones = clamp(max(beam1, beam2) + 0.38 * min(beam1, beam2), 0.0, 1.0);
	float len_fade = smoothstep(0.0, 0.14, dx) * smoothstep(1.0, 0.16, dx);
	float strength = cones * len_fade * clamp(v_custom.a, 0.0, 1.0) * clamp(mix(0.62, 0.03, day_blend) + blizzard_factor * 0.26, 0.0, 0.78);
	if (strength < 0.01) discard;
	vec3 core_cream = vec3(1.0, 0.92, 0.70);
	vec3 edge_amber = vec3(1.0, 0.62, 0.20);
	vec3 warm = mix(edge_amber, core_cream, smoothstep(0.55, 0.0, dx) * cones);
	vec3 raider = mix(vec3(1.0, 0.74, 0.18), vec3(1.0, 0.92, 0.52), smoothstep(0.5, 0.0, dx));
	ALBEDO = mix(warm, raider, step(0.5, v_custom.r));
	ALPHA = strength;
}
