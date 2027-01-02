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
	vec2 p_aspect = (UV - 0.5) * vec2(aspect / 1.7777778, 1.0) * vec2(1.12, 1.0);
	float uv_dist = length(UV - 0.5) * 1.90;
	float aspect_dist = length(p_aspect) * 1.48;
	float dist = mix(uv_dist, aspect_dist, 0.42);
	if (dist < 0.58) {
		COLOR = vec4(0.0);
	} else {
		float base_vig = smoothstep(0.60, 1.24, dist) * (0.14 + frost_intensity * 0.22);
		vec3 col = vec3(0.045, 0.070, 0.098);
		float alpha = base_vig;

		if (frost_intensity > 0.01) {
			vec2 corner = abs(UV - 0.5) * 2.0;
			float corner_bias = corner.x * corner.y * 0.24;
			if (dist + corner_bias > 0.56) {
				vec2 cp = vec2((UV.x - 0.5) * aspect * 11.5 + 9.0, UV.y * 11.5);
				float n = fbm(cp + vec2(sin(time_sec * 0.06) * 0.05, 0.0));
				float edge = smoothstep(0.68, 1.16, dist + corner_bias + (n - 0.50) * 0.22);
				if (edge > 0.001) {
					float ridge_a = 1.0 - abs(noise2d(cp * 3.8 + n * 1.4) * 2.0 - 1.0);
					float ridge_b = 1.0 - abs(noise2d(cp * 7.6 - n * 1.2) * 2.0 - 1.0);
					float needles = pow(clamp(ridge_a * 0.65 + ridge_b * 0.35, 0.0, 1.0), 2.4);
					float frost_a = clamp((edge * 0.24 + needles * edge * 0.62) * frost_intensity, 0.0, 0.48);
					vec3 frost_col = mix(vec3(0.70, 0.86, 0.96), vec3(0.94, 0.99, 1.0), needles);
					col = mix(col, frost_col, clamp(frost_a / max(0.001, alpha + frost_a), 0.0, 1.0));
					alpha = clamp(alpha + frost_a * (1.0 - alpha * 0.45), 0.0, 0.50);
				}
			}
		}

		COLOR = vec4(col, alpha);
	}
}
