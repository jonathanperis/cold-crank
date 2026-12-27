shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform float day_blend : hint_range(0.0, 1.0) = 1.0;
uniform float snow_intensity : hint_range(0.0, 1.0) = 0.78;
uniform float has_pbr_maps = 0.0;
uniform float has_snow_detail = 0.0;
uniform float use_baked_pbr = 0.0;
uniform float has_baked_normal = 0.0;
uniform float has_baked_orm = 0.0;
uniform float has_baked_emission = 0.0;
uniform float sim_time = 0.0;
uniform float pumpjack_anim = 0.0;
uniform float is_pipe_asset = 0.0;
uniform float has_surface_tex = 0.0;
uniform vec2 surface_origin = vec2(-64.0, -64.0);
uniform float surface_span = 128.0;
uniform sampler2D surface_tex : filter_linear, repeat_disable;

uniform sampler2D concrete_detail_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D concrete_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D steel_detail_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D steel_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D snow_detail_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D baked_albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D baked_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D baked_orm_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D baked_emission_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;

varying vec3 v_world_pos;
varying vec3 v_local_pos;
varying vec3 v_world_normal;
varying vec4 v_color;
varying vec4 v_custom;
varying vec2 v_uv;
varying vec2 v_uv2;

vec4 sample_triplanar(sampler2D tex, vec3 pos, vec3 n_abs, float scale) {
	vec3 w = pow(max(n_abs, vec3(0.001)), vec3(4.0));
	w /= (w.x + w.y + w.z);
	return texture(tex, pos.zy * scale) * w.x
		+ texture(tex, pos.xz * scale) * w.y
		+ texture(tex, pos.xy * scale) * w.z;
}

void vertex() {
	vec3 pos = VERTEX;
	if (pumpjack_anim > 0.5 && pos.y > 1.85 && !(INSTANCE_CUSTOM.r > 0.40 && INSTANCE_CUSTOM.r < 0.85)) {
		float w = clamp((pos.y - 1.85) / 1.2, 0.0, 1.0);
		pos.y += sin(sim_time * 3.2 + INSTANCE_CUSTOM.b * 6.2831853) * 0.14 * w;
	}
	v_world_pos = (MODEL_MATRIX * vec4(pos, 1.0)).xyz;
	v_local_pos = pos;
	v_world_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	v_color = COLOR;
	v_custom = INSTANCE_CUSTOM;
	v_uv = UV;
	v_uv2 = UV2;
	VERTEX = pos;
}

void fragment() {
	float state_code = v_custom.r; // 0.0=normal, 0.25=additive, 0.50=starved, 0.75=gelified, 1.0=alarm
	float dmg_ratio = v_custom.g;
	float var_seed = v_custom.b;
	float mat_cls = v_color.a;

	vec3 n_abs = abs(normalize(v_world_normal));
	// Detect valid baked UV2 (non-zero AO written by Blender studio kit; legacy meshes fallback to 1.0).
	bool has_uv2 = v_uv2.x > 0.02;
	float baked_ao = has_uv2 ? clamp(v_uv2.x, 0.22, 1.0) : mix(0.55, 1.0, smoothstep(0.0, 1.45, v_world_pos.y));
	float edge_wear = has_uv2 ? clamp(v_uv2.y, 0.0, 1.0) : 0.0;
	float height_ao = mix(0.68, 1.0, smoothstep(0.0, 1.10, v_world_pos.y));
	float ao = baked_ao * height_ao;

	float inst_var = mix(0.92, 1.08, var_seed);
	vec3 lin_base = max(v_color.rgb, vec3(0.0)) * inst_var;

	vec3 snow_col = vec3(0.72, 0.78, 0.86);
	vec3 frost_col = vec3(0.46, 0.54, 0.62);
	vec3 additive_cyan = vec3(0.10, 0.48, 0.62);
	vec3 common_amber = vec3(0.82, 0.42, 0.08);
	vec3 alarm_red = vec3(0.68, 0.10, 0.07);

	bool is_gelified = state_code > 0.65 && state_code < 0.85;
	bool is_additive = state_code > 0.15 && state_code < 0.35;
	bool is_starved = state_code > 0.40 && state_code < 0.60;
	bool is_alarm = state_code > 0.90;

	bool use_real_uv = (abs(dFdx(v_uv.x)) + abs(dFdy(v_uv.x)) + abs(dFdx(v_uv.y)) + abs(dFdy(v_uv.y))) > 0.00001;

	if (use_baked_pbr > 0.5) {
		vec3 raw_tex = max(texture(baked_albedo_tex, v_uv).rgb, vec3(0.0));
		vec3 tex_col = raw_tex * inst_var;
		float orm_r = 0.62;
		float orm_m = 0.16;
		float orm_ao = 1.0;
		if (has_baked_orm > 0.5) {
			vec3 orm = texture(baked_orm_tex, v_uv).rgb;
			orm_ao = clamp(orm.r, 0.25, 1.0);
			orm_r = clamp(orm.g, 0.12, 0.96);
			orm_m = clamp(orm.b, 0.0, 1.0);
		}
		float hero_ao = clamp(orm_ao, 0.35, 1.0);
		float hero_r = clamp(orm_r, 0.14, 0.96);
		float hero_m = clamp(orm_m, 0.0, 1.0);
		float ground_ao = mix(0.82, 1.0, smoothstep(0.0, 0.55, v_world_pos.y));
		vec3 hero_col = tex_col * mix(0.45, 1.0, hero_ao) * ground_ao;

		// Deeper roof slate contrast so building silhouettes read clearly against arctic snow.
		float roof_mask = smoothstep(0.72, 0.92, v_world_normal.y);
		hero_col = mix(hero_col, hero_col * vec3(0.68, 0.72, 0.78), roof_mask * 0.45);

		// Faction roof/trim accents encoded in INSTANCE_CUSTOM.a (0=player, 0.33=Nomad, 0.66=Trench, 1.0=Consortium).
		float fac = v_custom.a;
		if (v_world_normal.y > 0.70 && fac > 0.20) {
			vec3 fac_tint = fac < 0.50
				? vec3(0.55, 0.24, 0.12)
				: (fac < 0.82 ? vec3(0.28, 0.34, 0.22) : vec3(0.54, 0.16, 0.14));
			hero_col = mix(hero_col, fac_tint, 0.34 * smoothstep(0.70, 0.90, v_world_normal.y));
		}

		hero_col = mix(hero_col, hero_col * vec3(0.52, 0.43, 0.38), dmg_ratio * 0.60);
		if (is_gelified) hero_col = mix(hero_col, frost_col * 0.72, 0.34);

		float dyn_snow = clamp(smoothstep(0.76, 0.96, v_world_normal.y) * max(0.0, snow_intensity - 0.52) * 1.15, 0.0, 0.58);
		if (has_surface_tex > 0.5) {
			vec2 s_rel = (v_world_pos.xz - surface_origin) / max(surface_span, 1.0);
			if (s_rel.x >= 0.0 && s_rel.x <= 1.0 && s_rel.y >= 0.0 && s_rel.y <= 1.0) {
				float temp_n = texture(surface_tex, s_rel).b;
				dyn_snow *= (1.0 - smoothstep(0.60, 0.88, temp_n) * 0.85);
			}
		}

		vec3 hero_snow = vec3(0.78, 0.84, 0.90);
		ALBEDO = mix(hero_col, hero_snow, dyn_snow);
		ROUGHNESS = mix(hero_r, 0.90, dyn_snow);
		METALLIC = mix(hero_m, 0.01, dyn_snow);

		vec3 em = vec3(0.0);
		vec3 baked_em = (has_baked_emission > 0.5) ? max(texture(baked_emission_tex, v_uv).rgb, vec3(0.0)) : vec3(0.0);
		if (has_baked_emission > 0.5 && !is_starved && !is_gelified) {
			float flick = 0.93 + 0.07 * sin(sim_time * 8.5 + var_seed * 19.0);
			em += baked_em * mix(1.45, 0.95, day_blend) * flick;
		}
		if (is_additive && !is_starved && !is_gelified) {
			if (is_pipe_asset > 1.5) {
				float collar = smoothstep(0.84, 0.91, abs(v_local_pos.x)) * smoothstep(0.55, 0.68, v_local_pos.y) * (1.0 - roof_mask * 0.90);
				em += additive_cyan * collar * mix(0.55, 0.35, day_blend);
			} else if (is_pipe_asset > 0.5) {
				float collar = smoothstep(0.42, 0.48, abs(v_local_pos.x)) * smoothstep(0.08, 0.20, v_local_pos.y) * (1.0 - roof_mask * 0.90);
				em += additive_cyan * collar * mix(0.55, 0.35, day_blend);
			} else if (hero_m > 0.22) {
				float fitting_mask = smoothstep(0.22, 0.48, hero_m) * (1.0 - roof_mask * 0.65);
				em += additive_cyan * fitting_mask * mix(0.58, 0.36, day_blend);
			}
		}
		if (is_alarm && v_local_pos.y > 1.35 && roof_mask < 0.45) {
			float pulse = 0.45 + 0.55 * abs(sin(sim_time * 5.8));
			em += alarm_red * pulse * smoothstep(1.35, 1.95, v_local_pos.y) * mix(1.85, 1.35, day_blend);
		}
		EMISSION = em;

		if (has_baked_normal > 0.5 && use_real_uv) {
			NORMAL_MAP = texture(baked_normal_tex, v_uv).rgb;
			NORMAL_MAP_DEPTH = mix(1.0, 0.25, dyn_snow);
		}
	} else if (mat_cls <= 0.22) {
		// MAT_BEACON: Furnace core, headlights, Geneva-safe amber hospital emblem, militia armbands.
		ALBEDO = lin_base;
		EMISSION = lin_base * mix(2.25, 1.45, day_blend);
		ROUGHNESS = 0.26;
		METALLIC = 0.08;
	} else if (mat_cls <= 0.42) {
		// MAT_WINDOW_LIT: Recessed warm-lit interior window panes & furnace grates.
		// Dims realistically to dark reflective cold glass when building is starved or gelified!
		if (is_starved || is_gelified) {
			ALBEDO = vec3(0.035, 0.048, 0.068);
			EMISSION = vec3(0.0);
			ROUGHNESS = 0.20;
			METALLIC = 0.48;
		} else {
			float pane_var = 0.78 + 0.38 * fract(sin(dot(floor(v_world_pos * 1.8), vec3(12.9898, 78.233, 37.719))) * 43758.5453);
			vec3 glow = lin_base * pane_var;
			ALBEDO = glow * 0.65;
			EMISSION = glow * mix(2.10, 1.25, day_blend);
			ROUGHNESS = 0.20;
			METALLIC = 0.10;
		}
	} else if (mat_cls <= 0.60) {
		// MAT_FLUID: Dynamic fluid gauge collar / valve status ring (clean diegetic signaling).
		vec3 ind_col = common_amber;
		if (is_alarm) ind_col = alarm_red;
		else if (is_gelified) ind_col = frost_col;
		else if (is_additive) ind_col = additive_cyan;
		else if (is_starved) ind_col = vec3(0.06, 0.07, 0.09);
		ALBEDO = ind_col;
		EMISSION = (is_starved || is_gelified) ? vec3(0.0) : ind_col * mix(0.88, 0.48, day_blend);
		ROUGHNESS = 0.30;
		METALLIC = 0.20;
	} else if (mat_cls <= 0.73) {
		// MAT_GLASS: Frosted cold industrial wired glazing / dark unlit windows / greenhouse glass (procedural frost grain, zero dead glass texture).
		float frost_g = fract(sin(dot(floor(v_world_pos.xz * 6.0 + v_world_pos.y * 4.0), vec2(12.9898, 78.233))) * 43758.5453);
		vec3 gd_rgb = mix(vec3(0.14, 0.20, 0.27), vec3(0.24, 0.30, 0.36), frost_g);
		float gd_rough = mix(0.20, 0.34, frost_g);
		vec3 glass_col = mix(lin_base, gd_rgb, 0.65) * mix(0.65, 1.0, ao);
		bool warm_green = lin_base.g > lin_base.r * 1.15;
		if (warm_green && !is_starved && !is_gelified) {
			EMISSION = vec3(0.32, 0.38, 0.22) * mix(0.95, 0.42, day_blend);
		}
		ALBEDO = glass_col;
		ROUGHNESS = clamp(gd_rough, 0.14, 0.88);
		METALLIC = 0.42;
		SPECULAR = 0.75;
	} else if (mat_cls <= 0.86) {
		// MAT_STEEL: Heavy riveted gunmetal iron, pipes, armor & crawler tracks (true tangent-space normal!).
		vec4 sd = use_real_uv ? texture(steel_detail_tex, v_uv) : sample_triplanar(steel_detail_tex, v_world_pos, n_abs, 0.35);
		vec3 mod_val = mix(vec3(0.45), vec3(1.50), sd.rgb);
		vec3 col = clamp(lin_base * mod_val, vec3(0.0), vec3(1.0));
		col = mix(col, min(vec3(1.0), col * 1.45 + vec3(0.04, 0.045, 0.05)), edge_wear * 0.34);
		col = mix(col, col * vec3(0.55, 0.40, 0.33), dmg_ratio * 0.60);
		if (is_gelified) col = mix(col, frost_col * 0.70, 0.40);
		col *= mix(0.45, 1.0, ao);
		float snow_mask = smoothstep(0.66, 0.94, v_world_normal.y) * snow_intensity * 0.34;
		if (has_surface_tex > 0.5) {
			vec2 s_rel = (v_world_pos.xz - surface_origin) / max(surface_span, 1.0);
			if (s_rel.x >= 0.0 && s_rel.x <= 1.0 && s_rel.y >= 0.0 && s_rel.y <= 1.0) {
				snow_mask *= (1.0 - smoothstep(0.60, 0.88, texture(surface_tex, s_rel).b) * 0.85);
			}
		}
		ALBEDO = mix(col, snow_col, snow_mask);
		ROUGHNESS = mix(clamp(sd.a - edge_wear * 0.18, 0.22, 0.94), 0.90, snow_mask);
		METALLIC = mix(0.72, 0.03, snow_mask);
		if (is_pipe_asset > 0.5 && is_additive && !is_starved && !is_gelified) {
			float l1_collar = smoothstep(0.42, 0.48, abs(v_local_pos.x)) * smoothstep(0.08, 0.20, v_local_pos.y);
			EMISSION = additive_cyan * l1_collar * mix(0.55, 0.35, day_blend);
		}
		if (has_pbr_maps > 0.5 && use_real_uv) {
			NORMAL_MAP = texture(steel_normal_tex, v_uv).rgb;
			NORMAL_MAP_DEPTH = mix(1.05, 0.18, snow_mask);
		}
	} else if (mat_cls <= 0.95) {
		// MAT_SNOW: Explicit sculpted snowdrifts & roof snow-caps (clean matte arctic snow).
		vec3 sc = mix(vec3(0.46, 0.53, 0.62), vec3(0.72, 0.79, 0.87), clamp(v_world_normal.y * 0.65 + 0.35, 0.0, 1.0));
		float s_rough = 0.92;
		if (has_snow_detail > 0.5) {
			vec4 sdet = use_real_uv ? texture(snow_detail_tex, v_uv * 0.5) : sample_triplanar(snow_detail_tex, v_world_pos, n_abs, 0.25);
			sc = mix(sc, sdet.rgb, 0.55);
			s_rough = clamp(sdet.a, 0.72, 0.96);
		}
		ALBEDO = sc * mix(0.72, 1.0, ao);
		ROUGHNESS = s_rough;
		METALLIC = 0.01;
		SPECULAR = 0.22;
	} else {
		// MAT_CONC: Board-formed poured brutalist concrete / sandbags / masonry (true tangent-space normal!).
		vec4 cd = use_real_uv ? texture(concrete_detail_tex, v_uv) : sample_triplanar(concrete_detail_tex, v_world_pos, n_abs, 0.32);
		vec3 mod_val = mix(vec3(0.45), vec3(1.50), cd.rgb);
		vec3 col = clamp(lin_base * mod_val, vec3(0.0), vec3(1.0));
		col = mix(col, min(vec3(1.0), col * 1.24 + vec3(0.03)), edge_wear * 0.26);
		col = mix(col, col * vec3(0.46, 0.41, 0.38), dmg_ratio * 0.65);
		if (is_gelified) col = mix(col, frost_col * 0.65, 0.30);
		col *= mix(0.42, 1.0, ao);
		float snow_mask = smoothstep(0.62, 0.90, v_world_normal.y) * snow_intensity * 0.52;
		if (has_surface_tex > 0.5) {
			vec2 s_rel = (v_world_pos.xz - surface_origin) / max(surface_span, 1.0);
			if (s_rel.x >= 0.0 && s_rel.x <= 1.0 && s_rel.y >= 0.0 && s_rel.y <= 1.0) {
				snow_mask *= (1.0 - smoothstep(0.60, 0.88, texture(surface_tex, s_rel).b) * 0.85);
			}
		}
		ALBEDO = mix(col, snow_col, snow_mask);
		ROUGHNESS = mix(clamp(cd.a, 0.65, 0.98), 0.94, snow_mask);
		METALLIC = mix(0.05, 0.01, snow_mask);
		if (has_pbr_maps > 0.5 && use_real_uv) {
			NORMAL_MAP = texture(concrete_normal_tex, v_uv).rgb;
			NORMAL_MAP_DEPTH = mix(1.15, 0.20, snow_mask);
		}
	}
}
