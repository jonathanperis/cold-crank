shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform float sim_time = 0.0;
uniform float blizzard_wind : hint_range(0.0, 1.0) = 0.0;
uniform float arm_swing_scale = 1.0;
uniform float use_baked_pbr = 0.0;
uniform float has_baked_normal = 0.0;
uniform sampler2D baked_albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D baked_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;

varying vec3 v_world_normal;
varying vec4 v_color;
varying vec4 v_custom;
varying vec2 v_uv;
varying vec2 v_uv2;

void vertex() {
	float move_amp = INSTANCE_CUSTOM.a;
	vec3 pos = VERTEX;

	if (move_amp > 0.001) {
		float phase = sim_time * 7.8 + INSTANCE_CUSTOM.b * 6.2831853;
		float s = sin(phase);
		float bob = abs(s) * move_amp;

		if (pos.y < 0.268) {
			// Hip-pivot leg swing around y = 0.285 with smooth hem blend (zero coat/hip tearing)
			float leg_w = smoothstep(0.268, 0.175, pos.y);
			float side = pos.x >= 0.0 ? 1.0 : -1.0;
			float ang = s * side * 0.34 * move_amp * leg_w;
			float ca = cos(ang);
			float sa = sin(ang);
			float dy = pos.y - 0.285;
			float dz = pos.z;
			pos.y = 0.285 + dy * ca - dz * sa + max(0.0, s * side) * 0.020 * move_amp * leg_w;
			pos.z = dy * sa + dz * ca;
		} else {
			// Natural stride bob, gentle lateral weight shift & forward stride lean
			pos.y += bob * 0.015;
			float h = pos.y - 0.268;
			pos.x += s * 0.007 * move_amp;
			pos.z += (blizzard_wind * 0.10 + 0.025 * move_amp) * h;

			// Subtle natural shoulder/torso counter-twist around Y
			float tw = s * 0.075 * move_amp * smoothstep(0.28, 0.56, pos.y);
			float ct = cos(tw);
			float st = sin(tw);
			float tx = pos.x * ct - pos.z * st;
			float tz = pos.x * st + pos.z * ct;
			pos.x = tx;
			pos.z = tz;

			// Shoulder-pivot arm swing protecting coat chest & right-hip tool pouch (|x| <= 0.136);
			// disabled (arm_swing_scale = 0.0) for two-handed riflemen so steel barrels stay rigid.
			if (arm_swing_scale > 0.01 && abs(pos.x) > 0.138 && pos.y < 0.56) {
				float arm_w = smoothstep(0.138, 0.168, abs(pos.x)) * smoothstep(0.56, 0.44, pos.y);
				float arm_side = pos.x >= 0.0 ? -1.0 : 1.0;
				float aang = s * arm_side * 0.26 * move_amp * arm_w * arm_swing_scale;
				float ca = cos(aang);
				float sa = sin(aang);
				float dy = pos.y - 0.545;
				float dz = pos.z;
				pos.y = 0.545 + dy * ca - dz * sa;
				pos.z = dy * sa + dz * ca;
			}
		}
	} else if (pos.y >= 0.268 && blizzard_wind > 0.001) {
		pos.z += blizzard_wind * 0.10 * (pos.y - 0.268);
	}

	VERTEX = pos;
	v_world_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	v_color = COLOR;
	v_custom = INSTANCE_CUSTOM;
	v_uv = UV;
	v_uv2 = UV2;
}

void fragment() {
	float ao = v_uv2.x > 0.02 ? clamp(v_uv2.x, 0.35, 1.0) : 1.0;
	bool hypothermia = v_custom.r > 0.90;
	float snow_dust = smoothstep(0.66, 0.92, v_world_normal.y) * 0.26;
	vec3 snow_col = vec3(0.64, 0.71, 0.79);

	if (use_baked_pbr > 0.5) {
		// Calibrated albedo (no double gamma crush!) so coats & class accents match 06-citizens-classes-sheet.jpg!
		vec3 tex_col = max(texture(baked_albedo_tex, v_uv).rgb, vec3(0.0)) * 1.15;
		vec3 out_col = mix(tex_col * ao, snow_col, snow_dust);
		if (hypothermia) {
			out_col = mix(out_col, vec3(0.55, 0.68, 0.85), 0.35);
		}
		ALBEDO = out_col;
		ROUGHNESS = mix(0.86, 0.92, snow_dust);
		METALLIC = 0.02;
		if (has_baked_normal > 0.5) {
			NORMAL_MAP = texture(baked_normal_tex, v_uv).rgb;
			NORMAL_MAP_DEPTH = 1.05;
		}
	} else {
		vec3 col = max(v_color.rgb, vec3(0.0));
		float mat_cls = v_color.a;
		if (mat_cls <= 0.22) {
			ALBEDO = col;
			EMISSION = col * 1.45;
			ROUGHNESS = 0.32;
		} else {
			vec3 out_col = mix(col * ao, snow_col, snow_dust);
			if (hypothermia) {
				out_col = mix(out_col, vec3(0.55, 0.68, 0.85), 0.35);
			}
			ALBEDO = out_col;
			ROUGHNESS = mix(0.82, 0.40, mat_cls < 0.85 ? 1.0 : 0.0);
			METALLIC = mat_cls < 0.85 ? 0.38 : 0.04;
		}
	}
}
