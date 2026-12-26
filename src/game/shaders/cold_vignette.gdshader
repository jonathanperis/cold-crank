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
	vec2 p = (UV - 0.5) * vec2(1.14, 1.0);
	float dist = length(p) * 1.46;
	if (dist < 0.54 && frost_intensity <= 0.01) {
		COLOR = vec4(0.0);
	} else {
		// Subtle cold dark-slate cinematic vignette
		float base_vig = smoothstep(0.56, 1.24, dist) * (0.14 + frost_intensity * 0.16);
		vec3 col = vec3(0.045, 0.070, 0.098);
		float alpha = base_vig;

		// Crystalline pale-cyan rime frost creeping into extreme outer corners during severe blizzards
		if (frost_intensity > 0.01) {
			vec2 cp = UV * vec2(18.0, 10.5);
			float n = fbm(cp + vec2(sin(time_sec * 0.08) * 0.08, 0.0));
			float fine = noise2d(cp * 3.8 + n * 1.4);
			float edge = smoothstep(0.66, 1.08, dist + (n - 0.48) * 0.24);
			float crystal = smoothstep(0.42, 0.88, fine) * edge;
			float frost_a = clamp((edge * 0.46 + crystal * 0.52) * frost_intensity, 0.0, 0.78);
			vec3 frost_col = mix(vec3(0.68, 0.84, 0.96), vec3(0.88, 0.96, 1.0), fine);
			col = mix(col, frost_col, clamp(frost_a / max(0.001, alpha + frost_a), 0.0, 1.0));
			alpha = clamp(alpha + frost_a * (1.0 - alpha * 0.40), 0.0, 0.82);
		}

		COLOR = vec4(col, alpha);
	}
}
