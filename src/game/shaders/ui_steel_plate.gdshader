shader_type canvas_item;

uniform vec4 base_color : source_color = vec4(0.082, 0.100, 0.124, 0.96);
uniform vec4 top_tint : source_color = vec4(0.16, 0.19, 0.23, 0.96);
uniform float grain_strength : hint_range(0.0, 0.12) = 0.032;

float hash12(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

void fragment() {
	float v = clamp(1.0 - UV.y, 0.0, 1.0);
	vec3 col = mix(base_color.rgb * 0.78, top_tint.rgb, pow(v, 1.6) * 0.82);

	// Horizontal brushed cast-iron micro-grain
	float streak = (hash12(vec2(floor(UV.x * 48.0), floor(UV.y * 220.0))) - 0.5) * grain_strength;
	float micro = (hash12(floor(UV * vec2(260.0, 180.0))) - 0.5) * grain_strength * 0.45;
	col = clamp(col + vec3(streak + micro), 0.0, 1.0);

	// Subtle icy sheen along extreme top edge
	float rim = smoothstep(0.06, 0.0, UV.y) * 0.09;
	col += vec3(0.68, 0.80, 0.90) * rim;

	COLOR = vec4(col, COLOR.a * base_color.a);
}
