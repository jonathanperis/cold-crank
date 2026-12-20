shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;

uniform sampler2D overlay_tex : filter_nearest, repeat_disable;
uniform float overlay_alpha : hint_range(0.0, 1.0) = 0.68;

void fragment() {
	vec4 sample_col = texture(overlay_tex, UV);
	float scan = 0.92 + 0.08 * sin(UV.y * 256.0 * 3.14159265);
	ALBEDO = sample_col.rgb * scan;
	ALPHA = sample_col.a * overlay_alpha;
}
