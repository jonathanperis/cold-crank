shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform vec4 snow_light : source_color = vec4(0.86, 0.90, 0.95, 1.0);
uniform vec4 snow_mid : source_color = vec4(0.65, 0.72, 0.80, 1.0);
uniform vec4 snow_shadow_tint : source_color = vec4(0.38, 0.47, 0.57, 1.0);
uniform vec4 grid_line_color : source_color = vec4(0.247, 0.820, 0.910, 1.0);

uniform sampler2D surface_tex : filter_linear, repeat_disable;
uniform sampler2D snow_normal_tex : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D snow_detail_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D road_detail_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float has_surface_tex = 0.0;
uniform float has_snow_normal = 0.0;
uniform float has_snow_detail = 0.0;
uniform float has_road_detail = 0.0;
uniform vec2 surface_origin = vec2(-64.0, -64.0);
uniform float surface_span = 128.0;
uniform float build_grid_alpha = 0.0;

varying vec3 world_pos;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.5);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float eval_ground_disp(vec2 xz) {
	if (has_surface_tex <= 0.5) return 0.0;
	float inv_span = 1.0 / max(surface_span, 1.0);
	vec2 rel = (xz - surface_origin) * inv_span;
	if (rel.x < 0.0 || rel.x > 1.0 || rel.y < 0.0 || rel.y > 1.0) return 0.0;
	// Snap vertex lookup to texel center so Oil/Ore/Chem/Rubble/Fire edges never bilinear-spike phantom ice ridges!
	vec2 rel_snap = (floor(xz - surface_origin) + 0.5) * inv_span;
	vec4 s_c = textureLod(surface_tex, clamp(rel_snap, vec2(0.0), vec2(1.0)), 0.0);
	float r_c = s_c.g;
	float temp_c = s_c.b;
	float open_snow = (1.0 - smoothstep(0.03, 0.22, r_c)) * (1.0 - smoothstep(0.62, 0.80, temp_c));
	vec2 wp_rot = vec2(xz.x * 0.866 + xz.y * 0.5, -xz.x * 0.5 + xz.y * 0.866);
	float mound = vnoise(wp_rot * 0.085) * 0.65 + vnoise(wp_rot * 0.21 + vec2(3.7, -5.2)) * 0.35;
	float ridge = (s_c.a > 0.055 && s_c.a < 0.078) ? (0.36 * (0.5 + 0.5 * vnoise(wp_rot * 0.35))) : 0.0;
	return mound * 0.14 * open_snow + ridge;
}

void vertex() {
	vec3 wp_base = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float h0 = eval_ground_disp(wp_base.xz);
	float eps = 2.0;
	float hx = eval_ground_disp(wp_base.xz + vec2(eps, 0.0));
	float hz = eval_ground_disp(wp_base.xz + vec2(0.0, eps));
	VERTEX.y += h0;
	NORMAL = normalize(vec3(h0 - hx, eps, h0 - hz));
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 tile_uv = fract(world_pos.xz);
	float tile_edge = 1.0 - smoothstep(0.0, 0.04, min(min(tile_uv.x, 1.0 - tile_uv.x), min(tile_uv.y, 1.0 - tile_uv.y)));

	// Anisotropic wind-swept arctic sastrugi FBM aligned along prevailing wind vector
	vec2 wp = vec2(world_pos.x * 0.866 + world_pos.z * 0.5, -world_pos.x * 0.5 + world_pos.z * 0.866);
	float warp_n = vnoise(wp * 0.045 + vec2(4.2, -2.7)) * 2.4;
	vec2 wp_w = wp + vec2(warp_n * 0.45, warp_n * 1.15);
	float sas_macro = vnoise(vec2(wp_w.x * 0.022, wp_w.y * 0.077)) * 0.58 + vnoise(vec2(wp_w.x * 0.055, wp_w.y * 0.192) + vec2(7.3, -1.9)) * 0.42;
	float sas_fine = vnoise(vec2(wp_w.x * 0.14, wp_w.y * 0.49) + vec2(-3.1, 5.4));
	float wind_streak = 0.5 + 0.5 * sin(wp_w.y * 0.34 + sas_macro * 4.2 + sas_fine * 1.2);
	float micro = hash21(floor(world_pos.xz * 5.0)) * 0.022 - 0.011;
	// Subtle ice-crystal glints on sunlit powdery snow ridges (distance-faded to prevent shimmer)
	float glint_fade = 1.0 - smoothstep(26.0, 62.0, length(world_pos - CAMERA_POSITION_WORLD));
	float glint = step(0.987, hash21(floor(world_pos.xz * 14.0))) * smoothstep(0.55, 0.88, sas_macro * 0.6 + wind_streak * 0.4) * glint_fade;

	vec3 n_map = vec3(0.5, 0.5, 1.0);
	float height_val = sas_macro * 0.72 + sas_fine * 0.28;
	vec2 uv_s1 = wp * 0.052;
	if (has_snow_normal > 0.5) {
		n_map = texture(snow_normal_tex, uv_s1).rgb;
	}

	vec3 snow_col = mix(snow_shadow_tint.rgb, snow_mid.rgb, smoothstep(0.18, 0.64, sas_macro * 0.68 + height_val * 0.32));
	snow_col = mix(snow_col, snow_light.rgb, smoothstep(0.42, 0.86, height_val * 0.58 + wind_streak * 0.42)) + vec3(micro) + vec3(glint * 0.16);
	float rough = mix(0.88, 0.64, wind_streak * 0.55 + glint * 0.45);
	if (has_snow_detail > 0.5) {
		vec4 sd1 = texture(snow_detail_tex, uv_s1);
		float detail_h = dot(sd1.rgb, vec3(0.3333));
		height_val = mix(height_val, detail_h, 0.42);
		snow_col = mix(snow_col, snow_col * mix(vec3(0.88), vec3(1.14), sd1.rgb), 0.52);
		rough = mix(rough, sd1.a, 0.42);
	}
	vec3 col = snow_col;
	float spec = 0.24 + glint * 0.42;
	float snow_normal_mask = 1.0;

	float inv_span = 1.0 / max(surface_span, 1.0);
	vec2 rel = (world_pos.xz - surface_origin) * inv_span;
	if (has_surface_tex > 0.5 && rel.x >= 0.0 && rel.x <= 1.0 && rel.y >= 0.0 && rel.y <= 1.0) {
		vec2 rel_snap = (floor(world_pos.xz - surface_origin) + 0.5) * inv_span;
		vec4 surf_snap = textureLod(surface_tex, clamp(rel_snap, vec2(0.0), vec2(1.0)), 0.0);
		vec4 surf_lin = texture(surface_tex, rel);
		float snow_frac = clamp(surf_lin.r, 0.0, 1.0);
		float road_tier = surf_snap.g;
		float surf_g_lin = surf_lin.g;
		float drift_n = (vnoise(world_pos.xz * 0.85) - 0.5) + (vnoise(world_pos.xz * 2.4) - 0.5) * 0.4;
		float road_blend = smoothstep(0.10, 0.44, surf_g_lin + drift_n * 0.14);
		float ground_fx = surf_snap.a; // 0=clean, ~0.55=rubble gravel, ~1.0=charred chemical fire soot

		// Domain-warped thermal halo eliminates blocky square melt patches around boilers
		vec2 w_off = vec2(vnoise(world_pos.xz * 0.22) - 0.5, vnoise(world_pos.xz * 0.22 + vec2(9.1, 3.7)) - 0.5) * (2.6 * inv_span);
		float temp_norm = texture(surface_tex, clamp(rel + w_off, vec2(0.0), vec2(1.0))).b;
		float warmth = smoothstep(0.68, 0.96, temp_norm);
		vec3 glazed_slate = vec3(0.42, 0.49, 0.56);
		snow_col = mix(snow_col, glazed_slate, warmth * 0.24);
		col = snow_col;
		rough = mix(rough, 0.36, warmth * 0.44);
		spec = mix(spec, 0.40, warmth * 0.38);

		if (road_tier > 0.16 || road_blend > 0.01) {
			// Unified multi-lane boulevard distance field using 4 texel-snapped neighbors (heated curbs stay straight; plowed/compact blend organically via bilinear surf.g!).
			float r_e = textureLod(surface_tex, clamp(rel_snap + vec2(inv_span, 0.0), vec2(0.0), vec2(1.0)), 0.0).g;
			float r_w = textureLod(surface_tex, clamp(rel_snap + vec2(-inv_span, 0.0), vec2(0.0), vec2(1.0)), 0.0).g;
			float r_n = textureLod(surface_tex, clamp(rel_snap + vec2(0.0, -inv_span), vec2(0.0), vec2(1.0)), 0.0).g;
			float r_s = textureLod(surface_tex, clamp(rel_snap + vec2(0.0, inv_span), vec2(0.0), vec2(1.0)), 0.0).g;
			bool b_e = r_e > 0.78;
			bool b_w = r_w > 0.78;
			bool b_n = r_n > 0.78;
			bool b_s = r_s > 0.78;
			bool adj_e = r_e > 0.16;
			bool adj_w = r_w > 0.16;
			bool adj_n = r_n > 0.16;
			bool adj_s = r_s > 0.16;

			float curb_d = 1.0;
			if (!adj_e) curb_d = min(curb_d, 1.0 - tile_uv.x);
			if (!adj_w) curb_d = min(curb_d, tile_uv.x);
			if (!adj_n) curb_d = min(curb_d, tile_uv.y);
			if (!adj_s) curb_d = min(curb_d, 1.0 - tile_uv.y);
			float straight_curb_d = 1.0;
			if (!b_e) straight_curb_d = min(straight_curb_d, 1.0 - tile_uv.x);
			if (!b_w) straight_curb_d = min(straight_curb_d, tile_uv.x);
			if (!b_n) straight_curb_d = min(straight_curb_d, tile_uv.y);
			if (!b_s) straight_curb_d = min(straight_curb_d, 1.0 - tile_uv.y);
			curb_d = max(0.0, curb_d + drift_n * 0.14);
			snow_normal_mask = mix(1.0, 0.15, road_tier > 0.78 ? 1.0 : road_blend);

			float ew_score = (adj_e ? 1.0 : 0.0) + (adj_w ? 1.0 : 0.0);
			float ns_score = (adj_n ? 1.0 : 0.0) + (adj_s ? 1.0 : 0.0);
			if (abs(ew_score - ns_score) < 0.5 || (ew_score > 1.5 && ns_score > 1.5)) {
				float r_e2 = textureLod(surface_tex, clamp(rel_snap + vec2(inv_span * 2.0, 0.0), vec2(0.0), vec2(1.0)), 0.0).g;
				float r_w2 = textureLod(surface_tex, clamp(rel_snap + vec2(-inv_span * 2.0, 0.0), vec2(0.0), vec2(1.0)), 0.0).g;
				float r_n2 = textureLod(surface_tex, clamp(rel_snap + vec2(0.0, -inv_span * 2.0), vec2(0.0), vec2(1.0)), 0.0).g;
				float r_s2 = textureLod(surface_tex, clamp(rel_snap + vec2(0.0, inv_span * 2.0), vec2(0.0), vec2(1.0)), 0.0).g;
				ew_score += (r_e2 > 0.16 ? 1.0 : 0.0) + (r_w2 > 0.16 ? 1.0 : 0.0);
				ns_score += (r_n2 > 0.16 ? 1.0 : 0.0) + (r_s2 > 0.16 ? 1.0 : 0.0);
			}
			bool is_ns = ns_score > ew_score;
			float lane_coord = is_ns ? world_pos.x : world_pos.z;
			float along_pos = is_ns ? world_pos.z : world_pos.x;
			float noise_edge = vnoise(world_pos.xz * 1.35) * 0.14;
			float track_var = vnoise(vec2(along_pos * 0.28, lane_coord * 3.2));
			float f_lane = fract(lane_coord * 0.55 + 0.15);
			float ruts = (smoothstep(0.14, 0.22, f_lane) * (1.0 - smoothstep(0.31, 0.39, f_lane))
				+ smoothstep(0.61, 0.69, f_lane) * (1.0 - smoothstep(0.78, 0.86, f_lane))) * (0.72 + 0.28 * track_var);
			float center_spine = 1.0 - smoothstep(0.0, 0.16, abs(f_lane - 0.50));
			if ((adj_e || adj_w) && (adj_n || adj_s) && (ew_score >= 1.5 && ns_score >= 1.5 || (ew_score >= 1.0 && ns_score >= 1.0))) {
				// Soften cross-ruts inside junctions while keeping subtle slush variation.
				ruts *= 0.22;
				center_spine *= 0.15;
			}

			vec4 rdet = vec4(0.24, 0.29, 0.35, 0.42);
			if (has_road_detail > 0.5) {
				rdet = texture(road_detail_tex, world_pos.xz * 0.16);
			}

			if (road_tier > 0.78) {
				// Heated promenade: dark wet slate with weathered ironstone curbs feathered by wind-blown snow drifts.
				vec3 rdet_cool = rdet.rgb * vec3(0.68, 0.80, 1.04);
				vec3 heated_slate = mix(vec3(0.13, 0.17, 0.23) * (0.88 + 0.18 * vnoise(world_pos.xz * 2.2)), rdet_cool * 0.88, has_road_detail * 0.42);
				heated_slate = mix(heated_slate, vec3(0.07, 0.09, 0.13), ruts * 0.68);
				heated_slate = mix(heated_slate, snow_mid.rgb * 0.76, center_spine * 0.14);
				float curb_n = vnoise(world_pos.xz * 3.8);
				float curb_edge = smoothstep(0.14, 0.02, straight_curb_d + drift_n * 0.05) * smoothstep(0.15, 0.72, 1.0 - snow_frac * 0.65);
				vec3 stone_curb = mix(vec3(0.22, 0.25, 0.29), vec3(0.42, 0.34, 0.25), smoothstep(0.62, 0.90, curb_n) * 0.55);
				col = mix(heated_slate, stone_curb, curb_edge * 0.55);
				col = mix(col, snow_col, smoothstep(0.52, 0.88, snow_frac + drift_n * 0.25) * 0.22);
				rough = mix(0.46, 0.34, ruts);
				spec = mix(0.40, 0.50, ruts);
			} else if (road_tier > 0.46 || road_blend > 0.35) {
				// Wide unified plowed boulevard: dark wet blue-slate crawler tracks blended smoothly into snow drifts!
				float road_mask = road_tier > 0.46 ? smoothstep(0.42, 0.68, road_tier) * max(road_blend, 0.42) : smoothstep(0.35, 0.72, road_blend) * 0.85;
				float outer_berm = (1.0 - smoothstep(0.0, 0.26, curb_d + noise_edge * 0.52));
				float berm_crest = smoothstep(0.0, 0.14, curb_d) * (1.0 - smoothstep(0.14, 0.30, curb_d));
				vec3 rdet_cool = rdet.rgb * vec3(0.66, 0.78, 1.04);
				vec3 slate_road = mix(vec3(0.13, 0.18, 0.25) * (0.88 + 0.20 * vnoise(world_pos.xz * 2.8)), rdet_cool * 0.88, has_road_detail * 0.42);
				slate_road = mix(slate_road, vec3(0.06, 0.08, 0.12), ruts * 0.82);
				float cover = smoothstep(0.14, 0.62, snow_frac + noise_edge * 0.90 - ruts * 0.60 + center_spine * 0.20);
				vec3 road_col = mix(slate_road, snow_col, clamp(cover * 0.56 + outer_berm * 0.62, 0.0, 1.0));
				road_col = mix(road_col, snow_light.rgb, berm_crest * 0.54);
				col = mix(snow_col, road_col, road_mask);
				float lane_rough = mix(mix(0.42, 0.30, ruts), 0.86, cover);
				rough = mix(rough, lane_rough, road_mask);
				spec = mix(spec, mix(mix(0.36, 0.44, ruts), 0.20, cover), road_mask);
			} else {
				// Compacted longitudinal snow tracks carved by heavy crawlers, seamlessly feathering into virgin snow.
				float track_mask = road_blend * (road_tier > 0.16 ? smoothstep(0.18, 0.42, road_tier) : 0.45);
				vec3 slush_track = mix(vec3(0.24, 0.30, 0.38), vec3(0.09, 0.12, 0.18), ruts * 0.82);
				float cover = smoothstep(0.06, 0.54, snow_frac + noise_edge * 0.95 - ruts * 0.40);
				col = mix(snow_col, mix(slush_track, snow_col, cover), track_mask);
				rough = mix(rough, mix(0.62, 0.88, cover), track_mask);
				spec = mix(spec, mix(0.34, 0.22, cover), track_mask);
			}
		}

		// Subtle deposit & impassable ridge tints (ground_fx < 0.25 from SimBridgeNode: 18=Ridge, 22=Oil, 38=Ore, 52=Chem)
		if (ground_fx > 0.04 && ground_fx <= 0.24 && road_tier <= 0.16) {
			float tn = vnoise(world_pos.xz * 2.1);
			if (ground_fx < 0.078) {
				vec3 ridge_col = mix(vec3(0.30, 0.44, 0.56), vec3(0.56, 0.70, 0.80), tn);
				col = mix(col, ridge_col, 0.76);
				rough = 0.34;
				spec = 0.48;
				snow_normal_mask = 0.35;
			} else if (ground_fx < 0.12) {
				float vein = smoothstep(0.36, 0.72, vnoise(world_pos.xz * 1.45 + vec2(2.3, -1.7)));
				col = mix(col, vec3(0.08, 0.09, 0.11), vein * 0.68);
				rough = mix(rough, 0.28, vein * 0.65);
				spec = mix(spec, 0.52, vein * 0.55);
			} else if (ground_fx < 0.18) {
				float outcrop = smoothstep(0.34, 0.74, tn);
				col = mix(col, vec3(0.46, 0.29, 0.20), outcrop * 0.62);
				rough = mix(rough, 0.88, outcrop * 0.55);
			} else {
				float vent = smoothstep(0.34, 0.72, vnoise(world_pos.xz * 1.7 + vec2(-3.1, 4.2)));
				col = mix(col, vec3(0.36, 0.62, 0.56), vent * 0.58);
				rough = mix(rough, 0.60, vent * 0.50);
			}
		}

		// Rubble gravel & debris grit around ruins
		if (ground_fx > 0.25 && ground_fx <= 0.78) {
			float grit = vnoise(world_pos.xz * 4.5);
			vec3 rubble_col = mix(vec3(0.16, 0.15, 0.14), vec3(0.30, 0.28, 0.26), grit);
			col = mix(col, rubble_col, 0.62 * smoothstep(0.25, 0.55, ground_fx));
			rough = 0.94;
			snow_normal_mask = 0.25;
		} else if (ground_fx > 0.78) {
			// Scorched oil-diesel soot crater beneath Chemical Fires!
			float soot_n = vnoise(world_pos.xz * 2.6);
			vec3 soot = mix(vec3(0.03, 0.025, 0.022), vec3(0.14, 0.08, 0.04), soot_n);
			col = mix(col, soot, 0.82 * smoothstep(0.78, 0.96, ground_fx));
			rough = 0.70;
			snow_normal_mask = 0.25;
		}
	}

	// 3-level Symmetric 8x8 Square Blueprint Grid (appears ONLY while placing buildings/roads!)
	if (build_grid_alpha > 0.005) {
		vec2 lot_uv = fract((world_pos.xz - 4.5) / 8.0);
		float lot_edge = 1.0 - smoothstep(0.0, 0.026, min(min(lot_uv.x, 1.0 - lot_uv.x), min(lot_uv.y, 1.0 - lot_uv.y)));
		vec2 local_8 = lot_uv * 8.0;
		float pad_dx = abs(local_8.x - 4.0);
		float pad_dy = abs(local_8.y - 4.0);
		float pad_dist = max(pad_dx, pad_dy);
		float pad_line = (1.0 - smoothstep(0.0, 0.11, abs(pad_dist - 2.15))) * step(pad_dist, 2.30);
		float pad_fill = (1.0 - step(2.15, pad_dist)) * 0.08;
		col = mix(col, grid_line_color.rgb, tile_edge * build_grid_alpha * 0.20);
		col = mix(col, vec3(0.95, 0.68, 0.24), pad_fill * build_grid_alpha);
		col = mix(col, vec3(0.95, 0.68, 0.24), pad_line * build_grid_alpha * 1.15);
		col = mix(col, grid_line_color.rgb, lot_edge * build_grid_alpha * 2.15);
	}

	ALBEDO = col;
	ROUGHNESS = rough;
	SPECULAR = spec;
	NORMAL_MAP = n_map;
	NORMAL_MAP_DEPTH = 0.85 * snow_normal_mask;
}
