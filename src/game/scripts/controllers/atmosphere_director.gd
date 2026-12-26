extends Node

## Manages lighting, sky/fog/blizzard mood, world-anchored spindrift, snow particles,
## vignette frost shader, dynamic hearth/fire/streetlamp/headlight pools, audio cues,
## and Desktop High vs. Steam Deck graphics presets.

var main: Node3D = null
var audio: Node = null
var fire_lights: Array[OmniLight3D] = []
var hearth_lights: Array[OmniLight3D] = []
var streetlamp_lights: Array[OmniLight3D] = []
var headlight_spots: Array[SpotLight3D] = []
var rim_light: DirectionalLight3D = null
var snow_particles: CPUParticles3D = null
var spindrift_mmi: MultiMeshInstance3D = null
var spindrift_mat: ShaderMaterial = null
var vignette_mat: ShaderMaterial = null

var day_blend: float = 1.0
var citizen_sim_time: float = 0.0
var current_graphics_preset: String = "High"
var current_fullscreen: bool = false
var current_vsync: bool = true
var master_db: float = -14.0
var ambience_scale: float = 1.0
var sfx_scale: float = 1.0
var music_scale: float = 0.55
var max_hearth_lights: int = 6
var max_streetlamp_lights: int = 6

var _flicker_time: float = 0.0
var _last_sky_day: float = -1.0
var _last_sky_blizz: float = -1.0
var _last_mat_day: float = -1.0
var _last_mat_blizz: float = -1.0
var _last_mat_sim_time: float = -1.0
var _last_light_rig_pos: Vector3 = Vector3(1e9, 0.0, 0.0)
var _last_light_tick: int = -1
var _listener_3d: AudioListener3D = null


func setup(p_main: Node3D) -> void:
	main = p_main
	_setup_snow_particles()
	_setup_audio_and_lights()
	if main._camera_rig != null and DisplayServer.get_name() != "headless":
		_listener_3d = AudioListener3D.new()
		_listener_3d.name = "RigAudioListener3D"
		_listener_3d.position = Vector3(0.0, 14.0, 0.0)
		main._camera_rig.add_child(_listener_3d)
		_listener_3d.make_current()


func _setup_snow_particles() -> void:
	snow_particles = CPUParticles3D.new()
	snow_particles.name = "BlizzardSnow"
	snow_particles.amount = 380
	snow_particles.lifetime = 2.4
	snow_particles.preprocess = 1.4
	snow_particles.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	snow_particles.emission_box_extents = Vector3(34.0, 14.0, 34.0)
	snow_particles.position = Vector3(0.0, 14.0, 0.0)
	snow_particles.direction = Vector3(0.55, -1.0, 0.25)
	snow_particles.spread = 18.0
	snow_particles.gravity = Vector3(0.75, -2.2, 0.30)
	snow_particles.initial_velocity_min = 3.2
	snow_particles.initial_velocity_max = 6.8
	var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	img.fill(Color(0.0, 0.0, 0.0, 0.0))
	var c_ang := cos(deg_to_rad(28.0)); var s_ang := sin(deg_to_rad(28.0))
	for y in range(64):
		for x in range(64):
			var rx := float(x) - 31.5; var ry := float(y) - 31.5
			var lx := (rx * c_ang - ry * s_ang) * 0.58; var ly := (rx * s_ang + ry * c_ang) * 1.18
			var d := sqrt(lx * lx + ly * ly)
			if d < 16.0:
				var f := 1.0 - d / 16.0
				var a := f * f * f * 0.78
				if a > 0.004:
					img.set_pixel(x, y, Color(0.92, 0.96, 1.0, a))
	var gtex := ImageTexture.create_from_image(img)
	var pmesh := QuadMesh.new()
	pmesh.size = Vector2(0.26, 0.26)
	var pmat := StandardMaterial3D.new()
	pmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	pmat.albedo_texture = gtex
	pmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	pmat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	pmat.vertex_color_use_as_albedo = true
	pmesh.material = pmat
	snow_particles.mesh = pmesh
	snow_particles.scale_amount_min = 0.55
	snow_particles.scale_amount_max = 1.65
	var ramp := Gradient.new()
	ramp.offsets = PackedFloat32Array([0.0, 0.14, 0.80, 1.0])
	ramp.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 0.92), Color(1, 1, 1, 0.80), Color(1, 1, 1, 0)])
	snow_particles.color_ramp = ramp
	main._camera_rig.add_child(snow_particles)

	if ResourceLoader.exists("res://shaders/vfx_spindrift.gdshader"):
		var sd_sh := load("res://shaders/vfx_spindrift.gdshader") as Shader
		spindrift_mat = ShaderMaterial.new()
		spindrift_mat.shader = sd_sh
		var sd_mesh := QuadMesh.new()
		sd_mesh.size = Vector2(18.0, 3.2)
		sd_mesh.material = spindrift_mat
		var sd_mm := MultiMesh.new()
		sd_mm.transform_format = MultiMesh.TRANSFORM_3D
		sd_mm.use_colors = false
		sd_mm.use_custom_data = true
		sd_mm.instance_count = 20
		sd_mm.mesh = sd_mesh
		for i in range(20):
			var gx := -28.0 + float(i % 5) * (56.0 / 4.0) + sin(float(i) * 2.1) * 2.6
			var gz := -24.0 + float(i / 5) * (48.0 / 3.0) + cos(float(i) * 1.7) * 2.8
			var gy := 0.85 + fmod(float(i) * 0.37, 1.15)
			var sc := 0.88 + float(i % 4) * 0.14
			sd_mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, -0.38).scaled(Vector3(sc, 1.0, 1.0)), Vector3(gx, gy, gz)))
			sd_mm.set_instance_custom_data(i, Color(0.0, 0.0, float(i) / 20.0, minf(0.90, 0.52 + float((i * 3) % 5) * 0.09)))
		spindrift_mmi = MultiMeshInstance3D.new()
		spindrift_mmi.name = "GroundSpindriftMmi"
		spindrift_mmi.multimesh = sd_mm
		spindrift_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		main.add_child(spindrift_mmi)


func _setup_audio_and_lights() -> void:
	var audio_script := load("res://scripts/audio_controller.gd") as Script
	if audio_script != null:
		audio = audio_script.new()
		audio.name = "AudioController"
		main.add_child(audio)
	for i in range(4):
		var fl := OmniLight3D.new()
		fl.name = "FireLight%d" % i
		fl.light_color = Color(1.0, 0.50, 0.14, 1.0)
		fl.omni_range = 24.0; fl.omni_attenuation = 1.15
		fl.light_energy = 0.0; fl.light_volumetric_fog_energy = 0.15; fl.visible = false
		main.add_child(fl); fire_lights.append(fl)
	for i in range(6):
		var hl := OmniLight3D.new()
		hl.name = "HearthLight%d" % i
		hl.light_color = Color(1.0, 0.56, 0.18, 1.0)
		hl.omni_range = 11.0; hl.omni_attenuation = 1.35
		hl.light_energy = 0.0; hl.light_volumetric_fog_energy = 0.06
		hl.shadow_enabled = false; hl.visible = false
		main.add_child(hl); hearth_lights.append(hl)
	for i in range(6):
		var sl := OmniLight3D.new()
		sl.name = "StreetlampLight%d" % i
		sl.light_color = Color(1.0, 0.72, 0.34, 1.0)
		sl.omni_range = 9.0; sl.omni_attenuation = 1.45
		sl.light_energy = 0.0; sl.light_volumetric_fog_energy = 0.05
		sl.shadow_enabled = false; sl.visible = false
		main.add_child(sl); streetlamp_lights.append(sl)
	for i in range(4):
		var sp := SpotLight3D.new()
		sp.name = "VehicleHeadlight%d" % i
		sp.light_color = Color(1.0, 0.80, 0.44, 1.0)
		sp.light_energy = 0.0; sp.light_volumetric_fog_energy = 0.28
		sp.spot_range = 15.0; sp.spot_angle = 36.0; sp.spot_angle_attenuation = 1.35
		sp.shadow_enabled = false; sp.visible = false
		main.add_child(sp); headlight_spots.append(sp)
	rim_light = main.get_node_or_null("ArcticRimLight") as DirectionalLight3D


func update_lighting_and_atmosphere(delta: float, pulse_t: float) -> void:
	var target_day := 1.0 if main.sim.get_shift_phase() == 0 else 0.0
	day_blend = lerpf(day_blend, target_day, minf(1.0, delta * 2.5))
	var tier: int = main.sim.get_climate_tier()
	var blizzard_factor := clampf(float(tier - 1) / 3.0, 0.0, 1.0)
	if main._sun_light != null:
		var base_energy := lerpf(0.32, 0.96, day_blend)
		main._sun_light.light_energy = lerpf(base_energy, base_energy * 0.58, blizzard_factor)
		var base_col := Color(0.34, 0.46, 0.64).lerp(Color(0.88, 0.93, 0.98), day_blend)
		main._sun_light.light_color = base_col.lerp(Color(0.54, 0.66, 0.78), blizzard_factor * 0.62)
	if rim_light != null:
		rim_light.light_energy = lerpf(0.22, 0.30, day_blend) + blizzard_factor * 0.08
	if main._world_env != null and main._world_env.environment != null:
		var env: Environment = main._world_env.environment
		env.ambient_light_energy = lerpf(lerpf(0.20, 0.42, day_blend), 0.24, blizzard_factor)
		if env.sky != null and env.sky.sky_material is ProceduralSkyMaterial and (absf(day_blend - _last_sky_day) > 0.015 or absf(blizzard_factor - _last_sky_blizz) > 0.015):
			_last_sky_day = day_blend
			_last_sky_blizz = blizzard_factor
			var sm := env.sky.sky_material as ProceduralSkyMaterial
			var top_base := Color(0.06, 0.10, 0.17).lerp(Color(0.26, 0.36, 0.46), day_blend)
			var hor_base := Color(0.16, 0.24, 0.34).lerp(Color(0.62, 0.72, 0.80), day_blend)
			var gbot_base := Color(0.05, 0.08, 0.13).lerp(Color(0.22, 0.29, 0.36), day_blend)
			var ghor_base := Color(0.14, 0.20, 0.28).lerp(Color(0.50, 0.60, 0.68), day_blend)
			var storm_haze := Color(0.30, 0.38, 0.46)
			sm.sky_top_color = top_base.lerp(storm_haze * 0.68, blizzard_factor * 0.70)
			sm.sky_horizon_color = hor_base.lerp(storm_haze * 1.12, blizzard_factor * 0.75)
			sm.ground_bottom_color = gbot_base.lerp(storm_haze * 0.55, blizzard_factor * 0.60)
			sm.ground_horizon_color = ghor_base.lerp(storm_haze * 0.92, blizzard_factor * 0.70)
		var fog_base := Color(0.16, 0.24, 0.36).lerp(Color(0.56, 0.66, 0.74), day_blend)
		env.fog_light_color = fog_base.lerp(Color(0.28, 0.37, 0.48), blizzard_factor * 0.78)
		env.fog_depth_begin = lerpf(24.0, 8.5, blizzard_factor)
		env.fog_depth_end = lerpf(118.0, 62.0, blizzard_factor)

	var wr = main.world_renderer
	if wr.headlight_mat != null:
		wr.headlight_mat.set_shader_parameter("day_blend", day_blend)
	if spindrift_mmi != null:
		spindrift_mmi.visible = blizzard_factor >= 0.20
		if main._camera_rig != null:
			# Snap spindrift bounds to 16m grid so terrain-locked world XZ wisps never slide when panning!
			spindrift_mmi.position = Vector3(floor(main._camera_rig.position.x / 16.0) * 16.0, 0.0, floor(main._camera_rig.position.z / 16.0) * 16.0)
	if spindrift_mat != null:
		spindrift_mat.set_shader_parameter("day_blend", day_blend)
		spindrift_mat.set_shader_parameter("blizzard_factor", blizzard_factor)
	if vignette_mat != null:
		var frost := clampf((-main.sim.get_ambient_temp() - 20.0) / 28.0, 0.0, 0.92)
		vignette_mat.set_shader_parameter("frost_intensity", frost)
		vignette_mat.set_shader_parameter("time_sec", pulse_t)
	if snow_particles != null:
		snow_particles.local_coords = false
		snow_particles.amount = (180 if current_graphics_preset == "Steam Deck" else (960 if blizzard_factor >= 0.60 else 380))
		snow_particles.speed_scale = lerpf(0.75, 2.45, blizzard_factor)
		snow_particles.direction = Vector3(lerpf(0.2, 2.4, blizzard_factor), -1.0, lerpf(0.1, 0.6, blizzard_factor)).normalized()
		snow_particles.gravity = Vector3(lerpf(0.5, 16.0, blizzard_factor), -3.0, lerpf(0.2, 4.0, blizzard_factor))
		snow_particles.initial_velocity_min = lerpf(4.0, 14.0, blizzard_factor)
		snow_particles.initial_velocity_max = lerpf(7.0, 22.0, blizzard_factor)
		var pmesh := snow_particles.mesh as QuadMesh
		if pmesh != null:
			pmesh.size = Vector2(0.09, 0.75) if blizzard_factor >= 0.60 else Vector2(0.26, 0.26)

	var snow_int := lerpf(0.68, 1.0, blizzard_factor)
	if absf(day_blend - _last_mat_day) > 0.005 or absf(blizzard_factor - _last_mat_blizz) > 0.005:
		_last_mat_day = day_blend
		_last_mat_blizz = blizzard_factor
		if wr.brutalist_mat != null:
			wr.brutalist_mat.set_shader_parameter("day_blend", day_blend)
			wr.brutalist_mat.set_shader_parameter("snow_intensity", snow_int)
		for m in wr.baked_brutalist_mats:
			m.set_shader_parameter("day_blend", day_blend)
			m.set_shader_parameter("snow_intensity", snow_int)
	var spd: int = main.sim.get_speed()
	if spd > 0:
		citizen_sim_time += delta * float(spd)
	if wr.citizen_mat != null:
		wr.citizen_mat.set_shader_parameter("sim_time", citizen_sim_time)
		wr.citizen_mat.set_shader_parameter("blizzard_wind", blizzard_factor)
	for m in wr.baked_citizen_mats:
		m.set_shader_parameter("sim_time", citizen_sim_time)
		m.set_shader_parameter("blizzard_wind", blizzard_factor)
	if absf(citizen_sim_time - _last_mat_sim_time) > 0.016 or _last_mat_sim_time < 0.0:
		_last_mat_sim_time = citizen_sim_time
		if wr.brutalist_mat != null:
			wr.brutalist_mat.set_shader_parameter("sim_time", citizen_sim_time)
		for m in wr.baked_brutalist_mats:
			m.set_shader_parameter("sim_time", citizen_sim_time)


func force_material_refresh() -> void:
	_last_mat_day = -1.0
	_last_sky_day = -1.0
	_last_mat_sim_time = -1.0


func update_audio_and_fire_lights(delta: float) -> void:
	_flicker_time += delta
	if audio != null:
		var eco_a: PackedFloat32Array = main.sim.get_economy_snapshot()
		var raiders_live: bool = eco_a.size() >= 30 and eco_a[28] > 0.5
		audio.set_state(main.sim.get_speed() == 0, main.sim.get_climate_tier(), raiders_live)
		if main._camera_rig != null:
			audio.set_zoom(main._camera_rig.zoom_t)
			audio.set_listener_world_pos(main._camera_rig.position)
		var evs: PackedFloat32Array = main.sim.drain_audio_events()
		for i in range(evs.size() / 4):
			var o := i * 4
			audio.trigger_cue_3d(int(evs[o]), evs[o + 1], evs[o + 2], maxf(0.25, evs[o + 3]))
	var fpos: PackedFloat32Array = main.sim.get_active_fire_positions()
	var fn := fpos.size() / 3
	for i in range(fire_lights.size()):
		var fl := fire_lights[i]
		if i < fn:
			fl.position = Vector3(fpos[i * 3], 3.4, fpos[i * 3 + 1])
			fl.light_energy = 4.5 * fpos[i * 3 + 2] * (0.85 + 0.25 * sin(_flicker_time * 13.0 + float(i) * 2.1))
			fl.visible = true
		else:
			fl.visible = false

	var cpos: Vector3 = main._camera_rig.position if main._camera_rig != null else Vector3.ZERO
	var cur_tick: int = main.sim.get_tick()
	if main.sim.get_speed() == 0 and cur_tick == _last_light_tick and cpos.distance_squared_to(_last_light_rig_pos) < 0.25:
		return
	_last_light_tick = cur_tick
	_last_light_rig_pos = cpos
	var cached: Dictionary = main.world_renderer.cached_arch_bufs
	var h_cands: Array = []
	for hk in [1, 26, 20, 2, 3, 4, 5, 25, 37]:
		var buf: PackedFloat32Array = cached.get(hk, PackedFloat32Array())
		for j in range(buf.size() / 16):
			var o := j * 16
			var state_code := buf[o + 12]
			if state_code > 0.40 and state_code < 0.85:
				continue
			var local_z := Vector3(buf[o + 2], 0.0, buf[o + 10])
			local_z = Vector3(0.0, 0.0, 1.0) if local_z.length_squared() < 0.01 else local_z.normalized()
			var lp := Vector3(buf[o + 3], 1.05 if hk == 1 else 1.40, buf[o + 11]) + local_z * (2.15 if hk == 1 else 1.55)
			h_cands.append([cpos.distance_squared_to(lp), lp, hk])
	h_cands.sort_custom(func(a, b): return float(a[0]) < float(b[0]))
	var hearth_cap := mini(hearth_lights.size(), max_hearth_lights)
	for hi in range(hearth_lights.size()):
		var hl := hearth_lights[hi]
		if hi < hearth_cap and hi < h_cands.size():
			hl.position = h_cands[hi][1]
			hl.light_color = Color(0.98, 0.84, 0.44, 1.0) if int(h_cands[hi][2]) == 4 else Color(1.0, 0.56, 0.18, 1.0)
			hl.light_energy = lerpf(1.55, 0.72, day_blend) * (0.94 + 0.06 * sin(_flicker_time * 5.0 + float(hi) * 1.7))
			hl.visible = true
		else:
			hl.visible = false

	if main._camera_rig != null and streetlamp_lights.size() > 0:
		var candidates: Array = []
		for bp in main.urban_dressing.streetlamp_bulb_positions:
			candidates.append([cpos.distance_squared_to(bp), bp])
		candidates.sort_custom(func(a, b): return float(a[0]) < float(b[0]))
		var lamp_cap := mini(streetlamp_lights.size(), max_streetlamp_lights)
		for si in range(streetlamp_lights.size()):
			var sl := streetlamp_lights[si]
			if si < lamp_cap and si < candidates.size():
				sl.position = (candidates[si][1] as Vector3) + Vector3(0.0, -0.15, 0.0)
				sl.light_energy = lerpf(1.65, 0.70, day_blend)
				sl.visible = true
			else:
				sl.visible = false

	if headlight_spots.size() > 0:
		var tier: int = main.sim.get_climate_tier()
		var blizz := clampf(float(tier - 1) / 3.0, 0.0, 1.0)
		var spot_energy := lerpf(4.4, 1.15, day_blend) + blizz * 1.1
		var v_cands: Array = []
		for vk_spec in [[30, 0.0], [48, 0.0], [50, 0.0], [46, 1.0], [39, 1.0], [49, 2.0]]:
			var vk: int = vk_spec[0]; var prio: float = vk_spec[1]
			var buf: PackedFloat32Array = cached.get(vk, PackedFloat32Array())
			for vi in range(buf.size() / 16):
				var o := vi * 16
				if buf[o + 12] > 0.65 and buf[o + 12] < 0.85:
					continue
				var fwd := Vector3(buf[o], 0.0, buf[o + 8]).normalized()
				if fwd.length_squared() < 0.1: fwd = Vector3(1.0, 0.0, 0.0)
				var is_train := (vk == 48 or vk == 50)
				var pos := Vector3(buf[o + 3], 1.85 if is_train else 1.25, buf[o + 11]) + fwd * (3.4 if is_train else 1.25)
				v_cands.append([prio * 400.0 + cpos.distance_squared_to(Vector3(buf[o + 3], 0.0, buf[o + 11])), pos, fwd])
		v_cands.sort_custom(func(a, b): return float(a[0]) < float(b[0]))
		for hi_s in range(headlight_spots.size()):
			var sp := headlight_spots[hi_s]
			if hi_s < v_cands.size():
				var pos: Vector3 = v_cands[hi_s][1]
				sp.position = pos
				sp.look_at(pos + (v_cands[hi_s][2] as Vector3) * 8.0 + Vector3(0.0, -1.65, 0.0), Vector3.UP)
				sp.light_energy = spot_energy
				sp.visible = true
			else:
				sp.visible = false


func apply_graphics_preset(preset: String) -> void:
	current_graphics_preset = preset
	var is_deck := preset == "Steam Deck"
	if main._world_env != null and main._world_env.environment != null:
		main._world_env.environment.ssao_enabled = not is_deck
		main._world_env.environment.ssil_enabled = false
		main._world_env.environment.glow_enabled = not is_deck
	if snow_particles != null:
		snow_particles.amount = 140 if is_deck else 380
	if main._sun_light != null:
		main._sun_light.directional_shadow_max_distance = 72.0 if is_deck else 96.0
	max_hearth_lights = 3 if is_deck else 6
	max_streetlamp_lights = 3 if is_deck else 6
	var vp := main.get_viewport()
	if vp != null:
		vp.scaling_3d_scale = 0.75 if is_deck else 1.0
		vp.msaa_3d = Viewport.MSAA_DISABLED if is_deck else Viewport.MSAA_2X
		if main.get_window() != null and is_deck:
			var dpi_scale := DisplayServer.screen_get_scale()
			if dpi_scale > 1.0:
				vp.scaling_3d_scale = minf(vp.scaling_3d_scale, 1.0 / dpi_scale)
	var localized_preset := tr("UI_SYS_PRESET_DECK" if is_deck else "UI_SYS_PRESET_HIGH")
	main.hud_coord.show_toast(tr("UI_PRESET_APPLIED") % localized_preset)
	if main.hud_coord.has_method("show_modal_status"):
		main.hud_coord.show_modal_status(tr("UI_PRESET_APPLIED") % localized_preset)


func apply_display_mode(fullscreen: bool) -> void:
	current_fullscreen = fullscreen
	if DisplayServer.get_name() == "headless":
		return
	var target := DisplayServer.WINDOW_MODE_FULLSCREEN if fullscreen else DisplayServer.WINDOW_MODE_WINDOWED
	if DisplayServer.window_get_mode() != target:
		DisplayServer.window_set_mode(target)


func apply_vsync(enabled: bool) -> void:
	current_vsync = enabled
	if DisplayServer.get_name() == "headless":
		return
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if enabled else DisplayServer.VSYNC_DISABLED)
