shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform vec4 snow_light : source_color = vec4(0.863, 0.902, 0.933, 1.0); // #DCE6EE
uniform vec4 snow_mid : source_color = vec4(0.706, 0.769, 0.824, 1.0);
uniform vec4 grid_line_color : source_color = vec4(0.427, 0.502, 0.569, 1.0); // #6D8091
uniform vec4 chunk_border_color : source_color = vec4(0.106, 0.149, 0.192, 1.0); // #1B2631

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 tile_uv = fract(world_pos.xz);
	float tile_edge = 1.0 - smoothstep(0.0, 0.045, min(min(tile_uv.x, 1.0 - tile_uv.x), min(tile_uv.y, 1.0 - tile_uv.y)));

	vec2 chunk_uv = fract(world_pos.xz / 64.0);
	float chunk_edge = 1.0 - smoothstep(0.0, 0.008, min(min(chunk_uv.x, 1.0 - chunk_uv.x), min(chunk_uv.y, 1.0 - chunk_uv.y)));

	// Subtle procedural snow drift variation (Vulkan & Metal portable).
	float drift = 0.5 + 0.5 * sin(world_pos.x * 0.09 + cos(world_pos.z * 0.07) * 2.1);
	vec3 base_col = mix(snow_mid.rgb, snow_light.rgb, drift * 0.65 + 0.2);

	vec3 col = mix(base_col, grid_line_color.rgb, tile_edge * 0.24);
	col = mix(col, chunk_border_color.rgb, chunk_edge * 0.55);

	ALBEDO = col;
	ROUGHNESS = 0.88;
	SPECULAR = 0.15;
}
