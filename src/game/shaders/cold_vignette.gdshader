shader_type canvas_item;

void fragment() {
	vec2 p = (UV - 0.5) * vec2(1.15, 1.0);
	float dist = length(p) * 1.45;
	float vig = smoothstep(0.46, 1.18, dist) * 0.28;
	COLOR = vec4(0.035, 0.055, 0.075, vig);
}
