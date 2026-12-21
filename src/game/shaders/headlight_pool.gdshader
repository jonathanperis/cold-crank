shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled;

uniform float day_blend : hint_range(0.0, 1.0) = 1.0;

varying vec2 v_uv;
varying vec4 v_custom;

void vertex() {
	v_uv = UV;
	v_custom = INSTANCE_CUSTOM;
}

void fragment() {
	// Elongated soft headlight cone cast forward along +X (mapped to UV.x 0->1).
	float dx = clamp(v_uv.x, 0.0, 1.0);
	float dy = abs(v_uv.y - 0.5) * 2.0;
	float half_w = mix(0.18, 0.92, dx);
	float side = smoothstep(half_w, 0.0, dy);
	float len_fade = smoothstep(0.0, 0.12, dx) * smoothstep(1.0, 0.18, dx);
	float strength = side * len_fade * clamp(v_custom.a, 0.0, 1.0) * mix(0.46, 0.14, day_blend);
	if (strength < 0.01) discard;
	vec3 warm = vec3(1.0, 0.72, 0.30);
	vec3 raider = vec3(1.0, 0.86, 0.22);
	ALBEDO = mix(warm, raider, step(0.5, v_custom.r));
	ALPHA = strength;
}
