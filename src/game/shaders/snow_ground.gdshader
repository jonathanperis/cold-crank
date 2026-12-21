shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform vec4 snow_light : source_color = vec4(0.84, 0.89, 0.95, 1.0);
uniform vec4 snow_mid : source_color = vec4(0.66, 0.74, 0.83, 1.0);
uniform vec4 snow_shadow_tint : source_color = vec4(0.45, 0.54, 0.66, 1.0);
uniform vec4 grid_line_color : source_color = vec4(0.247, 0.820, 0.910, 1.0);

uniform sampler2D surface_tex : filter_linear, repeat_disable;
uniform sampler2D snow_normal_tex : filter_linear_mipmap, repeat_enable;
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

void vertex() {
	vec3 wp_base = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float disp = 0.0;
	if (has_surface_tex > 0.5) {
		float inv_span = 1.0 / max(surface_span, 1.0);
		vec2 rel = (wp_base.xz - surface_origin) * inv_span;
		if (rel.x >= 0.0 && rel.x <= 1.0 && rel.y >= 0.0 && rel.y <= 1.0) {
			vec4 s_c = textureLod(surface_tex, rel, 0.0);
			float r_c = s_c.g;
			float temp_c = s_c.b;
			float r_l = textureLod(surface_tex, clamp(rel + vec2(-inv_span, 0.0), vec2(0.0), vec2(1.0)), 0.0).g;
			float r_r = textureLod(surface_tex, clamp(rel + vec2(inv_span, 0.0), vec2(0.0), vec2(1.0)), 0.0).g;
			float r_u = textureLod(surface_tex, clamp(rel + vec2(0.0, -inv_span), vec2(0.0), vec2(1.0)), 0.0).g;
			float r_d = textureLod(surface_tex, clamp(rel + vec2(0.0, inv_span), vec2(0.0), vec2(1.0)), 0.0).g;
			float road_near = max(max(r_l, r_r), max(r_u, r_d));
			float open_snow = (1.0 - smoothstep(0.05, 0.16, r_c)) * (1.0 - smoothstep(0.62, 0.80, temp_c));
			vec2 wp_rot = vec2(wp_base.x * 0.866 + wp_base.z * 0.5, -wp_base.x * 0.5 + wp_base.z * 0.866);
			float mound = vnoise(wp_rot * 0.085) * 0.65 + vnoise(wp_rot * 0.21 + vec2(3.7, -5.2)) * 0.35;
			float curb_berm = smoothstep(0.20, 0.55, road_near) * (1.0 - smoothstep(0.06, 0.16, r_c)) * 0.055;
			disp = (mound * 0.24 + curb_berm) * open_snow;
		}
	}
	VERTEX.y += disp;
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
	float micro = hash21(floor(world_pos.xz * 5.0)) * 0.024 - 0.012;

	vec3 n_map = vec3(0.5, 0.5, 1.0);
	float height_val = sas_macro * 0.72 + sas_fine * 0.28;
	vec2 uv_s1 = wp * 0.042;
	vec2 uv_s2 = vec2(wp.x * 0.7071 - wp.y * 0.7071, wp.x * 0.7071 + wp.y * 0.7071) * 0.115 + vec2(0.37, -0.21);
	if (has_snow_normal > 0.5) {
		vec4 sn1 = texture(snow_normal_tex, uv_s1);
		vec4 sn2 = texture(snow_normal_tex, uv_s2);
		n_map = normalize(mix(sn1.rgb, sn2.rgb, 0.44) * 2.0 - 1.0) * 0.5 + 0.5;
		height_val = mix(height_val, mix(sn1.a, sn2.a, 0.38), 0.52);
	}

	vec3 snow_col = mix(snow_shadow_tint.rgb, snow_mid.rgb, smoothstep(0.18, 0.64, sas_macro * 0.68 + height_val * 0.32));
	snow_col = mix(snow_col, snow_light.rgb, smoothstep(0.42, 0.88, height_val * 0.58 + wind_streak * 0.42)) + vec3(micro);
	float rough = mix(0.92, 0.72, wind_streak * 0.55);
	if (has_snow_detail > 0.5) {
		vec4 sd1 = texture(snow_detail_tex, uv_s1);
		vec4 sd2 = texture(snow_detail_tex, uv_s2);
		vec3 sdet = mix(sd1.rgb, sd2.rgb, 0.42);
		snow_col = mix(snow_col, snow_col * mix(vec3(0.84), vec3(1.16), sdet), 0.58);
		rough = mix(rough, mix(sd1.a, sd2.a, 0.40), 0.48);
	}
	vec3 col = snow_col;
	float spec = 0.22;

	vec2 rel = (world_pos.xz - surface_origin) / max(surface_span, 1.0);
	if (has_surface_tex > 0.5 && rel.x >= 0.0 && rel.x <= 1.0 && rel.y >= 0.0 && rel.y <= 1.0) {
		vec4 surf = texture(surface_tex, rel);
		float snow_frac = clamp(surf.r, 0.0, 1.0);
		float road_tier = surf.g;
		float ground_fx = surf.a; // 0=clean, ~0.55=rubble gravel, ~1.0=charred chemical fire soot

		// Domain-warped thermal halo eliminates blocky square melt patches around boilers
		vec2 w_off = vec2(vnoise(world_pos.xz * 0.22) - 0.5, vnoise(world_pos.xz * 0.22 + vec2(9.1, 3.7)) - 0.5) * (2.6 / max(surface_span, 1.0));
		float temp_norm = texture(surface_tex, clamp(rel + w_off, vec2(0.0), vec2(1.0))).b;
		float warmth = smoothstep(0.68, 0.96, temp_norm);
		vec3 glazed_slate = vec3(0.36, 0.42, 0.49);
		snow_col = mix(snow_col, glazed_slate, warmth * 0.28);
		col = snow_col;
		rough = mix(rough, 0.42, warmth * 0.42);
		spec = mix(spec, 0.36, warmth * 0.35);

		// Direction-aware twin vehicle crawler tracks & snowplow curbs (zero zebra stripes!)
		float inv_span = 1.0 / max(surface_span, 1.0);
		float r_e = texture(surface_tex, clamp(rel + vec2(inv_span, 0.0), vec2(0.0), vec2(1.0))).g;
		float r_w = texture(surface_tex, clamp(rel + vec2(-inv_span, 0.0), vec2(0.0), vec2(1.0))).g;
		float r_n = texture(surface_tex, clamp(rel + vec2(0.0, -inv_span), vec2(0.0), vec2(1.0))).g;
		float r_s = texture(surface_tex, clamp(rel + vec2(0.0, inv_span), vec2(0.0), vec2(1.0))).g;
		float ew_conn = (r_e > 0.16 ? 1.0 : 0.0) + (r_w > 0.16 ? 1.0 : 0.0);
		float ns_conn = (r_n > 0.16 ? 1.0 : 0.0) + (r_s > 0.16 ? 1.0 : 0.0);
		bool is_ns = ns_conn > ew_conn;
		bool is_inter = ew_conn > 0.5 && ns_conn > 0.5 && abs(ew_conn - ns_conn) < 0.5;
		float cross_uv = is_ns ? tile_uv.x : tile_uv.y;
		float along_pos = is_ns ? world_pos.z : world_pos.x;
		float cross_pos = is_ns ? world_pos.x : world_pos.z;

		float noise_edge = vnoise(world_pos.xz * 1.45) * 0.14;
		float track_var = vnoise(vec2(along_pos * 0.35, cross_pos * 3.8));
		float ruts = smoothstep(0.18, 0.25, cross_uv) * (1.0 - smoothstep(0.32, 0.39, cross_uv))
			+ smoothstep(0.61, 0.68, cross_uv) * (1.0 - smoothstep(0.75, 0.82, cross_uv));
		if (is_inter) {
			float ruts_alt = smoothstep(0.18, 0.25, tile_uv.x) * (1.0 - smoothstep(0.32, 0.39, tile_uv.x))
				+ smoothstep(0.61, 0.68, tile_uv.x) * (1.0 - smoothstep(0.75, 0.82, tile_uv.x));
			ruts = max(ruts, ruts_alt) * 0.65;
		}
		ruts = clamp(ruts, 0.0, 1.0) * (0.68 + 0.32 * track_var);

		vec4 rdet = vec4(0.20, 0.24, 0.29, 0.52);
		if (has_road_detail > 0.5) {
			rdet = texture(road_detail_tex, world_pos.xz * 0.18);
		}

		if (road_tier > 0.78) {
			// Heated corridor: wet dark slate with subtle warm amber curb strips along road edges.
			vec3 heated_slate = mix(vec3(0.16, 0.19, 0.24) * (0.88 + 0.22 * vnoise(world_pos.xz * 2.4)), rdet.rgb * 0.92, has_road_detail * 0.58);
			heated_slate = mix(heated_slate, vec3(0.09, 0.11, 0.14), ruts * 0.52);
			float edge_d = is_inter ? min(min(tile_uv.x, 1.0 - tile_uv.x), min(tile_uv.y, 1.0 - tile_uv.y)) : min(cross_uv, 1.0 - cross_uv);
			float curb = smoothstep(0.08, 0.01, edge_d);
			col = mix(heated_slate, vec3(0.92, 0.54, 0.16), curb * (is_inter ? 0.35 : 0.72));
			rough = mix(0.42, clamp(rdet.a, 0.26, 0.74), has_road_detail * 0.50);
			spec = 0.42;
		} else if (road_tier > 0.46) {
			// Snow-dusted plowed slate avenue with longitudinal crawler tracks & crisp white curb snowbanks.
			float road_mask = smoothstep(0.42, 0.68, road_tier);
			float edge_d = is_inter ? 0.35 : min(cross_uv, 1.0 - cross_uv);
			float drift_edge = smoothstep(0.0, 0.24, edge_d + noise_edge * 0.65);
			float berm = smoothstep(0.0, 0.15, edge_d) * (1.0 - smoothstep(0.15, 0.27, edge_d));
			vec3 slate_road = mix(vec3(0.19, 0.23, 0.28) * (0.90 + 0.18 * vnoise(world_pos.xz * 3.1)), rdet.rgb * 0.95, has_road_detail * 0.55);
			slate_road = mix(slate_road, vec3(0.09, 0.11, 0.14), ruts * 0.62);
			float cover = smoothstep(0.08, 0.58, snow_frac + noise_edge * 1.15 - ruts * 0.38);
			vec3 road_col = mix(slate_road, snow_col, clamp(cover * 0.76 + (1.0 - drift_edge) * 0.58, 0.0, 1.0));
			road_col = mix(road_col, snow_light.rgb * 0.98, berm * 0.48);
			col = mix(snow_col, road_col, road_mask);
			rough = mix(rough, mix(mix(0.48, rdet.a, has_road_detail * 0.55), 0.88, cover), road_mask);
			spec = mix(spec, mix(0.36, 0.20, cover), road_mask);
		} else if (road_tier > 0.16) {
			// Compacted longitudinal snow tracks carved by heavy crawlers with raised wind-dusted center crown.
			float track_mask = smoothstep(0.18, 0.42, road_tier);
			vec3 slush_track = mix(vec3(0.28, 0.33, 0.40), vec3(0.14, 0.17, 0.22), ruts * 0.68);
			float cover = smoothstep(0.06, 0.54, snow_frac + noise_edge * 1.05 - ruts * 0.34);
			col = mix(snow_col, mix(slush_track, snow_col, cover), track_mask);
		}

		// Rubble gravel & debris grit around ruins
		if (ground_fx > 0.25 && ground_fx <= 0.78) {
			float grit = vnoise(world_pos.xz * 4.5);
			vec3 rubble_col = mix(vec3(0.14, 0.13, 0.12), vec3(0.26, 0.24, 0.22), grit);
			col = mix(col, rubble_col, 0.62 * smoothstep(0.25, 0.55, ground_fx));
			rough = 0.96;
		} else if (ground_fx > 0.78) {
			// Scorched oil-diesel soot crater beneath Chemical Fires!
			float soot_n = vnoise(world_pos.xz * 2.6);
			vec3 soot = mix(vec3(0.03, 0.025, 0.022), vec3(0.12, 0.07, 0.04), soot_n);
			col = mix(col, soot, 0.82 * smoothstep(0.78, 0.96, ground_fx));
			rough = 0.72;
		}
	}

	// Build-mode tactical grid appears ONLY while placing buildings/roads!
	if (build_grid_alpha > 0.005) {
		col = mix(col, grid_line_color.rgb, tile_edge * build_grid_alpha);
	}

	ALBEDO = col;
	ROUGHNESS = rough;
	SPECULAR = spec;
	NORMAL_MAP = n_map;
	NORMAL_MAP_DEPTH = 0.85;
}
