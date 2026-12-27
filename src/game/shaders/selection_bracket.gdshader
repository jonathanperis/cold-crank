shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;

uniform vec4 bracket_color : source_color = vec4(0.247, 0.82, 0.91, 0.92);
uniform float arm_length : hint_range(0.10, 0.45) = 0.26;
uniform float line_width : hint_range(0.02, 0.12) = 0.055;
uniform float hairline_width : hint_range(0.005, 0.04) = 0.012;
uniform float pulse_speed : hint_range(0.0, 6.0) = 2.4;
uniform float sim_time = 0.0;

void fragment() {
	vec2 p = abs(UV - vec2(0.5)) * 2.0; // 0 at center, 1 at outer border
	vec2 fw = max(fwidth(p), vec2(0.004));
	float edge_x = 1.0 - p.x;
	float edge_y = 1.0 - p.y;
	float arm = arm_length * 2.0;

	float in_corner_x = (1.0 - smoothstep(line_width - fw.x, line_width + fw.x, edge_x))
		* (1.0 - smoothstep(arm - fw.y, arm + fw.y, edge_y));
	float in_corner_y = (1.0 - smoothstep(line_width - fw.y, line_width + fw.y, edge_y))
		* (1.0 - smoothstep(arm - fw.x, arm + fw.x, edge_x));
	float corner_mask = max(in_corner_x, in_corner_y);

	float hair_x = 1.0 - smoothstep(hairline_width - fw.x, hairline_width + fw.x, edge_x);
	float hair_y = 1.0 - smoothstep(hairline_width - fw.y, hairline_width + fw.y, edge_y);
	float hair_mask = max(hair_x, hair_y);

	float pulse = 0.5 + 0.5 * sin(sim_time * pulse_speed);
	float alpha = max(
		max(corner_mask * bracket_color.a * (0.85 + 0.15 * pulse), hair_mask * bracket_color.a * 0.30),
		0.05 + 0.04 * pulse
	);

	ALBEDO = bracket_color.rgb;
	ALPHA = alpha;
}
