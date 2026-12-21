shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;

varying vec2 v_uv;
varying vec4 v_custom;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

void vertex() {
	// Spherical billboard preserving per-instance scale from MODEL_MATRIX.
	float sx = length(MODEL_MATRIX[0].xyz);
	float sy = length(MODEL_MATRIX[1].xyz);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(
		vec4(INV_VIEW_MATRIX[0].xyz * sx, 0.0),
		vec4(INV_VIEW_MATRIX[1].xyz * sy, 0.0),
		vec4(INV_VIEW_MATRIX[2].xyz * sx, 0.0),
		MODEL_MATRIX[3]
	);
	v_uv = UV;
	v_custom = INSTANCE_CUSTOM;
}

void fragment() {
	vec2 p = v_uv * 2.0 - 1.0;
	float r = length(p);
	float seed = v_custom.b * 17.3;
	float life_fade = clamp(v_custom.a, 0.0, 1.0);
	float tint_dark = clamp(v_custom.g, 0.25, 1.0);

	float n1 = vnoise(p * 2.4 + vec2(TIME * 0.45 + seed, -TIME * 0.32));
	float n2 = vnoise(p * 5.2 + vec2(-TIME * 0.65, TIME * 0.25 + seed));
	float puff = (n1 * 0.65 + n2 * 0.35);

	float edge = smoothstep(0.95, 0.18, r + (puff - 0.5) * 0.42);
	float alpha = edge * life_fade * 0.78;
	if (alpha < 0.02) discard;

	vec3 soot = vec3(0.04, 0.045, 0.055);
	vec3 haze = vec3(0.16, 0.18, 0.21);
	ALBEDO = mix(soot, haze, clamp(puff * (1.2 - tint_dark * 0.5) + v_uv.y * 0.25, 0.0, 1.0));
	ALPHA = alpha;
}
