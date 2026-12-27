shader_type canvas_item;

uniform float frost_intensity : hint_range(0.0, 1.0) = 0.0;
uniform float time_sec = 0.0;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.345);
	return fract(p.x * p.y);
}

float noise2d(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x),
		u.y
	);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 4; i++) {
		v += a * noise2d(p);
		p *= 2.06;
		a *= 0.5;
	}
	return v;
}

void fragment() {
	float aspect = SCREEN_PIXEL_SIZE.y / max(SCREEN_PIXEL_SIZE.x, 1e-5);
	vec2 p_aspect = (UV - 0.5) * vec2(aspect / 1.7777778, 1.0) * vec2(1.14, 1.0);
	float uv_dist = length(UV - 0.5) * 1.92;
	float aspect_dist = length(p_aspect) * 1.46;
	float dist = mix(uv_dist, aspect_dist, 0.35);
	if (dist < 0.44) {
		COLOR = vec4(0.0);
	} else {
		// Subtle cold dark-slate cinematic vignette
		float base_vig = smoothstep(0.48, 1.18, dist) * (0.14 + frost_intensity * 0.24);
		vec3 col = vec3(0.045, 0.070, 0.098);
		float alpha = base_vig;

		// Directional crystalline pale-cyan rime frost creeping inward during severe blizzards
		if (frost_intensity > 0.01) {
			vec2 cp = vec2((UV.x - 0.5) * aspect * 8.5 + 9.0, UV.y * 8.5);
			float n = fbm(cp + vec2(sin(time_sec * 0.08) * 0.08, 0.0));
			float fine = noise2d(cp * 4.0 + n * 1.6);
			float wind_bias = 0.06 * (UV.x - 0.5);
			float edge = smoothstep(0.48, 1.04, dist + wind_bias + (n - 0.48) * 0.26);
			float crystal = smoothstep(0.32, 0.78, fine) * edge;
			float frost_a = clamp((edge * 0.54 + crystal * 0.66) * frost_intensity, 0.0, 0.74);
			vec3 frost_col = mix(vec3(0.68, 0.84, 0.95), vec3(0.92, 0.98, 1.0), fine);
			col = mix(col, frost_col, clamp(frost_a / max(0.001, alpha + frost_a), 0.0, 1.0));
			alpha = clamp(alpha + frost_a * (1.0 - alpha * 0.36), 0.0, 0.74);
		}

		COLOR = vec4(col, alpha);
	}
}
