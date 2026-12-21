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
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

void vertex() {
	// Tight wispy coal smoke plume tilted gently along arctic wind vector.
	float sx = length(MODEL_MATRIX[0].xyz) * 1.15;
	float sy = length(MODEL_MATRIX[1].xyz) * 1.25;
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
	// Strong diagonal wind shear matching arctic blizzard direction
	p.x -= (p.y + 0.5) * 0.45;
	float r = length(p * vec2(1.05, 0.88));
	float seed = v_custom.b * 17.3;
	float life_fade = clamp(v_custom.a, 0.0, 1.0);
	float tint_dark = clamp(v_custom.g, 0.25, 1.0);
	float ember_glow = clamp(v_custom.r, 0.0, 1.0);

	float n1 = vnoise(p * 2.4 + vec2(TIME * 0.55 + seed, -TIME * 0.40));
	float n2 = vnoise(p * 5.2 + vec2(-TIME * 0.85, TIME * 0.30 + seed));
	float puff = (n1 * 0.60 + n2 * 0.40);

	float edge = smoothstep(0.90, 0.14, r + (puff - 0.5) * 0.50);
	float alpha = edge * life_fade * 0.78;
	if (alpha < 0.02) discard;

	vec3 soot = vec3(0.016, 0.020, 0.026);
	vec3 ash = vec3(0.11, 0.13, 0.17);
	vec3 out_col = mix(soot, ash, clamp(puff * (1.02 - tint_dark * 0.50) + (1.0 - v_uv.y) * 0.16, 0.0, 1.0));
	if (ember_glow > 0.05) {
		out_col += vec3(0.98, 0.44, 0.10) * smoothstep(0.58, 0.0, v_uv.y) * 0.90 * ember_glow;
	}
	ALBEDO = out_col;
	ALPHA = alpha;
}
