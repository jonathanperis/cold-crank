shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform float day_blend : hint_range(0.0, 1.0) = 1.0;
uniform float snow_intensity : hint_range(0.0, 1.0) = 0.78;

varying vec3 v_world_pos;
varying vec3 v_world_normal;
varying vec4 v_color;
varying vec4 v_custom;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_color = COLOR;
	v_custom = INSTANCE_CUSTOM;
}

void fragment() {
	float state_code = v_custom.r;  // 0.0=normal, 0.25=additive, 0.50=starved/frozen, 0.75=gelified, 1.0=alarm/critical
	float dmg_ratio = v_custom.g;   // 0.0=intact, 0.5=damaged, 1.0=critical
	float var_seed = v_custom.b;    // 0..1 per-instance weathering variation
	float mat_cls = v_color.a;

	// Subtle multiplicative brutalist concrete/steel grain so broad faces read tactile, never checker-mottled.
	float grain = hash21(floor(v_world_pos.xz * 6.0 + v_world_pos.y * 4.0)) * 0.14 - 0.07;
	float height_ao = mix(0.60, 1.0, clamp(v_world_pos.y / 3.2, 0.0, 1.0));
	float inst_var = mix(0.92, 1.06, var_seed);
	// glTF 2.0 COLOR_0 is already linear RGB — do NOT re-apply pow(1.55)!
	vec3 lin_base = max(v_color.rgb, vec3(0.0)) * inst_var;
	float base_lum = dot(v_color.rgb, vec3(0.2126, 0.7152, 0.0722));

	vec3 snow_col = vec3(0.32, 0.38, 0.45);
	vec3 frost_col = vec3(0.32, 0.56, 0.78);
	vec3 additive_cyan = vec3(0.04, 0.48, 0.66);
	vec3 common_amber = vec3(0.86, 0.34, 0.04);
	vec3 alarm_red = vec3(0.68, 0.04, 0.03);

	bool is_gelified = state_code > 0.65 && state_code < 0.85;
	bool is_additive = state_code > 0.15 && state_code < 0.35;
	bool is_starved = state_code > 0.40 && state_code < 0.60;
	bool is_alarm = state_code > 0.90;

	if (mat_cls <= 0.22) {
		// Always-on beacon, Hospital industrial emblem, chemical fire core, militia armband, raider headlights.
		ALBEDO = lin_base;
		EMISSION = lin_base * mix(1.95, 1.35, day_blend);
		ROUGHNESS = 0.28;
		METALLIC = 0.05;
	} else if (mat_cls <= 0.42) {
		// Warm windows, furnace grates, headlights (dim off when starved/frozen/gelified!).
		if (is_starved || is_gelified) {
			ALBEDO = vec3(0.03, 0.04, 0.06);
			EMISSION = vec3(0.0);
			ROUGHNESS = 0.35;
			METALLIC = 0.25;
		} else {
			float em_pow = mix(2.25, 1.35, day_blend);
			ALBEDO = lin_base;
			EMISSION = lin_base * em_pow;
			ROUGHNESS = 0.24;
			METALLIC = 0.05;
		}
	} else if (mat_cls <= 0.66) {
		// Dynamic fluid / valve / indicator ring (shifts between Amber, Cyan Additive, Frost, and Alarm Red).
		vec3 ind_col = common_amber;
		if (is_alarm) ind_col = alarm_red;
		else if (is_gelified) ind_col = frost_col;
		else if (is_additive) ind_col = additive_cyan;
		else if (is_starved) ind_col = vec3(0.06, 0.07, 0.09);
		ALBEDO = ind_col;
		EMISSION = is_starved ? vec3(0.0) : ind_col * mix(1.55, 1.05, day_blend);
		ROUGHNESS = 0.30;
		METALLIC = 0.15;
	} else if (mat_cls <= 0.88) {
		// Heavy oiled iron / steel / armor / tracks (metallic with restrained snow dust on flat tops).
		vec3 col = clamp(lin_base * (1.0 + grain), vec3(0.0), vec3(1.0)) * height_ao;
		col = mix(col, col * vec3(0.55, 0.48, 0.44), dmg_ratio * 0.55);
		if (is_gelified) col = mix(col, frost_col * 0.65, 0.48);
		float snow_mask = smoothstep(0.68, 0.94, v_world_normal.y) * snow_intensity * 0.34;
		ALBEDO = mix(col, snow_col, snow_mask);
		ROUGHNESS = mix(0.46, 0.90, snow_mask);
		METALLIC = mix(0.62, 0.05, snow_mask);
		if (is_alarm) EMISSION = alarm_red * 0.16;
	} else {
		// Brutalist poured concrete / stone / sandbags (skip snow on dark billowing smoke clouds: linear lum ~0.015!).
		vec3 col = clamp(lin_base * (1.0 + grain), vec3(0.0), vec3(1.0)) * height_ao;
		col = mix(col, col * vec3(0.50, 0.46, 0.43), dmg_ratio * 0.60);
		if (is_gelified) col = mix(col, frost_col * 0.65, 0.36);
		float is_smoke = base_lum < 0.022 ? 0.0 : 1.0;
		float snow_mask = smoothstep(0.62, 0.88, v_world_normal.y) * snow_intensity * 0.58 * is_smoke;
		ALBEDO = mix(col, snow_col, snow_mask);
		ROUGHNESS = mix(0.88, 0.95, snow_mask);
		METALLIC = mix(0.06, 0.02, snow_mask);
		if (is_alarm) EMISSION = alarm_red * 0.10;
	}
}
