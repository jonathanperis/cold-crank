shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform float sim_time = 0.0;
uniform float blizzard_wind : hint_range(0.0, 1.0) = 0.0;

varying vec3 v_world_normal;
varying vec4 v_color;
varying vec4 v_custom;

void vertex() {
	float phase = sim_time * 7.8 + INSTANCE_CUSTOM.b * 6.2831853;
	float move_amp = INSTANCE_CUSTOM.a;
	vec3 pos = VERTEX;

	// Pure GPU walk cycle: legs (y < 0.58) counter-swing along Z using sign(x).
	if (pos.y < 0.58) {
		float side = pos.x >= 0.0 ? 1.0 : -1.0;
		float swing = sin(phase) * side * 0.16 * move_amp;
		pos.z += swing;
		pos.y += max(0.0, sin(phase * side)) * 0.055 * move_amp;
	} else {
		// Upper torso bob + subtle forward lean against blizzard wind.
		pos.y += abs(cos(phase)) * 0.045 * move_amp;
		float h = pos.y - 0.58;
		pos.z += blizzard_wind * 0.10 * h;
		if (abs(pos.x) > 0.25 && pos.y < 1.15) {
			float arm_side = pos.x >= 0.0 ? -1.0 : 1.0;
			pos.z += sin(phase) * arm_side * 0.10 * move_amp;
		}
	}

	VERTEX = pos;
	v_world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_color = COLOR;
	v_custom = INSTANCE_CUSTOM;
}

void fragment() {
	vec3 col = max(v_color.rgb, vec3(0.0));
	float mat_cls = v_color.a;
	bool hypothermia = v_custom.r > 0.90;

	if (mat_cls <= 0.22) {
		// Always-on cyan Engineer tank / crimson Militia armband.
		ALBEDO = col;
		EMISSION = col * 1.4;
		ROUGHNESS = 0.35;
	} else {
		float snow_dust = smoothstep(0.65, 0.92, v_world_normal.y) * 0.22;
		vec3 snow_col = vec3(0.58, 0.65, 0.72);
		vec3 out_col = mix(col, snow_col, snow_dust);
		if (hypothermia) {
			out_col = mix(out_col, vec3(0.75, 0.08, 0.06), 0.38);
		}
		ALBEDO = out_col;
		ROUGHNESS = mix(0.72, 0.42, mat_cls < 0.85 ? 1.0 : 0.0);
		METALLIC = mat_cls < 0.85 ? 0.35 : 0.06;
	}
}
