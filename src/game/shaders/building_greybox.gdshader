shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

varying vec3 v_world_pos;
varying vec3 v_world_normal;
varying vec4 v_color;

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_color = COLOR;
}

void fragment() {
	// Convert sRGB instance colors from C# MultiMesh buffer to linear space for accurate 60-30-10 contrast.
	vec3 lin_col = pow(max(v_color.rgb, vec3(0.0)), vec3(2.2));
	if (v_color.a < 0.95) {
		// Selective emissive channel (furnaces, windows, beacons, headlights, fluid lights) — opaque pass.
		ALBEDO = lin_col;
		EMISSION = lin_col * 2.4;
		ROUGHNESS = 0.28;
		METALLIC = 0.08;
	} else {
		// Brutalist concrete/steel: vertical grounding + procedural snow accumulation on upward faces (docs/10).
		float height_ao = mix(0.65, 1.0, clamp(v_world_pos.y / 3.4, 0.0, 1.0));
		vec3 base_col = lin_col * height_ao;
		float snow_mask = smoothstep(0.68, 0.92, v_world_normal.y);
		vec3 snow_col = pow(vec3(0.84, 0.89, 0.93), vec3(2.2));
		ALBEDO = mix(base_col, snow_col, snow_mask * 0.78);
		ROUGHNESS = mix(0.76, 0.92, snow_mask);
		METALLIC = mix(0.28, 0.02, snow_mask);
	}
}
