shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform vec4 snow_light : source_color = vec4(0.60, 0.67, 0.74, 1.0);
uniform vec4 snow_mid : source_color = vec4(0.39, 0.46, 0.54, 1.0);
uniform vec4 grid_line_color : source_color = vec4(0.28, 0.34, 0.40, 1.0);
uniform vec4 chunk_border_color : source_color = vec4(0.08, 0.11, 0.15, 1.0);
uniform sampler2D surface_tex : filter_nearest, repeat_disable;
uniform float has_surface_tex = 0.0;

varying vec3 world_pos;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.5);
	return fract(p.x * p.y);
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 tile_uv = fract(world_pos.xz);
	float tile_edge = 1.0 - smoothstep(0.0, 0.04, min(min(tile_uv.x, 1.0 - tile_uv.x), min(tile_uv.y, 1.0 - tile_uv.y)));

	vec2 chunk_uv = fract(world_pos.xz / 64.0);
	float chunk_edge = 1.0 - smoothstep(0.0, 0.004, min(min(chunk_uv.x, 1.0 - chunk_uv.x), min(chunk_uv.y, 1.0 - chunk_uv.y)));

	float drift = 0.5 + 0.5 * sin(world_pos.x * 0.09 + cos(world_pos.z * 0.07) * 2.1);
	float wind_streak = 0.5 + 0.5 * sin(world_pos.x * 0.42 + world_pos.z * 0.14);
	float fine_grain = hash21(floor(world_pos.xz * 3.5)) * 0.045 - 0.022;
	vec3 snow_col = mix(snow_mid.rgb, snow_light.rgb, drift * 0.52 + wind_streak * 0.16 + 0.18) + vec3(fine_grain);
	vec3 col = snow_col;
	float rough = 0.90;

	if (has_surface_tex > 0.5 && world_pos.x >= -64.0 && world_pos.x < 64.0 && world_pos.z >= -64.0 && world_pos.z < 64.0) {
		vec2 suv = (world_pos.xz + vec2(64.0)) / 128.0;
		vec4 surf = texture(surface_tex, suv);
		float snow_frac = clamp(surf.r, 0.0, 1.0);
		float road_tier = surf.g;
		float temp_norm = surf.b;

		// Subtle thermal snowmelt tint near active Boilers / Chemical Fires.
		float warmth = smoothstep(0.68, 0.96, temp_norm);
		snow_col = mix(snow_col, vec3(0.32, 0.34, 0.36), warmth * 0.36);
		col = snow_col;

		if (road_tier > 0.8) {
			// Heated corridor: warm brutalist slate with crisp glowing amber trim.
			col = mix(vec3(0.13, 0.15, 0.17), vec3(0.949, 0.624, 0.239), tile_edge * 0.65);
			rough = 0.62;
		} else if (road_tier > 0.5) {
			// Concrete road: dark wet asphalt with subtle twin tire/track ruts.
			float ruts = smoothstep(0.26, 0.30, tile_uv.y) * (1.0 - smoothstep(0.34, 0.38, tile_uv.y))
				+ smoothstep(0.62, 0.66, tile_uv.y) * (1.0 - smoothstep(0.70, 0.74, tile_uv.y));
			vec3 concrete = vec3(0.16, 0.18, 0.21) * (1.0 - clamp(ruts, 0.0, 1.0) * 0.26);
			col = mix(concrete, snow_col, smoothstep(0.03, 0.58, snow_frac));
			rough = mix(0.58, 0.90, smoothstep(0.03, 0.58, snow_frac));
		} else if (road_tier > 0.2) {
			// Compacted gravel/snow lane.
			vec3 gravel = vec3(0.26, 0.29, 0.32);
			col = mix(gravel, snow_col, smoothstep(0.02, 0.50, snow_frac));
		}
	}

	col = mix(col, grid_line_color.rgb, tile_edge * 0.13);
	col = mix(col, chunk_border_color.rgb, chunk_edge * 0.24);

	ALBEDO = col;
	ROUGHNESS = rough;
	SPECULAR = 0.18;
}
