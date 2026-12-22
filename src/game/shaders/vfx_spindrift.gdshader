shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, fog_disabled;

varying vec2 v_uv;
varying vec4 v_custom;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.5);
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
	v_uv = UV;
	v_custom = INSTANCE_CUSTOM;
}

void fragment() {
	vec2 p = v_uv * 2.0 - 1.0;
	float edge = smoothstep(1.0, 0.35, abs(p.x)) * smoothstep(1.0, 0.40, abs(p.y));
	float seed = v_custom.b * 13.7;
	float drift_a = vnoise(vec2(v_uv.x * 2.4 - TIME * 0.34 + seed, v_uv.y * 5.2 + seed));
	float drift_b = vnoise(vec2(v_uv.x * 5.1 - TIME * 0.62, v_uv.y * 9.0 + seed * 1.3));
	float wisp = smoothstep(0.42, 0.90, drift_a * 0.62 + drift_b * 0.38);
	float alpha = edge * wisp * clamp(v_custom.a, 0.0, 1.0) * 0.10;
	if (alpha < 0.008) discard;
	ALBEDO = mix(vec3(0.68, 0.76, 0.82), vec3(0.84, 0.89, 0.93), wisp);
	ALPHA = alpha;
}
