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
	// Elongated billowing coal smoke plume tilted gently along arctic wind vector.
	float sx = length(MODEL_MATRIX[0].xyz) * 1.45;
	float sy = length(MODEL_MATRIX[1].xyz) * 1.55;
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
	// Subtle diagonal wind shear matching arctic blizzard direction
	p.x -= (p.y + 0.4) * 0.28;
	float r = length(p * vec2(1.0, 0.90));
	float seed = v_custom.b * 17.3;
	float life_fade = clamp(v_custom.a, 0.0, 1.0);
	float tint_dark = clamp(v_custom.g, 0.25, 1.0);

	float n1 = vnoise(p * 2.2 + vec2(TIME * 0.55 + seed, -TIME * 0.40));
	float n2 = vnoise(p * 4.8 + vec2(-TIME * 0.85, TIME * 0.30 + seed));
	float puff = (n1 * 0.62 + n2 * 0.38);

	float edge = smoothstep(0.96, 0.14, r + (puff - 0.5) * 0.48);
	float alpha = edge * life_fade * 0.86;
	if (alpha < 0.02) discard;

	vec3 soot = vec3(0.032, 0.036, 0.044);
	vec3 ash = vec3(0.18, 0.20, 0.24);
	ALBEDO = mix(soot, ash, clamp(puff * (1.15 - tint_dark * 0.45) + (1.0 - v_uv.y) * 0.22, 0.0, 1.0));
	ALPHA = alpha;
}
