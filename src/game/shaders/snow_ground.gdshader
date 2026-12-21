shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform vec4 snow_light : source_color = vec4(0.74, 0.79, 0.85, 1.0);
uniform vec4 snow_mid : source_color = vec4(0.55, 0.62, 0.70, 1.0);
uniform vec4 snow_shadow_tint : source_color = vec4(0.39, 0.46, 0.55, 1.0);
uniform vec4 grid_line_color : source_color = vec4(0.247, 0.820, 0.910, 1.0);

uniform sampler2D surface_tex : filter_linear, repeat_disable;
uniform sampler2D snow_normal_tex : filter_linear_mipmap, repeat_enable;
uniform float has_surface_tex = 0.0;
uniform float has_snow_normal = 0.0;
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
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 tile_uv = fract(world_pos.xz);
	float tile_edge = 1.0 - smoothstep(0.0, 0.04, min(min(tile_uv.x, 1.0 - tile_uv.x), min(tile_uv.y, 1.0 - tile_uv.y)));

	// Dual-scale wind-swept arctic sastrugi snow relief (zero harsh chunk lines!)
	float macro_drift = vnoise(world_pos.xz * 0.035) * 0.55 + vnoise(world_pos.xz * 0.11 + vec2(3.1, -1.7)) * 0.45;
	float wind_streak = 0.5 + 0.5 * sin(world_pos.x * 0.24 + world_pos.z * 0.08 + macro_drift * 3.8);
	float micro = hash21(floor(world_pos.xz * 5.0)) * 0.032 - 0.016;

	vec3 n_map = vec3(0.5, 0.5, 1.0);
	float height_val = macro_drift;
	if (has_snow_normal > 0.5) {
		vec4 sn1 = texture(snow_normal_tex, world_pos.xz * 0.055);
		vec2 rot_uv = vec2(world_pos.x * 0.866 - world_pos.z * 0.5, world_pos.x * 0.5 + world_pos.z * 0.866) * 0.165;
		vec4 sn2 = texture(snow_normal_tex, rot_uv);
		n_map = normalize(mix(sn1.rgb, sn2.rgb, 0.42) * 2.0 - 1.0) * 0.5 + 0.5;
		height_val = mix(sn1.a, sn2.a, 0.35);
	}

	vec3 snow_col = mix(snow_shadow_tint.rgb, snow_mid.rgb, smoothstep(0.18, 0.62, macro_drift * 0.72 + height_val * 0.28));
	snow_col = mix(snow_col, snow_light.rgb, smoothstep(0.45, 0.90, height_val * 0.62 + wind_streak * 0.38)) + vec3(micro);
	vec3 col = snow_col;
	float rough = mix(0.92, 0.74, wind_streak * 0.5);
	float spec = 0.20;

	vec2 rel = (world_pos.xz - surface_origin) / max(surface_span, 1.0);
	if (has_surface_tex > 0.5 && rel.x >= 0.0 && rel.x <= 1.0 && rel.y >= 0.0 && rel.y <= 1.0) {
		vec4 surf = texture(surface_tex, rel);
		float snow_frac = clamp(surf.r, 0.0, 1.0);
		float road_tier = surf.g;
		float temp_norm = surf.b;
		float ground_fx = surf.a; // 0=clean, ~0.55=rubble gravel, ~1.0=charred chemical fire soot

		// Subtle thermal snowmelt & wet concrete halo around Boilers / Active Fires.
		float warmth = smoothstep(0.66, 0.95, temp_norm);
		vec3 melt_slush = vec3(0.17, 0.19, 0.22);
		snow_col = mix(snow_col, melt_slush, warmth * 0.48);
		col = snow_col;
		rough = mix(rough, 0.58, warmth * 0.45);

		// Organic twin vehicle track / road shoulder texture
		float noise_edge = vnoise(world_pos.xz * 1.45) * 0.16;
		float track_var = vnoise(vec2(world_pos.x * 0.55, world_pos.z * 2.8));
		float ruts = smoothstep(0.22, 0.29, tile_uv.y) * (1.0 - smoothstep(0.35, 0.42, tile_uv.y))
			+ smoothstep(0.58, 0.65, tile_uv.y) * (1.0 - smoothstep(0.71, 0.78, tile_uv.y));
		ruts = clamp(ruts, 0.0, 1.0) * (0.65 + 0.35 * track_var);

		if (road_tier > 0.78) {
			// Heated corridor: warm wet slate with understated glowing amber curb strips.
			vec3 heated_slate = vec3(0.11, 0.13, 0.15) * (0.86 + 0.24 * vnoise(world_pos.xz * 2.4));
			float curb = smoothstep(0.06, 0.0, min(tile_uv.y, 1.0 - tile_uv.y));
			col = mix(heated_slate, vec3(0.82, 0.48, 0.16), curb * 0.55);
			rough = 0.48;
			spec = 0.34;
		} else if (road_tier > 0.46) {
			// Concrete avenue with dark wet twin crawler ruts & drifted snowy berm shoulders.
			float road_mask = smoothstep(0.46, 0.64, road_tier);
			float berm = smoothstep(0.0, 0.14, min(tile_uv.y, 1.0 - tile_uv.y)) * (1.0 - smoothstep(0.14, 0.24, min(tile_uv.y, 1.0 - tile_uv.y)));
			vec3 asphalt = vec3(0.12, 0.14, 0.17) * (0.88 + 0.20 * vnoise(world_pos.xz * 3.1)) * (1.0 - ruts * 0.44);
			float cover = smoothstep(0.05, 0.54, snow_frac + noise_edge - ruts * 0.22);
			vec3 road_col = mix(asphalt, snow_col, cover);
			road_col = mix(road_col, snow_light.rgb * 0.94, berm * 0.52);
			col = mix(snow_col, road_col, road_mask);
			rough = mix(rough, mix(0.46, 0.88, cover), road_mask);
			spec = mix(spec, mix(0.38, 0.18, cover), road_mask);
		} else if (road_tier > 0.16) {
			// Compacted snow/mud tracks carved by heavy crawlers with raised track ridges.
			float track_mask = smoothstep(0.16, 0.34, road_tier);
			vec3 mud_snow = vec3(0.20, 0.23, 0.28) * (1.0 - ruts * 0.38);
			float cover = smoothstep(0.04, 0.50, snow_frac + noise_edge - ruts * 0.18);
			col = mix(snow_col, mix(mud_snow, snow_col, cover), track_mask);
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
	NORMAL_MAP_DEPTH = 0.62;
}
