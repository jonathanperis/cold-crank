shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, fog_disabled;

uniform float sim_time = 0.0;

varying vec2 v_uv;
varying vec4 v_custom;
varying vec3 v_world_pos;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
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
	// Elongated billowing coal smoke / wispy steam ribbon sheared tightly along arctic wind vector.
	float sx = length(MODEL_MATRIX[0].xyz) * 1.38;
	float sy = length(MODEL_MATRIX[1].xyz) * 1.12;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(
		vec4(INV_VIEW_MATRIX[0].xyz * sx, 0.0),
		vec4(INV_VIEW_MATRIX[1].xyz * sy, 0.0),
		vec4(INV_VIEW_MATRIX[2].xyz * sx, 0.0),
		MODEL_MATRIX[3]
	);
	v_uv = UV;
	v_custom = INSTANCE_CUSTOM;
	v_world_pos = MODEL_MATRIX[3].xyz;
}

void fragment() {
	float life_fade = clamp(v_custom.a, 0.0, 1.0);
	if (life_fade < 0.01) discard;
	float cam_dist = length(v_world_pos - CAMERA_POSITION_WORLD);
	if (cam_dist >= 145.0) discard;
	vec2 p = v_uv * 2.0 - 1.0;
	// Strong diagonal wind shear matching arctic blizzard direction
	p.x -= (p.y + 0.5) * 0.62;
	float r = length(p * vec2(0.86, 0.96));
	if (r > 1.25) discard;
	float uv_mask = smoothstep(0.0, 0.14, v_uv.x) * smoothstep(1.0, 0.86, v_uv.x) * smoothstep(0.0, 0.12, v_uv.y) * smoothstep(1.0, 0.88, v_uv.y);
	if (uv_mask < 0.005) discard;

	float seed = v_custom.b * 17.3;
	float tint_dark = clamp(v_custom.g, 0.0, 1.0);
	float ember_glow = clamp(v_custom.r, 0.0, 1.0);

	float n1 = vnoise(p * 2.2 + vec2(sim_time * 0.55 + seed, -sim_time * 0.42));
	float n2 = vnoise(p * 4.8 + vec2(-sim_time * 0.90, sim_time * 0.34 + seed));
	float n3 = vnoise(p * 9.5 + vec2(sim_time * 0.65 - seed, -sim_time * 1.10));
	float puff = (n1 * 0.50 + n2 * 0.32 + n3 * 0.18);

	float edge = smoothstep(0.92, 0.24, r + (puff - 0.5) * 0.58) * uv_mask;
	float dist_fade = smoothstep(145.0, 42.0, cam_dist);

	if (tint_dark < 0.40) {
		// Delicate white-blue exhaust steam wisp (Boiler manifolds, Canteen, Greenhouse, Refinery vents)
		float alpha = edge * life_fade * dist_fade * 0.22;
		if (alpha < 0.015) discard;
		vec3 steam_col = mix(vec3(0.66, 0.75, 0.82), vec3(0.82, 0.88, 0.93), clamp(puff * 0.8 + (1.0 - v_uv.y) * 0.25, 0.0, 1.0));
		ALBEDO = steam_col;
		ALPHA = alpha;
	} else {
		// Dense jet-black billowing coal smoke plume + fiery chimney-mouth ember glow + rising sparks!
		float alpha = edge * edge * life_fade * dist_fade * 0.95;
		if (alpha < 0.02) discard;
		vec3 soot = vec3(0.022, 0.026, 0.034);
		vec3 charcoal = vec3(0.14, 0.17, 0.21);
		vec3 out_col = mix(soot, charcoal, clamp(puff * (1.0 - tint_dark * 0.42) + (1.0 - v_uv.y) * 0.10, 0.0, 1.0));
		// Controlled manual far-distance atmospheric tint (~20%) without bleaching foreground soot
		float far_mist = clamp((cam_dist - 36.0) / 95.0, 0.0, 0.22);
		out_col = mix(out_col, vec3(0.32, 0.39, 0.45), far_mist);
		if (ember_glow > 0.05) {
			float mouth = smoothstep(0.36, 0.0, v_uv.y) * smoothstep(0.65, 0.10, abs(p.x + 0.12));
			out_col += vec3(1.25, 0.50, 0.10) * mouth * ember_glow;
			vec2 sp_uv = v_uv * 28.0 + vec2(seed * 3.1, -sim_time * 5.2);
			vec2 f_sp = fract(sp_uv) - 0.5;
			float spark = smoothstep(0.24, 0.04, length(f_sp)) * step(0.95, hash21(floor(sp_uv))) * smoothstep(0.65, 0.02, v_uv.y);
			out_col += vec3(1.9, 0.85, 0.22) * spark * ember_glow;
		}
		ALBEDO = out_col;
		ALPHA = alpha;
	}
}
