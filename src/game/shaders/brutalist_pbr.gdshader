shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform float day_blend : hint_range(0.0, 1.0) = 1.0;
uniform float snow_intensity : hint_range(0.0, 1.0) = 0.78;
uniform float has_pbr_maps = 0.0;
uniform float has_snow_detail = 0.0;
uniform float has_glass_normal = 0.0;
uniform float use_baked_pbr = 0.0;
uniform float has_baked_normal = 0.0;
uniform float has_baked_orm = 0.0;
uniform float studio_hero_pbr = 0.0;
uniform float has_baked_emission = 0.0;
uniform float greenhouse_glow = 0.0;
uniform float hospital_roof_fix = 0.0;

uniform sampler2D concrete_detail_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D concrete_normal_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D steel_detail_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D steel_normal_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D glass_detail_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D glass_normal_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D snow_detail_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D baked_albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D baked_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D baked_orm_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D baked_emission_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;

varying vec3 v_world_pos;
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
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_color = COLOR;
	v_custom = INSTANCE_CUSTOM;
	v_uv = UV;
	v_uv2 = UV2;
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
	vec3 frost_col = vec3(0.32, 0.54, 0.76);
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
		if (studio_hero_pbr > 0.5) {
			float hero_ao = clamp(orm_ao, 0.35, 1.0);
			float hero_r = clamp(orm_r, 0.14, 0.96);
			float hero_m = clamp(orm_m, 0.0, 1.0);
			float ground_ao = mix(0.82, 1.0, smoothstep(0.0, 0.55, v_world_pos.y));
			vec3 hero_col = tex_col * mix(0.45, 1.0, hero_ao) * ground_ao;
			hero_col = mix(hero_col, hero_col * vec3(0.52, 0.43, 0.38), dmg_ratio * 0.60);
			if (is_gelified) hero_col = mix(hero_col, frost_col * 0.72, 0.34);
			float dyn_snow = clamp(smoothstep(0.76, 0.96, v_world_normal.y) * max(0.0, snow_intensity - 0.76) * 1.15, 0.0, 0.55);
			vec3 hero_snow = vec3(0.78, 0.84, 0.90);
			ALBEDO = mix(hero_col, hero_snow, dyn_snow);
			ROUGHNESS = mix(hero_r, 0.90, dyn_snow);
			METALLIC = mix(hero_m, 0.01, dyn_snow);
			if (has_baked_emission > 0.5 && !is_starved && !is_gelified) {
				EMISSION = max(texture(baked_emission_tex, v_uv).rgb, vec3(0.0)) * mix(1.45, 0.95, day_blend);
			}
			if (has_baked_normal > 0.5 && use_real_uv) {
				NORMAL_MAP = texture(baked_normal_tex, v_uv).rgb;
				NORMAL_MAP_DEPTH = mix(1.0, 0.25, dyn_snow);
			}
		} else {
			// Convert linear albedo back to sRGB for accurate masking of baked amber windows & rooftop snow!
			vec3 srgb_tex = pow(max(raw_tex, vec3(0.0)), vec3(1.0 / 2.2));
			float srgb_lum = dot(srgb_tex, vec3(0.2126, 0.7152, 0.0722));
			float warm_mask = smoothstep(0.32, 0.58, srgb_tex.r)
				* smoothstep(0.14, 0.34, srgb_tex.g)
				* (1.0 - smoothstep(0.24, 0.44, srgb_tex.b))
				* smoothstep(0.12, 0.26, srgb_tex.r - srgb_tex.b);
			float cyan_mask = smoothstep(0.36, 0.62, srgb_tex.b)
				* smoothstep(0.32, 0.56, srgb_tex.g)
				* (1.0 - smoothstep(0.18, 0.36, srgb_tex.r));

			// Lived-in recessed dark apartment/hall window bay illumination (~44% deterministic multi-hue tungsten bays)
			float win_bay_mask = 0.0;
			float win_hue_seed = 0.5;
			if (abs(v_world_normal.y) < 0.24 && v_world_pos.y > 0.54 && v_world_pos.y < 3.45) {
				float is_recessed_glass = (1.0 - smoothstep(0.12, 0.19, srgb_lum)) * (1.0 - smoothstep(0.78, 0.88, baked_ao));
				vec3 win_cell = floor(v_world_pos * vec3(1.5, 1.8, 1.5));
				float cell_hash = fract(sin(dot(win_cell, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
				win_hue_seed = fract(sin(dot(win_cell + vec3(5.3, 11.7, 2.9), vec3(23.14, 67.71, 41.23))) * 29483.17);
				win_bay_mask = is_recessed_glass * step(0.56, cell_hash);
			}
			vec3 win_col = mix(vec3(1.0, 0.62, 0.20), vec3(1.0, 0.84, 0.48), win_hue_seed);
			if (win_hue_seed < 0.30) {
				win_col = vec3(1.0, 0.52, 0.14); // Hearth amber
			} else if (win_hue_seed > 0.72) {
				win_col = vec3(1.0, 0.88, 0.62); // Incandescent cream
			}
			float total_warm = max(warm_mask, win_bay_mask * 0.88);

			// Separate baked rooftop snow from weathered slate concrete
			float maxc = max(srgb_tex.r, max(srgb_tex.g, srgb_tex.b));
			float minc = min(srgb_tex.r, min(srgb_tex.g, srgb_tex.b));
			float sat = (maxc - minc) / max(maxc, 0.001);
			float baked_snow_mask = smoothstep(0.62, 0.78, srgb_lum) * (1.0 - smoothstep(0.14, 0.24, sat)) * smoothstep(0.42, 0.68, v_world_normal.y);

			// Rich cool gunmetal slate concrete matching 01-metropolis-blizzard.jpg & 07-hud-mockup.jpg (crisp moody contrast!)
			// Baked 2K PBR assets already embed micro-sharpened albedo & Sobel-fused normal relief (zero redundant triplanar fetches!).
			vec3 lifted_wall = pow(max(tex_col, vec3(0.0)), vec3(1.12)) * 0.62 * vec3(0.86, 0.92, 0.99);
			// Hospital roof patch fix: mute flat bright/tan roof cross pad into understated dark slate + subtle amber mark
			bool is_hosp_roof_patch = hospital_roof_fix > 0.5 && v_world_normal.y > 0.84 && (srgb_lum > 0.62 || (srgb_tex.r > 0.45 && srgb_tex.g > 0.38 && (srgb_tex.r - srgb_tex.b) > 0.12));
			if (is_hosp_roof_patch) {
				lifted_wall = mix(vec3(0.18, 0.22, 0.27), vec3(0.54, 0.40, 0.18), 0.25);
				baked_snow_mask *= 0.15;
			}
			// Subtle frosted architectural edge catch from Blender curvature UV2.y
			lifted_wall = mix(lifted_wall, vec3(0.62, 0.70, 0.78), edge_wear * 0.24);

			vec3 warm_keep = mix(tex_col, win_col, win_bay_mask * (1.0 - warm_mask));
			vec3 emissive_keep = mix(lifted_wall, warm_keep, is_hosp_roof_patch ? 0.0 : max(total_warm, cyan_mask));

			vec3 roof_snow = vec3(0.80, 0.85, 0.90);
			if (has_snow_detail > 0.5 && (baked_snow_mask > 0.01 || v_world_normal.y > 0.58)) {
				vec4 sd = texture(snow_detail_tex, v_world_pos.xz * 0.26);
				roof_snow = mix(roof_snow, roof_snow * mix(vec3(0.86), vec3(1.10), sd.rgb), 0.42);
			}
			vec3 base_ground = mix(emissive_keep, roof_snow, baked_snow_mask);

			float base_ground_ao = mix(0.58, 1.0, smoothstep(0.0, 0.85, v_world_pos.y));
			vec3 col = base_ground * mix(0.68, 1.0, ao * orm_ao) * mix(base_ground_ao, 1.0, baked_snow_mask);
			col = mix(col, col * vec3(0.55, 0.45, 0.39), dmg_ratio * 0.58);
			if (is_gelified) col = mix(col, frost_col * 0.72, 0.34);

			float snow_mask = max(baked_snow_mask * 0.78, smoothstep(0.60, 0.88, v_world_normal.y) * snow_intensity * 0.44);
			if (is_hosp_roof_patch) {
				snow_mask *= 0.15;
			}
			ALBEDO = mix(col, roof_snow, snow_mask);
			ROUGHNESS = mix(clamp(orm_r, 0.16, 0.94), 0.88, snow_mask);
			METALLIC = mix(orm_m, 0.01, snow_mask);
			if (!is_starved && !is_gelified) {
				vec3 em = vec3(0.0);
				if (warm_mask > 0.01 && !is_hosp_roof_patch) {
					em += mix(tex_col, vec3(1.0, 0.56, 0.15), 0.48) * warm_mask * mix(2.75, 1.65, day_blend);
				}
				if (win_bay_mask > 0.01 && warm_mask < 0.2) {
					em += win_col * win_bay_mask * mix(2.05, 1.12, day_blend);
				}
				if (cyan_mask > 0.01) {
					em += vec3(0.18, 0.86, 0.98) * cyan_mask * mix(1.95, 1.08, day_blend);
				}
				if (greenhouse_glow > 0.5 && v_world_pos.y > 0.72 && snow_mask < 0.30) {
					float glass_bay = 1.0 - smoothstep(0.16, 0.38, srgb_lum);
					em += vec3(0.95, 0.72, 0.28) * glass_bay * mix(0.46, 0.22, day_blend);
				}
				EMISSION = em;
			}
			if (has_baked_normal > 0.5 && use_real_uv) {
				NORMAL_MAP = texture(baked_normal_tex, v_uv).rgb;
				NORMAL_MAP_DEPTH = mix(1.25, 0.22, snow_mask);
			}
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
		EMISSION = is_starved ? vec3(0.0) : ind_col * mix(0.88, 0.48, day_blend);
		ROUGHNESS = 0.30;
		METALLIC = 0.20;
	} else if (mat_cls <= 0.73) {
		// MAT_GLASS: Frosted cold industrial wired glazing / dark unlit windows / greenhouse glass.
		vec3 gd_rgb = vec3(0.18, 0.24, 0.30);
		float gd_rough = 0.24;
		if (has_pbr_maps > 0.5) {
			vec4 gd = use_real_uv ? texture(glass_detail_tex, v_uv * 1.4) : sample_triplanar(glass_detail_tex, v_world_pos, n_abs, 0.45);
			gd_rgb = gd.rgb;
			gd_rough = gd.a;
		}
		vec3 glass_col = mix(lin_base, gd_rgb, 0.65) * mix(0.65, 1.0, ao);
		// Subtle warm interior greenhouse/hall spill when operational!
		bool warm_green = lin_base.g > lin_base.r * 1.15;
		if (warm_green && !is_starved && !is_gelified) {
			EMISSION = vec3(0.32, 0.38, 0.22) * mix(0.95, 0.42, day_blend);
		}
		ALBEDO = glass_col;
		ROUGHNESS = clamp(gd_rough, 0.14, 0.88);
		METALLIC = 0.42;
		SPECULAR = 0.75;
		if (has_glass_normal > 0.5 && use_real_uv) {
			NORMAL_MAP = texture(glass_normal_tex, v_uv * 1.4).rgb;
			NORMAL_MAP_DEPTH = 0.72;
		}
	} else if (mat_cls <= 0.86) {
		// MAT_STEEL: Heavy riveted gunmetal iron, pipes, armor & crawler tracks (true tangent-space normal!).
		vec4 sd = use_real_uv ? texture(steel_detail_tex, v_uv) : sample_triplanar(steel_detail_tex, v_world_pos, n_abs, 0.35);
		vec3 n_sample = use_real_uv ? texture(steel_normal_tex, v_uv).rgb : sample_triplanar(steel_normal_tex, v_world_pos, n_abs, 0.35).rgb;
		vec3 mod_val = mix(vec3(0.45), vec3(1.50), sd.rgb);
		vec3 col = clamp(lin_base * mod_val, vec3(0.0), vec3(1.0));
		// Edge wear highlights bare brushed steel along sharp ridges (no cartoon outlines!)
		col = mix(col, min(vec3(1.0), col * 1.45 + vec3(0.04, 0.045, 0.05)), edge_wear * 0.34);
		col = mix(col, col * vec3(0.55, 0.40, 0.33), dmg_ratio * 0.60);
		if (is_gelified) col = mix(col, frost_col * 0.70, 0.40);
		col *= mix(0.45, 1.0, ao);
		float snow_mask = smoothstep(0.66, 0.94, v_world_normal.y) * snow_intensity * 0.34;
		ALBEDO = mix(col, snow_col, snow_mask);
		ROUGHNESS = mix(clamp(sd.a - edge_wear * 0.18, 0.22, 0.94), 0.90, snow_mask);
		METALLIC = mix(0.72, 0.03, snow_mask);
		if (has_pbr_maps > 0.5 && use_real_uv) {
			NORMAL_MAP = n_sample;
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
		vec3 n_sample = use_real_uv ? texture(concrete_normal_tex, v_uv).rgb : sample_triplanar(concrete_normal_tex, v_world_pos, n_abs, 0.32).rgb;
		vec3 mod_val = mix(vec3(0.45), vec3(1.50), cd.rgb);
		vec3 col = clamp(lin_base * mod_val, vec3(0.0), vec3(1.0));
		// Subtle chipped pale concrete highlight along sharp corners
		col = mix(col, min(vec3(1.0), col * 1.24 + vec3(0.03)), edge_wear * 0.26);
		col = mix(col, col * vec3(0.46, 0.41, 0.38), dmg_ratio * 0.65);
		if (is_gelified) col = mix(col, frost_col * 0.65, 0.30);
		col *= mix(0.42, 1.0, ao);
		float snow_mask = smoothstep(0.62, 0.90, v_world_normal.y) * snow_intensity * 0.52;
		ALBEDO = mix(col, snow_col, snow_mask);
		ROUGHNESS = mix(clamp(cd.a, 0.65, 0.98), 0.94, snow_mask);
		METALLIC = mix(0.05, 0.01, snow_mask);
		if (has_pbr_maps > 0.5 && use_real_uv) {
			NORMAL_MAP = n_sample;
			NORMAL_MAP_DEPTH = mix(1.15, 0.20, snow_mask);
		}
	}
}
