shader_type canvas_item;

void fragment() {
	vec2 p = (UV - 0.5) * vec2(1.15, 1.0);
	float dist = length(p) * 1.45;
	float vig = smoothstep(0.56, 1.24, dist) * 0.13;
	COLOR = vec4(0.06, 0.09, 0.12, vig);
}
