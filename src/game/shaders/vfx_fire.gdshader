shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled;

uniform float sim_time = 0.0;

varying vec2 v_uv;
varying vec4 v_custom;

float hash21(vec2 p) {
	p = fract(p * vec2(231.41, 789.13));
	p += dot(p, p + 19.19);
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
	// Vertical flame billboard facing camera horizontally while rising upward.
	float sx = length(MODEL_MATRIX[0].xyz);
	float sy = length(MODEL_MATRIX[1].xyz);
	vec3 right = normalize(vec3(INV_VIEW_MATRIX[0].x, 0.0, INV_VIEW_MATRIX[0].z));
	vec3 up = vec3(0.0, 1.0, 0.0);
	vec3 fwd = cross(right, up);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(
		vec4(right * sx, 0.0),
		vec4(up * sy, 0.0),
		vec4(fwd * sx, 0.0),
		MODEL_MATRIX[3]
	);
	v_uv = UV;
	v_custom = INSTANCE_CUSTOM;
}

void fragment() {
	float seed = v_custom.b * 13.7;
	float x = (v_uv.x - 0.5) * 2.0;
	float y = 1.0 - v_uv.y; // 0 at base, 1 at flame tip

	float n1 = vnoise(vec2(x * 3.0 + seed, y * 4.5 - sim_time * 5.8));
	float n2 = vnoise(vec2(x * 6.5 - sim_time * 1.4, y * 9.0 - sim_time * 9.2 + seed));
	float turb = (n1 * 0.65 + n2 * 0.35) - 0.45;

	float taper = mix(0.88, 0.14, smoothstep(0.05, 0.95, y));
	float flame = smoothstep(taper, taper * 0.18, abs(x) + turb * (0.28 + 0.55 * y));
	float vmask = smoothstep(0.0, 0.12, y) * smoothstep(1.0, 0.25, y);
	float intensity = flame * vmask * clamp(v_custom.a, 0.5, 1.5);
	if (intensity < 0.03) discard;

	vec3 red_tip = vec3(0.95, 0.16, 0.02);
	vec3 orange_mid = vec3(1.15, 0.48, 0.06);
	vec3 white_core = vec3(1.55, 1.28, 0.62);

	vec3 col = mix(red_tip, orange_mid, smoothstep(0.2, 0.55, intensity));
	col = mix(col, white_core, smoothstep(0.68, 0.96, intensity * (1.1 - y * 0.55)));
	ALBEDO = col;
	ALPHA = clamp(intensity * 1.15, 0.0, 1.0);
}
