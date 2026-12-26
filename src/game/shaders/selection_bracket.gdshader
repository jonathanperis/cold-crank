shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;

uniform vec4 bracket_color : source_color = vec4(0.247, 0.82, 0.91, 0.92);
uniform float arm_length : hint_range(0.10, 0.45) = 0.26;
uniform float line_width : hint_range(0.02, 0.12) = 0.055;
uniform float hairline_width : hint_range(0.005, 0.04) = 0.012;
uniform float pulse_speed : hint_range(0.0, 6.0) = 2.4;

void fragment() {
	vec2 p = abs(UV - vec2(0.5)) * 2.0; // 0 at center, 1 at outer border
	float edge_x = 1.0 - p.x;
	float edge_y = 1.0 - p.y;

	bool in_corner_x = edge_x <= line_width && edge_y <= (arm_length * 2.0);
	bool in_corner_y = edge_y <= line_width && edge_x <= (arm_length * 2.0);
	bool in_hairline = (edge_x <= hairline_width) || (edge_y <= hairline_width);

	float pulse = 0.5 + 0.5 * sin(TIME * pulse_speed);
	float alpha = 0.0;
	if (in_corner_x || in_corner_y) {
		alpha = bracket_color.a * (0.85 + 0.15 * pulse);
	} else if (in_hairline) {
		alpha = bracket_color.a * 0.30;
	} else {
		alpha = 0.05 + 0.04 * pulse;
	}

	ALBEDO = bracket_color.rgb;
	ALPHA = alpha;
}
