shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, fog_disabled;

uniform float day_blend : hint_range(0.0, 1.0) = 1.0;
uniform float blizzard_factor : hint_range(0.0, 1.0) = 0.45;
uniform sampler2D depth_tex : hint_depth_texture, filter_linear;

varying vec2 v_uv;
varying vec4 v_custom;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.5);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

void vertex() {
	v_uv = UV;
	v_custom = INSTANCE_CUSTOM;
}

void fragment() {
	float raw_depth = texture(depth_tex, SCREEN_UV).r;
	vec4 upos = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, raw_depth, 1.0);
	float scene_z = -(upos.z / upos.w);
	float frag_z = -VERTEX.z;
	float soft_fade = smoothstep(0.0, 1.8, max(0.0, scene_z - frag_z));
	vec2 p = v_uv * 2.0 - 1.0;
	float h_edge = smoothstep(1.0, 0.28, abs(p.x));
	float v_edge = smoothstep(0.0, 0.22, v_uv.y) * smoothstep(1.0, 0.16, v_uv.y);
	float seed = v_custom.b * 17.3;
	float wind = mix(0.28, 0.92, blizzard_factor);
	float warp = vnoise(vec2(v_uv.x * 1.8 - TIME * wind * 0.55 + seed, v_uv.y * 2.6 + seed)) * 0.45;
	float drift_a = vnoise(vec2(v_uv.x * 2.2 - TIME * wind + seed + warp, v_uv.y * 3.4 + seed));
	float drift_b = vnoise(vec2(v_uv.x * 4.6 - TIME * wind * 1.45, v_uv.y * 6.2 + seed * 1.4));
	float wisp = smoothstep(0.32, 0.88, drift_a * 0.62 + drift_b * 0.38);
	float alpha = soft_fade * h_edge * v_edge * wisp * clamp(v_custom.a, 0.0, 1.0) * mix(0.11, 0.22, blizzard_factor);
	if (alpha < 0.008) discard;
	vec3 night_mist = mix(vec3(0.18, 0.26, 0.38), vec3(0.34, 0.44, 0.56), wisp);
	vec3 day_mist = mix(vec3(0.68, 0.77, 0.84), vec3(0.88, 0.93, 0.97), wisp);
	ALBEDO = mix(night_mist, day_mist, day_blend);
	ALPHA = alpha;
}
