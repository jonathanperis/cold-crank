shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform float day_blend : hint_range(0.0, 1.0) = 1.0;
uniform float snow_intensity : hint_range(0.0, 1.0) = 0.78;
uniform float has_pbr_maps = 0.0;

uniform sampler2D concrete_detail_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D concrete_normal_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D steel_detail_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D steel_normal_tex : filter_linear_mipmap, repeat_enable;

varying vec3 v_world_pos;
varying vec3 v_world_normal;
varying vec4 v_color;
varying vec4 v_custom;

vec4 sample_triplanar(sampler2D tex, vec3 pos, vec3 n_abs, float scale) {
	vec3 w = pow(max(n_abs, vec3(0.001)), vec3(4.0));
	w /= (w.x + w.y + w.z);
	vec4 tx = texture(tex, pos.zy * scale);
	vec4 ty = texture(tex, pos.xz * scale);
	vec4 tz = texture(tex, pos.xy * scale);
	return tx * w.x + ty * w.y + tz * w.z;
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

	vec3 n_abs = abs(normalize(v_world_normal));
	// Strong grounding contact AO so structures sit solidly in the arctic snowdrift.
	float height_ao = mix(0.48, 1.0, smoothstep(0.0, 1.45, v_world_pos.y));
	float inst_var = mix(0.90, 1.08, var_seed);
	// glTF 2.0 COLOR_0 is already linear RGB — never double-apply pow(1.55).
	vec3 lin_base = max(v_color.rgb, vec3(0.0)) * inst_var;
	float base_lum = dot(v_color.rgb, vec3(0.2126, 0.7152, 0.0722));

	vec3 snow_col = vec3(0.44, 0.51, 0.59);
	vec3 frost_col = vec3(0.30, 0.54, 0.76);
	vec3 additive_cyan = vec3(0.08, 0.50, 0.66); // Restrained industrial gauge cyan (no neon tube!)
	vec3 common_amber = vec3(0.84, 0.36, 0.06);
	vec3 alarm_red = vec3(0.68, 0.05, 0.04);

	bool is_gelified = state_code > 0.65 && state_code < 0.85;
	bool is_additive = state_code > 0.15 && state_code < 0.35;
	bool is_starved = state_code > 0.40 && state_code < 0.60;
	bool is_alarm = state_code > 0.90;

	if (mat_cls <= 0.22) {
		// Always-on beacons, Geneva-safe amber Hospital emblem, headlights, militia armband.
		ALBEDO = lin_base;
		EMISSION = lin_base * mix(1.65, 1.10, day_blend);
		ROUGHNESS = 0.30;
		METALLIC = 0.08;
	} else if (mat_cls <= 0.42) {
		// Multi-pane 1940s industrial windows / furnace grates with dark iron mullions!
		if (is_starved || is_gelified) {
			ALBEDO = vec3(0.025, 0.035, 0.05);
			EMISSION = vec3(0.0);
			ROUGHNESS = 0.32;
			METALLIC = 0.30;
		} else {
			vec2 wuv = fract(vec2(v_world_pos.x + v_world_pos.z, v_world_pos.y) * 2.4);
			float mullion = step(0.08, wuv.x) * step(wuv.x, 0.92) * step(0.10, wuv.y) * step(wuv.y, 0.90);
			float bar_v = 1.0 - (1.0 - step(0.06, abs(wuv.x - 0.5)));
			float pane = mullion * bar_v;
			vec3 glow_col = mix(vec3(0.04, 0.05, 0.06), lin_base, pane);
			float em_pow = mix(2.15, 1.25, day_blend) * pane;
			ALBEDO = glow_col;
			EMISSION = lin_base * em_pow;
			ROUGHNESS = mix(0.65, 0.22, pane);
			METALLIC = mix(0.60, 0.05, pane);
		}
	} else if (mat_cls <= 0.66) {
		// Dynamic fluid pressure gauge collar / valve ring (understated industrial accent).
		vec3 ind_col = common_amber;
		if (is_alarm) ind_col = alarm_red;
		else if (is_gelified) ind_col = frost_col;
		else if (is_additive) ind_col = additive_cyan;
		else if (is_starved) ind_col = vec3(0.05, 0.06, 0.08);
		ALBEDO = ind_col;
		EMISSION = is_starved ? vec3(0.0) : ind_col * mix(1.08, 0.68, day_blend);
		ROUGHNESS = 0.34;
		METALLIC = 0.22;
	} else if (mat_cls <= 0.88) {
		// Riveted heavy oiled iron / armor / crawler tracks via triplanar PBR maps.
		vec3 detail_rgb = vec3(0.5);
		float detail_rough = 0.48;
		vec3 n_sample = vec3(0.5, 0.5, 1.0);
		if (has_pbr_maps > 0.5) {
			vec4 sd = sample_triplanar(steel_detail_tex, v_world_pos, n_abs, 0.28);
			detail_rgb = sd.rgb;
			detail_rough = sd.a;
			n_sample = sample_triplanar(steel_normal_tex, v_world_pos, n_abs, 0.28).rgb;
		}
		vec3 mod_val = mix(vec3(0.64), vec3(1.36), detail_rgb);
		vec3 col = clamp(lin_base * mod_val, vec3(0.0), vec3(1.0)) * height_ao;
		col = mix(col, col * vec3(0.58, 0.44, 0.38), dmg_ratio * 0.58);
		if (is_gelified) col = mix(col, frost_col * 0.60, 0.44);
		float snow_mask = smoothstep(0.66, 0.94, v_world_normal.y) * snow_intensity * 0.36;
		ALBEDO = mix(col, snow_col, snow_mask);
		ROUGHNESS = mix(detail_rough, 0.88, snow_mask);
		METALLIC = mix(0.68, 0.04, snow_mask);
		NORMAL_MAP = n_sample;
		NORMAL_MAP_DEPTH = mix(0.85, 0.20, snow_mask);
		if (is_alarm) EMISSION = alarm_red * 0.14;
	} else {
		// Weathered board-formed brutalist poured concrete / sandbags via triplanar PBR maps.
		vec3 detail_rgb = vec3(0.5);
		float detail_rough = 0.88;
		vec3 n_sample = vec3(0.5, 0.5, 1.0);
		if (has_pbr_maps > 0.5) {
			vec4 cd = sample_triplanar(concrete_detail_tex, v_world_pos, n_abs, 0.24);
			detail_rgb = cd.rgb;
			detail_rough = cd.a;
			n_sample = sample_triplanar(concrete_normal_tex, v_world_pos, n_abs, 0.24).rgb;
		}
		vec3 mod_val = mix(vec3(0.62), vec3(1.38), detail_rgb);
		vec3 col = clamp(lin_base * mod_val, vec3(0.0), vec3(1.0)) * height_ao;
		col = mix(col, col * vec3(0.48, 0.43, 0.40), dmg_ratio * 0.62);
		if (is_gelified) col = mix(col, frost_col * 0.62, 0.34);
		float is_smoke = base_lum < 0.022 ? 0.0 : 1.0;
		float snow_mask = smoothstep(0.58, 0.88, v_world_normal.y) * snow_intensity * 0.56 * is_smoke;
		ALBEDO = mix(col, snow_col, snow_mask);
		ROUGHNESS = mix(detail_rough, 0.94, snow_mask);
		METALLIC = mix(0.08, 0.02, snow_mask);
		NORMAL_MAP = n_sample;
		NORMAL_MAP_DEPTH = mix(0.90, 0.22, snow_mask);
		if (is_alarm) EMISSION = alarm_red * 0.08;
	}
}
