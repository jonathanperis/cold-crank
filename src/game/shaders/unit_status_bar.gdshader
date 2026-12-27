shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_opaque, skip_vertex_transform;

uniform float sim_time = 0.0;

varying vec4 v_data;

void vertex() {
	// Camera-facing billboard quad scaled by model basis length, zero rotation distortion.
	vec3 world_origin = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec3 view_pos = (VIEW_MATRIX * vec4(world_origin, 1.0)).xyz;
	float sx = length(MODEL_MATRIX[0].xyz);
	float sy = length(MODEL_MATRIX[1].xyz);
	view_pos.xy += VERTEX.xy * vec2(sx, sy);
	VERTEX = view_pos;
	POSITION = PROJECTION_MATRIX * vec4(VERTEX, 1.0);
	v_data = INSTANCE_CUSTOM;
}

void fragment() {
	float hp = clamp(v_data.r, 0.0, 1.0);
	float ammo = clamp(v_data.g, 0.0, 1.0);
	float fuel = clamp(v_data.b, 0.0, 1.0);
	int flags = int(floor(v_data.a + 0.5));
	bool selected = (flags & 1) != 0;
	bool hostile = (flags & 2) != 0;
	bool gelified = (flags & 4) != 0;

	vec2 uv = UV;
	// Crisp dark steel border + inner dividers calibrated in linear HDR space (prevents ACES pastel washout!).
	float border = step(uv.x, 0.025) + step(0.975, uv.x) + step(uv.y, 0.08) + step(0.92, uv.y);
	vec3 frame_col = vec3(0.015, 0.02, 0.028);
	if (selected) {
		frame_col = vec3(0.72, 0.34, 0.02);
	} else if (gelified) {
		float pulse = 0.5 + 0.5 * sin(sim_time * 6.0);
		frame_col = mix(vec3(0.02, 0.24, 0.58), vec3(0.18, 0.62, 0.85), pulse);
	} else if (hostile) {
		frame_col = vec3(0.55, 0.025, 0.02);
	}

	vec3 empty_track = vec3(0.008, 0.010, 0.014);
	vec3 col = empty_track;
	float frac = (uv.x - 0.025) / 0.95;

	if (border > 0.5) {
		col = frame_col;
	} else if (uv.y >= 0.36 && uv.y < 0.42) {
		col = vec3(0.004, 0.005, 0.008);
	} else if (uv.y >= 0.65 && uv.y < 0.71) {
		col = vec3(0.004, 0.005, 0.008);
	} else if (uv.y < 0.36) {
		if (frac <= hp) {
			col = hostile ? vec3(0.62, 0.03, 0.02) : mix(vec3(0.64, 0.04, 0.02), vec3(0.03, 0.46, 0.11), smoothstep(0.2, 0.75, hp));
		}
	} else if (uv.y < 0.65) {
		if (frac <= ammo) {
			col = vec3(0.70, 0.30, 0.015);
		}
	} else {
		if (frac <= fuel) {
			col = gelified ? vec3(0.10, 0.56, 0.82) : vec3(0.015, 0.28, 0.52);
		}
	}

	ALBEDO = col;
}
