extends Node2D
## 부여전기 — 게임 본체 (월드·이동·NPC·몬스터·분위기). 화면 UI는 ui.gd

const T := 48
const CHUNK := 16
const WALK_MS := 250.0   # 걷기: 한 칸에 0.25초 (바람의나라보다 살짝 빠르게)
const RUN_MS := 160.0    # 달리기
const DIRS := [Vector2i(0, 1), Vector2i(-1, 0), Vector2i(1, 0), Vector2i(0, -1)] # 아래 왼 오른 위
const CLOTH_COLORS := ["#4a7ab0", "#b5523b", "#3f8a5a", "#8a5aa8"]
const SAVE_PATH := "user://sabi_save.json"   # 사비의 바다: 예전(부여전기) 저장은 쓰지 않음
const HOME := "sabi"

var G: Dictionary = {}          # game.json (ITEMS, NPCS, MONSTERS ...)
var maps: Dictionary = {}       # id → 맵 데이터
var map: Dictionary = {}
var state := "title"
var now := 0.0                  # ms
var pl: Dictionary = {}
var pe := {"fx": 0.0, "fy": 0.0, "t": 1.0, "swing": -9999.0, "cast": -9999.0}
var input_dir := -1
var input_act := false
var npcs: Array = []
var mons: Array = []
var last_zone := ""
var fading := false
var act_cd := 0.0
var combat_notice := false
var lock_msg_t := -9999.0
var title_pan := 0.0

# 노드
var cam: Camera2D
var ground_layer: Node2D
var ground_fx: Node2D
var flat_layer: Node2D
var ents: Node2D
var fx: Node2D
var grade_rect: ColorRect; var amb: Node2D; var chimneys: Array = []; var incense: Array = []; var flowers: Array = []
var SWAY: ShaderMaterial; var BOB: ShaderMaterial
const SWAY_KINDS := ["pine", "pine2", "oak", "willow", "cherry", "bigtree", "ytree_c", "ytree_o", "bush", "reeds", "grass", "banner", "laundry", "lily"]
const SMOKE_BLDS := ["house", "house2", "fisher", "tavern", "smith", "hideout"]
var player_node: Node2D
var ui: CanvasLayer

var tex_cache: Dictionary = {}
var chunk_nodes: Dictionary = {}
var anim_objs: Array = []     # [sprite, [tex...]]
var torches: Array = []
var water_tiles: Array = []
var clouds: Array = []
var parts: Array = []
var floats: Array = []
var drops: Array = []         # 바닥에 떨어진 물건 {x, y, id, n} (id == "money" 이면 엽전)
var respawns: Array = []      # {t, sp}
var regen_t := 0.0
var pot_cd := 0.0
var shake_until := -1.0; var shake_amp := 0.0   # 화면 흔들림
var combo_n := 0; var combo_t := -9999.0          # 3연타
var hurt_t := -9999.0         # 플레이어가 맞은 시각 (붉게 깜빡)
var lvl_fx := -9999.0         # 레벨업 빛
var sk_cd: Dictionary = {}    # 기술 → 다시 쓸 수 있는 시각
var skill_fx: Array = []      # 기술 효과 그림
var atk_buff := 0.0; var atk_buff_until := -1.0
var buffs: Dictionary = {}     # 부적 효과: 종류 → {"amt", "until"}
var lotus_n := 0; var lotus_t := 0.0; var lotus_amt := 0; var ward_col := Color.WHITE   # 연화·호신부
var poison_until := -1.0; var poison_t := 0.0
var bot = null                # 자동 플레이 시험 봇
var pad_used := false         # 게임패드(컨트롤러)를 쓰는 중
func buff(k: String) -> float:
	var b = buffs.get(k)
	return float(b.amt) if b != null and now < float(b.until) else 0.0

var S: Dictionary = {}          # 마을 사람 말·도감 글 (tools/story.py)
var pets: Array = []            # 마을 동물·찾는 동물
var _chat_t := 3000.0

# ───────── 시작 ─────────
func _ready() -> void:
	randomize()
	G = _load_json("res://data/game.json"); S = _load_json("res://data/story.json"); DOOR = _load_json("res://data/doors.json")
	for id in G.MAPS:
		maps[id] = _load_json("res://data/map_%s.json" % id)
	_make_interiors()
	ground_layer = Node2D.new(); ground_layer.z_index = -20; add_child(ground_layer)
	ground_fx = Node2D.new(); ground_fx.z_index = -15; ground_fx.draw.connect(_draw_ground_fx); add_child(ground_fx)
	flat_layer = Node2D.new(); flat_layer.z_index = -10; add_child(flat_layer)
	ents = Node2D.new(); ents.y_sort_enabled = true; add_child(ents)
	fx = Node2D.new(); fx.z_index = 20; fx.draw.connect(_draw_fx); add_child(fx)
	amb = Node2D.new(); amb.z_index = 19; amb.draw.connect(_draw_amb); add_child(amb)
	_grade_init()
	cam = Camera2D.new(); add_child(cam); cam.make_current()
	ui = preload("res://scripts/ui.gd").new(); ui.game = self; add_child(ui)
	scene.setup(self); add_child(scene)
	_audio_init()
	get_viewport().size_changed.connect(_update_zoom)
	_update_zoom()
	pl = new_player()
	enter_map(HOME, int(maps[HOME].start.x), int(maps[HOME].start.y), 0, true)
	ui.show_title(load_save() != null)
	play_bgm("bgm_title")
	if not OS.has_environment("BUYEO_SHOT") and not OS.has_environment("BUYEO_BOT"): check_update()

# ───────── 업데이트 확인 (처음 화면에서만, 게임 중엔 안 함) ─────────
const REPO := "kakario777-netizen/buyeo-rpg"
var _upd_dl: HTTPRequest = null

func _vnum(p: String) -> int:
	if not FileAccess.file_exists(p): return 0
	var t := FileAccess.get_file_as_string(p).strip_edges()
	return int(t) if t.is_valid_int() else 0

func check_update() -> void:
	ui.set_update_state("업데이트 확인 중…", -1.0, true)
	var cur := maxi(_vnum("res://version.txt"), _vnum("user://patch_ver.txt") if FileAccess.file_exists("user://patch.pck") else 0)
	var h := HTTPRequest.new(); h.timeout = 6; add_child(h)
	var latest := {}
	if h.request("https://api.github.com/repos/%s/releases/latest" % REPO, ["User-Agent: buyeo-rpg", "Accept: application/vnd.github+json"]) == OK:
		var r: Array = await h.request_completed
		if r[0] == HTTPRequest.RESULT_SUCCESS and r[1] == 200:
			var j = JSON.parse_string((r[3] as PackedByteArray).get_string_from_utf8())
			if typeof(j) == TYPE_DICTIONARY:
				var n_s := String(j.get("tag_name", "")).get_slice("-", 1)
				for a in j.get("assets", []):
					if String(a.get("name", "")) == "buyeo.pck": latest = {"n": int(n_s) if n_s.is_valid_int() else 0, "url": a.browser_download_url}
	h.queue_free()
	if latest.is_empty() or int(latest.n) <= cur or state != "title":
		ui.set_update_state("최신 버전이에요" if not latest.is_empty() else "", -1.0, false); return
	ui.set_update_state("새 버전 받는 중…", 0.0, true)
	_upd_dl = HTTPRequest.new(); _upd_dl.timeout = 300; _upd_dl.download_file = "user://patch_dl.pck"; _upd_dl.max_redirects = 10; add_child(_upd_dl)
	var ok := false
	if _upd_dl.request(latest.url, ["User-Agent: buyeo-rpg"]) == OK:
		var r2: Array = await _upd_dl.request_completed
		ok = r2[0] == HTTPRequest.RESULT_SUCCESS and r2[1] == 200
	_upd_dl.queue_free(); _upd_dl = null
	if not ok:
		ui.set_update_state("업데이트를 못 받았어요 — 그대로 할 수 있어요", -1.0, false); return
	DirAccess.remove_absolute("user://patch.pck")
	DirAccess.rename_absolute("user://patch_dl.pck", "user://patch.pck")
	var f := FileAccess.open("user://patch_ver.txt", FileAccess.WRITE); f.store_string(str(latest.n)); f.close()
	ui.set_update_state("새 버전 적용 중…", 1.0, true)
	await get_tree().create_timer(0.3).timeout
	get_tree().change_scene_to_file("res://boot.tscn")   # 새 내용으로 다시 불러옴

# 저장하고 처음 화면으로 (다시 업데이트 확인)
func save_and_title() -> void:
	if state == "play" and not pl.dead: save_game()
	get_tree().change_scene_to_file("res://boot.tscn")

# ───────── 소리 · 설정 ─────────
var _was_in := false
var cfg := {"bgm": 0.6, "sfx": 0.8, "voice": 1.0, "fx": true, "fps": 60, "pad": 0.8, "shake": true}
var bgm_p: AudioStreamPlayer; var amb_p: AudioStreamPlayer; var sfx_ps: Array = []; var cur_bgm := ""; var cur_amb := ""
var _snd := {}; var _snd_t := {}
const CFG_PATH := "user://settings.json"

func _audio_init() -> void:
	if FileAccess.file_exists(CFG_PATH):
		var j = JSON.parse_string(FileAccess.get_file_as_string(CFG_PATH))
		if typeof(j) == TYPE_DICTIONARY:
			for k in j: cfg[k] = j[k]
	bgm_p = AudioStreamPlayer.new(); add_child(bgm_p)
	amb_p = AudioStreamPlayer.new(); add_child(amb_p)
	voice_p = AudioStreamPlayer.new(); add_child(voice_p)
	for i in 12:
		var a := AudioStreamPlayer.new(); add_child(a); sfx_ps.append(a)
	apply_cfg()

func save_cfg() -> void:
	var f := FileAccess.open(CFG_PATH, FileAccess.WRITE)
	if f: f.store_string(JSON.stringify(cfg)); f.close()

func apply_cfg() -> void:
	bgm_p.volume_db = linear_to_db(maxf(.0001, float(cfg.bgm))) - 4.0
	amb_p.volume_db = linear_to_db(maxf(.0001, float(cfg.bgm))) - 13.0
	for a in sfx_ps: a.volume_db = linear_to_db(maxf(.0001, float(cfg.sfx)))
	voice_p.volume_db = linear_to_db(maxf(.0001, float(cfg.voice))) + 1.0
	Engine.max_fps = int(cfg.fps)
	if ui != null: ui.set_touch_alpha(float(cfg.pad))

# 주민 목소리 (voice/lines.json 의 이름 = snd/voice/<이름>.ogg). 말하는 동안 배경음은 낮춤
var voice_p: AudioStreamPlayer; var voice_id := ""
func say_voice(id: String) -> void:
	stop_voice(); if not scene.on: stop_spots()
	if voice_p == null or float(cfg.voice) <= .001: return
	var st := _stream("voice/" + id)
	if st == null: return
	voice_id = id; voice_p.stream = st; voice_p.play(); _duck(true)
	voice_p.finished.connect(func(): voice_id = ""; _duck(false), CONNECT_ONE_SHOT)

# 지나가며 들리는 말(혼잣말·장면 외침·문 너머): 가까울수록 크게. 대화창 목소리가 나올 땐 조용히
var VMAP := {}; var spot_ps: Array = []; var _spot_last := {}; var _spot_next := 0.0
func voice_of(who: String, text: String) -> String:
	if VMAP.is_empty(): VMAP = _load_json("res://data/voice_map.json")
	return String(VMAP.get(who + "|" + text, ""))
func say_spot(who: String, text: String, tx: int, ty: int, crowd := false) -> void:
	if float(cfg.voice) <= .001 or bot != null: return
	var id := voice_of(who, text); var d: int = absi(tx - int(pl.x)) + absi(ty - int(pl.y))
	if id == "" or (not crowd and who != "knock" and (d > 9 or voice_id != "" or now < _spot_next or now < float(_spot_last.get(id, -99999.0)) + 45000.0)): return
	var st := _stream("voice/" + id)
	if st == null: return
	var p: AudioStreamPlayer = null
	for q: AudioStreamPlayer in spot_ps: if not q.playing: p = q; break
	if p == null:
		if spot_ps.size() >= 4: return
		p = AudioStreamPlayer.new(); add_child(p); spot_ps.append(p)
	var base := linear_to_db(float(cfg.voice)) - (7.0 if crowd else 3.0 + maxf(0.0, d - 2) * 1.6)
	p.stream = st; p.volume_db = base; p.play(); _spot_last[id] = now
	if not crowd: _spot_next = now + st.get_length() * 1000.0 + 3500.0
func _mate_who(e: Dictionary) -> String: return "mate_f" if String(e.get("key", "")).begins_with("player_f") else "mate_m"
func stop_spots() -> void:
	for q: AudioStreamPlayer in spot_ps: q.stop()

func stop_voice() -> void:
	if voice_p == null or voice_id == "": return
	voice_id = ""; voice_p.stop(); _duck(false)
	for c in voice_p.finished.get_connections(): voice_p.finished.disconnect(c.callable)

func _duck(on: bool) -> void:
	create_tween().tween_property(bgm_p, "volume_db", linear_to_db(maxf(.0001, float(cfg.bgm))) - (12.0 if on else 4.0), .35)

func _stream(n: String) -> AudioStream:
	if not _snd.has(n):
		var p := "res://snd/%s.ogg" % n
		_snd[n] = load(p) if ResourceLoader.exists(p) else null
	return _snd[n]

# 새 소리(sfx/list.json, 일레븐랩스)가 있으면 그것, 없으면 예전 소리
const SK_SND := {"slash": "s_slash", "vital": "s_slash", "whirl": "s_whirl", "cleave": "s_heavy", "roar": "s_roar", "wall": "s_ward", "ward": "s_ward", "dagger": "s_dagger", "fan": "s_dagger", "shadow": "s_shadow",
	"poison": "s_poison", "ember": "s_ember", "icicle": "s_ice", "frost": "s_ice", "thunder": "s_thunder", "dragon": "s_dragon", "heaven": "s_heaven", "spirit": "s_holy", "lotus": "s_holy"}
const MON_SND := {"rabbit": "m_small", "rat": "m_small", "squirrel": "m_small", "big_squirrel": "m_small", "old_squirrel": "m_small", "kkwong": "m_pheasant", "dukkeobi": "m_toad", "neoguri": "m_badger", "ojeori": "m_badger", "sudal": "m_badger",
	"snake": "m_snake", "watersnake": "m_snake", "salmosa": "m_snake", "baeksa": "m_snake", "seasnake": "m_snake", "wild_dog": "m_dog", "fox": "m_fox", "bulyeou": "m_fox", "sekkori": "m_fox", "gorani": "m_deer", "salkwaengi": "m_cat",
	"wolf": "m_wolf", "jaetwolf": "m_wolf", "bakjwi": "m_bat", "bakjwi2": "m_bat", "galmaegi": "m_gull", "goeae": "m_gull", "kkotge": "m_crab", "gaetgajae": "m_crab", "wanggajae": "m_crab", "boar": "m_boar", "metdwaeji": "m_boar",
	"bear": "m_bear", "bear_m": "m_bear", "heukgom": "m_bear", "muneo": "m_octopus", "haegol_byeongsa": "m_bone", "nalgeun_haegol": "m_bone", "haegol_gungsu": "m_bone", "yeoubul": "m_spirit", "dokkaebibul": "m_spirit", "jinmyosu": "m_stone",
	"pyobeom": "m_leopard", "sangun": "m_tiger", "dogul": "m_man", "dogul_boss": "m_man", "haejeok": "m_man", "haejeok_bow": "m_man", "haejeok_boss": "m_man",
	"sanyang": "m_deer", "seurasoni": "m_leopard", "dokkaebi": "m_man", "bingapot": "m_bone", "bulgasari_boss": "m_bear"}
const MON_PIT := {"rat": 1.12, "big_squirrel": .85, "old_squirrel": .72, "baeksa": .75, "sekkori": .8, "bear_m": 1.35, "heukgom": .88, "bakjwi2": .8, "wanggajae": .8, "nalgeun_haegol": .88, "jaetwolf": .92, "dogul_boss": .8, "haejeok_boss": .76, "haejeok": .94, "sudal": 1.2, "neoguri": 1.08, "sanyang": .78, "seurasoni": 1.12, "dokkaebi": .84, "bingapot": .72, "bulgasari_boss": .68}
const DRINK := ["makgeolli", "dongdongju", "baekhwaju", "nokcha", "toad_ooze"]
var _snd_has := {}; var _sk_quiet := 0.0; var _cry_next := 0.0; var _idle_next := 0.0; var _ham_next := 0.0
func has_snd(n: String) -> bool:
	if not _snd_has.has(n): _snd_has[n] = ResourceLoader.exists("res://snd/%s.ogg" % n)
	return _snd_has[n]
func snd(n: String, old := "", pitch_var := 0.05, vol := 0.0, pitch := 1.0) -> void:
	if has_snd(n): sfx(n, pitch_var, vol, pitch)
	elif old != "": sfx(old, pitch_var)
func _mid(m: Dictionary) -> String: return String(m.id).trim_suffix("_gold")
func cry(m: Dictionary, pitch := 1.0, vol := 0.0) -> void:   # 짐승 울음: 한꺼번에 여럿이 울지 않게
	var id := _mid(m); var n: String = MON_SND.get(id, "")
	if n == "" or bot != null or (now < _cry_next and not m.def.get("boss", false)): return
	var d: int = absi(int(m.x) - int(pl.x)) + absi(int(m.y) - int(pl.y))
	if d > 12: return
	_cry_next = now + 260.0; snd(n, "", .07, vol - maxf(0.0, d - 3) * 1.3, pitch * float(MON_PIT.get(id, 1.0)))
func _foot() -> void:
	if bot != null or pl.dead or scene.on: return
	var c := String(map.g[int(pl.y)])[int(pl.x)]; var n := "f_dirt"
	if map.get("interior", false) or c == "=": n = "f_wood"
	elif map.get("fx", "") == "dark": n = "f_stone"
	elif c in ["s", "h"]: n = "f_sand"
	snd(n, "", .12, 0.0 if pl.get("run", false) else -2.0)
func _idle_snd() -> void:   # 가끔 들리는 짐승·마을 동물 소리, 대장간 망치질
	if bot != null or scene.on or pl.dead: return
	if now > _idle_next:
		_idle_next = now + randf_range(9000.0, 17000.0); var near := []
		for m in mons: if m.dying < 0 and not m.aggro and absi(m.x - int(pl.x)) + absi(m.y - int(pl.y)) <= 8: near.append(m)
		if not near.is_empty(): cry(near[randi() % near.size()], 1.0, -7.0)
		else:
			for p in pets: if not String(p.id).begins_with("i_") and absi(int(p.x) - int(pl.x)) + absi(int(p.y) - int(pl.y)) <= 6: near.append(p)
			if not near.is_empty(): snd(String(near[randi() % near.size()].k), "", .08, -6.0)
	if now > _ham_next:
		_ham_next = now + randf_range(700.0, 900.0) + (0.0 if randf() < .7 else 5000.0)
		for n in npcs:
			if not String(n.get("id", "")) in ["smith", "u_smith"]: continue
			var d: int = absi(int(n.x) - int(pl.x)) + absi(int(n.y) - int(pl.y))
			if d <= 9 and voice_id == "": snd("hammer", "", .04, -5.0 - d * 1.6)

func sfx(n: String, pitch_var := 0.06, vol := 0.0, pitch := 1.0) -> void:
	if sfx_ps.is_empty() or float(cfg.sfx) <= 0.001: return
	var st := _stream(n)
	if st == null: return
	var t := Time.get_ticks_msec()
	if t - int(_snd_t.get(n, -999)) < 45: return   # 같은 소리 겹침 방지
	_snd_t[n] = t
	for a in sfx_ps:
		if not a.playing:
			a.stream = st; a.pitch_scale = pitch * (1.0 + randf_range(-pitch_var, pitch_var)); a.volume_db = linear_to_db(maxf(.0001, float(cfg.sfx))) + vol; a.play(); return

func play_bgm(n: String) -> void:
	if n == cur_bgm or bgm_p == null: return
	cur_bgm = n
	var st := _stream(n)
	if st == null: bgm_p.stop(); return
	if st is AudioStreamOggVorbis: st.loop = true
	var tw := create_tween()
	if bgm_p.playing: tw.tween_property(bgm_p, "volume_db", -40.0, .6)
	tw.tween_callback(func():
		if cur_bgm != n: return   # 그새 다른 곡으로 바뀜
		bgm_p.stream = st; bgm_p.play(); bgm_p.volume_db = -40.0)
	tw.tween_property(bgm_p, "volume_db", linear_to_db(maxf(.0001, float(cfg.bgm))) - 4.0, 1.0)

func play_amb(n: String) -> void:
	if n == cur_amb or amb_p == null: return
	cur_amb = n
	if n == "": amb_p.stop(); return
	var st := _stream(n)
	if st == null: return
	if st is AudioStreamOggVorbis: st.loop = true
	amb_p.stream = st; amb_p.play()

func _map_music() -> void:
	if state != "play": return
	var id: String = String(map.get("id", ""))
	if map.get("fx", "") == "dark": play_bgm("bgm_cave")
	elif map.get("interior", false): play_bgm(cur_bgm if cur_bgm in ["bgm_town", "bgm_ungjin"] else "bgm_town")   # 집 안은 들어온 마을 음악 그대로
	else: play_bgm({"sabi": "bgm_town", "ungjin": "bgm_ungjin", "geumgang": "bgm_geumgang", "unbong": "bgm_geumgang", "gogunsan": "bgm_island"}.get(id, "bgm_field"))
	var a := ""
	if map.get("fx", "") == "dark": a = "a_cave"
	elif map.get("interior", false): a = "a_tavern" if npcs.any(func(n): return "jumo" in String(n.id)) else ""
	elif id in ["sabi", "ungjin"]: a = "a_town"
	elif id in ["baekma", "geumgang"]: a = "a_river"
	elif id == "busosan": a = "a_forest"
	elif id in ["getbeol", "gogunsan"]: a = "amb_sea"
	play_amb(a if a == "" or has_snd(a) else ("amb_sea" if id in ["sabi", "baekma"] else ""))

func _fx_snd(e: Dictionary) -> void:
	if now < _sk_quiet and String(e.kind) != "hit": return   # 기술 소리가 따로 났을 때
	match String(e.kind):
		"slash": sfx("swing")
		"punch": sfx("punch")
		"arrow": sfx("arrow")
		"hit": sfx("hurt")
		"heal": sfx("heal")
		"ring": sfx("swing" if e.sheet == "fx_slash" else "water")
		"strike": sfx("fire")
		"puff": sfx("swing")
		"quake": sfx("hurt")
		"bolt": sfx("water" if Color(e.get("col", Color.RED)).b > Color(e.get("col", Color.RED)).r else "fire")

# ───────── 살아 있는 풍경 ─────────
func _sway_mat() -> ShaderMaterial:
	if SWAY == null:
		var sh := Shader.new()
		sh.code = """shader_type canvas_item;
void vertex() {
	float ph = MODEL_MATRIX[3].x * 0.013 + MODEL_MATRIX[3].y * 0.007;
	float k = (1.0 - UV.y); k = k * k;
	VERTEX.x += (sin(TIME * 1.25 + ph) * 2.6 + sin(TIME * 2.9 + ph * 2.0) * 0.8) * k;
}"""
		SWAY = ShaderMaterial.new(); SWAY.shader = sh
	return SWAY

func _bob_mat() -> ShaderMaterial:
	if BOB == null:
		var sh := Shader.new()
		sh.code = """shader_type canvas_item;
void vertex() {
	float ph = MODEL_MATRIX[3].x * 0.02;
	VERTEX.y += sin(TIME * 1.4 + ph) * 3.0;
	VERTEX.x += sin(TIME * 0.7 + ph) * 1.5 * (1.0 - UV.y);
}"""
		BOB = ShaderMaterial.new(); BOB.shader = sh
	return BOB

# 화면 전체 색감: 따뜻한 한지빛 + 가장자리 옅은 어둠
func _grade_init() -> void:
	var cl := CanvasLayer.new(); cl.layer = 5; add_child(cl)
	var r := ColorRect.new(); r.set_anchors_preset(Control.PRESET_FULL_RECT); r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sh := Shader.new()
	sh.code = """shader_type canvas_item;
uniform sampler2D SCREEN_TEXTURE : hint_screen_texture, filter_linear;
void fragment() {
	vec3 c = texture(SCREEN_TEXTURE, SCREEN_UV).rgb;
	float l = dot(c, vec3(0.299, 0.587, 0.114));
	c = mix(vec3(l), c, 0.93);
	c *= vec3(1.035, 1.0, 0.93);
	c = mix(c, c * c * (3.0 - 2.0 * c), 0.18);
	vec2 d = (SCREEN_UV - 0.5) * vec2(1.0, 0.85);
	c *= mix(0.80, 1.0, smoothstep(0.78, 0.32, length(d)));
	COLOR = vec4(c, 1.0);
}"""
	var mt := ShaderMaterial.new(); mt.shader = sh; r.material = mt; cl.add_child(r)
	grade_rect = r

func _view_rect() -> Rect2:
	var inv := get_viewport().get_canvas_transform().affine_inverse()
	return Rect2(inv * Vector2.ZERO, inv.basis_xform(get_viewport().get_visible_rect().size)).grow(120)

func _draw_amb() -> void:
	if map.is_empty() or not cfg.fx or state != "play": return
	var vr := _view_rect(); var t := now / 1000.0
	# 굴뚝 연기
	for c in chimneys:
		if not vr.has_point(c): continue
		var sd: float = fmod(c.x * 0.37, 7.0)
		for k in 6:
			var ph: float = fmod(t * 0.42 + k / 6.0 + sd, 1.0)
			var p: Vector2 = c + Vector2(sin(t * 0.9 + k + sd) * 5.0 + ph * 14.0, -ph * 70.0)
			amb.draw_circle(p, 5.0 + ph * 11.0, Color(0.93, 0.92, 0.9, 0.30 * (1.0 - ph) * min(1.0, ph * 6.0)))
	# 금동향로 향 연기: 가늘게 올라가다 산·물결 모양으로 번짐
	for c in incense:
		for k in 34:
			var ph: float = fmod(t * 0.16 + k / 34.0, 1.0); var wv: float = ph * ph * 46.0
			var p: Vector2 = c + Vector2(sin(ph * 9.0 - t * 1.3) * wv * .6 + sin(ph * 4.0 + t * .5) * wv * .5, -ph * 190.0)
			amb.draw_circle(p, 3.0 + ph * 15.0, Color(.97, .97, 1.0, .42 * pow(1.0 - ph, 1.3) * minf(1.0, ph * 12.0)))
	# 나비: 날개 두 쌍을 팔랑이며 꽃 위를 맴돎
	for f in flowers:
		if not vr.has_point(f): continue
		var sd2: float = fmod(f.x * 0.11 + f.y * 0.07, 6.28)
		var p2: Vector2 = f + Vector2(sin(t * 0.7 + sd2) * 30.0 + sin(t * 1.9 + sd2) * 6.0, cos(t * 0.5 + sd2 * 1.3) * 16.0 - 24.0 + sin(t * 3.1 + sd2) * 3.0)
		var fl: float = 0.25 + 0.75 * absf(sin(t * 8.0 + sd2))
		var bc: Color = [Color("#fff3a8"), Color("#ffb3cf"), Color("#a9d8ff"), Color("#ffffff"), Color("#ffc07a")][int(sd2 * 10) % 5]
		amb.draw_circle(f + Vector2(p2.x - f.x, 2), 2.0, Color(0, 0, 0, .15))
		for sg: float in [-1.0, 1.0]:
			amb.draw_colored_polygon(PackedVector2Array([p2, p2 + Vector2(sg * 3.0 * fl, -6), p2 + Vector2(sg * 7.0 * fl, -5), p2 + Vector2(sg * 6.5 * fl, -1)]), bc)
			amb.draw_colored_polygon(PackedVector2Array([p2, p2 + Vector2(sg * 5.5 * fl, 0), p2 + Vector2(sg * 4.5 * fl, 4), p2 + Vector2(sg * 1.5 * fl, 4)]), bc.darkened(.14))
		amb.draw_line(p2 + Vector2(0, -4), p2 + Vector2(0, 3), Color("#4a3322"), 1.5)
	# 새 떼 (가끔 하늘을 가로지름)
	var cyc: float = fmod(t, 26.0)
	if cyc < 9.0 and not map.get("interior", false) and map.get("fx", "") != "dark":   # 집 안·굴에는 새 떼 없음
		var seed_: float = floor(t / 26.0)
		var y0: float = vr.position.y + vr.size.y * (0.18 + fmod(seed_ * 0.37, 0.4))
		var x0: float = vr.position.x - 80.0 + cyc / 9.0 * (vr.size.x + 160.0)
		var gull: bool = String(map.get("id", "")) in ["sabi", "getbeol", "gogunsan"] and fmod(seed_, 2.0) < 1.0
		var col := Color(0.97, 0.97, 0.95, 0.95) if gull else Color(0.93, 0.92, 0.87, 0.95)   # 바다는 갈매기, 들은 백로
		for b in 5:
			var bp := Vector2(x0 - b * 22.0 - (b % 2) * 6.0, y0 + abs(b - 2) * 12.0 + sin(t * 2.0 + b) * 3.0)
			var fl: float = sin(t * 9.0 + b * 1.7) * 4.0
			var wl := bp + Vector2(-9, -fl - 2); var wr := bp + Vector2(5, -fl - 4)
			amb.draw_primitive(PackedVector2Array([bp + Vector2(-3, 0), wl, bp + Vector2(1, -2)]), PackedColorArray([col]), PackedVector2Array())
			amb.draw_primitive(PackedVector2Array([bp + Vector2(-1, 0), wr, bp + Vector2(4, -1)]), PackedColorArray([col.darkened(.12)]), PackedVector2Array())
			amb.draw_colored_polygon(PackedVector2Array([bp + Vector2(-6, 1), bp + Vector2(-1, -2), bp + Vector2(5, -1), bp + Vector2(8, 0), bp + Vector2(4, 2), bp + Vector2(-2, 2)]), col)

func _load_json(p: String) -> Variant:
	return JSON.parse_string(FileAccess.get_file_as_string(p))

func obj_tex(dir: String, name: String) -> Array:
	# 새 그림(2배 해상도, img/<dir>2/)이 있으면 그걸 반으로 줄여 쓰고, 없으면 예전 그림
	var hi := tex("res://img/%s2/%s.png" % [dir, name])
	if hi != null: return [hi, 0.5]
	return [tex("res://img/%s/%s.png" % [dir, name]), 1.0]

func tex(path: String) -> Texture2D:
	if not tex_cache.has(path):
		tex_cache[path] = load(path) if ResourceLoader.exists(path) else null
	return tex_cache[path]

func new_player() -> Dictionary:
	return {"name": "나그네", "gender": "m", "color": 0, "job": "peasant", "lv": 1, "exp": 0,
		"hp": 50, "maxHp": 50, "mp": 20, "maxMp": 20, "str": 5, "dex": 5, "int": 5, "con": 5, "money": 100,
		"inv": [{"id": "jumeokbap", "n": 3}, {"id": "herb", "n": 5}, {"id": "return_bell", "n": 1}],
		"eq": {"weapon": "wood_sword", "helm": null, "armor": "hemp_cloth", "shield": null, "boots": "straw_shoes", "acc": null},
		"map": HOME, "x": 0, "y": 0, "dir": 0, "visited": [HOME], "dead": false, "skills": [], "qi": 0, "qon": false, "qcnt": 0, "store": [], "qv": 3, "qd": [], "side": {}, "offers": [], "qf": [], "dexk": {}, "dexi": {}, "pets": 0}

func exp_need(lv: int) -> int:
	# 뒤로 갈수록 확 느려짐 (Lv5 약 1.5배, Lv15 약 5배, Lv25 약 13배)
	return int(floor(30.0 * pow(lv, 1.8) * (1.0 + pow(lv / 7.0, 2.0))))

# ───────── 화면 배율 (가로: 최소 가로 16칸·세로 8.5칸) ─────────
func _update_zoom() -> void:
	var vs := get_viewport_rect().size
	var z: float
	if vs.x > vs.y: z = min(vs.x / (16.0 * T), vs.y / (8.5 * T))
	else: z = vs.x / (11.5 * T)
	cam.zoom = Vector2(z, z)

func view_size() -> Vector2:
	return get_viewport_rect().size / cam.zoom.x

# ───────── 캐릭터 그림 ─────────
# 주인공 동작 시트(<key>_act.png): 4줄 × 16칸 (공격 8칸 + 기술 8칸). 없으면 빈 배열
# 걷기 8칸 시트(있으면). 움직인 거리로 칸을 넘겨서 발이 미끄러지지 않음
func walk_frames(key: String) -> Array:
	var ck := "walk:" + key
	if tex_cache.has(ck): return tex_cache[ck]
	var out := []; var path := "res://img/chr/%s_walk.png" % key
	if ResourceLoader.exists(path):
		var t: Texture2D = load(path); var fw := t.get_width() / 8.0; var fh := t.get_height() / 4.0
		for d in 4:
			var row := []
			for f in 8:
				var a := AtlasTexture.new(); a.atlas = t; a.region = Rect2(f * fw, d * fh, fw, fh); row.append(a)
			out.append(row)
	tex_cache[ck] = out
	return out

const STRIDE := 84.0   # 두 걸음(걷기 8칸)에 가는 거리
func walk_tex(e: Dictionary, key: String, dir: int, pos: Vector2) -> Texture2D:
	var lp: Vector2 = e.get("wp", pos); var d := lp.distance_to(pos); e.wp = pos
	if d > 0.0 and d < T * 2: e.wd = fmod(float(e.get("wd", 0.0)) + d, STRIDE); e.wt = now
	var w := walk_frames(key)
	if w.is_empty(): return char_frames(key)[dir][0]
	if now - float(e.get("wt", -999.0)) > 70.0:
		e.wd = STRIDE * .25; return char_frames(key)[dir][0]   # 멈추면 서기, 다시 걸을 때는 발을 내딛는 칸부터
	return w[dir][int(float(e.wd) / STRIDE * 8.0) % 8]

func act_frames(key: String) -> Array:
	var ck := "act:" + key
	if tex_cache.has(ck): return tex_cache[ck]
	var out := []
	var path := "res://img/chr/%s_act.png" % key
	if ResourceLoader.exists(path):
		var t: Texture2D = load(path)
		var fw := t.get_width() / 16.0; var fh := t.get_height() / 4.0
		for d in 4:
			var row := []
			for f in 16:
				var a := AtlasTexture.new(); a.atlas = t; a.region = Rect2(f * fw, d * fh, fw, fh); row.append(a)
			out.append(row)
	tex_cache[ck] = out
	return out

func char_frames(key: String) -> Array:
	var ck := "frames:" + key
	if tex_cache.has(ck): return tex_cache[ck]
	var t := tex("res://img/chr/%s.png" % key)
	var out := []
	var fw := t.get_width() / 3.0
	var fh := t.get_height() / 4.0
	for d in 4:
		var row := []
		for f in 3:
			var a := AtlasTexture.new(); a.atlas = t; a.region = Rect2(f * fw, d * fh, fw, fh); row.append(a)
		out.append(row)
	tex_cache[ck] = out
	return out

var MON_ART: Dictionary = {}
var MON_NEW: Dictionary = {}   # 새 몬스터 시트(걷기·공격·쓰러짐 따로)
var WALL_U: Dictionary = {}
const CORNER_V := {"swall_h": "swall_v", "ewall_h": "ewall_v", "castle4": "cwall_v"}
const WALL_FAM := {"castle4": ["castle", "h"], "cwall_v": ["castle", "v"], "swall_h": ["giwa", "h"], "swall_v": ["giwa", "v"], "ewall_h": ["earth", "h"], "ewall_v": ["earth", "v"], "fence_h": ["fence", "h"], "fence_h2": ["fence", "h"], "fence_v": ["fence", "v"]}   # 담 종류 → [한 벌 이름, 방향]
const NO_SHADOW := ["lily", "lotus", "cloud0", "cloud2", "reeds", "boat", "sailboat", "wreck", "dock", "net", "fence", "fence_h", "fence_h2", "fence_v", "grass", "waterfall", "in_mat", "searock", "shroom"]
var _shadow_t: Texture2D
func _shadow_tex() -> Texture2D:
	if _shadow_t == null:
		var gr := Gradient.new(); gr.set_color(0, Color(0, 0, 0, 0.38)); gr.set_color(1, Color(0, 0, 0, 0)); gr.add_point(0.55, Color(0, 0, 0, 0.22))
		var g := GradientTexture2D.new(); g.gradient = gr; g.fill = GradientTexture2D.FILL_RADIAL; g.fill_from = Vector2(.5, .5); g.fill_to = Vector2(1, .5); g.width = 64; g.height = 64
		_shadow_t = g
	return _shadow_t   # 이어 그리는 담 (tools/wall_tiles.py)
func mon_frames(key: String) -> Array:
	if MON_ART.is_empty(): MON_ART = JSON.parse_string(FileAccess.get_file_as_string("res://data/mon_art.json"))
	var ck := "mon:" + key
	if tex_cache.has(ck): return tex_cache[ck]
	var t := tex("res://img/mon/%s.png" % key)
	var out := []
	# 새 시트(tools/pack_mon.py): 칸 13개 = 서기 1 + 걷기 4 + 공격 6 + 쓰러짐 2 → 칸 수만 다르고 자르는 법은 같음
	var lay = MON_ART.get(key, 1)
	if typeof(lay) == TYPE_DICTIONARY: MON_NEW[key] = lay
	# 4줄(아래·왼·오른·위) × 걷기 n칸 (n 은 data/mon_art.json)
	var nf: int = (1 + int(lay.walk) + int(lay.atk) + int(lay.dead)) if typeof(lay) == TYPE_DICTIONARY else int(lay)
	var fw := t.get_width() / float(nf); var fh := t.get_height() / 4.0
	for d in 4:
		var row := []
		for f in nf:
			var a := AtlasTexture.new(); a.atlas = t; a.region = Rect2(f * fw, d * fh, fw, fh); row.append(a)
			if typeof(lay) == TYPE_DICTIONARY and float(lay.get("foot", 0)) > 0: a.set_meta("foot", float(lay.foot))   # 발바닥보다 아래로 내려오는 그림(쓰러진 몸·내리친 무기)
		out.append(row)
	tex_cache[ck] = out
	return out

const BLADE := {"wood_sword": "wood", "bronze_sword": "bronze", "ring_sword": "ring", "chil_sword": "chil", "yongbong_sword": "yongbong", "geumdong_sword": "geumdong", "sangun_sword": "sangun", "haeryong_sword": "haeryong", "musoe_sword": "musoe"}
func player_key() -> String:
	var k := "player_%s_%d" % ["f" if pl.gender == "f" else "m", int(pl.color)]
	if pl.has("eq") and pl.eq.get("weapon") != null:   # 칼마다 그 칼을 든 그림(tools/blades.py, 칠지도는 픽셀랩)
		var wk: String = BLADE.get(String(pl.eq.weapon).get_slice("__", 0), "iron")
		for v in [wk, "iron"]: if ResourceLoader.exists("res://img/chr/%s_%s.png" % [k, v]): return "%s_%s" % [k, v]
	return k

# 사람/몬스터 노드: 원점 = 발밑(정렬 기준), 자식 스프라이트와 이름표
func make_actor(name_text: String, name_col: Color) -> Node2D:
	var n := Node2D.new()
	var sh := Sprite2D.new(); sh.name = "Sh"; sh.texture = _shadow_tex(); sh.scale = Vector2(30.0 / 64.0, 11.0 / 64.0); sh.position = Vector2(T / 2.0, -3); sh.self_modulate = Color(1, 1, 1, 1.8); n.add_child(sh)   # 발밑 그림자
	var s := Sprite2D.new(); s.centered = false; s.name = "S"; n.add_child(s)
	if name_text != "":
		var l := Label.new(); l.name = "L"; l.text = name_text
		l.add_theme_font_size_override("font_size", 13)
		l.add_theme_color_override("font_color", name_col)
		l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
		l.add_theme_constant_override("outline_size", 4)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.size = Vector2(160, 20); l.position = Vector2(-80, -60)
		n.add_child(l)
	return n

const MON_SIZE := {"rat": .8}   # 새 동물 그림은 크기가 이미 맞춰져 있음
const ART_K := 0.5   # 캐릭터·동물 그림은 2배 해상도 → 반으로 줄여 그림

# 도트 그림(3배로 키운 시트)이 화면에서 정수 픽셀로 보이게 배율을 살짝 맞춤
func _pix_k(k: float, up := 3.0) -> float:
	# 도트 1칸을 '진짜 화면 픽셀' 정수로 맞춤. 화면 늘이기(stretch) 배율까지 곱해야 함 —
	# 예전엔 늘이기 전 단위로 반올림해서, 폰에서 주인공(고운 점)은 1칸으로 깎이고 NPC는 2칸으로 올라가 키가 안 맞았음
	var z: float = (cam.zoom.x if cam else 1.0) * get_viewport().get_final_transform().x.x
	var dot: float = maxf(1.0, roundf(up * k * z))   # 도트 1칸의 화면 픽셀 (up = 시트를 키운 배수)
	return dot / (up * z)   # (예전엔 여기에 화면 늘이기 배율을 한 번 더 곱해서, 폰처럼 큰 화면일수록 사람·몬스터만 커지고 집·소품은 그대로라 비율이 깨졌음)

func set_actor_frame(n: Node2D, t: Texture2D, flip := false, bob := 0.0) -> void:
	var s: Sprite2D = n.get_node("S")
	var k: float = _pix_k(n.get_meta("k", ART_K), n.get_meta("up", 3.0))
	s.texture = t; s.flip_h = flip; s.scale = Vector2(k, k)
	var sz := t.get_size() * k; var ft: float = float(t.get_meta("foot", 0.0)) * k; bob -= ft
	var zs: float = cam.zoom.x * get_viewport().get_final_transform().x.x
	s.position = (Vector2(T / 2.0 - sz.x / 2.0, 1 - sz.y - bob) * zs).round() / zs   # 원점이 칸 아래 끝(-1)
	if n.has_node("L"): (n.get_node("L") as Label).position = Vector2(T / 2.0 - 80, 1 - sz.y + ft + _tex_top(t) * k - (30 if n.has_meta("mon") else 18))   # 이름은 머리 바로 위(짐승은 체력 띠 자리만큼 더 위)

var _wid_cache := {}
func _tex_wid(t: Texture2D) -> float:   # 그림 칸 안 실제 몸통 폭(px)
	var id := t.get_instance_id()
	if not _wid_cache.has(id):
		var v := t.get_width() * .6; var at := t as AtlasTexture
		if at and at.atlas:
			var full := at.atlas.get_image()
			if full and not full.is_compressed(): v = full.get_region(Rect2i(at.region)).get_used_rect().size.x
		_wid_cache[id] = v
	return _wid_cache[id]

var _top_cache := {}
# 그림 칸 위쪽 빈 줄 수(머리 위 여백). 칸마다 한 번만 계산
func _tex_top(t: Texture2D) -> int:
	var id := t.get_instance_id()
	if _top_cache.has(id): return _top_cache[id]
	var v := 0
	var img: Image = null
	if t is AtlasTexture and (t as AtlasTexture).atlas:
		var at := t as AtlasTexture
		var full := at.atlas.get_image()
		if full: img = full.get_region(Rect2i(at.region))
	else:
		img = t.get_image()
	if img:
		if img.is_compressed(): img = null
	if img: v = img.get_used_rect().position.y
	_top_cache[id] = v
	return v

# ───────── 맵 진입 ─────────
# 이야기에 따라 달라지는 마을: 향로를 되찾은 뒤에는 사비궁 앞마당에 향로가 놓임
const BURNER_AT := Vector2i(56, 16)
func _story_objs() -> void:
	var m: Dictionary = maps.sabi; var have: bool = (pl.get("qd", []) as Array).has("home"); var row: String = m.solid[BURNER_AT.y]
	m.objs = (m.objs as Array).filter(func(o): return o[0] != "burner")
	if have: m.objs.append(["burner", BURNER_AT.x, BURNER_AT.y, 1])
	m.solid[BURNER_AT.y] = row.substr(0, BURNER_AT.x) + ("1" if have else "0") + row.substr(BURNER_AT.x + 1)

func enter_map(id: String, x: int, y: int, dir: int, quiet := false) -> void:
	_was_in = not map.is_empty() and (map.get("interior", false) or map.get("fx", "") == "dark")
	if id == "sabi": _story_objs()
	map = maps[id]
	if id in ["sabi", "ungjin"]: pl.town = id
	pl.map = id; pl.x = x; pl.y = y; pl.dir = dir
	pe.fx = float(x); pe.fy = float(y); pe.t = 1.0
	_build_world()
	if not pl.visited.has(id): pl.visited.append(id)
	if state == "play" and not quiet and (map.get("interior", false) or map.get("fx", "") == "dark" or _was_in): snd("d_wood" if map.get("interior", false) else "d_cave", "door")
	_map_music()
	last_zone = zone_name()
	ui.set_zone(place_name())
	var c := Vector2(x * T + T / 2.0, y * T + T / 2.0)
	cam.position = _clamp_cam(c)
	if state == "play" and not quiet:
		ui.log_msg("〈%s〉에 들어섰습니다." % map.name, Color("#ffd166"))
		ui.banner(map.name)

func _clear(n: Node) -> void:
	for c in n.get_children(): c.queue_free()

# ───── 담·성벽: 칸을 줄로 묶어 한 번에 그림. 그림은 반 크기(0.5)로 찍고, 땅에 닿는 줄은 칸의 아래쪽 ─────
# 가로 담 = 지붕+앞면, 세로 담 = 위에서 본 지붕 띠(담 높이만큼 위로 올려 그림).
# 뒤쪽 모서리 = 지붕이 꺾여 이어지는 조각(성벽은 망루), 앞쪽 모서리·트인 끝 = 기둥
var WALLS := {}
func _wall_spr(n: String, x: float, y: float, sort: float, reg := Rect2()) -> void:
	var t: Texture2D = tex("res://img/wall/%s.png" % n)
	if t == null: return
	var s := Sprite2D.new(); s.centered = false; s.texture = t; s.scale = Vector2(0.5, 0.5)
	if reg.size.x > 0: s.region_enabled = true; s.region_rect = reg; s.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	s.position = Vector2(x, sort); s.offset = Vector2(0, (y - sort) * 2.0); ents.add_child(s)

func _build_walls() -> void:
	if WALLS.is_empty(): WALLS = JSON.parse_string(FileAccess.get_file_as_string("res://data/walls.json"))
	var hs := {}; var vs := {}   # "종류,x,y" → 칸
	for o in map.objs:
		if not WALL_FAM.has(o[0]): continue
		var f: Array = WALL_FAM[o[0]]
		for i in int(o[3]): (hs if f[1] == "h" else vs)["%s,%d,%d" % [f[0], int(o[1]) + i, int(o[2])]] = [f[0], int(o[1]) + i, int(o[2])]
	for k in hs: vs.erase(k)   # 모서리 칸은 가로 담이 맡음
	for c in hs.values():   # 가로 줄
		if not WALLS.has(c[0]): continue
		var f: String = c[0]; var x0: int = c[1]; var y: int = c[2]
		if hs.has("%s,%d,%d" % [f, x0 - 1, y]): continue
		var x1 := x0
		while hs.has("%s,%d,%d" % [f, x1 + 1, y]): x1 += 1
		var w: Dictionary = WALLS[f]; var hh: float = w.h[1] * 0.5; var gy := float((y + 1) * T); var pw: float = w.post[0] * 0.5; var ph: float = w.post[1] * 0.5
		var lim := [float(x0 * T), float((x1 + 1) * T)]
		for e in 2:
			var ex: int = [x0, x1][e]; var cx := ex * T + T / 2.0
			var down := vs.has("%s,%d,%d" % [f, ex, y + 1]); var up := vs.has("%s,%d,%d" % [f, ex, y - 1])
			if down and not up and w.has("tl"):   # 뒤쪽 모서리: 지붕이 꺾여 내려옴
				lim[e] = cx + (11.0 if e == 0 else -11.0)
				var n: String = f + ["_tl", "_tr"][e]
				_wall_spr(n, cx - (15.0 if e == 0 else 13.0), gy - hh - 2.0, gy - 0.5)
			elif down or up:
				lim[e] = cx; _wall_spr(f + "_post", cx - pw / 2.0, gy - ph, gy - 0.4)
			elif not _in_bld(Vector2i(ex, y)):   # 트인 끝: 기둥 바깥면이 담 끝
				var px: float = lim[0] if e == 0 else lim[1] - pw
				_wall_spr(f + "_post", px, gy - ph, gy - 0.4); lim[e] = px + pw / 2.0
		_wall_spr(f + "_h", lim[0], gy - hh, gy - 1.0, Rect2(0, 0, (lim[1] - lim[0]) * 2.0, w.h[1]))
	for c in vs.values():   # 세로 줄
		if not WALLS.has(c[0]): continue
		var f: String = c[0]; var x: int = c[1]; var y0: int = c[2]
		if vs.has("%s,%d,%d" % [f, x, y0 - 1]): continue
		var y1 := y0
		while vs.has("%s,%d,%d" % [f, x, y1 + 1]): y1 += 1
		var w: Dictionary = WALLS[f]; var hh: float = w.h[1] * 0.5; var vw: float = w.v[0] * 0.5; var cx := x * T + T / 2.0
		var pw: float = w.post[0] * 0.5; var ph: float = w.post[1] * 0.5; var rf: float = w.roof * 0.5
		var top := y0 * T - hh; var bot := (y1 + 1) * T - hh
		if hs.has("%s,%d,%d" % [f, x, y0 - 1]):
			top = (y0 * T - hh - 2.0 + w.tl[1] * 0.5) if w.has("tl") else (y0 * T - ph + rf)
		else:   # 위쪽 트인 끝: 기둥 지붕만 보임
			_wall_spr(f + "_post", cx - pw / 2.0, top - 4.0, y0 * T + 0.5, Rect2(0, 0, w.post[0], w.roof)); top += rf - 6.0
		if hs.has("%s,%d,%d" % [f, x, y1 + 1]): bot += T   # 앞 담 기둥 뒤로 들어감
		else:
			var g := float((y1 + 1) * T); _wall_spr(f + "_post", cx - pw / 2.0, g - ph, g - 0.4)
		var yy := top; var cy := y0
		while yy < bot:   # 칸마다 끊어 그려 사람과 앞뒤가 맞게(무늬는 이어짐)
			var ny: float = minf(bot, maxf(yy, (cy + 1) * T - hh))
			if cy > y1: ny = bot
			if ny > yy: _wall_spr(f + "_v", cx - vw / 2.0, yy, minf(cy, y1) * T + T - 1.0, Rect2(0, (yy - top) * 2.0, w.v[0], (ny - yy) * 2.0))
			yy = ny; cy += 1

func _in_bld(c: Vector2i) -> bool:
	for b in map.blds:
		if c.x >= int(b[1]) and c.x < int(b[1]) + int(b[3]) and c.y >= int(b[2]) and c.y < int(b[2]) + int(b[4]): return true
	return false

func _build_world() -> void:
	_clear(ground_layer); _clear(flat_layer); _clear(ents)
	ground_layer.modulate = Color(1.75, 1.65, 1.5) if map.get("fx", "") == "dark" else Color.WHITE   # 굴 바닥 그림이 원래 어두워서 밝힘
	doors.clear(); chunk_nodes.clear(); anim_objs.clear(); torches.clear(); flowers.clear(); water_tiles.clear(); floats.clear(); parts.clear(); drops.clear(); respawns.clear()
	var od: Dictionary = G.OBJ_DEF
	if WALL_U.is_empty(): WALL_U = JSON.parse_string(FileAccess.get_file_as_string("res://data/wall_units.json"))
	var wall_keys := {}
	tall.clear()
	for o in map.objs:
		if WALL_U.has(o[0]):   # 담이 덮는 칸 표시(옆에 같은 담이 이어지는지 볼 때)
			for i in int(o[3]): wall_keys["%s,%d,%d" % [o[0], int(o[1]) + i, o[2]]] = true
	for o in map.objs:
		var kind: String = o[0]; var ox: int = o[1]; var oy: int = o[2]; var ow: int = o[3]
		if WALL_FAM.has(kind): continue   # 담은 _build_walls에서 줄 단위로 그림
		var d: Dictionary = od.get(kind, {})
		var frames := []
		var k := 1.0
		if kind == "waterfall": frames = [tex("res://img/obj/waterfall_0.png"), tex("res://img/obj/waterfall_1.png")]
		else:
			var ot: Array = obj_tex("obj", kind); frames = [ot[0]]; k = ot[1]
		k *= float(d.get("scale", 1.0))
		var t: Texture2D = frames[0]
		if t == null: continue
		var tw: float = t.get_width() * k; var th: float = t.get_height() * k
		var dx := (ox + ow / 2.0) * T - tw / 2.0
		var dy := (oy + 1) * T - th
		var s := Sprite2D.new(); s.centered = false; s.texture = t; s.scale = Vector2(k, k)
		var caps := []   # 담 줄 끝 마감 [원본 영역, 그릴 위치(왼쪽 위)]
		var wu: Dictionary = WALL_U.get(kind, {})
		if not wu.is_empty() and tex("res://img/obj2/%s_u.png" % kind) != null:
			# 담: 조각마다 '끝없이 이어지는 띠'에서 세상 좌표에 맞는 부분을 그려 옆 조각과 무늬가 이어짐(이음매·마감선 없음)
			var ut: Texture2D = tex("res://img/obj2/%s_u.png" % kind); var c: float = float(wu.c)
			s.texture = ut; s.region_enabled = true; s.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
			var tw0: float = t.get_width(); var th0: float = t.get_height()
			if wu.ax == "h":
				# 꺾이는 곳(세로 담과 만나는 칸): 가로 담을 세로 담 한가운데에서 끝내 모서리가 딱 맞물리게(밖으로 반 칸 삐져나오지 않게)
				var x0 := 0.0; var x1 := tw0
				var vk: String = CORNER_V.get(kind, "")
				var lend := not wall_keys.has("%s,%d,%d" % [kind, ox - 1, oy])
				var rend := not wall_keys.has("%s,%d,%d" % [kind, ox + ow, oy])
				var tl: int = ox; var tr: int = ox + ow - 1
				if vk != "":
					var hw := 14.0 if vk == "cwall_v" else 9.0
					if lend and (wall_keys.has("%s,%d,%d" % [vk, tl, oy + 1]) or wall_keys.has("%s,%d,%d" % [vk, tl, oy - 1])): x0 = maxf(0.0, ((tl * T + T / 2.0 - hw) - dx) / k)
					if rend and (wall_keys.has("%s,%d,%d" % [vk, tr, oy + 1]) or wall_keys.has("%s,%d,%d" % [vk, tr, oy - 1])): x1 = minf(tw0, ((tr * T + T / 2.0 + hw) - dx) / k)
				s.region_rect = Rect2(fposmod((dx + x0 * k) / k, ut.get_width()), 0, x1 - x0, th0)
				dx += x0 * k
				if lend: caps.append([Rect2(0, 0, c, th0), Vector2(dx, dy)])
				if rend: caps.append([Rect2(tw0 - c, 0, c, th0), Vector2(dx + (x1 - x0 - c) * k, dy)])
			else:
				s.region_rect = Rect2(0, fposmod(dy / k, ut.get_height()), tw0, th0)
				if not wall_keys.has("%s,%d,%d" % [kind, ox, oy - 1]):
					caps.append([Rect2(0, 0, tw0, c), Vector2(dx, dy)])
				if not wall_keys.has("%s,%d,%d" % [kind, ox, oy + 1]): caps.append([Rect2(0, th0 - c, tw0, c), Vector2(dx, dy + (th0 - c) * k)])
		if kind in SWAY_KINDS:
			s.material = _sway_mat()
			# 같은 나무가 줄지어 똑같아 보이지 않게: 자리마다 좌우 뒤집기·색 조금씩
			var hv: int = (ox * 73856093) ^ (oy * 19349663)
			if hv % 2: s.flip_h = true
			var tint: float = 0.94 + float(abs(hv) % 7) * 0.02
			s.modulate = Color(tint, tint, tint * 0.98)
		if wu.is_empty() and not d.get("flat", 0) and not kind in NO_SHADOW:
			# 발밑 그늘(소품이 땅에 붙어 보이게)
			var sh := Sprite2D.new(); sh.texture = _shadow_tex()
			var sw: float = minf(tw * 0.62, ow * T * 1.1)
			sh.scale = Vector2(sw / 64.0, sw * 0.28 / 64.0)
			sh.position = Vector2(dx + tw / 2.0, (oy + 1) * T - 5); flat_layer.add_child(sh)
		elif kind in ["boat", "sailboat", "wreck"]: s.material = _bob_mat()
		if d.get("flat", 0):
			if kind.begins_with("flw") or kind.begins_with("fern"):   # 칸에 맞춰 줄 서지 않게 자리마다 조금씩 비켜 심음
				var h := absi((ox * 73856093) ^ (oy * 19349663)); dx += float(h % 33) - 16.0; dy += float((h / 37) % 29) - 16.0; s.flip_h = h % 2 == 0
			s.position = Vector2(dx, dy); flat_layer.add_child(s)
		else:
			var sy := oy * T + T - 1 + float(d.get("dy", 0))
			s.position = Vector2(dx, sy); s.offset = Vector2(0, dy - sy) / k; ents.add_child(s)
			if wu.is_empty() and th > 84.0 and tw > 60.0: tall.append([s, Rect2(dx + tw * .14, dy + 4, tw * .72, th - 8), s.modulate.a])
			for cp in caps:
				var cs := Sprite2D.new(); cs.centered = false; cs.texture = t; cs.scale = Vector2(k, k)
				cs.region_enabled = true; cs.region_rect = cp[0]
				cs.position = Vector2(cp[1].x, sy); cs.offset = Vector2(0, cp[1].y - sy) / k; ents.add_child(cs)
		if frames.size() > 1: anim_objs.append([s, frames])
		if kind.begins_with("flw") and (ox * 7 + oy * 13) % 5 == 0: flowers.append(Vector2((ox + .5) * T, (oy + .5) * T))
		if kind == "torch" or kind == "brazier" or kind == "in_candle": torches.append(Vector2i(ox, oy))
	_build_walls()
	chimneys.clear()
	for b in map.blds:
		if String(b[0]) in SMOKE_BLDS and not map.get("interior", false): chimneys.append(Vector2((b[1] + b[3] * 0.72) * T, (b[2] + b[4]) * T - 118.0))
	incense.clear()
	for o in map.objs: if o[0] == "burner": incense.append(Vector2((o[1] + .5) * T, (o[2] + 1) * T - 78.0))
	if map.get("fx", "") != "dark" and not map.get("interior", false):
		for y in map.h:
			var rw: String = map.g[y]
			for x in map.w:
				if rw[x] == "*" and int(x * 7 + y * 13) % 31 == 0: flowers.append(Vector2(x * T + T / 2.0, y * T + T / 2.0))
	for b in map.blds:
		var bt: Array = obj_tex("bld", b[0])
		var t: Texture2D = bt[0]; var bk: float = bt[1]
		if t == null: continue
		var by: int = b[2] + b[4]
		var s := Sprite2D.new(); s.centered = false; s.texture = t; s.scale = Vector2(bk, bk)
		var sy := by * T - 1.0
		s.position = Vector2(b[1] * T, sy); s.offset = Vector2(0, by * T - t.get_height() * bk - sy) / bk
		ents.add_child(s); _door_add(b, s)
		if not map.get("interior", false): tall.append([s, Rect2(b[1] * T + 6, sy - t.get_height() * bk + _tex_top(t) * bk, t.get_width() * bk - 12, (t.get_height() - _tex_top(t)) * bk), 1.0])
		if b[5] != "":
			# 지붕에 묻히지 않게 지붕 꼭대기 위에 작은 현판으로
			var l := Label.new(); l.text = b[5]
			l.add_theme_font_size_override("font_size", 13)
			l.add_theme_color_override("font_color", Color("#ffe2a0"))
			var pb := StyleBoxFlat.new(); pb.bg_color = Color("#2b1a10", .92); pb.border_color = Color("#a57a3a"); pb.set_border_width_all(1); pb.set_corner_radius_all(3)
			pb.content_margin_left = 8; pb.content_margin_right = 8; pb.content_margin_top = 1; pb.content_margin_bottom = 2
			l.add_theme_stylebox_override("normal", pb); l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			var lw: float = l.get_theme_default_font().get_string_size(b[5], HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x + 18.0
			l.size = Vector2(lw, 22); l.position = Vector2(b[3] * T / 2.0 - lw / 2.0, s.offset.y * bk + _tex_top(t) * bk - 20) / bk; l.scale = Vector2(1, 1) / bk; l.z_index = 1
			s.add_child(l)
	for y in map.h:
		var row: String = map.g[y]
		for x in map.w:
			if row[x] == "~": water_tiles.append(Vector2i(x, y))
	# NPC
	npcs.clear()
	for n in map.npcs:
		var def: Dictionary = G.NPCS[n[0]]
		var col := Color("#e8e0c8") if def.get("wander", 0) else Color("#9fe0ff")
		var node := make_actor(def.name, col); ents.add_child(node)
		if def.has("up"): node.set_meta("up", float(def.up))
		if def.has("scale"): node.set_meta("k", ART_K * float(def.scale))
		var e := {"id": n[0], "def": def, "x": int(n[1]), "y": int(n[2]), "fx": float(n[1]), "fy": float(n[2]), "t": 1.0, "dir": int(n[3]),
			"home": Vector2i(n[1], n[2]), "say": "", "say_t": -1.0, "li": randi() % def.lines.size(), "next": now + randf() * 3000, "talking": 0.0, "node": node, "frames": char_frames(String(def.get("sprite", "npc_" + n[0])))}
		npcs.append(e)
	pets.clear(); _spawn_pets()
	# 몬스터
	mons.clear()
	for sp in map.spawns:
		for i in int(sp.n): _spawn_mon(sp)
	if state == "play": _spawn_mates()
	# 플레이어
	player_node = make_actor("", Color.WHITE); player_node.set_meta("up", 2.0); ents.add_child(player_node)
	player_node.visible = state == "play"
	# 구름
	clouds.clear()
	for i in (0 if map.get("interior", false) else 4):
		clouds.append({"x": randf() * map.w * T, "y": randf() * map.h * T, "rx": 150 + randf() * 150, "ry": 78 + randf() * 60, "v": 12 + randf() * 12, "k": i % 3 + 1})
	_update_chunks(true)

func _mon_ground_ok(def: Dictionary, x: int, y: int) -> bool:   # 물가 동물은 뻘·모래 위에만
	for l in map.locks:   # 아직 못 가는 칸엔 몬스터도 안 들어감(거기 떨어진 물건을 못 줍게 되므로)
		if l[0] == x and l[1] == y: return false
	var gr: String = def.get("ground", "")
	return gr == "" or map.get("fx", "") == "dark" or gr.contains((map.g[y] as String)[x])

func _zoo(id: String, i: int) -> void:   # 크기 비교 그림용
	var def: Dictionary = G.MONSTERS[id]; var node := make_actor("", Color.WHITE); ents.add_child(node); node.set_meta("up", 2.0); node.set_meta("k", ART_K * float(def.get("scale", 1.0)))
	var px: float = pl.x - 8.2 + (i % 8) * 2.25; var py: float = pl.y - 3 + (i / 8) * 2.2
	if i >= 24: px = pl.x - 8.0 + (i - 24) * 2.7
	node.position = Vector2(px * T, py * T); set_actor_frame(node, mon_frames(def.sprite)[1][0])

func _spawn_mon(sp: Dictionary) -> void:
	for k in 40:
		var x := int(sp.x) + randi() % int(sp.w)
		var y := int(sp.y) + randi() % int(sp.h)
		if not blocked(x, y, null) and _mon_ground_ok(G.MONSTERS[sp.mon], x, y):
			var def: Dictionary = G.MONSTERS[sp.mon]
			var gold: bool = not def.get("boss", false) and (gold_next or randf() < GOLD_RATE)
			if gold:   # 금빛 짐승: 드물게 나오는 센 놈. 꼭 좋은 걸 떨어뜨림
				gold_next = false; def = def.duplicate(); def.name = "금빛 " + String(def.name); def.hp = int(def.hp) * 3; def.exp = int(def.exp) * 5; def["gold"] = true; def.erase("tint"); def["money"] = true
			var node := make_actor(def.name if gold or def.get("boss", false) else "", Color("#ffe27a") if gold else Color("#ff8a6a")); ents.add_child(node); node.set_meta("mon", true)
			var mf := mon_frames(def.sprite)
			var sh: Sprite2D = node.get_node("Sh")   # 그림자 폭 = 몸통 폭
			var msc: float = float(def.get("scale", 1.0))
			var bw: float = clampf(_tex_wid(mf[0][0]) * ART_K * msc * 0.8, 16.0, 130.0)
			sh.scale = Vector2(bw / 64.0, bw * .34 / 64.0)
			if String(def.sprite) in ["bakjwi", "galmaegi", "yeoubul"]: sh.modulate.a = .6
			if MON_NEW.has(String(def.sprite)):
				node.set_meta("up", 2.0); node.set_meta("k", ART_K * msc)   # 우두머리는 크게, 새끼는 작게
			else:
				node.set_meta("k", ART_K * float(MON_SIZE.get(String(def.sprite), 1.0)) * float(def.get("scale", 1.0)))
			mons.append({"id": sp.mon, "def": def, "x": x, "y": y, "fx": float(x), "fy": float(y), "t": 1.0,
				"dir": randi() % 4, "next": now + randf() * 2000, "home": Vector2i(x, y), "node": node, "frames": mf,
				"hp": int(def.hp), "sp": sp, "aggro": false, "atk_t": 0.0, "flash": -9999.0, "hpshow": -9999.0, "dying": -1.0})
			return

# ───────── 바닥 조각 (화면 근처만 불러옴) ─────────
func _update_chunks(force := false) -> void:
	if map.get("interior", false):
		if not chunk_nodes.has(Vector2i(-9, -9)):
			var fl := Node2D.new(); fl.draw.connect(_draw_interior_cb); ground_layer.add_child(fl)
			chunk_nodes[Vector2i(-9, -9)] = fl
		return
	var vs := view_size()
	var tl := cam.position - vs / 2 - Vector2(T, T) * 2
	var br := cam.position + vs / 2 + Vector2(T, T) * 2
	var cs := CHUNK * T
	var x0 := maxi(0, int(floor(tl.x / cs))); var y0 := maxi(0, int(floor(tl.y / cs)))
	var x1 := mini(int(ceil(map.w / float(CHUNK))) - 1, int(floor(br.x / cs)))
	var y1 := mini(int(ceil(map.h / float(CHUNK))) - 1, int(floor(br.y / cs)))
	var want := {}
	for cy in range(y0, y1 + 1):
		for cx in range(x0, x1 + 1):
			var k := Vector2i(cx, cy); want[k] = true
			if not chunk_nodes.has(k):
				var p := "res://ground/%s/%d_%d.webp" % [map.id, cx, cy]
				var s := Sprite2D.new(); s.centered = false; s.position = Vector2(cx * cs, cy * cs)
				s.texture = load(p); ground_layer.add_child(s); chunk_nodes[k] = s
	for k in chunk_nodes.keys():
		if not want.has(k): chunk_nodes[k].queue_free(); chunk_nodes.erase(k)

# ───────── 건물 안 ─────────
# 가게·길드 주인이 앞에 서 있는 건물은 가운데 아래 칸을 문으로 열고, 안에 작은 방을 만들어 주인을 들여보냄
const OWNERS := ["m_warrior", "m_mage", "m_rogue", "m_priest", "shrine", "smith", "jumo", "storage", "tailor", "herbalist", "u_jumo", "u_smith", "u_herb", "u_storage", "u_priest", "u_shrine", "y_smith", "y_storage"]
const IN_W := 11
const IN_H := 8

func _bld_for(m: Dictionary, n: Array) -> Array:
	var best := []
	for b in m.blds:
		var bx: int = int(b[1]); var by: int = int(b[2]); var bw: int = int(b[3]); var bh: int = int(b[4])
		if bx - 1 <= int(n[1]) and int(n[1]) <= bx + bw and by <= int(n[2]) and int(n[2]) <= by + bh + 2: best = b
	return best

func _make_interiors() -> void:
	for mid in maps.keys().duplicate():
		var m: Dictionary = maps[mid]
		var keep := []
		for n in m.npcs:
			var b := _bld_for(m, n)
			if not OWNERS.has(String(n[0])) or b.is_empty():
				keep.append(n); continue
			var dx: int = int(b[1]) + int(b[3]) / 2; var dy: int = int(b[2]) + int(b[4]) - 1
			var iid := "in_%s_%d_%d" % [mid, dx, dy]
			if maps.has(iid):
				keep.append(n); continue
			var row: String = m.solid[dy]; m.solid[dy] = row.substr(0, dx) + "0" + row.substr(dx + 1)
			m.exits.append([dx, dy, iid, IN_W / 2, IN_H - 2, 3])
			var g := []; var so := []; var sh := []
			for y in IN_H:
				g.append(".".repeat(IN_W)); sh.append("0".repeat(IN_W))
				if y < 2: so.append("1".repeat(IN_W))
				elif y == IN_H - 1: so.append("1".repeat(IN_W / 2) + "0" + "1".repeat(IN_W / 2))
				else: so.append("1" + "0".repeat(IN_W - 2) + "1")
			var props := _room_props(String(n[0]))
			for o in props:
				if not G.OBJ_DEF.get(o[0], {}).get("solid", 0): continue
				for xx in range(int(o[1]), int(o[1]) + int(o[3])):
					var rr: String = so[int(o[2])]; so[int(o[2])] = rr.substr(0, xx) + "1" + rr.substr(xx + 1)
			var nm: String = String(b[5]) if String(b[5]) != "" else "%s의 집" % G.NPCS[n[0]].name
			maps[iid] = {"id": iid, "name": nm, "w": IN_W, "h": IN_H, "fx": "none", "g": g, "solid": so, "shade": sh,
				"objs": props, "blds": [], "npcs": [[n[0], IN_W / 2 + (2 if String(n[0]) in ["shrine", "m_priest", "u_shrine", "u_priest"] else 0), 2 if _has_counter(props) else 3, 0]],
				"exits": [[IN_W / 2, IN_H - 1, mid, dx, dy + 1, 0]], "locks": [], "bdir": {}, "zones": [], "spawns": [],
				"start": null, "interior": true}
		m.npcs = keep

func _has_counter(props: Array) -> bool:
	for o in props: if o[0] == "in_counter": return true
	return false

func _room_props(owner: String) -> Array:
	var c := IN_W / 2; var R := IN_W - 3
	owner = {"u_herb": "herbalist", "u_priest": "m_priest"}.get(owner, owner.trim_prefix("u_"))   # 웅진 가게도 같은 꾸밈
	match owner:   # 주인마다 방이 다르게 보이게
		"smith": return [["in_forge2", 1, 2, 2], ["in_counter", c - 1, 3, 3], ["in_weapons", R, 2, 2], ["in_crates", 1, 6, 2], ["in_jars", IN_W - 2, 5, 1]]
		"jumo": return [["in_counter", c - 1, 3, 3], ["in_jars", 1, 2, 1], ["in_jars", 2, 2, 1], ["in_shelf", R, 2, 2], ["in_mat", 1, 5, 2], ["in_table", 1, 5, 2], ["in_mat", R, 5, 2], ["in_table", R, 5, 2]]
		"shrine": return [["in_altar", c - 1, 2, 3], ["in_candle", 3, 2, 1], ["in_silk", 1, 2, 2], ["in_jars", IN_W - 2, 2, 1], ["in_candle", 1, 5, 1], ["in_candle", IN_W - 2, 5, 1]]
		"m_priest": return [["in_altar", c - 1, 2, 3], ["in_candle", 1, 2, 1], ["in_candle", IN_W - 2, 2, 1], ["in_mat", 2, 5, 2], ["in_mat", IN_W - 4, 5, 2], ["in_candle", 1, 6, 1], ["in_candle", IN_W - 2, 6, 1]]
		"storage": return [["in_crates", 1, 2, 2], ["in_crates", R, 2, 2], ["in_shelf", 3, 2, 2], ["in_shelf", 6, 2, 2], ["in_crates", 1, 5, 2], ["in_jars", IN_W - 2, 5, 1], ["in_jars", IN_W - 2, 6, 1]]
		"tailor": return [["in_counter", c - 1, 3, 3], ["in_silk", 1, 2, 2], ["in_silk", R, 2, 2], ["in_mat", 1, 5, 2], ["in_crates", R, 6, 2]]
		"herbalist": return [["in_counter", c - 1, 3, 3], ["in_herbs", 1, 2, 2], ["in_herbs", R, 2, 2], ["in_jars", 1, 5, 1], ["in_jars", 1, 6, 1], ["in_table", R, 6, 2]]
		"m_mage": return [["in_screen", c - 1, 2, 3], ["in_star", 1, 3, 2], ["in_shelf", R, 2, 2], ["in_candle", 1, 6, 1], ["in_mat", R, 5, 2]]
		"m_rogue": return [["in_screen", c - 1, 2, 3], ["in_crates", 1, 2, 2], ["in_weapons", R, 2, 2], ["in_candle", IN_W - 2, 6, 1], ["in_table", 1, 6, 2]]
		"m_warrior": return [["in_weapons", 1, 2, 2], ["in_weapons", R, 2, 2], ["in_screen", c - 1, 2, 3], ["in_candle", 1, 6, 1], ["in_candle", IN_W - 2, 6, 1]]
	return [["in_shelf", 1, 2, 2], ["in_jars", IN_W - 2, 2, 1], ["in_mat", 1, 5, 2], ["in_table", 1, 5, 2]]

func _draw_interior_cb() -> void:
	var n = chunk_nodes.get(Vector2i(-9, -9))
	if n != null and is_instance_valid(n) and map.get("interior", false): _draw_interior(n)

func _post(n: Node2D, r: Rect2) -> void:   # 나무 기둥·벽 두께(밝은 면·결·어두운 면)
	n.draw_rect(r, Color("#5f3f26"))
	n.draw_rect(Rect2(r.position, Vector2(3, r.size.y)), Color("#80573a")); n.draw_rect(Rect2(r.position + Vector2(r.size.x - 3, 0), Vector2(3, r.size.y)), Color("#36220f"))
	var x := r.position.x + 6
	while x < r.end.x - 4: n.draw_line(Vector2(x, r.position.y), Vector2(x, r.end.y), Color("#4b301b"), 1); x += 5

func _draw_interior(n: Node2D) -> void:
	var W: float = map.w * T; var H: float = map.h * T
	n.draw_rect(Rect2(-3000, -3000, W + 6000, H + 6000), Color("#0b0806"))
	# 마루
	n.draw_rect(Rect2(T, 2 * T, W - 2 * T, H - 3 * T), Color("#a5713e"))
	var ft := tex("res://img/ui/tx_floor.png"); var wt := tex("res://img/ui/tx_inwall.png")
	if ft != null and wt != null:
		for yy in range(2, int(map.h) - 1, 2):
			for xx in range(1, int(map.w) - 1, 2):
				var fw: float = minf(2 * T, W - T - xx * T); var fh: float = minf(2 * T, H - T - yy * T)
				n.draw_texture_rect_region(ft, Rect2(xx * T, yy * T, fw, fh), Rect2(0, 0, ft.get_width() * fw / (2 * T), ft.get_height() * fh / (2 * T)))
		# 뒷벽: 그림을 통째로만 놓고(창이 잘리지 않게) 남는 폭은 양옆 기둥으로
		var ww: float = 2.0 * T * wt.get_width() / wt.get_height(); var iw: float = W - 2.0 * T
		var cnt: int = maxi(1, int(iw / ww)); var side: float = (iw - ww * cnt) / 2.0
		n.draw_rect(Rect2(T, 0, iw, 2 * T), Color("#4a2f1c"))
		for i in cnt: n.draw_texture_rect(wt, Rect2(T + side + i * ww, 0, ww, 2 * T), false)
		for px: float in [T + side - 7.0, T + side + cnt * ww - 7.0]: _post(n, Rect2(px, 0, 14, 2 * T))
		n.draw_rect(Rect2(T, 2 * T, iw, 7), Color(0, 0, 0, .22))
		# 옆벽·앞벽: 나무 결이 있는 벽 두께
		for r: Rect2 in [Rect2(T - 22, 0, 22, H - T + 22), Rect2(W - T, 0, 22, H - T + 22)]:
			_post(n, r)
		var fy: float = H - T; var mid: float = (IN_W / 2) * T
		for r: Rect2 in [Rect2(T - 22, fy, mid - T + 22, 26), Rect2(mid + T, fy, W - T + 22 - mid - T, 26)]:
			n.draw_rect(r, Color("#4e321d")); n.draw_rect(Rect2(r.position, Vector2(r.size.x, 4)), Color("#8a5f38")); n.draw_rect(Rect2(r.position + Vector2(0, 22), Vector2(r.size.x, 4)), Color("#2a190e"))
		# 문턱: 열린 문으로 바깥 빛이 비침
		for k in 12:
			var q: float = k / 12.0
			n.draw_rect(Rect2(mid - q * 6.0, fy + 26 - (k + 1) * 6.0, T + q * 12.0, 6), Color(1, .93, .7, .42 * (1.0 - q)))
		n.draw_rect(Rect2(mid, fy + 20, T, 7), Color("#8a5f38")); n.draw_rect(Rect2(mid, fy + 25, T, 3), Color("#3a2414"))
		for px: float in [mid - 9.0, mid + T - 1.0]: _post(n, Rect2(px, fy - 8, 10, 38))
		return
	for y in range(int(2 * T), int(H - T), 12):
		n.draw_line(Vector2(T, y), Vector2(W - T, y), Color(0, 0, 0, .14), 1)
		var off: int = (y / 12) % 3 * 40
		for x in range(int(T) + off, int(W - T), 120): n.draw_line(Vector2(x, y), Vector2(x, y + 12), Color(0, 0, 0, .12), 1)
	# 뒷벽(창호지 벽 + 기둥 + 들보)
	n.draw_rect(Rect2(T, 0, W - 2 * T, 2 * T), Color("#e6d7b5"))
	n.draw_rect(Rect2(T, 2 * T - 14, W - 2 * T, 14), Color("#6e4a2c"))
	n.draw_rect(Rect2(T, 0, W - 2 * T, 10), Color("#4e321d"))
	for i in 4:
		var px: float = T + (W - 2 * T) * i / 3.0 - (8 if i == 3 else 0)
		n.draw_rect(Rect2(px, 0, 8, 2 * T), Color("#5a3a22"))
	for i in 2:
		var wx: float = T + (W - 2 * T) * (i * 2 + 1) / 6.0 + 4
		n.draw_rect(Rect2(wx, 22, 70, 46), Color("#f4ead2")); 
		for k in 5: n.draw_line(Vector2(wx + k * 14 + 7, 22), Vector2(wx + k * 14 + 7, 68), Color("#7a5634"), 2)
		for k in 3: n.draw_line(Vector2(wx, 22 + k * 15 + 8), Vector2(wx + 70, 22 + k * 15 + 8), Color("#7a5634"), 2)
	# 옆벽·앞벽
	n.draw_rect(Rect2(0, 0, T, H), Color("#4e321d")); n.draw_rect(Rect2(W - T, 0, T, H), Color("#4e321d"))
	n.draw_rect(Rect2(0, H - T, W, T), Color("#4e321d"))
	# 문(바깥 빛이 들어옴)
	var dxp: float = (IN_W / 2) * T
	n.draw_rect(Rect2(dxp, H - T, T, T), Color("#d9c48e"))
	n.draw_rect(Rect2(dxp - 4, H - T, 4, T), Color("#2a1a10")); n.draw_rect(Rect2(dxp + T, H - T, 4, T), Color("#2a1a10"))

# ───────── 칸 판정 ─────────
func solid(x: int, y: int) -> bool:
	if x < 0 or y < 0 or x >= map.w or y >= map.h: return true
	return (map.solid[y] as String)[x] == "1"

func blocked(x: int, y: int, self_e) -> bool:
	if solid(x, y): return true
	var is_pl: bool = self_e is String and self_e == "pl"
	if not is_pl and not pl.dead:   # 대화·상점 중에도 플레이어 칸은 막힘
		if int(pl.x) == x and int(pl.y) == y: return true
		if pe.t < 1.0 and roundi(pe.fx) == x and roundi(pe.fy) == y: return true   # 걸어 나가는 중인 칸
	for n in npcs:
		if n.x == x and n.y == y: return true
	for m in mons:
		if m.dying >= 0 or (self_e is Dictionary and m == self_e): continue   # (문자열 "pl"과 몬스터를 == 비교하면 오류로 판정이 통째로 무시됐음)
		if m.x == x and m.y == y: return true
		if m.t < 1.0 and roundi(m.fx) == x and roundi(m.fy) == y: return true
	return false

func is_exit(x: int, y: int) -> Array:
	for e in map.exits:
		if e[0] == x and e[1] == y: return e
	return []

func zone_name() -> String:
	for z in map.zones:
		if pl.y >= z.y0 and pl.y <= z.y1: return z.name
	return map.name

# 왼쪽 위 이름표: 집 가까이 서면 그 집 이름(예전엔 수성당 앞에서도 '사비궁'이라고 떴음)
var _doors := {}
func place_name() -> String:
	if not _doors.has(map.id):
		var L := []
		for mid in maps:
			if String(mid).begins_with("in_" + String(map.id)): L.append([Vector2i(int(maps[mid].exits[0][3]), int(maps[mid].exits[0][4])), maps[mid].name])
		_doors[map.id] = L
	for d: Array in _doors[map.id]:
		if absi(int(pl.x) - d[0].x) <= 5 and int(pl.y) - d[0].y >= -5 and int(pl.y) - d[0].y <= 5: return d[1]
	return zone_name()

# ───────── 이동 ─────────
func step_ms() -> float:
	return (RUN_MS if pl.get("run", false) else WALK_MS) / (1.0 + buff("spd"))

func toggle_run() -> void:
	pl.run = not pl.get("run", false)
	ui.run_btn.queue_redraw()
	ui.log_msg("달리기" if pl.run else "걷기", Color("#cccccc"))

func try_step(d: int) -> void:
	pl.dir = d
	var nx: int = pl.x + DIRS[d].x; var ny: int = pl.y + DIRS[d].y
	for l in map.locks:
		if l[0] == nx and l[1] == ny:
			if now - lock_msg_t > 1500: ui.log_msg(l[2], Color("#aaaaaa")); lock_msg_t = now
			return
	if pl.dead:
		if solid(nx, ny): return
	elif blocked(nx, ny, "pl"):
		if d == 3 and bot == null and _is_knock(nx, ny): _knock(nx, ny)
		return
	if not pl.dead and not doors.is_empty() and _gate_stop(nx, ny): return
	if bot == null and d == 3 and not doors.is_empty():
		var dr := _door_at(nx, ny); var dx := is_exit(nx, ny)
		if not dr.is_empty() and dx.size() > 0: door_enter(dr, dx); return
	pe.fx = float(pl.x); pe.fy = float(pl.y); pl.x = nx; pl.y = ny; pe.t = 0.0; _foot()

# ───────── 민가 문 두드리기: 문 앞에서 위로 밀거나 행동 버튼 → 똑똑. 집마다 처음 한 번은 작은 선물이 나오기도 함 ─────────
const KNOCK := {"house": ["누구요? …아, 나그네였구먼!", "지금 밥 짓느라 바빠요~", "문은 열려 있는데 발 디딜 틈이 없다오.", "쉿, 아기가 막 잠들었어요.", "할머니! 누가 왔어요!", "장날에 다시 오시구려.", "아무도 없소! …앗, 대답해 버렸네.", "방금 군고구마가 다 떨어졌는데, 아깝구먼."],
	"fisher": ["바깥양반은 바다에 나갔다오.", "오늘은 물때가 좋다던데요!", "그물 꿰매는 중이라 손이 없수다.", "생선 냄새나지요? 허허.", "파도가 높으니 조심하시구려."]}
const KNOCK_GIFT := [["jumeokbap", 2, "먼 길 가는데 이거라도 들고 가요."], ["boritteok", 1, "마침 떡을 쪘지 뭐예요."], ["kkuldanji", 1, "꿀 좀 가져가요. 벌통이 풍년이라오."], ["insam", 1, "텃밭에서 캔 거라오. 기운 내시구려."]]
var scene = preload("res://scripts/scene.gd").new()
var knock_e := {}
func _knock(x: int, y: int) -> bool:
	if pl.dead or map.get("interior", false): return false
	for b in map.blds:
		if not KNOCK.has(b[0]) or y != int(b[2]) + int(b[4]) - 1 or absi(x - (int(b[1]) + int(b[3]) / 2)) > 0: continue
		if now < float(knock_e.get("next", 0.0)): return true
		if knock_e.has("node") and is_instance_valid(knock_e.node): knock_e.node.queue_free()
		var nd := Node2D.new(); nd.position = Vector2(x * T + T / 2.0, (y + 1) * T); ents.add_child(nd)
		var id := "%s/%d/%d" % [map.id, int(b[1]), int(b[2])]; var L: Array = KNOCK[b[0]]; var h: int = absi(hash(id)); var seen: Array = pl.get("knock", [])
		knock_e = {"node": nd, "next": now + 2600.0, "say": "", "say_t": 0.0, "x": x, "y": y}
		pe["bump"] = now; snd("d_knock", "punch"); add_float(x, y, "똑똑", Color("#ffe9b0"))
		var me := knock_e; var line: String = L[(h + int(me.next / 2600.0)) % L.size()]
		await get_tree().create_timer(.55).timeout
		if knock_e != me or not is_instance_valid(nd): return true
		if not seen.has(id):
			seen.append(id); pl["knock"] = seen
			if h % 2 == 0:
				var gf: Array = KNOCK_GIFT[(h / 2) % KNOCK_GIFT.size()]; line = gf[2]; give(gf[0], gf[1]); sfx("pickup"); ui.log_msg("%s ×%d 받음" % [G.ITEMS[gf[0]].name, gf[1]], Color("#ffd9a0"))
		say(me, line, 2600.0); return true
	return false
func _is_knock(x: int, y: int) -> bool:
	for b in map.blds: if KNOCK.has(b[0]) and y == int(b[2]) + int(b[4]) - 1 and x == int(b[1]) + int(b[3]) / 2: return true
	return false

func arrive() -> void:
	pick_up()
	var ex := is_exit(pl.x, pl.y)
	if ex.size() > 0:
		if bot == null and map.get("interior", false): door_leave(ex); return
		fade_to(func(): enter_map(ex[2], int(ex[3]), int(ex[4]), int(ex[5])))
		return
	var z := zone_name(); ui.set_zone(place_name())
	if z != last_zone:
		last_zone = z; ui.banner(z)

# ───────── 문 여닫기 ─────────
# 건물 그림 좌표(0.5배로 그려짐): rect = 문 칸 자리, open = 문 안쪽 네모, sill = 문지방 높이
var DOOR: Dictionary = {}   # godot/data/doors.json (tools/doors.py): open=문 안쪽, sill=문지방, k=문지방에서의 키, spd=걸리는 시간 배수
var doors := []          # {b, s(건물), p(문짝 그림), f(칸), clip(문 안에 있을 때 주인공을 담는 틀)}
var cut = null           # 연출 중 주인공 자리 {"pos", "k"(크기), "c"(밝기)}

func _door_add(b: Array, s: Sprite2D) -> void:
	if b[0] != "gate" and not maps.has("in_%s_%d_%d" % [map.id, int(b[1]) + int(b[3]) / 2, int(b[2]) + int(b[4]) - 1]): return
	if not DOOR.has(b[0]) or not ResourceLoader.exists("res://img/door/%s.png" % b[0]): return
	var D: Dictionary = DOOR[b[0]]
	if int(D.n) > 1: s.texture = tex("res://img/bld2/%s_open.png" % b[0])
	var a := AtlasTexture.new(); a.atlas = tex("res://img/door/%s.png" % b[0])
	var o := s.offset + Vector2(D.open[0], D.open[1]) ; var cl := Control.new(); cl.clip_contents = true; cl.position = o; cl.size = Vector2(D.open[2], D.open[3]); cl.mouse_filter = Control.MOUSE_FILTER_IGNORE; s.add_child(cl)
	var p := Sprite2D.new(); p.centered = false; p.texture = a; p.position = s.offset + Vector2(D.rect[0], D.rect[1]); s.add_child(p)
	doors.append({"b": b, "s": s, "p": p, "a": a, "D": D, "clip": cl, "f": -1, "v": 0.0, "want": false, "hold": 0.0}); _door_set(doors[-1], 0)

func _door_set(d: Dictionary, f: int) -> void:
	if d.f == f: return
	d.f = f; d.a.region = Rect2(f * float(d.D.rect[2]), 0, d.D.rect[2], d.D.rect[3])

func _door_at(x: int, y: int) -> Dictionary:   # 이 칸이 여닫는 문의 문지방인가
	for d in doors: if x == int(d.b[1]) + int(d.b[3]) / 2 and y == int(d.b[2]) + int(d.b[4]) - 1: return d
	return {}

func _door_swing(d: Dictionary, open: bool, ms: float) -> void:
	var tw: Tween = d.s.create_tween(); var n: int = int(d.D.n) - 1   # 건물에 묶음: 맵이 바뀌면 같이 사라짐
	tw.tween_method(func(v: float): _door_set(d, int(round(v))), 0.0 if open else float(n), float(n) if open else 0.0, ms / 1000.0).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT if open else Tween.EASE_IN)
	await tw.finished

# 성문: 닫힌 문에 부딪히면 '쿵' 하고 살짝 튕기고, 그사이 문이 열림. 다 지나가면 닫힘
const GATE_OPEN := 520.0; const GATE_SHUT := 620.0; const BUMP := 260.0
func _gate_in(d: Dictionary, x: int, y: int) -> bool:
	return x >= int(d.b[1]) and x < int(d.b[1]) + int(d.b[3]) and y >= int(d.b[2]) and y < int(d.b[2]) + int(d.b[4])

func _gate_stop(nx: int, ny: int) -> bool:   # 이 걸음이 닫힌 성문에 막히는가
	for d in doors:
		if d.b[0] != "gate" or not _gate_in(d, nx, ny) or _gate_in(d, int(pl.x), int(pl.y)): continue
		if d.v >= .72: return false
		if not d.want: d.want = true; snd("d_gate", "door")
		d.hold = now + 1600.0
		if now - float(pe.get("bump", -9999.0)) > 900.0 and d.v < .3: pe["bump"] = now; sfx("punch", 0.0)
		return true
	return false

func _gate_tick(dt: float) -> void:
	for d in doors:
		if d.b[0] != "gate": continue
		var used: bool = _gate_in(d, int(pl.x), int(pl.y)) or (pe.t < 1.0 and _gate_in(d, roundi(pe.fx), roundi(pe.fy)))
		for n in npcs: if _gate_in(d, int(n.x), int(n.y)) or (n.t < 1.0 and _gate_in(d, roundi(n.fx), roundi(n.fy))): used = true
		if used:
			if not d.want: d.want = true; d.v = 1.0   # 문 안에서 시작한 경우
			d.hold = maxf(d.hold, now + 120.0)
		elif d.want and now > d.hold: d.want = false; snd("d_gate", "door", .03, -4.0, .9)
		d.v = clampf(d.v + (dt / GATE_OPEN if d.want else -dt / GATE_SHUT), 0.0, 1.0)
		_door_set(d, int(round(smoothstep(0.0, 1.0, d.v) * (int(d.D.n) - 1))))

# 문지방(sill)과 방 안쪽(in) 발 자리
func _door_pts(d: Dictionary) -> Array:
	var bk: float = d.s.scale.x; var base: Vector2 = d.s.position + (d.s.offset + Vector2(float(d.D.open[0]) + float(d.D.open[2]) / 2.0, d.D.sill)) * bk
	return [base - Vector2(T / 2.0, 0), base - Vector2(T / 2.0, 11)]

# 밖(발 자리 a) ↔ 문지방 ↔ 방 안. v=0 밖, 1 방 안. 다가갈수록 조금씩 작아지고, 문지방을 넘으면 어두워짐
func _cut_path(d: Dictionary, a: Vector2, v: float) -> void:
	var pt := _door_pts(d); var l1: float = a.distance_to(pt[0]); var l2: float = (pt[0] as Vector2).distance_to(pt[1]) * 1.6
	var m := v * (l1 + l2); var sm: float = l1 / (l1 + l2); var ks: float = d.D.k; var ki: float = ks * .87
	if m <= l1: cut = {"pos": a.lerp(pt[0], m / l1), "k": lerpf(1.0, ks, v / sm), "c": 1.0}
	else:
		var q := (m - l1) / l2; cut = {"pos": (pt[0] as Vector2).lerp(pt[1], q), "k": lerpf(ks, ki, q), "c": lerpf(1.0, .5, q)}
	_to_clip(d, m > l1); _cut_apply()

func _cut_walk(d: Dictionary, a: Vector2, into: bool, ms: float) -> void:   # 들어갈 땐 점점 느려지고, 나올 땐 천천히 걸음을 뗌
	var tw := create_tween()
	tw.tween_method(func(v: float): _cut_path(d, a, v), 0.0 if into else 1.0, 1.0 if into else 0.0, ms / 1000.0).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT if into else Tween.EASE_IN)
	await tw.finished

func _cut_apply() -> void:   # 문 드나드는 연출
	var cp: Vector2 = cut.pos; var ck: float = cut.k
	set_actor_frame(player_node, walk_tex(pe, player_key(), int(pl.dir), cp)); player_node.modulate = Color(cut.c, cut.c, cut.c)
	var off := Vector2(T / 2.0 * (1.0 - ck), 0)
	var par: Node = player_node.get_parent()
	if par is Control:
		var bs: Sprite2D = par.get_parent(); player_node.scale = Vector2(ck, ck) / bs.scale; player_node.position = (cp + off - bs.position) / bs.scale - par.position
	else: player_node.scale = Vector2(ck, ck); player_node.position = cp + off
	player_node.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR   # 줄어드는 동안 점이 들쭉날쭉하지 않게
	player_node.z_index = 0 if par is Control else 1   # 계단 위에서는 건물보다 앞

func _to_clip(d: Dictionary, on: bool) -> void:   # 문 안으로 들어간 뒤엔 문틀·문짝 뒤에 그려지게 건물 안 틀로 옮김
	var par: Node = d.clip if on else ents
	if player_node.get_parent() == par: return
	player_node.get_parent().remove_child(player_node); par.add_child(player_node)
	if not on: player_node.scale = Vector2.ONE
	if cut != null: _cut_apply()   # 옮긴 그 순간에도 자리가 맞게

func door_enter(d: Dictionary, ex: Array) -> void:
	fading = true; input_dir = -1; var sp: float = d.D.spd; var mv: bool = int(d.D.n) > 1
	var from: Vector2 = player_node.position; cut = {"pos": from, "k": 1.0, "c": 1.0}
	if mv: snd("d_wood", "door"); _door_swing(d, true, 620.0 * sp); await get_tree().create_timer(.38 * sp).timeout   # 문이 반쯤 열리면 걷기 시작
	await _cut_walk(d, from, true, 1250.0 * sp)
	if mv: await _door_swing(d, false, 420.0 * sp); sfx("door", 0.0); await get_tree().create_timer(.1).timeout
	ui.fade(true); await get_tree().create_timer(.26).timeout
	cut = null; _to_clip(d, false)
	enter_map(ex[2], int(ex[3]), int(ex[4]), int(ex[5]))
	ui.fade(false); await get_tree().create_timer(.25).timeout
	fading = false

func doors_named(ex: Array) -> Array:   # 나가는 쪽 건물이 여닫는 문이면(그땐 큰 글씨·소리 생략)
	for b in maps[ex[2]].blds: if DOOR.has(b[0]) and int(ex[3]) == int(b[1]) + int(b[3]) / 2 and int(ex[4]) == int(b[2]) + int(b[4]): return b
	return []

func door_leave(ex: Array) -> void:
	fading = true; input_dir = -1
	ui.fade(true); await get_tree().create_timer(.26).timeout
	enter_map(ex[2], int(ex[3]), int(ex[4]), int(ex[5]), not doors_named(ex).is_empty())
	var d := _door_at(int(pl.x), int(pl.y) - 1)
	if d.is_empty():
		ui.fade(false); await get_tree().create_timer(.25).timeout; fading = false; return
	var to := Vector2(pl.x * T, pl.y * T + T - .5); var sp: float = d.D.spd; var mv: bool = int(d.D.n) > 1
	_cut_path(d, to, 1.0)
	ui.fade(false); await get_tree().create_timer(.22).timeout
	if mv: snd("d_wood", "door"); await _door_swing(d, true, 560.0 * sp)
	await _cut_walk(d, to, false, 1050.0 * sp)
	cut = null; fading = false
	if not mv: return
	var mid: String = map.id; await _door_swing(d, false, 420.0)
	if map.id == mid: sfx("door", 0.0)

func fade_to(cb: Callable) -> void:
	fading = true
	ui.fade(true)
	await get_tree().create_timer(0.26).timeout
	cb.call()
	ui.fade(false)
	await get_tree().create_timer(0.25).timeout
	fading = false

# 물건 살펴보기: 앞에 있는 물건을 행동 단추로 들여다봄
const LOOKS := {
	"jangseung": ["부릅뜬 눈이 길목을 지키고 있다.", "누가 콧등에 엿을 붙여 놓았다.", "'나쁜 것은 돌아가라'고 새겨져 있다."],
	"sotdae": ["장대 끝 나무 오리가 바다 쪽을 보고 있다.", "올해도 물고기 많이 잡게 해 달라는 솟대다."],
	"pagoda": ["돌이끼 사이로 연꽃무늬가 보인다.", "탑돌이를 한 발자국이 반들반들하다."], "pagoda2": ["탑 모서리의 풍경이 딸랑 울린다."],
	"jars": ["된장 냄새가 구수하다.", "뚜껑에 돌이 얹혀 있다. 열지 말라는 뜻이다.", "간장 독에 하늘이 비친다."], "in_jars": ["빈 독이다. 술 냄새만 남았다."],
	"haystack": ["짚가리 속에서 무언가 부스럭… 쥐였다.", "눕고 싶을 만큼 푹신해 보인다."],
	"fishrack": ["조기가 꾸덕꾸덕 잘 말라 간다.", "갈매기가 한 마리 물어 간 자리가 비어 있다."], "net": ["그물코마다 소금이 하얗게 앉았다."],
	"laundry": ["방망이로 두들겨 빤 옷이 바람에 마른다.", "작은 버선 한 짝이 모자란다."], "garden": ["배추가 속이 꽉 찼다. 서리는 안 된다.", "누가 무를 하나 뽑아 간 자국이 있다."],
	"coop": ["꼬꼬댁! 알 품는 중이라 예민하다."], "cart": ["바퀴 한쪽이 삐걱거리게 생겼다.", "짚더미가 한가득 실렸다."], "firewood": ["겨울 날 장작이 가지런하다."],
	"mill": ["소 대신 사람이 밀어도 될 것 같다. 하지만 하고 싶진 않다."], "pyeongsang": ["낮잠 자기 딱 좋은 자리다."], "saltpile": ["새하얀 소금이다. 손끝에 찍어 보니 짜다."],
	"boat": ["배 밑에 물이 조금 고여 있다."], "wreck": ["부서진 배다. 뱃머리에 이빨 자국이 있다."], "lantern": ["석등 안에 촛농이 굳어 있다."], "banner": ["깃발에 백제 무늬가 그려져 있다."],
	"flag_black": ["해적의 검은 깃발이다. 소금기와 술 냄새가 난다."], "bones": ["누구의 뼈일까. 두 손을 모았다."], "in_crates": ["남의 짐이다. 밧줄이 단단히 묶여 있다."], "in_weapons": ["날이 무뎌 쓸 만한 것은 없다."],
	"stall_r": ["알록달록한 옷감이 쌓여 있다."], "stall_b": ["그릇과 항아리를 판다."], "stall_g": ["아침에 딴 푸성귀가 싱싱하다."], "stall_y": ["엿 냄새가 달다. 아이들이 떠나질 않는다."], "stall_w": ["생선 눈이 맑다. 오늘 잡은 것이다."], "stall": ["장사하는 이가 잠깐 자리를 비웠다."],
	"bigtree": ["둘레가 세 아름은 된다. 마을보다 나이가 많다."], "ytree_o": ["소원 천이 바람에 나부낀다."], "ytree_c": ["소원 천이 바람에 나부낀다. '우리 아들 무사히'"], "burner": ["산 위에 산, 그 위에 봉황. 향 연기가 구름처럼 흐른다."], "stump": ["나이테를 세다가 잊어버렸다."], "scarecrow": ["허수아비 어깨에 참새가 앉았던 흔적이 있다."]}
var _well_t := -99999.0
func _look_at(f: Vector2i) -> bool:
	for o in map.objs:
		if int(o[2]) != f.y or f.x < int(o[1]) or f.x >= int(o[1]) + int(o[3]): continue
		var k := String(o[0])
		if k == "board": ui.open_board(); return true
		if k == "sign": ui.log_msg("이정표: " + _sign_text(), Color("#ffe2a0")); return true
		if k == "well":
			if now - _well_t < 60000.0: ui.log_msg("배가 물로 출렁거린다. 조금 있다 마시자.", Color("#d8cdb4")); return true
			_well_t = now; pl.hp = mini(int(pl.maxHp), int(pl.hp) + int(pl.maxHp) / 5); pl.mp = mini(int(pl.maxMp), int(pl.mp) + int(pl.maxMp) / 5); ui.hud_key = ""
			ui.log_msg("우물물을 한 바가지 마셨다. 속까지 시원하다.", Color("#9fe0ff")); snd("well", "heal"); return true
		if LOOKS.has(k): var ls: Array = LOOKS[k]; ui.log_msg(ls[randi() % ls.size()], Color("#d8cdb4")); return true
	return false

func _sign_text() -> String:   # 지도 가장자리 출구 → "북쪽 금강 상류 · 동쪽 …"
	var out := []; var seen := {}
	for e in map.exits:
		if seen.has(e[2]) or String(e[2]).begins_with("in_"): continue
		seen[e[2]] = 1; var x: int = e[0]; var y: int = e[1]; var nm := String(maps[e[2]].name)
		out.append(("서쪽 " if x <= 1 else ("동쪽 " if x >= map.w - 2 else ("북쪽 " if y <= 1 else ("남쪽 " if y >= map.h - 2 else "")))) + nm)
	return " · ".join(out) if not out.is_empty() else "글씨가 닳아 읽을 수 없다."

func do_action() -> void:
	if now < act_cd: return
	var f: Vector2i = Vector2i(pl.x, pl.y) + DIRS[pl.dir]
	var over: bool = map.get("interior", false) and solid(f.x, f.y)   # 가게 책상 너머 주인에게도 말 걸기
	for n in npcs:
		if (n.x == f.x and n.y == f.y) or (over and n.x == f.x + DIRS[pl.dir].x and n.y == f.y + DIRS[pl.dir].y): act_cd = now + 380; talk(n); return
	if pl.dead:
		act_cd = now + 1500
		ui.log_msg("혼령은 싸울 수 없어요. 가까운 마을의 무녀를 찾아가세요.", Color("#aab4ff")); return
	var target = _mon_at(f)
	if target == null:
		for pt in pets:
			if (pt.x == f.x and pt.y == f.y) or (pt.x == int(pl.x) and pt.y == int(pl.y)): act_cd = now + 500; pet_touch(pt); return
		# 바로 옆에 있는 몬스터 쪽으로 돌아서 때림 (터치 조작 편하게)
		for d in 4:
			var m = _mon_at(Vector2i(pl.x, pl.y) + DIRS[d])
			if m != null: pl.dir = d; target = m; break
	if target == null and pl.dir == 3 and _is_knock(f.x, f.y): act_cd = now + 500; _knock(f.x, f.y); return
	if target == null and _look_at(f): act_cd = now + 500; return
	act_cd = now + attack_ms()
	pe.swing = now
	if target != null:
		combo_n = combo_n + 1 if now - combo_t < 1100.0 else 1
		combo_t = now
		var heavy: bool = false   # 바람의나라식: 연타 없음
		if heavy:
			combo_n = 0
			add_float_px(_player_px() + Vector2(0, -88), "연타!", Color("#ffb347"), 17)
			# 세 번째는 넓게: 앞 칸 양옆(대각)까지 벰
			var side := Vector2i(DIRS[pl.dir].y, DIRS[pl.dir].x)
			for sp in [Vector2i(target.x, target.y) + side, Vector2i(target.x, target.y) - side]:
				var o = _mon_at(sp)
				if o != null: player_attack(o, 1.0)
		player_attack(target, 1.4 if heavy else 1.0)
		var wpn: bool = pl.eq.get("weapon") != null
		skill_fx.append({"kind": "punch" if not wpn else "slash", "t0": now, "p": _player_px() + Vector2(DIRS[pl.dir]) * 30 + Vector2(0, -24), "d": pl.dir, "sc": (.7 if heavy else .46)})
	elif _drop_at(pl.x, pl.y): pick_up()

func _mon_at(p: Vector2i):
	for m in mons:
		if m.dying < 0 and m.x == p.x and m.y == p.y: return m
	return null

# ───────── 전투 ─────────
func attack_ms() -> float:
	return max(330.0, 520.0 - float(pl.dex) * 4.0)   # 민첩이 높을수록 빨리 휘두름

func atk_range() -> Vector2i:
	var w: Dictionary = G.ITEMS.get(str(pl.eq.weapon), {})
	var a: Array = w.get("atk", [1, 2])
	var bonus: int = int(pl.str / 2) + int(pl.lv / 3) + (int(pl.dex / 3) if pl.job == "rogue" else (int(pl.int / 3) if pl.job == "priest" else 0))   # 자객은 날램이, 승려는 법력이 칼끝에 실림
	var k: float = 1.0 + (atk_buff if now < atk_buff_until else 0.0) + buff("atk")
	return Vector2i(int((int(a[0]) + bonus) * k), int((int(a[1]) + bonus) * k))

func def_total() -> int:
	var d: int = int(pl.con / 3)
	for k in pl.eq.values():
		if k != null and G.ITEMS.has(k): d += int(G.ITEMS[k].get("def", 0))
	return d

# 레벨 차이: 나보다 센 짐승은 덜 아파하고 더 아프게 때림(한 단계마다). 약한 짐승은 그 반대
func gap_deal(m: Dictionary) -> float:
	var d: int = int(m.def.lv) - int(pl.lv); return clampf(1.0 - d * (.09 if d > 0 else .03), .3, 1.25)
func gap_take(m: Dictionary) -> float:
	var d: int = int(m.def.lv) - int(pl.lv); return clampf(1.0 + d * (.14 if d > 0 else .05), .55, 2.4)
# 같은 두목 굴에서 세 번 넘게 쓰러지면, 그 두목을 이길 때까지 받는 피해가 한 번에 8%씩(많아야 40%) 줄어듦
func _mercy() -> float: return 1.0 - clampf((int(pl.get("lost", {}).get(map.id, 0)) - 2) * .08, 0.0, .4)
func hostile(m: Dictionary) -> bool:   # 먼저 덤비는 놈은 굴 안에만. 들판 짐승은 건드려야 싸움
	return m.def.aggressive and map.get("fx", "") == "dark"

func player_attack(m: Dictionary, mult := 1.0) -> void:
	var lvdiff: int = int(m.def.lv) - int(pl.lv)
	var hit: float = clamp(0.92 - lvdiff * 0.03 + pl.dex * 0.004, 0.55, 0.98)
	if not m.aggro:
		cry(m)
		if m.def.get("boss", false): snd("boss")
	if not m.aggro: m.atk_t = now + 450   # 처음 맞을 때만 잠깐 멈칫, 그 뒤엔 바로 반격
	m.aggro = true; m.hpshow = now; m.mine = true   # 내가 건드린 놈은 다른 수련자가 안 뺏음
	if randf() > hit:
		add_float_px(_hurt_px(m), "빗나감", Color("#cccccc"), 15); snd("h_miss"); return
	var r := atk_range()
	var dmg: int = maxi(1, int((r.x + randi() % (r.y - r.x + 1)) * mult * gap_deal(m)))
	var crit: bool = randf() < 0.05 + pl.dex * 0.002
	if crit: dmg = int(dmg * 1.6)
	m.hp -= dmg; m.flash = now
	if crit: snd("h_crit", "hit")
	elif pl.eq.get("weapon") != null: snd("h_blade", "hit", .08)
	else: sfx("hit")
	m.kb = Vector2(m.x - pl.x, m.y - pl.y).normalized()   # 맞으면 뒤로 살짝 밀림
	m.wind = -1.0; m.atk_t = max(float(m.atk_t), now + 260.0)   # 맞으면 공격 준비가 끊김
	skill_fx.append({"kind": "spark", "t0": now + 40.0, "p": _actor_px(m) + Vector2(randf_range(-8, 8), -30 + randf_range(-8, 8)), "rot": randf() * PI, "big": crit or mult > 1.0})
	if crit:
		add_float_px(_hurt_px(m), str(dmg), Color("#ffd23f"), 22)
	else:
		add_float_px(_hurt_px(m), str(dmg), Color.WHITE, 18)
	if m.hp <= 0: kill_mon(m)

# 히트스톱: 아주 짧게 시간을 멈춰 '퍽' 하는 손맛
var _stop_n := 0
func hitstop(sec: float) -> void:
	_stop_n += 1; Engine.time_scale = 0.05
	await get_tree().create_timer(sec, true, false, true).timeout
	_stop_n -= 1
	if _stop_n <= 0: Engine.time_scale = 1.0

func shake(amp: float, ms: float) -> void:
	if not cfg.get("shake", true): return
	shake_amp = max(shake_amp if now < shake_until else 0.0, amp); shake_until = now + ms

const Q_COL := [Color("#c79e4e"), Color("#c79e4e"), Color("#7fc8ff"), Color("#ffb84a")]   # 물건 등급 색: 보통·정교한·신령한
const GOLD_RATE := 0.01
var gold_next := false
func mon_tint(m: Dictionary) -> Color:
	if m.def.get("gold", false): var g := 1.0 + .12 * sin(now / 260.0); return Color(1.75 * g, 1.4 * g, .55)
	return Color(m.def.get("tint", "#ffffff"))

# 장비 득템: 보통 짐승 0.8%, 우두머리 60%, 금빛 짐승은 꼭. 짐승 레벨에 맞는 장비 가운데 하나
func gear_drop(m: Dictionary) -> void:
	var gold: bool = m.def.get("gold", false); var boss: bool = m.def.get("boss", false)
	if randf() > (1.0 if gold else (.6 if boss else .008)): return
	var lv: int = int(m.def.lv); var pool := []
	for id: String in G.ITEMS:
		var it: Dictionary = G.ITEMS[id]
		if not it.has("price") or not it.type in ["weapon", "armor", "helm", "shield", "acc"] or it.has("q"): continue
		if int(it.get("lv", 0)) <= lv + 3 and int(it.get("lv", 0)) >= lv - 7: pool.append(id)
	if pool.is_empty(): return
	var id: String = pool[randi() % pool.size()]; var r := randf() * (.55 if gold or boss else 1.0)
	var q := 3 if r < .06 else (2 if r < .32 else 1)
	if q > 1 and G.ITEMS.has("%s__%d" % [id, q]): id = "%s__%d" % [id, q]
	else: q = 1
	if bot: bot.ev("득템 %s ← %s Lv%d" % [G.ITEMS[id].name, m.def.name, int(pl.lv)])
	var spot := Vector2i(m.x, m.y)
	if _drop_at(spot.x, spot.y): spot = _free_drop_spot(spot)
	drops.append({"x": spot.x, "y": spot.y, "id": id, "n": 1, "q": q, "t0": now})
	snd("rare", "levelup" if q == 3 else "quest"); ui.log_msg("무언가 번쩍입니다! %s" % G.ITEMS[id].name, Q_COL[q].lightened(.3))
	for n in npcs: if n.has("mate") and absi(n.x - m.x) + absi(n.y - m.y) < 10: say(n, S.mates.drop[randi() % S.mates.drop.size()]); break

func kill_mon(m: Dictionary) -> void:
	m.dying = now; m.aggro = false; sfx("mon_die", .06, -7.0 if has_snd(MON_SND.get(_mid(m), "-")) else 0.0); _cry_next = 0.0; cry(m, .8)
	if bot: bot.kills += 1
	ui.log_msg("%s을(를) 쓰러뜨렸습니다. 경험치 +%d" % [m.def.name, int(m.def.exp)], Color("#ffe08a"))
	gain_exp(int(m.def.exp))
	if m.def.get("boss", false) and pl.has("lost"): pl.lost.erase(map.id)
	quest_on_kill(m.id); dex_kill(m)
	if quest_state() == "ready" and cur_quest().get("target", "") == m.id and bot == null:   # 이야기 장면
		if m.id == "sangun": _scene_soon("tiger", m)
		elif m.id == "bulgasari_boss": _scene_soon("bulga", m)
		elif m.id == "haejeok_boss": _scene_soon("found", Vector2i(int(m.x), int(m.y)))
	# 전리품: 바람의나라처럼 짐승마다 고유 물건 (엽전은 일부 큰 짐승만)
	var lv: int = int(m.def.lv)
	if m.def.get("money", false): drops.append({"x": m.x, "y": m.y, "id": "money", "n": lv * (8 + randi() % 8)})
	for d in m.def.drops:
		var did: String = d[0] if d is Array else String(d)
		var ch: float = float(d[1]) if d is Array else 0.8
		if randf() < ch and G.ITEMS.has(did):
			var spot := Vector2i(m.x, m.y)
			if _drop_at(spot.x, spot.y): spot = _free_drop_spot(spot)
			drops.append({"x": spot.x, "y": spot.y, "id": did, "n": 1})
	gear_drop(m)
	respawns.append({"t": now + (60000.0 if m.def.get("boss", false) else 12000.0 + randf() * 10000.0), "sp": m.sp})

func _scene_soon(id: String, data = null) -> void:
	await get_tree().create_timer(.25 if id in ["tiger", "bulga"] else 1.3).timeout
	if not pl.dead: scene.play(id, data)

func _free_drop_spot(c: Vector2i) -> Vector2i:
	for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, -1)]:
		var p: Vector2i = c + d
		if not solid(p.x, p.y) and not _drop_at(p.x, p.y) and p != Vector2i(int(pl.x), int(pl.y)): return p   # 내 발밑에 떨어지면 못 주움
	return c

func _drop_at(x: int, y: int) -> bool:
	for d in drops:
		if d.x == x and d.y == y: return true
	return false

func pick_up() -> void:
	if pl.dead: return
	for i in range(drops.size() - 1, -1, -1):
		var d: Dictionary = drops[i]
		if d.x != pl.x or d.y != pl.y: continue
		if d.id == "money":
			pl.money += int(d.n); sfx("coin"); ui.log_msg("엽전 %d전을 주웠습니다." % int(d.n), Color("#ffd166"))
			add_float_px(_player_px() + Vector2(0, -60), "+%d전" % int(d.n), Color("#ffd166"), 15)
		elif add_item(d.id, int(d.n)):
			sfx("pickup"); ui.log_msg("%s을(를) 주웠습니다." % G.ITEMS[d.id].name, Color("#c8f0a0"))
			if d.has("q"): ui.big(G.ITEMS[d.id].name, "가방에서 눌러 갖춰 보세요", Q_COL[int(d.q)].lightened(.25))
		else:
			ui.log_msg("가방이 가득 찼어요.", Color("#ff9a7a")); continue
		drops.remove_at(i)

func gain_exp(n: int) -> void:
	n = int(n * (1.0 + buff("exp")))
	pl.exp += n
	while pl.exp >= exp_need(pl.lv):
		pl.exp -= exp_need(pl.lv); pl.lv += 1
		var gr: Dictionary = G.JOB_GROW.get(pl.job, G.JOB_GROW.peasant)
		for st in gr.stat: pl[st] = int(pl[st]) + int(gr.stat[st])
		pl.maxHp += int(gr.hp) + int(pl.con / 3); pl.maxMp += int(gr.mp) + int(pl.int / 3)
		pl.hp = pl.maxHp; pl.mp = pl.maxMp
		lvl_fx = now; sfx("levelup", 0.0)
		var names := {"str": "힘", "dex": "민첩", "int": "지력", "con": "기골"}; var up := []
		for st in gr.stat: if int(gr.stat[st]) > 0 and names.has(st): up.append("%s +%d" % [names[st], int(gr.stat[st])])
		ui.level_up(int(pl.lv), "체력 +%d · 마력 +%d%s" % [int(gr.hp) + int(pl.con / 3), int(gr.mp) + int(pl.int / 3), "" if up.is_empty() else " · " + " · ".join(up)])
		_cheer()
		ui.log_msg("레벨이 올랐습니다! (Lv %d) 체력·마력이 가득 찼어요." % pl.lv, Color("#ffe066"))
		if pl.lv == 5 and pl.job == "peasant":
			ui.log_msg("이제 사비성 수련처에서 직업을 고를 수 있어요.", Color("#9fe0ff"))
		if pl.job != "peasant": _learn_skills()
		save_game()

func mon_attack(m: Dictionary) -> void:
	if randf() < minf(.3, 0.06 + pl.dex * 0.003):   # 민첩할수록 잘 피함(예전엔 부호가 거꾸로였음)
		add_float_px(_player_px() + Vector2(0, -56), "피함", Color("#aaddff"), 15); return
	m.atk_anim = now
	var a: Array = m.def.atk
	var raw: float = float(int(a[0]) + randi() % (int(a[1]) - int(a[0]) + 1))   # 방어는 절반만 깎고, 아무리 단단해도 3할은 맞음
	var dmg: int = maxi(1, int(maxf(raw * .3, raw - def_total() * .5) * gap_take(m) * (1.0 - buff("def")) * _mercy()))
	pl.hp = maxi(0, int(pl.hp) - dmg); hurt_t = now
	skill_fx.append({"kind": "hit", "t0": now, "p": _player_px() + Vector2(0, -30)})
	add_float_px(_player_px() + Vector2(0, -14), str(dmg), Color("#ff5a4a"), 18)   # 위 칸 짐승을 안 가리게 몸 쪽에
	if m.def.get("poison", 0) and randf() < .3 and now > poison_until:
		poison_until = now + 12000; ui.log_msg("독에 당했습니다! 해독초나 녹차로 풀 수 있어요.", Color("#9aff7a"))
	if pl.hp <= 0: player_die(m)

func player_die(m: Dictionary) -> void:
	pl.dead = true; pl.hp = 0; sfx("death", 0.0)
	if mons.any(func(o): return o.def.get("boss", false) and o.dying < 0 and (o.aggro or o == m)):   # 두목과 싸우다 쓰러짐
		if not pl.has("lost"): pl["lost"] = {}
		pl.lost[map.id] = int(pl.lost.get(map.id, 0)) + 1
		if int(pl.lost[map.id]) == 3: ui.log_msg("몇 번 겨뤄 보니 놈의 움직임이 눈에 익는다. 이제 덜 아프게 맞을 것 같다.", Color("#ffe2a0"))
	for o in mons: o.aggro = false
	var lost: int = int(pl.exp * 0.1)
	pl.exp -= lost
	ui.banner("혼령이 되었습니다")
	ui.log_msg("%s에게 쓰러졌습니다. 경험치를 %d 잃었어요." % [m.def.name, lost], Color("#ff8a7a"))
	ui.log_msg("혼령으로 사비성 수성당이나 웅진 곰사당 무녀를 찾아가면 되살아납니다.", Color("#aab4ff"))
	save_game()

func revive() -> void:
	pl.dead = false; pl.hp = pl.maxHp; pl.mp = pl.maxMp; lvl_fx = now; poison_until = -1.0; sfx("heal", 0.0)
	ui.banner("다시 몸을 얻었습니다")
	ui.log_msg("무녀의 기도로 되살아났습니다.", Color("#c8f0a0"))
	save_game()

func _actor_px(e: Dictionary) -> Vector2:
	return Vector2(lerp(e.fx, float(e.x), e.t) * T + T / 2.0, lerp(e.fy, float(e.y), e.t) * T + T)

# 나무·지붕 뒤에 주인공이 가려지면 그 그림만 살짝 비치게
var tall: Array = []
func _see_through(dt: float) -> void:
	var p := _player_px(); var body := Rect2(p.x - 13, p.y - 50, 26, 46)
	for a in tall:
		var s: Sprite2D = a[0]
		if not is_instance_valid(s): continue
		var hid: bool = s.position.y > p.y and body.intersection(a[1]).get_area() > 500.0
		var to: float = .45 if hid else float(a[2])
		if s.modulate.a != to: s.modulate.a = move_toward(s.modulate.a, to, dt / 260.0)

# 짐승 그림 꼭대기까지의 높이(발밑 기준, 위가 음수)
func mon_top(m: Dictionary) -> float:
	var ms: Sprite2D = m.node.get_node("S")
	return ms.position.y + _tex_top(ms.texture) * ms.scale.y if ms.texture != null else -40.0
# 피해 숫자 자리: 체력 띠와 겹치지 않게. 키 큰 놈은 몸통에
func _hurt_px(m: Dictionary) -> Vector2:
	return _actor_px(m) + Vector2(0, maxf(-74.0, mon_top(m) - 24.0 - float(m.get("lift", 0.0))))

func _player_px() -> Vector2:
	return Vector2(lerp(pe.fx, float(pl.x), pe.t) * T + T / 2.0, lerp(pe.fy, float(pl.y), pe.t) * T + T)

# ───────── 직업·기술 ─────────
func join_job(job: String) -> void:
	if pl.job != "peasant": ui.log_msg("이미 %s의 길을 걷고 있어요." % G.JOBS[pl.job].name, Color("#aaaaaa")); return
	if int(pl.lv) < 5: ui.log_msg("5레벨이 되어야 입문할 수 있어요. (지금 %d레벨)" % int(pl.lv), Color("#ff9a7a")); return
	pl.job = job
	var en: Dictionary = G.JOB_GROW[job].get("enter", {})
	for k in en: pl[k] = int(pl[k]) + int(en[k])
	pl.hp = pl.maxHp; pl.mp = pl.maxMp; lvl_fx = now
	ui.banner("%s 입문" % G.JOBS[job].name)
	ui.log_msg("%s에 들었습니다. 이제 %s입니다!" % [G.JOBS[job].hall, G.JOBS[job].name], Color("#ffe066"))
	_learn_skills()
	ui.refresh_skill_btns(); ui.hud_key = ""
	save_game()

func _learn_skills() -> void:
	for k in G.SKILLS:
		var sk: Dictionary = G.SKILLS[k]
		if sk.job == pl.job and int(sk.lv) <= int(pl.lv) and not pl.skills.has(k):
			pl.skills.append(k)
			ui.log_msg("새 기술을 익혔습니다: %s" % sk.name, Color("#9fe0ff"))
	ui.refresh_skill_btns()

func skill_ready(k: String) -> float:
	# 0이면 바로 쓸 수 있음, 아니면 남은 비율 (0~1)
	var sk: Dictionary = G.SKILLS[k]
	var t: float = float(sk_cd.get(k, 0.0))
	if now >= t: return 0.0
	return (t - now) / float(sk.cd)

func use_skill(i: int) -> void:
	if i >= pl.skills.size(): return
	var k: String = pl.skills[i]; var sk: Dictionary = G.SKILLS[k]
	if pl.dead: ui.log_msg("혼령은 기술을 쓸 수 없어요.", Color("#aab4ff")); return
	if skill_ready(k) > 0 or now < act_cd: return
	if int(pl.mp) < int(sk.mp): ui.log_msg("마력이 모자라요.", Color("#7ab8ff")); return
	var used := false
	match str(sk.kind):
		"melee":
			var tgt = _mon_at(Vector2i(pl.x, pl.y) + DIRS[pl.dir])
			if tgt == null:
				for d in 4:
					var m = _mon_at(Vector2i(pl.x, pl.y) + DIRS[d])
					if m != null: pl.dir = d; tgt = m; break
			if tgt == null: ui.log_msg("앞에 적이 없어요.", Color("#aaaaaa")); return
			pe.swing = now; skill_fx.append({"kind": "slash", "t0": now, "p": _player_px() + Vector2(DIRS[pl.dir]) * 30 + Vector2(0, -24), "d": pl.dir})
			var r := atk_range()
			var dmg: int = int((r.x + randi() % (r.y - r.x + 1)) * float(sk.mul))
			if float(sk.mul) >= 3.0: skill_fx.append({"kind": "quake", "t0": now + 60, "p": _actor_px(tgt)})
			_skill_hit(tgt, dmg, randf() < 0.05 + float(sk.get("crit", 0.0)), sk)
			used = true
		"around":   # 둘레의 적 모두
			var hits := _foes_near(int(sk.rad), 99)
			if hits.is_empty(): ui.log_msg("둘레에 적이 없어요.", Color("#aaaaaa")); return
			pe.swing = now; skill_fx.append({"kind": "ring", "t0": now, "p": _player_px() + Vector2(0, -20), "r": T * (int(sk.rad) + .2), "sheet": "fx_" + str(sk.fx)})
			for m in hits: _skill_hit(m, _skill_dmg(sk), false, sk)
			used = true
		"area":   # 넓은 곳의 적 여럿에게 하나씩 날아감
			var hits := _foes_near(int(sk.range), int(sk.max))
			if hits.is_empty(): ui.log_msg("%d칸 안에 적이 없어요." % int(sk.range), Color("#aaaaaa")); return
			for j in hits.size():
				skill_fx.append({"kind": "bolt", "t0": now + j * 50, "a": _player_px() + Vector2(0, -26), "b": _actor_px(hits[j]) + Vector2(0, -20), "col": Color(sk.col), "blade": sk.has("mul")})
				_skill_hit(hits[j], _skill_dmg(sk), false, sk)
			used = true
		"strike":   # 하늘에서 내리꽂음 + 곁의 적
			var hits := _foes_near(int(sk.range), 1)
			if hits.is_empty(): ui.log_msg("%d칸 안에 적이 없어요." % int(sk.range), Color("#aaaaaa")); return
			var tgt: Dictionary = hits[0]; var dmg := _skill_dmg(sk); var near := []
			for m in mons:
				if m != tgt and m.dying < 0 and maxi(absi(m.x - tgt.x), absi(m.y - tgt.y)) <= 1 and (m.aggro or not peaceful(m)): near.append(m)
			skill_fx.append({"kind": "strike", "t0": now, "p": _actor_px(tgt), "col": Color(sk.col), "zig": k == "thunder"})
			_face(tgt); _skill_hit(tgt, dmg, false, sk)
			for m in near: _skill_hit(m, int(dmg * float(sk.splash)), false, sk)
			used = true
		"leap":   # 적 등 뒤로 숨어들어 찌름
			var hits := _foes_near(int(sk.range), 1)
			if hits.is_empty(): ui.log_msg("%d칸 안에 적이 없어요." % int(sk.range), Color("#aaaaaa")); return
			var tgt: Dictionary = hits[0]; var spot = null
			for q in [Vector2i(tgt.x, tgt.y) - DIRS[tgt.dir]] + DIRS.map(func(v): return Vector2i(tgt.x, tgt.y) + v):
				if q == Vector2i(pl.x, pl.y) or (not blocked(q.x, q.y, null) and is_exit(q.x, q.y).is_empty() and _see(q.x, q.y)): spot = q; break
			if spot == null: ui.log_msg("숨어들 자리가 없어요.", Color("#aaaaaa")); return
			skill_fx.append({"kind": "puff", "t0": now, "p": _player_px() + Vector2(0, -24)})
			pl.x = spot.x; pl.y = spot.y; pe.fx = float(spot.x); pe.fy = float(spot.y); pe.t = 1.0
			skill_fx.append({"kind": "puff", "t0": now + 60, "p": _player_px() + Vector2(0, -24)})
			_face(tgt); pe.swing = now; skill_fx.append({"kind": "slash", "t0": now + 80, "p": _player_px() + Vector2(DIRS[pl.dir]) * 30 + Vector2(0, -24), "d": pl.dir})
			_skill_hit(tgt, _skill_dmg(sk), randf() < 0.05 + float(sk.crit), sk)
			used = true
		"ward":
			buffs["def"] = {"amt": float(sk.amt), "until": now + float(sk.dur)}; ward_col = Color(sk.col)
			ui.log_msg("%s! %d초 동안 받는 피해가 줄어듭니다." % [sk.name, int(float(sk.dur) / 1000)], Color(sk.col))
			skill_fx.append({"kind": "heal", "t0": now, "col": Color(sk.col)})
			used = true
		"ranged":
			var tgt = _ranged_target(int(sk.range))
			if tgt == null: ui.log_msg("%d칸 안에 겨눌 적이 없어요." % int(sk.range), Color("#aaaaaa")); return
			var dmg: int
			if sk.has("mul"):
				var r := atk_range(); dmg = int((r.x + randi() % (r.y - r.x + 1)) * float(sk.mul))
			else:
				dmg = int(float(sk.base) + float(pl.int) * float(sk.int) + int(pl.lv) / 2 + randi() % 4)
			skill_fx.append({"kind": "bolt", "t0": now, "a": _player_px() + Vector2(0, -26), "b": _actor_px(tgt) + Vector2(0, -20), "col": Color(sk.col), "blade": sk.has("mul"), "orb": k == "spirit"})
			_skill_hit(tgt, dmg, false, sk)
			used = true
		"heal":
			if pl.hp >= pl.maxHp: ui.log_msg("체력이 이미 가득해요.", Color("#aaaaaa")); return
			var h: int = int(float(sk.base) + float(pl.int) * float(sk.int))
			pl.hp = mini(pl.maxHp, int(pl.hp) + h)
			add_float_px(_player_px() + Vector2(0, -56), "+%d" % h, Color("#7dff8a"), 18)
			if sk.has("regen"): lotus_n = int(sk.regen); lotus_t = now + 1000; lotus_amt = maxi(3, int(pl.maxHp) / 40); poison_until = -1.0
			skill_fx.append({"kind": "heal", "t0": now, "col": Color(str(sk.get("col", "#ffffff")))})
			used = true
		"buff":
			atk_buff_until = now + float(sk.dur); atk_buff = float(sk.atk)
			ui.log_msg("기합! %d초 동안 공격력이 오릅니다." % int(float(sk.dur) / 1000), Color("#ffb070"))
			skill_fx.append({"kind": "heal", "t0": now, "col": Color("#ff9a40")})
			used = true
	if used:
		if has_snd(SK_SND.get(k, "-")): snd(SK_SND[k], "", .04); _sk_quiet = now + 450.0
		if str(sk.kind) != "melee": pe.cast = now
		pl.mp = int(pl.mp) - int(sk.mp)
		sk_cd[k] = now + float(sk.cd)
		act_cd = now + 300

func _skill_dmg(sk: Dictionary) -> int:
	if sk.has("mul"):
		var r := atk_range(); return int((r.x + randi() % (r.y - r.x + 1)) * float(sk.mul))
	return int(float(sk.base) + float(pl.int) * float(sk.int) + int(pl.lv) / 2 + randi() % 6)

func _face(m: Dictionary) -> void:
	var dx: int = m.x - int(pl.x); var dy: int = m.y - int(pl.y)
	pl.dir = (2 if dx > 0 else 1) if absi(dx) > absi(dy) else (0 if dy >= 0 else 3)

# 나와 싸우는 중이 아닌 놈(굴 안에서도 떼로 몰려오지 않게). 넓은 기술은 이런 놈을 함부로 건드리지 않음(주위가 모두 순하면 가장 가까운 놈부터)
func peaceful(m: Dictionary) -> bool: return not m.aggro

func _foes_near(rng: int, most: int) -> Array:
	var a := []
	for m in mons:
		var d: int = maxi(absi(m.x - int(pl.x)), absi(m.y - int(pl.y)))
		if m.dying >= 0 or d > rng or (d > 1 and not _see(m.x, m.y)): continue
		a.append([(100 if peaceful(m) else 0) + d, m])
	a.sort_custom(func(p, q): return p[0] < q[0])
	if a.is_empty(): return []
	var out := [a[0][1]]
	for j in range(1, a.size()):
		if out.size() >= most: break
		if a[j][0] < 100 or a[j][0] <= 101: out.append(a[j][1])   # 순한 짐승은 바로 곁에 있을 때만 휩쓸림
	return out

func _see(x: int, y: int) -> bool:   # 담 너머는 안 맞음
	var a := Vector2(int(pl.x), int(pl.y)); var b := Vector2(x, y); var n := int(maxf(absf(b.x - a.x), absf(b.y - a.y)))
	for j in range(1, n):
		var q := a.lerp(b, float(j) / n).round()
		if solid(int(q.x), int(q.y)): return false
	return true

func _dot_tick() -> void:   # 독칼·연화의 1초마다
	for m in mons:
		if int(m.get("dot_n", 0)) <= 0 or m.dying >= 0 or now < float(m.dot_t): continue
		m.dot_n -= 1; m.dot_t = now + 1000; m.hp -= int(m.dot_d); m.hpshow = now
		add_float_px(_hurt_px(m), str(int(m.dot_d)), Color("#9aff7a"), 16)
		if m.hp <= 0: kill_mon(m); return
	if lotus_n > 0 and now >= lotus_t:
		lotus_n -= 1; lotus_t = now + 1000
		if not pl.dead and pl.hp < pl.maxHp: pl.hp = mini(pl.maxHp, int(pl.hp) + lotus_amt); add_float_px(_player_px() + Vector2(0, -56), "+%d" % lotus_amt, Color("#7dff8a"), 15)

func _skill_hit(m: Dictionary, dmg: int, crit: bool, sk := {}) -> void:
	if sk.has("stun"): var st: float = float(sk.stun) * (.5 if m.def.get("boss", false) else 1.0); m.stun = now + st; m.atk_t = maxf(m.atk_t, now + st + 200); m.wind = -1.0
	if sk.has("dot"): m.dot_n = int(sk.ticks); m.dot_t = now + 1000; m.dot_d = maxi(1, int(dmg * float(sk.dot) / float(sk.mul) * gap_deal(m)))
	dmg = maxi(1, int(dmg * gap_deal(m) * (1.6 if crit else 1.0)))
	m.aggro = true; m.hpshow = now; m.flash = now; m.mine = true
	if m.atk_t < now + 400: m.atk_t = now + 400
	m.hp -= dmg
	if crit: snd("h_crit")
	elif randf() < .4: cry(m)
	add_float_px(_hurt_px(m), str(dmg), Color("#ffd23f") if crit else Color("#ffe6a0"), 22 if crit else 19)
	if m.hp <= 0: kill_mon(m)

func _clear_line(x0: int, y0: int, x1: int, y1: int) -> bool:
	var d := Vector2i(signi(x1 - x0), signi(y1 - y0)); var p := Vector2i(x0, y0) + d
	while p != Vector2i(x1, y1):
		if solid(p.x, p.y): return false
		p += d
	return true

func _ranged_target(rng: int):
	# 바라보는 쪽 일직선 → 없으면 다른 세 방향에서 가장 가까운 적 쪽으로 돌아섬
	var order := [pl.dir]
	for d in 4: if d != pl.dir: order.append(d)
	var best = null; var best_d := 99; var best_dir: int = int(pl.dir)
	for d in order:
		for s in range(1, rng + 1):
			var p: Vector2i = Vector2i(pl.x, pl.y) + DIRS[d] * s
			if solid(p.x, p.y): break
			var m = _mon_at(p)
			if m != null:
				if s < best_d or d == pl.dir and best == null: best = m; best_d = s; best_dir = d
				break
		if best != null and d == pl.dir: break
	if best != null: pl.dir = best_dir
	return best

# ───────── 퀘스트 (촌장의 초보 의뢰, 순서대로) ─────────
func cur_quest() -> Dictionary:
	var i: int = int(pl.get("qi", 0))
	if i >= G.QUESTS.size(): return {}
	return G.QUESTS[i]

func quest_progress() -> int:
	var q := cur_quest()
	if q.is_empty(): return 0
	if q.kind == "collect": return mini(int(q.n), item_count(q.target))
	if q.kind == "talk": return int(q.n) if pl.get("qon", false) else 0
	return mini(int(q.n), int(pl.get("qcnt", 0)))

func quest_state() -> String:
	# none(없음) / locked(조건 미달) / offer(받을 수 있음) / active(진행 중) / ready(보고 가능)
	var q := cur_quest()
	if q.is_empty(): return "none"
	if not pl.get("qon", false):
		if q.get("need_job", false) and pl.job == "peasant": return "locked"
		return "offer"
	return "ready" if quest_progress() >= int(q.n) else "active"

func quest_accept() -> void:
	var q := cur_quest(); var pre: int = int((pl.get("pre", {}) as Dictionary).get(q.id, 0)) if q.kind == "kill" else 0
	pl.qon = true; pl.qcnt = pre; pl.qf = []; snd("q_take", "quest")
	ui.log_msg("의뢰를 맡았습니다: %s" % q.title, Color("#9fe0ff"))
	if pre > 0:
		pl.pre.erase(q.id); ui.log_msg("오가며 이미 잡은 %d마리도 쳐 주었습니다.%s" % [pre, " 다시 말을 걸어 보세요!" if pre >= int(q.n) else ""], Color("#ffe066"))
	ui.hud_key = ""; _spawn_pets()

# 지금 말을 걸어야 할 사람 [id, 서 있는 자리] (없으면 빈 배열)
func quest_who(st := "") -> Array:
	var q := cur_quest()
	if st == "": st = quest_state()
	if st == "ready" and q.has("to"): return [q.to, q.get("to_at")]
	if st in ["offer", "ready"] or (st == "active"): return [q.giver, q.get("at")]
	return []

func quest_is(n: Dictionary) -> bool:
	var w := quest_who()
	if w.is_empty() or String(n.id) != String(w[0]): return false
	return w[1] == null or OWNERS.has(String(n.id)) or n.home == Vector2i(int(w[1][0]), int(w[1][1]))

func npc_spot(id: String, at) -> Array:   # 사람이 있는 곳 [맵, 칸]
	for mid in [HOME] + maps.keys():
		for n in maps[mid].npcs:
			if n[0] != id or (at != null and not maps[mid].get("interior", false) and (int(n[1]) != int(at[0]) or int(n[2]) != int(at[1]))): continue
			return [mid, Vector2i(int(n[1]), int(n[2]))]
	return []

func quest_place(id: String, at) -> String:
	var sp := npc_spot(id, at)
	var nm: String = G.NPCS[id].name
	if sp.is_empty(): return nm
	if not maps[sp[0]].get("interior", false) and sp[0] != HOME: return "%s %s" % [maps[sp[0]].name, nm] if not nm.begins_with(String(maps[sp[0]].name).left(2)) else nm
	if maps[sp[0]].get("interior", false) and nm.begins_with(String(maps[sp[0]].name)): return nm
	if maps[sp[0]].get("interior", false) and not String(maps[sp[0]].name).begins_with(nm): return "%s의 %s" % [maps[sp[0]].name, nm]
	for z in maps[sp[0]].zones: if sp[1].y >= z.y0 and sp[1].y <= z.y1 and z.name != maps[HOME].name: return "%s 앞 %s" % [z.name, nm] if z.name == "사비궁" else "%s %s" % [z.name, nm]
	return nm

# 작은 지도에 찍을 의뢰 자리: 이 맵 안이면 그 칸, 아니면 그쪽으로 가는 출구 칸
var _qs_key := ""; var _qs_val = null
func quest_spot():
	var st := quest_state(); var q := cur_quest()
	var key := "%s/%s/%d/%s/%d" % [map.id, st, int(pl.qi), pl.dead, (pl.get("qf", []) as Array).size()]
	if key == _qs_key: return _qs_val
	_qs_key = key; _qs_val = null
	var goal := []
	if pl.dead:
		goal = npc_spot("shrine", null); var g2 := npc_spot("y_shrine" if map.id in ["unbong", "mine_1", "mine_2", "mine_3"] else "u_shrine", null)
		if _route(map.id, g2[0]).size() < _route(map.id, goal[0]).size(): goal = g2
	elif st in ["offer", "ready"]:
		var w := quest_who(st); goal = npc_spot(w[0], w[1])
	elif st == "active" and q.kind in ["kill", "collect"]:
		var best := 1e9
		for mid in maps:
			for sp in maps[mid].spawns:
				var d: Dictionary = G.MONSTERS[sp.mon]; var ok: bool = q.kind == "kill" and sp.mon == q.target
				if q.kind == "collect": for dr in d.get("drops", []): ok = ok or (dr[0] if dr is Array else String(dr)) == q.target
				var hop := 0 if mid == map.id else _route(map.id, mid).size()
				if ok and hop < best: best = hop; goal = [mid, Vector2i(int(sp.x) + int(sp.w) / 2, int(sp.y) + int(sp.h) / 2)]
	elif st == "active" and q.kind == "find":
		for i in q.spots.size():
			if not (pl.get("qf", []) as Array).any(func(v): return int(v) == i): goal = [q.spots[i][0], Vector2i(int(q.spots[i][1]), int(q.spots[i][2]))]; break
	elif st == "active" and q.kind == "talk": goal = npc_spot(q.to, q.get("to_at"))
	if goal.is_empty(): return null
	if goal[0] == map.id: _qs_val = goal[1]
	else:
		var rt := _route(map.id, goal[0])
		if rt.size() > 0: _qs_val = rt[0]
	return _qs_val

func _route(from: String, to: String) -> Array:   # 맵 사이 길찾기 → 지나갈 출구 칸들
	var q := [from]; var prev := {from: null}
	while q.size() > 0:
		var m: String = q.pop_front()
		if m == to: break
		for e in maps[m].exits:
			if maps.has(e[2]) and not prev.has(e[2]): prev[e[2]] = [m, Vector2i(int(e[0]), int(e[1]))]; q.append(e[2])
	var out := []; var c := to
	while prev.get(c) != null: out.push_front(prev[c][1]); c = prev[c][0]
	return out

func quest_complete() -> void:
	var q := cur_quest()
	if q.kind == "collect":
		var need: int = int(q.n)
		for i in range(pl.inv.size() - 1, -1, -1):
			if need <= 0: break
			if pl.inv[i].id == q.target:
				var take: int = mini(need, int(pl.inv[i].n)); need -= take; remove_at(i, take)
	var r: Dictionary = q.reward
	snd("q_done", "quest")
	pl.money += int(r.get("money", 0))
	for it in r.get("items", []): give(it[0], int(it[1]))
	ui.quest_done(q)
	ui.log_msg("의뢰 완료: %s — 엽전 %d전, 경험치 %d" % [q.title, int(r.get("money", 0)), int(r.get("exp", 0))], Color("#ffe066"))
	for it in r.get("items", []): ui.log_msg("받은 물건: %s ×%d" % [G.ITEMS[it[0]].name, int(it[1])], Color("#c8f0a0"))
	if not pl.has("qd"): pl["qd"] = []
	pl.qd.append(q.id); var ch0: int = int(q.get("ch", 0))
	while int(pl.qi) < G.QUESTS.size() and (pl.qd as Array).has(G.QUESTS[int(pl.qi)].id): pl.qi = int(pl.qi) + 1
	var nq := cur_quest()
	var sc: bool = bot == null and q.id in ["home", "feast"]
	if sc: _story_objs(); get_tree().create_timer(1.6).timeout.connect(func(): await scene.play(q.id); if not nq.is_empty() and int(nq.get("ch", 0)) != ch0: ui.chapter(nq))
	elif not nq.is_empty() and int(nq.get("ch", 0)) != ch0: get_tree().create_timer(2.6).timeout.connect(func(): ui.chapter(nq))
	pl.qon = false; pl.qcnt = 0; pl.qf = []; _qs_key = ""
	gain_exp(int(r.get("exp", 0)))
	ui.hud_key = ""
	save_game()

# ───────── 방(榜): 나졸이 붙이는 일거리. 셋 가운데 하나를 골라 하고 또 할 수 있음 ─────────
func board_offers() -> Array:
	if not (pl.get("offers", []) as Array).is_empty(): return pl.offers
	var pool := {}; var boss_offer := {}
	for mid in G.MAPS:
		for sp in maps[mid].spawns:
			var d: Dictionary = G.MONSTERS[sp.mon]; var gap: int = int(d.lv) - int(pl.lv)
			if d.get("boss", false) or gap > 1 or gap < -4: continue
			pool[sp.mon] = [gap, mid]
	if cur_quest().is_empty():   # 이야기를 다 마친 뒤: 두목과 다시 겨루는 일거리가 먼저 하나
		var bs := []
		for mid in maps:
			for sp in maps[mid].get("spawns", []): if G.MONSTERS[sp.mon].get("boss", false) and int(G.MONSTERS[sp.mon].lv) >= 16 and sp.mon != pl.get("lastb", ""): bs.append(sp.mon)
		if not bs.is_empty():
			var bk: String = bs[randi() % bs.size()]; var bd: Dictionary = G.MONSTERS[bk]; boss_offer = {"t": bk, "n": 1, "c": 0, "money": int(bd.lv) * int(bd.lv) * 16, "exp": int(bd.exp), "item": ["hwanhondan", 1]}
	if pool.is_empty(): for k in ["dokkaebibul", "haejeok", "haejeok_bow"]: pool[k] = [-5, ""]
	var ks: Array = pool.keys(); ks.shuffle(); var out := []
	if not boss_offer.is_empty(): out.append(boss_offer)
	for k in ks.slice(0, 3 - out.size()):
		var d: Dictionary = G.MONSTERS[k]; var n: int = 8 + randi() % 3 * 2; var L: int = mini(int(d.lv), int(pl.lv))
		out.append({"t": k, "n": n, "c": 0, "money": int(n * (12 + L * L * 1.1)), "exp": int(d.exp) * n / 2 + int(exp_need(L) * .05), "item": ["jumeokbap" if L < 8 else ("boritteok" if L < 18 else "insam"), 3]})
	pl["offers"] = out; return out

func side_take(o: Dictionary) -> void:
	pl["side"] = o.duplicate(); pl["offers"] = []; snd("q_take", "quest"); ui.hud_key = ""
	ui.log_msg("방의 일거리를 맡았습니다: %s %d마리" % [G.MONSTERS[o.t].name, int(o.n)], Color("#ffd9a0")); save_game()

func side_ready() -> bool:
	var o: Dictionary = pl.get("side", {}); return not o.is_empty() and int(o.c) >= int(o.n)

func side_done() -> void:
	var o: Dictionary = pl.side; pl["side"] = {}; pl["lastb"] = o.t if G.MONSTERS[o.t].get("boss", false) else pl.get("lastb", ""); pl["sn"] = int(pl.get("sn", 0)) + 1
	pl.money += int(o.money); give(o.item[0], int(o.item[1])); snd("q_done", "quest"); ui.big("일거리 완료", "%s %d마리 · 엽전 %d전" % [G.MONSTERS[o.t].name, int(o.n), int(o.money)], Color("#ffd9a0"))
	ui.log_msg("일삯 엽전 %d전, 경험치 %d, %s ×%d" % [int(o.money), int(o.exp), G.ITEMS[o.item[0]].name, int(o.item[1])], Color("#ffe066")); gain_exp(int(o.exp)); ui.hud_key = ""; save_game()

func side_kill(mid: String) -> void:
	var o: Dictionary = pl.get("side", {})
	if o.is_empty() or o.t != mid or int(o.c) >= int(o.n): return
	o.c = int(o.c) + 1; ui.hud_key = ""
	if int(o.c) == int(o.n): ui.log_msg("일거리를 마쳤습니다! 방 붙이는 나졸에게 일삯을 받으세요.", Color("#ffe066"))

func quest_on_kill(mid: String) -> void:
	side_kill(mid)
	var q := cur_quest()
	# 다음에 나올 사냥 의뢰의 짐승을 오가며 미리 잡았으면 기억해 뒀다가 쳐 줌(같은 굴을 또 다녀오지 않게)
	for i in range(int(pl.get("qi", 0)) + (1 if pl.get("qon", false) else 0), mini(int(pl.get("qi", 0)) + 4, G.QUESTS.size())):
		var f: Dictionary = G.QUESTS[i]
		if f.kind == "kill" and int(f.n) > 1 and f.target == mid:
			if not pl.has("pre"): pl["pre"] = {}
			pl.pre[f.id] = mini(int(f.n), int(pl.pre.get(f.id, 0)) + 1)
	if q.is_empty() or not pl.get("qon", false) or q.kind != "kill" or q.target != mid: return
	pl.qcnt = int(pl.get("qcnt", 0)) + 1
	if int(pl.qcnt) <= int(q.n):
		ui.log_msg("%s %d/%d" % [q.title, int(pl.qcnt), int(q.n)], Color("#9fe0ff"))
		if int(pl.qcnt) == int(q.n): ui.log_msg("다 잡았습니다! %s에게 돌아가 알려 주세요." % G.NPCS[q.giver].name, Color("#ffe066"))
	ui.hud_key = ""

func quest_hint() -> String:
	var q := cur_quest()
	match quest_state():
		"offer": return "할 일 · %s에게 말 걸기" % G.NPCS[q.giver].name
		"locked": return "할 일 · 5레벨에 사비성 수련처에서 직업 고르기" if int(pl.lv) >= 5 else "할 일 · 5레벨까지 사냥하기 (지금 %d레벨)" % int(pl.lv)
		"active": return "할 일 · %s %d/%d" % [q.title, quest_progress(), int(q.n)]
		"ready": return "할 일 · %s에게 가기" % G.NPCS[quest_who()[0]].name
		"none": return "할 일 · 방(榜)에서 두목과 다시 겨루기"
	return ""

# ───────── 창고 ─────────
func store_put(idx: int) -> void:
	if not pl.has("store"): pl.store = []
	var s: Dictionary = pl.inv[idx]
	if pl.store.size() >= 40 and not (is_stack(s.id) and pl.store.any(func(x): return x.id == s.id)):
		ui.log_msg("창고가 가득 찼어요.", Color("#ff9a7a")); return
	var done := false
	if is_stack(s.id):
		for x in pl.store:
			if x.id == s.id: x.n += int(s.n); done = true; break
	if not done: pl.store.append({"id": s.id, "n": int(s.n)})
	pl.inv.remove_at(idx)

func store_take(idx: int) -> void:
	var s: Dictionary = pl.store[idx]
	if not add_item(s.id, int(s.n)): ui.log_msg("가방이 가득 찼어요.", Color("#ff9a7a")); return
	pl.store.remove_at(idx)

# ───────── 가방·장비 ─────────
func is_stack(id: String) -> bool:
	return ["use", "etc"].has(str(G.ITEMS[id].type))

func add_item(id: String, n := 1) -> bool:
	if not pl.has("dexi"): pl.dexi = {}
	pl.dexi[id] = 1
	if is_stack(id):
		for s in pl.inv:
			if s.id == id: s.n += n; return true
		if pl.inv.size() >= bag_max(): return false
		pl.inv.append({"id": id, "n": n}); return true
	for i in n:
		if pl.inv.size() >= bag_max(): return false
		pl.inv.append({"id": id, "n": 1})
	return true

# ───────── 도감 ─────────
const DEX_FRIEND := 30
func dex_kill(m: Dictionary) -> void:
	if not pl.has("dexk"): pl.dexk = {}
	var c: int = int(pl.dexk.get(m.id, 0)) + 1; pl.dexk[m.id] = c
	if c == 1: ui.log_msg("도감에 새 그림이 생겼어요: %s" % m.def.name, Color("#ffc2dd"))
	var boss: bool = m.def.get("boss", false); var goal: int = 3 if boss else DEX_FRIEND
	if c == goal:
		var gift: int = int(m.def.lv) * (400 if boss else 60); pl.money += gift
		ui.log_msg("도감 완성: %s! 선물로 엽전 %d전" % [m.def.name, gift], Color("#ffc2dd")); snd("rare", "quest"); ui.hud_key = ""

# 꼭 받아야 하는 물건(의뢰 보상·선물): 가방이 차면 창고로 보냄. 예전엔 그냥 사라졌음
func give(id: String, n := 1) -> void:
	for i in (1 if is_stack(id) else n):
		var c: int = n if is_stack(id) else 1
		if add_item(id, c): continue
		if not pl.has("store"): pl.store = []
		var got := false
		if is_stack(id):
			for x in pl.store: if x.id == id: x.n += c; got = true; break
		if not got: pl.store.append({"id": id, "n": c})
		ui.log_msg("가방이 가득 차서 %s은(는) 창고에 맡겨 두었습니다." % G.ITEMS[id].name, Color("#ffd166"))

func bag_max() -> int: return int(pl.get("bag", 24))

func item_count(id: String) -> int:
	var c := 0
	for s in pl.inv: if s.id == id: c += int(s.n)
	return c

func remove_at(idx: int, n := 1) -> void:
	var s: Dictionary = pl.inv[idx]
	s.n -= n
	if s.n <= 0: pl.inv.remove_at(idx)

func use_item(idx: int) -> bool:
	if idx < 0 or idx >= pl.inv.size(): return false
	var id: String = pl.inv[idx].id; var it: Dictionary = G.ITEMS[id]
	if it.type != "use": return false
	if pl.dead and not it.has("revive"): ui.log_msg("혼령은 물건을 쓸 수 없어요.", Color("#aab4ff")); return false
	if it.has("revive"):
		if not pl.dead: ui.log_msg("혼령일 때만 쓸 수 있어요.", Color("#aaaaaa")); return false
		remove_at(idx); revive(); return true
	if id == "return_bell" or it.has("warp"):
		var w: String = String(it.get("warp", pl.get("town", HOME)))
		if w == "escape":
			var key: String = String(pl.map).get_slice("_", 0)
			if not maps.has(key + "_1") or String(pl.map) == key: ui.log_msg("굴 안에서만 쓸 수 있어요.", Color("#aaaaaa")); return false
			var up: Array = maps[key + "_1"].exits.filter(func(e): return not String(e[2]).begins_with(key + "_"))[0]
			remove_at(idx); ui.close_panels(); snd("charm"); ui.log_msg("부적이 타오르며 굴 밖으로 나갑니다…", Color("#ffd166"))
			fade_to(func(): enter_map(up[2], int(up[3]), int(up[4]), 0)); return true
		if not maps.has(w): ui.log_msg("아직 갈 수 없는 곳이에요.", Color("#aaaaaa")); return false
		remove_at(idx); ui.close_panels(); snd("bell" if id == "return_bell" else "charm"); ui.log_msg("%s의 힘으로 길을 떠납니다…" % it.name, Color("#ffd166"))
		var st: Dictionary = maps[w].start
		fade_to(func(): enter_map(w, int(st.x), int(st.y), int(st.dir))); return true
	if it.has("buff"):
		buffs[it.buff] = {"amt": float(it.amt), "until": now + float(it.dur) * 1000.0}
		remove_at(idx); snd("charm"); ui.log_msg("%s의 기운이 감돕니다. (%d분)" % [it.name, int(float(it.dur) / 60.0)], Color("#ffd166"))
		skill_fx.append({"kind": "heal", "t0": now, "col": Color("#ffd166")}); return true
	if it.has("throw"):
		var tgt = _ranged_target(int(it.range))
		if tgt == null: ui.log_msg("%d칸 안에 겨눌 적이 없어요." % int(it.range), Color("#aaaaaa")); return false
		remove_at(idx); ui.close_panels()
		skill_fx.append({"kind": "arrow", "t0": now, "a": _player_px() + Vector2(0, -30), "b": _actor_px(tgt) + Vector2(0, -24)})
		_skill_hit(tgt, int(it.throw[0]) + randi() % (int(it.throw[1]) - int(it.throw[0]) + 1), false); return true
	if it.has("bait"):
		remove_at(idx); var c := 0
		for m in mons:
			if m.dying < 0 and absi(m.x - int(pl.x)) + absi(m.y - int(pl.y)) <= 9: m.aggro = true; c += 1
		ui.log_msg("미끼 냄새에 짐승 %d마리가 몰려옵니다!" % c, Color("#ffb070")); return true
	if it.has("dye"):
		remove_at(idx); pl.tint = (int(pl.get("tint", 0)) + 1) % TINTS.size()
		ui.log_msg("옷 물을 들였습니다.", Color("#c8f0a0")); return true
	if it.has("bag"):
		if bag_max() >= 48: ui.log_msg("가방을 더 늘릴 수 없어요.", Color("#aaaaaa")); return false
		remove_at(idx); pl.bag = bag_max() + int(it.bag); ui.log_msg("가방이 %d칸이 되었습니다." % bag_max(), Color("#c8f0a0")); return true
	if it.has("money"):
		remove_at(idx); var got: int = int(it.money[0]) + randi() % (int(it.money[1]) - int(it.money[0]) + 1)
		pl.money += got; snd("sell", "coin"); ui.log_msg("%s에서 엽전 %d전이 나왔습니다." % [it.name, got], Color("#ffd166"))
		if id == "mud_bead" and randf() < .4: give("herb", 2); ui.log_msg("약초 2뿌리도 나왔어요.", Color("#c8f0a0"))
		return true
	if it.has("perm"):
		remove_at(idx); pl[it.perm] = int(pl[it.perm]) + int(it.amt)
		ui.log_msg("%s을(를) 먹으니 몸에 힘이 솟습니다! (최대치 +%d)" % [it.name, int(it.amt)], Color("#ffe066")); lvl_fx = now; return true
	if it.has("cure"):
		if now >= poison_until and not it.has("mana"): ui.log_msg("독에 걸리지 않았어요.", Color("#aaaaaa")); return false
		poison_until = -1.0
	var hp_full: bool = pl.hp >= pl.maxHp; var mp_full: bool = pl.mp >= pl.maxMp
	if (it.has("heal") and not it.has("mana") and hp_full) or (it.has("mana") and not it.has("heal") and mp_full and not it.has("cure")) or (it.has("pct") and hp_full and mp_full):
		ui.log_msg("이미 가득해요.", Color("#aaaaaa")); return false
	if it.has("heal"):
		var h: int = mini(int(pl.maxHp) - int(pl.hp), int(it.heal)); pl.hp = int(pl.hp) + h
		add_float_px(_player_px() + Vector2(0, -56), "+%d" % h, Color("#7dff8a"), 16)
	if it.has("mana"):
		var mm: int = mini(int(pl.maxMp) - int(pl.mp), int(it.mana)); pl.mp = int(pl.mp) + mm
		add_float_px(_player_px() + Vector2(0, -40), "+%d" % mm, Color("#7ab8ff"), 16)
	if it.has("pct"):
		pl.hp = mini(pl.maxHp, int(pl.hp) + int(pl.maxHp * float(it.pct))); pl.mp = mini(pl.maxMp, int(pl.mp) + int(pl.maxMp * float(it.pct)))
	remove_at(idx); snd("drink" if id in DRINK else "eat", "pickup")
	ui.log_msg("%s을(를) 먹었습니다." % it.name, Color("#c8f0a0"))
	return true

const TINTS := ["#ffffff", "#c8d8ff", "#ffd0c0", "#d0ffd0", "#f0d8ff"]

func quick_id(kind: String) -> String:
	# 단축칸에 놓은 물약 (안 정했으면 가진 것 중 첫 번째)
	var q: Dictionary = pl.get("quick", {})
	if q.get(kind, "") != "": return q[kind]
	var cands := ["herb", "jumeokbap", "pine_nut", "barley_pouch", "boritteok", "insam", "ginseng"] if kind == "hp" else ["rice_cake", "makgeolli", "toad_ooze", "dongdongju"]
	for id in cands:
		if item_count(id) > 0: return id
	return cands[0]

func set_quick(kind: String, id: String) -> void:
	if not pl.has("quick"): pl.quick = {}
	pl.quick[kind] = id
	ui.log_msg("%s을(를) %s 단축칸에 놓았어요." % [G.ITEMS[id].name, "체력" if kind == "hp" else "마력"], Color("#c8f0a0"))

func quick_use(kind: String) -> void:
	if now < pot_cd: return
	pot_cd = now + 500
	var id := quick_id(kind)
	for i in pl.inv.size():
		if pl.inv[i].id == id: use_item(i); ui.hud_key = ""; return
	ui.log_msg("%s이(가) 없어요. 주막에서 사 두세요." % G.ITEMS[id].name, Color("#ff9a7a"))

func quick_heal() -> void:
	quick_use("hp")

func heal_count() -> int:
	return item_count("herb") + item_count("jumeokbap") + item_count("pine_nut")

func equip(idx: int) -> void:
	var id: String = pl.inv[idx].id; var it: Dictionary = G.ITEMS[id]
	var slot: String = it.type
	if not pl.eq.has(slot): return
	if int(it.get("lv", 0)) > int(pl.lv): ui.log_msg("%d레벨부터 쓸 수 있어요." % int(it.lv), Color("#ff9a7a")); return
	pl.inv.remove_at(idx)
	var old = pl.eq[slot]
	pl.eq[slot] = id
	if old != null: pl.inv.append({"id": old, "n": 1})
	sfx("equip"); ui.log_msg("%s을(를) 갖췄습니다." % it.name, Color("#c8f0a0"))

func unequip(slot: String) -> void:
	var k = pl.eq.get(slot)
	if k == null: return
	if pl.inv.size() >= bag_max(): ui.log_msg("가방이 가득 찼어요.", Color("#ff9a7a")); return
	pl.eq[slot] = null; pl.inv.append({"id": k, "n": 1})
	ui.log_msg("%s을(를) 벗었습니다." % G.ITEMS[k].name, Color("#cccccc"))

func buy(id: String) -> void:
	var it: Dictionary = G.ITEMS[id]; var price: int = int(it.price)
	if pl.money < price: ui.log_msg("엽전이 모자라요.", Color("#ff9a7a")); return
	if not add_item(id, 1): ui.log_msg("가방이 가득 찼어요.", Color("#ff9a7a")); return
	pl.money -= price; sfx("buy")
	ui.log_msg("%s을(를) %d전에 샀습니다." % [it.name, price], Color("#ffd166"))

func sell_price(id: String) -> int:
	var it: Dictionary = G.ITEMS[id]
	return int(it.get("sell", int(it.get("price", 0)) / 3))

func sell(idx: int, all := false) -> void:
	var s: Dictionary = pl.inv[idx]; var it: Dictionary = G.ITEMS[s.id]
	var n: int = int(s.n) if all else 1
	var gain: int = sell_price(s.id) * n
	remove_at(idx, n); pl.money += gain; snd("sell", "coin")
	ui.log_msg("%s %d개를 %d전에 팔았습니다." % [it.name, n, gain], Color("#ffd166"))

func drop_item(idx: int) -> void:
	var s: Dictionary = pl.inv[idx]
	drops.append({"x": pl.x, "y": pl.y, "id": s.id, "n": int(s.n)})
	ui.log_msg("%s을(를) 내려놓았습니다." % G.ITEMS[s.id].name, Color("#cccccc"))
	pl.inv.remove_at(idx)

func talk(n: Dictionary) -> void:
	n.dir = [3, 2, 1, 0][pl.dir]
	if n.has("mate"): mate_talk(n); return
	n.talking = now + 8000; n.say_t = -1.0
	if n.id in ["shrine", "u_shrine", "y_shrine"] and pl.dead: revive()
	ui.open_dialog(n)

var _floats_at := []   # 방금 띄운 글자들 [자리, 시각]
func add_float_px(p: Vector2, s: String, c: Color, size := 16) -> void:
	# 연달아 뜨는 숫자가 겹치지 않게 오른쪽·왼쪽으로 번갈아 비켜 띄움
	_floats_at = _floats_at.filter(func(e): return now - float(e[1]) < 650.0)
	var near := 0
	for e: Array in _floats_at: if (e[0] as Vector2).distance_to(p) < 40.0: near += 1
	_floats_at.append([p, now]); p += [Vector2.ZERO, Vector2(34, 5), Vector2(-34, 5), Vector2(20, 26), Vector2(-20, 26)][near % 5]
	var l := Label.new(); l.text = s; l.add_theme_font_size_override("font_size", size)
	if s.strip_edges().trim_prefix("+").trim_prefix("-").trim_suffix("!").is_valid_int():   # 피해·회복 숫자는 도트 숫자 글꼴
		l.add_theme_font_override("font", ui.num_font); l.add_theme_font_size_override("font_size", 22 if size >= 16 else 11)
	l.add_theme_color_override("font_color", c); l.add_theme_color_override("font_outline_color", Color.BLACK); l.add_theme_constant_override("outline_size", 5)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; l.size = Vector2(200, 30); l.position = p - Vector2(100, 15); l.z_index = 30
	l.scale = Vector2(.6, .6); l.pivot_offset = Vector2(100, 15)
	add_child(l)
	var tw := create_tween(); tw.set_parallel(true)
	tw.tween_property(l, "scale", Vector2.ONE, .12)
	tw.tween_property(l, "position:y", l.position.y - 34, .9).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.tween_property(l, "modulate:a", 0.0, .35).set_delay(.6)
	tw.chain().tween_callback(l.queue_free)

func add_float(x: int, y: int, s: String, c: Color) -> void:
	var l := Label.new(); l.text = s; l.add_theme_font_size_override("font_size", 14)
	l.add_theme_color_override("font_color", c); l.add_theme_color_override("font_outline_color", Color.BLACK); l.add_theme_constant_override("outline_size", 4)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; l.size = Vector2(200, 20); l.position = Vector2(x * T + T / 2.0 - 100, y * T - 40); l.z_index = 30
	add_child(l)
	var tw := create_tween(); tw.set_parallel(true)
	tw.tween_property(l, "position:y", l.position.y - 30, 1.2); tw.tween_property(l, "modulate:a", 0.0, 1.2)
	tw.chain().tween_callback(l.queue_free)

# ───────── 매 프레임 ─────────
func _process(delta: float) -> void:
	if _upd_dl != null and _upd_dl.get_body_size() > 0:
		var pr := float(_upd_dl.get_downloaded_bytes()) / _upd_dl.get_body_size()
		ui.set_update_state("새 버전 받는 중… %d%%" % int(pr * 100), pr, true)
	if ui.menu_is_open(): return   # 전체 메뉴를 보는 동안 게임 멈춤
	var dt: float = min(50.0, delta * 1000.0); now += dt
	if map.is_empty(): return
	if amb: amb.queue_redraw()
	if state == "play":
		if pe.t < 1.0:
			pe.t = min(1.0, pe.t + dt / step_ms())
			if pe.t >= 1.0: arrive()
		if not scene.on: _poll_pad()
		_gate_tick(dt)
		if pe.t >= 1.0 and input_dir >= 0 and not fading and not scene.on and not ui.panel_open(): try_step(input_dir)
		if input_act and not scene.on and not ui.panel_open(): do_action()
		if not scene.on: _update_regen(dt)
		_see_through(dt)
		for i in range(respawns.size() - 1, -1, -1):
			if now >= respawns[i].t: _spawn_mon(respawns[i].sp); respawns.remove_at(i)
		var target := Vector2(lerp(pe.fx, float(pl.x), pe.t) * T + T / 2.0, lerp(pe.fy, float(pl.y), pe.t) * T + T / 2.0)
		if scene.on and scene.focus != null: cam.position = _clamp_cam(scene.focus)
		else: cam.position = _clamp_cam(cam.position.lerp(target, min(1.0, dt / 90.0)))
		cam.offset = Vector2(randf_range(-1, 1), randf_range(-1, 1)) * shake_amp * (shake_until - now) / 200.0 if now < shake_until else Vector2.ZERO
		ui.update_hud()
	elif state == "title":
		title_pan += dt * 0.012
		var c := Vector2(map.w * T / 2.0 + sin(title_pan / 40.0) * 180, map.h * T / 2.0 + cos(title_pan / 55.0) * 240)
		cam.position = _clamp_cam(c)
	_update_mons(dt); _update_npcs(dt); _update_mates(); _update_pets(dt); _update_chat(dt); _update_atmos(dt); _idle_snd()
	_update_chunks()
	_sync_nodes()
	ground_fx.queue_redraw(); fx.queue_redraw()

func _update_regen(dt: float) -> void:
	if now < poison_until and not pl.dead:
		poison_t += dt
		if poison_t > 2000:
			poison_t = 0; var pd: int = maxi(1, int(pl.maxHp * 0.03)); pl.hp = maxi(1, int(pl.hp) - pd)
			add_float_px(_player_px() + Vector2(0, -56), str(pd), Color("#8aff6a"), 15)
	regen_t += dt
	if regen_t < 2000: return
	regen_t = 0
	if pl.dead: return
	var fighting := false
	for m in mons: if m.aggro: fighting = true
	var k: float = 0.5 if fighting else 1.0
	pl.hp = mini(pl.maxHp, int(pl.hp) + maxi(1, int(pl.maxHp * 0.03 * k)))
	pl.mp = mini(pl.maxMp, int(pl.mp) + maxi(1, int(pl.maxMp * 0.04 * k * (1.0 + buff("mpr")))))

func _clamp_cam(c: Vector2) -> Vector2:
	var half := view_size() / 2
	var mw: float = map.w * T; var mh: float = map.h * T
	c.x = mw / 2 if mw < half.x * 2 else clamp(c.x, half.x, mw - half.x)
	c.y = mh / 2 if mh < half.y * 2 else clamp(c.y, half.y, mh - half.y)
	return c

func _sync_nodes() -> void:
	# 플레이어
	if state == "play":
		var walking: bool = pe.t < 1.0 or input_dir >= 0
		var fr: int = [1, 0, 2, 0][int(now / (step_ms() * 0.62)) % 4] if walking else 0
		player_node.position = Vector2(lerp(pe.fx, float(pl.x), pe.t) * T, lerp(pe.fy, float(pl.y), pe.t) * T + T - 0.5)
		var sw_t: float = now - pe.swing
		var ct: float = now - float(pe.get("cast", -9999.0))
		var act := act_frames(player_key()); var wtx := walk_tex(pe, player_key(), int(pl.dir), player_node.position)
		if not act.is_empty() and sw_t >= 0 and sw_t < 320:
			set_actor_frame(player_node, act[pl.dir][mini(7, int(sw_t / 40.0))])   # 공격 8칸
		elif not act.is_empty() and ct >= 0 and ct < 400:
			set_actor_frame(player_node, act[pl.dir][8 + mini(7, int(ct / 50.0))])   # 기술 8칸
		elif sw_t >= 0 and sw_t < 260:
			# 때릴 때: 한 발 내딛는 그림 + 앞으로 살짝 쑥 (도트 그림체 유지)
			set_actor_frame(player_node, char_frames(player_key())[pl.dir][1])
			var lunge: float = sin(sw_t / 260.0 * PI) * 7.0
			var sp: Sprite2D = player_node.get_node("S")
			sp.position += (Vector2(DIRS[pl.dir]) * lunge).round()
		else:
			set_actor_frame(player_node, wtx)
		var bt: float = now - float(pe.get("bump", -9999.0))
		if bt < BUMP:   # 문에 부딪힘: 앞으로 툭 → 뒤로 살짝 밀림 → 제자리
			var bo: float = sin(bt / 90.0 * PI) * 5.0 if bt < 90.0 else -sin((bt - 90.0) / (BUMP - 90.0) * PI) * 4.0
			(player_node.get_node("S") as Sprite2D).position += (Vector2(DIRS[pl.dir]) * bo).round()
		var pm := Color(TINTS[int(pl.get("tint", 0)) % TINTS.size()])
		if now - hurt_t < 160: pm = Color(1.6, .55, .55, 1)
		player_node.modulate = pm
		if cut != null: _cut_apply()
		elif player_node.z_index != 0 or player_node.texture_filter != CanvasItem.TEXTURE_FILTER_PARENT_NODE: player_node.z_index = 0; player_node.texture_filter = CanvasItem.TEXTURE_FILTER_PARENT_NODE
		player_node.get_node("S").visible = not pl.dead; player_node.get_node("Sh").visible = not pl.dead
	var logr: Rect2 = ui.log_rect()
	for n in npcs:
		var px: float = lerp(n.fx, float(n.x), n.t) * T; var py: float = lerp(n.fy, float(n.y), n.t) * T
		n.node.position = Vector2(px, py + T - 1 - (absf(sin(now / 190.0 + float(n.ph))) * 6.0 if n.get("hop", false) else 0.0))
		var fr: int = [1, 0, 2, 0][int(now / 140) % 4] if n.t < 1.0 else 0
		var nb: float = abs(sin(n.t * PI * 2.0)) * 3.0 if n.t < 1.0 else 0.0   # 걸을 때 통통
		if n.has("mate"):
			var ma := act_frames(n.key); var ms: float = now - float(n.sw)
			if not ma.is_empty() and ms < 320.0: set_actor_frame(n.node, ma[n.dir][mini(7, int(ms / 40.0))])
			else: set_actor_frame(n.node, walk_tex(n, n.key, int(n.dir), n.node.position))
		elif not walk_frames(String(n.def.get("sprite", ""))).is_empty(): set_actor_frame(n.node, walk_tex(n, String(n.def.sprite), int(n.dir), n.node.position))
		else: set_actor_frame(n.node, n.frames[n.dir][fr], false, nb)
		var nl_: Label = n.node.get_node_or_null("L")   # 알림 글이 떠 있는 자리의 이름표는 잠깐 숨김
		if nl_: nl_.visible = not scene.on and not (ui.visible and logr.size.y > 0 and logr.intersects(Rect2(get_viewport().get_canvas_transform() * (n.node.position + Vector2(T / 2.0 - 34, nl_.position.y)), Vector2(68, 20) * cam.zoom)))
	for i in range(mons.size() - 1, -1, -1):
		var m: Dictionary = mons[i]
		if m.dying >= 0:
			var lay: Dictionary = MON_NEW.get(String(m.def.sprite), {})
			if not lay.is_empty():
				# 새 시트: 쓰러지는 두 칸(맞고 휘청 → 바닥에 누움) 뒤 잠깐 누워 있다가 서서히 사라짐
				var e: float = now - m.dying
				if e >= 1500.0: m.node.queue_free(); mons.remove_at(i); continue
				var d0: int = 1 + int(lay.walk) + int(lay.atk)
				set_actor_frame(m.node, m.frames[m.dir][d0 + (0 if e < 180.0 else 1)])
				var tint := mon_tint(m)
				m.node.modulate = Color(tint.r, tint.g, tint.b, clampf((1500.0 - e) / 600.0, 0.0, 1.0))
				continue
			var k: float = (now - m.dying) / 450.0
			if k >= 1.0: m.node.queue_free(); mons.remove_at(i); continue
			m.node.modulate = Color(1.5, 1.5, 1.5, 1.0 - k)
			continue
		m.node.modulate = Color(1.7, .6, .6, 1) if now - m.flash < 140 else mon_tint(m)
		var px: float = lerp(m.fx, float(m.x), m.t) * T; var py: float = lerp(m.fy, float(m.y), m.t) * T
		m.node.position = Vector2(px, py + T - 1)
		# 주인공 바로 위 칸의 작은 짐승은 머리에 가려 안 보여서, 가려진 동안만 살짝 올려 그림
		var lf: float = clampf(24.0 - (-mon_top(m) - 26.0), 0.0, 24.0) if m.x == int(pl.x) and m.y == int(pl.y) - 1 and pe.t >= .6 else 0.0
		m["lift"] = move_toward(float(m.get("lift", 0.0)), lf, get_process_delta_time() * 110.0); m.node.position.y -= float(m.lift)
		var wd: float = float(m.get("wind", -1.0))
		if wd >= 0.0 and now - m.flash >= 140:
			var wk: float = clampf((now - wd) / 420.0, 0.0, 1.0)
			m.node.position -= Vector2(DIRS[m.dir]) * 7.0 * wk   # 뒤로 젖힘
			m.node.modulate = m.node.modulate.lerp(Color(1.6, .75, .55), wk * (.6 + .4 * sin(now / 40.0)))
		if map.get("fx", "") == "dark":   # 굴: 불빛 밖 몬스터는 안 보임
			var lr: float = (330.0 if buff("light") > 0 else 230.0) * .85
			m.node.modulate.a = clampf((lr - m.node.position.distance_to(_player_px())) / 50.0 + 1.0, 0.0, 1.0)
		var row: Array = m.frames[m.dir]
		var at: float = now - float(m.get("atk_anim", -99999.0))
		var nl: Dictionary = MON_NEW.get(String(m.def.sprite), {})
		if not nl.is_empty():
			# 새 시트: 공격 6칸(약 0.42초) / 걷기 4칸 / 서기
			if at < 420.0:
				set_actor_frame(m.node, row[1 + int(nl.walk) + mini(int(nl.atk) - 1, int(at / 70.0))]); continue
			if m.t < 1.0: set_actor_frame(m.node, row[1 + int(now / 110) % int(nl.walk)])
			else: set_actor_frame(m.node, row[0])
			continue
		if at < 320.0 and row.size() >= 6:
			# 사람형: 공격 두 칸 (치켜들기 → 내려치기 / 시위 당김 → 튕김)
			set_actor_frame(m.node, row[4] if at < 160.0 else row[5])
			continue
		if at < 260.0 and row.size() > 1:
			# 짐승: 걷기 한 칸으로 앞으로 덥석 달려드는 모션
			var lunge: float = sin(at / 260.0 * PI) * 10.0
			m.node.position += Vector2(DIRS[m.dir]) * lunge
			set_actor_frame(m.node, row[2])
			continue
		if row.size() == 1:
			# 그림이 방향마다 한 장 → 걸을 때 깡충깡충 흔들어 걷는 느낌
			var bob: float = abs(sin(m.t * PI * 2.0)) * 3.0 if m.t < 1.0 else 0.0
			set_actor_frame(m.node, row[0], false, bob)
		else:
			var cyc: Array = [1, 2, 3, 2] if row.size() >= 4 else [1, 0, 2, 0]   # 6칸 시트도 앞 4칸이 걷기
			var fr: int = cyc[int(now / 120) % 4] if m.t < 1.0 else 0
			set_actor_frame(m.node, row[fr])
	for a in anim_objs:
		a[0].texture = a[1][int(now / 200) % a[1].size()]

func _update_mons(dt: float) -> void:
	if scene.on: return   # 이야기 장면 동안 짐승은 멈춤
	_dot_tick()
	for m in mons:
		if m.dying >= 0: continue
		if now < float(m.get("stun", -1.0)) and m.t >= 1.0: continue
		if m.t < 1.0: m.t = min(1.0, m.t + dt / (270.0 if m.aggro else 340.0)); continue
		var dx: int = int(pl.x) - int(m.x); var dy: int = int(pl.y) - int(m.y)
		var dist: int = absi(dx) + absi(dy)
		if state == "play" and not pl.dead and hostile(m) and not m.aggro and dist <= 4:
			m.aggro = true; m.atk_t = now + 600; cry(m)
			if m.def.get("boss", false): snd("boss")
		if m.aggro:
			if state != "play" or pl.dead or dist > 12 or absi(m.x - m.home.x) + absi(m.y - m.home.y) > 16:
				m.aggro = false; continue
			var rng: int = int(m.def.get("range", 1))
			if dist == 1 or (rng > 1 and (dx == 0 or dy == 0) and dist <= rng and _clear_line(m.x, m.y, int(pl.x), int(pl.y))):
				m.dir = 0 if dy > 0 else (3 if dy < 0 else (2 if dx > 0 else 1))
				if now >= m.atk_t:
					m.wind = -1.0
					m.atk_t = now + (1300.0 - float(m.def.lv) * 15.0) * (1.3 if dist > 1 else 1.0)
					if dist > 1: skill_fx.append({"kind": "arrow", "t0": now, "a": _actor_px(m) + Vector2(0, -30), "b": _player_px() + Vector2(0, -30)})
					mon_attack(m)
				continue
			m.wind = -1.0   # 멀어지면 예고 취소 (피함)
			if now < m.next: continue
			m.next = now + 560 + randf() * 260   # 쫓을 때도 한 칸씩 틱으로
			# 플레이어 쪽으로 한 칸 (막히면 다른 축)
			var opts := []
			if absi(dx) >= absi(dy): opts = [Vector2i(signi(dx), 0), Vector2i(0, signi(dy))]
			else: opts = [Vector2i(0, signi(dy)), Vector2i(signi(dx), 0)]
			for o in opts:
				if o == Vector2i.ZERO: continue
				var nx: int = m.x + o.x; var ny: int = m.y + o.y
				if not blocked(nx, ny, m) and is_exit(nx, ny).size() == 0 and _mon_ground_ok(m.def, nx, ny):
					m.dir = 0 if o.y > 0 else (3 if o.y < 0 else (2 if o.x > 0 else 1))
					m.fx = float(m.x); m.fy = float(m.y); m.x = nx; m.y = ny; m.t = 0.0
					m.atk_t = max(m.atk_t, now + 650.0); break
			continue
		if now < m.next: continue
		m.next = now + 700 + randf() * 1800
		if randf() < .35: continue
		var d := randi() % 4
		var nx: int = m.x + DIRS[d].x; var ny: int = m.y + DIRS[d].y
		if abs(nx - m.home.x) > 6 or abs(ny - m.home.y) > 6: continue
		m.dir = d
		if is_exit(nx, ny).size() > 0: continue
		if not blocked(nx, ny, m) and _mon_ground_ok(m.def, nx, ny): m.fx = float(m.x); m.fy = float(m.y); m.x = nx; m.y = ny; m.t = 0.0

func _choke(x: int, y: int) -> bool:   # 양옆이 막힌 한 칸짜리 통로
	return not solid(x, y) and ((solid(x - 1, y) and solid(x + 1, y)) or (solid(x, y - 1) and solid(x, y + 1)))

func _narrow(x: int, y: int) -> bool:   # 성문·울타리 문처럼 한 칸뿐인 길목과 그 바로 앞뒤: 마을 사람이 서면 길이 막힘
	if _choke(x, y): return true
	for v: Vector2i in DIRS: if _choke(x + v.x, y + v.y): return true
	return false

func _update_npcs(dt: float) -> void:
	for n in npcs:
		if n.t < 1.0: n.t = min(1.0, n.t + dt / 420.0); continue
		var w: int = int(n.def.get("wander", 0))
		if w == 0 or now < n.next or n.talking > now: continue
		n.next = now + 1500 + randf() * 3500
		if randf() < .3: continue
		var d := randi() % 4
		var nx: int = n.x + DIRS[d].x; var ny: int = n.y + DIRS[d].y; n.dir = d
		if abs(nx - n.home.x) > w or abs(ny - n.home.y) > w: continue
		if is_exit(nx, ny).size() > 0 or solid(nx, ny) or _narrow(nx, ny) or (pl.x == nx and pl.y == ny): continue
		var busy := false
		for o in npcs:
			if o != n and o.x == nx and o.y == ny: busy = true
		for m in mons:
			if m.x == nx and m.y == ny: busy = true
		if busy: continue
		n.fx = float(n.x); n.fy = float(n.y); n.x = nx; n.y = ny; n.t = 0.0

# ───────── 같이 사냥하는 다른 수련자 ─────────
func _spawn_mates() -> void:
	var c: int = int(S.mates.maps.get(map.id, 0)); var N: Array = S.mates.names; var off := randi() % N.size()
	var packs: Array = map.spawns.filter(func(s): return not G.MONSTERS[s.mon].get("boss", false)); packs.shuffle()
	for i in mini(c, packs.size()):
		var d: Array = N[(off + i) % N.size()]; var sp: Dictionary = packs[i]; var at := Vector2i(-1, -1)
		for k in 40:
			var x := int(sp.x) + randi() % int(sp.w); var y := int(sp.y) + randi() % int(sp.h)
			if not blocked(x, y, null) and not _narrow(x, y) and is_exit(x, y).is_empty(): at = Vector2i(x, y); break
		if at.x < 0: continue
		var key := "player_%s_%d_iron" % [d[1], int(d[2])]
		var node := make_actor(d[0], Color("#ffffff")); ents.add_child(node)
		npcs.append({"id": "mate", "def": {"name": d[0], "lines": [""], "wander": 0}, "x": at.x, "y": at.y, "fx": float(at.x), "fy": float(at.y), "t": 1.0, "dir": randi() % 4, "home": at, "say": "", "say_t": -1.0, "li": 0,
			"next": now + randf() * 2000.0, "talking": 0.0, "node": node, "frames": char_frames(key), "key": key, "mate": int(d[2]), "sw": -9999.0, "tgt": null, "stuck": 0, "bless": -99999.0})

func _update_mates() -> void:
	for n in npcs:
		if not n.has("mate") or n.t < 1.0 or now < n.next or n.talking > now: continue
		if absi(n.x - int(pl.x)) > 16 or absi(n.y - int(pl.y)) > 12: n.next = now + 900; continue
		var g = n.tgt
		if g == null or g.dying >= 0 or g.get("mine", false) or not is_instance_valid(g.node):
			g = null; var bd := 10
			for m in mons:
				if m.dying >= 0 or m.aggro or m.get("mine", false) or m.def.get("gold", false) or m.def.get("boss", false) or absi(m.x - n.home.x) + absi(m.y - n.home.y) > 13: continue
				if npcs.any(func(o): return o != n and o.has("mate") and o.tgt != null and is_same(o.tgt, m)): continue
				var dd: int = absi(m.x - n.x) + absi(m.y - n.y)
				if dd < bd: bd = dd; g = m
			n.tgt = g; n.stuck = 0; n.next = now + 500 + randf() * 1500; continue
		var dx: int = g.x - n.x; var dy: int = g.y - n.y
		if absi(dx) + absi(dy) == 1:
			n.dir = 0 if dy > 0 else (3 if dy < 0 else (2 if dx > 0 else 1)); n.sw = now; n.next = now + 950 + randf() * 250
			g.next = now + 1300; g.dir = 3 - n.dir; g.flash = now + 120; g.hpshow = now; g.hp -= int(ceil(float(g.def.hp) * randf_range(.16, .3)))
			if randf() < .5: g.atk_anim = now + 350
			if g.hp <= 0:
				g.dying = now; n.tgt = null; n.next = now + 1500 + randf() * 2500
				respawns.append({"t": now + 12000.0 + randf() * 8000.0, "sp": g.sp})
				if randf() < .35: say(n, S.mates.kill[randi() % S.mates.kill.size()], 1800)
			continue
		var opts := [Vector2i(signi(dx), 0), Vector2i(0, signi(dy))]
		if absi(dy) > absi(dx): opts.reverse()
		var moved := false
		for o: Vector2i in opts:
			var nx: int = n.x + o.x; var ny: int = n.y + o.y
			if o == Vector2i.ZERO or blocked(nx, ny, null) or _narrow(nx, ny) or not is_exit(nx, ny).is_empty(): continue
			n.dir = 0 if o.y > 0 else (3 if o.y < 0 else (2 if o.x > 0 else 1)); n.fx = float(n.x); n.fy = float(n.y); n.x = nx; n.y = ny; n.t = 0.0; moved = true; break
		if not moved:
			n.stuck += 1; n.next = now + 500
			if n.stuck > 3: n.tgt = null; n.next = now + 2500

func mate_talk(n: Dictionary) -> void:
	n.talking = now + 2600
	if float(pl.hp) < float(pl.maxHp) * .7 and now - float(n.bless) > 60000.0 and not pl.dead:   # 다친 사람 보면 기원해 주던 그 맛
		n.bless = now; var h: int = int(float(pl.maxHp) * .4); pl.hp = mini(int(pl.maxHp), int(pl.hp) + h); sfx("heal")
		add_float_px(_player_px() + Vector2(0, -60), "+%d" % h, Color("#9dff9d"), 18); say(n, S.mates.bless[randi() % 2], 3200); ui.hud_key = ""
		for i in 3: skill_fx.append({"kind": "heart", "t0": now + i * 140.0, "p": _player_px() + Vector2(-10 + i * 10, -44)})
	else: say(n, S.mates.tip[randi() % S.mates.tip.size()], 4500)

# ───────── 마을 동물 ─────────
const PET_SAY := {"cat": ["야옹~", "고롱고롱…", "냐아?"], "pup": ["멍!", "헥헥헥!", "왈왈!"], "hen": ["꼬꼬댁!", "꼬꼬꼬…"], "chick": ["삐약!", "삐약삐약!"], "bapul": ["꾸우?", "쩝쩝.", "꾸꾸!", "(바늘 없나 하는 눈치다)", "킁킁…"]}
func _pet_kind(k: String) -> String:
	for t in PET_SAY: if k.begins_with(t): return t
	return "cat"

func _add_pet(img: String, x: int, y: int, quest_i := -1) -> void:
	var node := Node2D.new(); ents.add_child(node)
	var sh := Sprite2D.new(); sh.texture = _shadow_tex(); sh.scale = Vector2(22.0 / 64.0, 8.0 / 64.0); sh.position = Vector2(T / 2.0, -4); node.add_child(sh)
	var s := Sprite2D.new(); s.texture = tex("res://img/pet/%s.png" % img) if not img.begins_with("i_") else tex("res://img/item/%s.png" % img.substr(2)); s.name = "S"; s.centered = false; node.add_child(s)
	s.scale = Vector2.ONE * _pix_k(.75 if _pet_kind(img) != "chick" else .9, 1.0)
	s.position = Vector2(T / 2.0 - s.texture.get_width() * s.scale.x / 2.0, -4.0 - s.texture.get_height() * s.scale.y)
	if img.begins_with("i_"):
		s.scale = Vector2.ONE * 34.0 / s.texture.get_width(); s.position = Vector2(T / 2.0 - 17.0, -38); s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	pets.append({"id": img, "k": _pet_kind(img), "x": x, "y": y, "fx": float(x), "fy": float(y), "t": 1.0, "node": node, "home": Vector2i(x, y),
		"next": now + randf() * 3000.0, "q": quest_i, "say": "", "say_t": -1.0, "jump": -9999.0})

func _spawn_pets() -> void:
	for p in pets: if is_instance_valid(p.node): p.node.queue_free()
	pets.clear(); _spawn_buddy()
	for p in S.pets: if p[0] == map.id: _add_pet(p[1], int(p[2]), int(p[3]))
	var q := cur_quest()
	if state == "play" and not q.is_empty() and q.kind == "find" and pl.get("qon", false):
		for i in q.spots.size():
			if q.spots[i][0] == map.id and not (pl.get("qf", []) as Array).any(func(v): return int(v) == i): _add_pet(q.img, int(q.spots[i][1]), int(q.spots[i][2]), i)

func pet_touch(p: Dictionary) -> void:
	var thing: bool = String(p.id).begins_with("i_"); p.jump = now
	if thing: sfx("pickup")
	else: snd(String(p.k), "pickup")
	if not thing: p.say = PET_SAY[p.k][randi() % PET_SAY[p.k].size()]; p.say_t = now + 1800
	if not thing: for i in 3: skill_fx.append({"kind": "heart", "t0": now + i * 140.0, "p": _actor_px(p) + Vector2(-10 + i * 10, -34)})
	if int(p.q) < 0:
		pl.pets = int(pl.get("pets", 0)) + 1; return
	var q := cur_quest(); var hw: Array = pl.get("qf", []); hw.append(int(p.q)); pl.qf = hw; pl.qcnt = hw.size()
	ui.log_msg("%s을(를) 찾았다! (%d/%d)" % [q.find, int(pl.qcnt), int(q.n)], Color("#ffc2dd")); sfx("quest", 0.0)
	if int(pl.qcnt) >= int(q.n): ui.log_msg(("다 찾았습니다. %s에게 알려 주세요." if thing else "꼭 안고 %s에게 데려다주세요.") % G.NPCS[q.giver].name, Color("#ffe066"))
	ui.hud_key = ""; pets.erase(p)
	var tw := create_tween(); tw.tween_interval(.7); tw.tween_property(p.node, "modulate:a", 0.0, .4); tw.tween_callback(p.node.queue_free)

# ── 밥풀이: 불가사리를 달랜 뒤로 주인공이 지나온 칸을 한 칸 뒤에서 졸졸 따라옴
var buddy := {}
func _spawn_buddy() -> void:
	if not buddy.is_empty() and is_instance_valid(buddy.node): buddy.node.queue_free()
	buddy = {}
	if state != "play" or not ((pl.get("qd", []) as Array).has("bulga") or (cur_quest().get("id", "") == "bulga" and quest_state() == "ready")): return
	var node := make_actor("밥풀이" if (pl.qd as Array).has("name") else "", Color("#ffd9b0")); ents.add_child(node); node.set_meta("up", 2.0); node.set_meta("k", ART_K)
	var x := int(pl.x); var y := int(pl.y)
	for d in [3 - int(pl.dir), 1, 2, 3, 0]:   # 등 뒤나 옆 빈 칸에서 시작
		if not blocked(x + DIRS[d].x, y + DIRS[d].y, "pl") and is_exit(x + DIRS[d].x, y + DIRS[d].y).is_empty(): x += DIRS[d].x; y += DIRS[d].y; break
	buddy = {"id": "bapul", "k": "bapul", "x": x, "y": y, "fx": float(x), "fy": float(y), "t": 1.0, "node": node, "home": Vector2i(x, y), "next": 0.0, "q": -1, "say": "", "say_t": -1.0, "jump": -9999.0, "dir": 0, "frames": mon_frames("bapul"), "px": int(pl.x), "py": int(pl.y), "anim": 0.0}
	pets.append(buddy)
func _update_buddy(p: Dictionary, dt: float) -> void:
	var x := int(pl.x); var y := int(pl.y)
	if x != int(p.px) or y != int(p.py):
		if absi(x - int(p.px)) + absi(y - int(p.py)) > 1: p.x = x; p.y = y; p.fx = float(x); p.fy = float(y); p.t = 1.0      # 순간이동
		else:
			p.fx = lerpf(p.fx, float(p.x), p.t); p.fy = lerpf(p.fy, float(p.y), p.t); p.x = int(p.px); p.y = int(p.py); p.t = 0.0
			var v := Vector2(float(p.x) - p.fx, float(p.y) - p.fy)
			if v.length() > .05: p.dir = (2 if v.x > 0 else 1) if absf(v.x) > absf(v.y) else (0 if v.y > 0 else 3)
		p.px = x; p.py = y
	p.t = clampf(pe.t, p.t, 1.0) if p.t < 1.0 else 1.0
	var mv: bool = p.t < 1.0; p.anim = float(p.anim) + dt if mv else 0.0
	var jk: float = (now - float(p.jump)) / 420.0; var hop := sin(jk * PI) * 12.0 if jk >= 0.0 and jk < 1.0 else 0.0
	if not mv and now > float(p.next):   # 가만히 있으면 가끔 폴짝
		if p.next > 0.0 and randf() < .5: p.jump = now
		p.next = now + 2600.0 + randf() * 5000.0
	p.node.position = Vector2(lerpf(p.fx, float(p.x), p.t) * T, lerpf(p.fy, float(p.y), p.t) * T + T - 3.0)
	p.node.modulate.a = .55 if pl.dead else 1.0
	set_actor_frame(p.node, p.frames[p.dir][(1 + int(p.anim / 95.0) % 4) if mv else 0], false, hop)

func _update_pets(dt: float) -> void:
	for p in pets:
		if p.k == "bapul": _update_buddy(p, dt); continue
		if p.t < 1.0: p.t = minf(1.0, p.t + dt / 520.0)
		elif String(p.id).contains("sit") or String(p.id).begins_with("i_"): pass
		elif now >= p.next or (p.x == int(pl.x) and p.y == int(pl.y)):
			p.next = now + 900 + randf() * 3600
			var d := randi() % 4; var nx: int = p.x + DIRS[d].x; var ny: int = p.y + DIRS[d].y; var rg := 1 if int(p.q) >= 0 else 4
			if absi(nx - p.home.x) <= rg and absi(ny - p.home.y) <= rg and not blocked(nx, ny, null) and is_exit(nx, ny).is_empty() and not pets.any(func(o): return o.x == nx and o.y == ny):
				p.fx = float(p.x); p.fy = float(p.y); p.x = nx; p.y = ny; p.t = 0.0
				if DIRS[d].x != 0: p.node.get_node("S").flip_h = DIRS[d].x > 0
		var hop: float = absf(sin(p.t * PI * 2.0)) * 5.0 if p.t < 1.0 else 0.0
		var jk: float = (now - float(p.jump)) / 420.0
		if jk >= 0.0 and jk < 1.0: hop = sin(jk * PI) * 14.0
		p.node.position = Vector2(lerpf(p.fx, float(p.x), p.t) * T, lerpf(p.fy, float(p.y), p.t) * T + T - 2.0)
		var s: Sprite2D = p.node.get_node("S")
		s.position.y = -4.0 - s.texture.get_height() * s.scale.y - hop

# 말풍선: 화면 안 사람 하나가 가끔 혼잣말. 주인공 형편에 따라 다르게 말함
func say(e: Dictionary, text: String, ms := 3000.0) -> void:
	e.say = text; e.say_t = now + ms
	var who := "knock" if e.has("next") and not e.has("id") else (_mate_who(e) if e.has("mate") else String(e.get("id", "")))
	if e.has("x"): say_spot(who, text, int(e.x), int(e.y), scene.on)
func _cheer() -> void:
	for n in npcs: if absi(n.x - int(pl.x)) + absi(n.y - int(pl.y)) < 8: say(n, S.mine.get(String(n.id), {}).get("cheer", "짝짝짝!"))
func _mine(e: Dictionary, k: String, d: Array) -> Array:
	var m: Dictionary = S.mine.get(String(e.id), {}); return [m[k]] if m.has(k) else d
func _update_chat(dt: float) -> void:
	if scene.on: return
	_chat_t -= dt
	if _chat_t > 0 or state != "play" or ui.panel_open(): return
	_chat_t = 2600 + randf() * 2600
	var r := _view_rect_tiles().grow(-3); var c := []
	for n in npcs: if r.has_point(Vector2i(n.x, n.y)) and n.talking < now and n.say_t < now and not (quest_state() in ["offer", "ready"] and quest_is(n)): c.append(n)
	for p in pets: if r.has_point(Vector2i(p.x, p.y)) and (int(p.q) >= 0 or randf() < .25): c.append(p)
	if c.is_empty(): return
	var e: Dictionary = c[randi() % c.size()]
	if e.has("k"):
		if String(e.id).begins_with("i_"): return
		say(e, PET_SAY[e.k][randi() % PET_SAY[e.k].size()], 1800)
		return
	var L: Array = S.mates.chat if e.has("mate") else S.chat.get(String(e.id), [])
	var near: bool = absi(e.x - int(pl.x)) + absi(e.y - int(pl.y)) <= 5
	if near and pl.dead and not e.id in ["shrine", "u_shrine", "y_shrine"]: L = _mine(e, "ghost", S.react.ghost)
	elif near and float(pl.hp) < float(pl.maxHp) * .35: L = _mine(e, "hurt", S.react.hurt)
	elif int(pl.qi) >= G.QUESTS.size() and randf() < .5: L = _mine(e, "feast", S.react.feast)
	if L.is_empty(): return
	var t: String = L[randi() % L.size()]
	if t != e.say or L.size() == 1: say(e, t)

func _draw_bubble(e: Dictionary, up: float) -> void:
	var left: float = float(e.say_t) - now
	if left <= 0.0 or not is_instance_valid(e.node): return
	var f: Font = ui.root.get_theme_default_font(); var fs := 13
	var w: float = f.get_string_size(e.say, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x + 16.0
	var a: float = clampf(left / 250.0, 0.0, 1.0)
	var p := Vector2(e.node.position.x + T / 2.0, e.node.position.y - up).round()
	var bx := Rect2(p + Vector2(-w / 2.0, -23), Vector2(w, 22))
	_bub.border_color = Color("#5a3d22", a); _bub.bg_color = Color("#fff8e6", .96 * a)
	fx.draw_style_box(_bub, bx)
	fx.draw_colored_polygon(PackedVector2Array([p + Vector2(-5, -2.5), p + Vector2(5, -2.5), p + Vector2(0, 5)]), Color("#fff8e6", a))
	fx.draw_polyline(PackedVector2Array([p + Vector2(-5, -1.5), p + Vector2(0, 5), p + Vector2(5, -1.5)]), Color("#5a3d22", a), 1.5)
	fx.draw_string(f, bx.position + Vector2(8, 16), e.say, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color("#3a2614", a))
var _bub := _make_bub()
func _make_bub() -> StyleBoxFlat:
	var b := StyleBoxFlat.new(); b.set_border_width_all(1); b.border_width_bottom = 2; b.set_corner_radius_all(7); return b

func _twinkle(p: Vector2, r: float, c: Color) -> void:   # 네 갈래 반짝이
	if r < .8: return
	fx.draw_colored_polygon(PackedVector2Array([p + Vector2(0, -r * 1.5), p + Vector2(r * .3, -r * .3), p + Vector2(r * 1.5, 0), p + Vector2(r * .3, r * .3), p + Vector2(0, r * 1.5), p + Vector2(-r * .3, r * .3), p + Vector2(-r * 1.5, 0), p + Vector2(-r * .3, -r * .3)]), c)

func _heart(p: Vector2, r: float, c: Color) -> void:
	if r < 1.0: return
	fx.draw_circle(p + Vector2(-r * .5, 0), r * .56, c); fx.draw_circle(p + Vector2(r * .5, 0), r * .56, c)
	fx.draw_colored_polygon(PackedVector2Array([p + Vector2(-r * 1.02, r * .15), p + Vector2(r * 1.02, r * .15), p + Vector2(0, r * 1.35)]), c)

# ───────── 분위기 ─────────
func _update_atmos(dt: float) -> void:
	for c in (clouds if cfg.fx and map.get("fx", "") != "dark" else []):
		c.x += c.v * dt / 1000.0; c.y += c.v * .3 * dt / 1000.0
		if c.x - c.rx > map.w * T: c.x = -c.rx; c.y = randf() * map.h * T
	var vs := view_size(); var tl := cam.position - vs / 2
	if map.fx != "none" and map.fx != "dark" and cfg.fx and parts.size() < 26 and randf() < dt / 160.0:
		var leaf: bool = map.fx == "leaves"
		var cols := ["#d98b2b", "#c0582a", "#8fbf4a", "#e0b040"] if leaf else ["#f8c8d8", "#ffffff", "#f4a0c0"]
		parts.append({"x": tl.x + randf() * vs.x, "y": tl.y - 18, "vy": 24 + randf() * 30, "ph": randf() * 6, "c": Color(cols[randi() % cols.size()]), "life": 0.0})
	for i in range(parts.size() - 1, -1, -1):
		var p: Dictionary = parts[i]
		p.life += dt; p.y += p.vy * dt / 1000.0; p.x += sin(now / 600.0 + p.ph) * .75
		if p.y > tl.y + vs.y + 30 or p.life > 14000: parts.remove_at(i)

func _view_rect_tiles() -> Rect2i:
	var vs := view_size(); var tl := cam.position - vs / 2
	return Rect2i(int(tl.x / T) - 2, int(tl.y / T) - 2, int(vs.x / T) + 5, int(vs.y / T) + 5)

func _draw_ground_fx() -> void:
	if map.is_empty(): return
	var r := _view_rect_tiles()
	# 물 반짝임
	for w in (water_tiles if cfg.fx else []):
		if not r.has_point(w): continue
		var ph: int = (w.x * 37 + w.y * 91) % 100
		var t2: float = fmod(now / 1600.0 + ph / 100.0, 1.0)
		if t2 < .5:
			var a: float = sin(t2 * PI * 2) * .8
			ground_fx.draw_rect(Rect2(w.x * T + (ph % 30) + 8 + t2 * 10, w.y * T + ((ph * 7) % 32) + 8, 6, 2), Color(1, 1, 1, .55 * a))
	# 바닥에 떨어진 엽전·물건
	for d in drops:
		var c := Vector2(d.x * T + T / 2.0, d.y * T + T / 2.0 + 6)
		if d.id == "money":
			for k in 3:
				var o := Vector2([-5, 4, -1][k], [2, 1, -3][k])
				ground_fx.draw_circle(c + o, 6, Color("#6a4a10")); ground_fx.draw_circle(c + o, 5, Color("#f0c040")); ground_fx.draw_rect(Rect2(c + o - Vector2(1.5, 1.5), Vector2(3, 3)), Color("#6a4a10"))
		else:
			_ellipse_on(ground_fx, c + Vector2(0, 8), 9, 3.5, Color(0, 0, 0, .3))
			var it := tex("res://img/item/%s.png" % String(d.id).get_slice("__", 0))
			if it != null: ground_fx.draw_texture_rect(it, Rect2(c + Vector2(-11, -13 + sin(now / 400.0 + d.x) * 1.2), Vector2(22, 22)), false)
			else:
				ground_fx.draw_circle(c, 10, Color("#4a2e14")); ground_fx.draw_circle(c, 9, Color("#b07a3e"))
	# 출구 빛
	var pt := tex("res://img/tile/portal_%d.png" % (int(now / 150) % 4))
	for e in map.exits:
		if (map.g[e[1]] as String)[e[0]] == "O": continue   # 사다리 구멍은 그림이 곧 표시
		if map.get("fx", "") != "dark" and (map.g[e[1]] as String)[e[0]] in [".", "*", "g"] and not map.get("interior", false) and not maps[e[2]].get("interior", false) and maps[e[2]].get("fx", "") != "dark": continue   # 길 밖 풀밭 칸엔 고리를 안 그림
		if r.has_point(Vector2i(e[0], e[1])) and pt: ground_fx.draw_texture(pt, Vector2(e[0] * T, e[1] * T))

func _draw_fx() -> void:
	if map.is_empty(): return
	var r := _view_rect_tiles()
	# 득템 빛기둥
	for d in drops:
		if not d.has("q") or not r.has_point(Vector2i(d.x, d.y)): continue
		var bc: Color = Q_COL[int(d.q)] if int(d.q) > 1 else Color("#fff0c0"); var bp := Vector2((d.x + .5) * T, (d.y + .5) * T + 12); var up := clampf((now - float(d.t0)) / 300.0, 0.0, 1.0)
		var hh: float = (90.0 + 30.0 * int(d.q)) * up; var pu := .75 + .25 * sin(now / 220.0)
		for i in 3:
			var hw: float = [13.0, 8.0, 3.5][i]; var aa: float = [.16, .24, .5][i] * pu
			fx.draw_polygon(PackedVector2Array([bp + Vector2(-hw, 0), bp + Vector2(hw, 0), bp + Vector2(hw * .7, -hh), bp + Vector2(-hw * .7, -hh)]), PackedColorArray([Color(bc, aa), Color(bc, aa), Color(bc, 0), Color(bc, 0)]))
		for i in 5:
			var ph := fmod(now / 1100.0 + i * .2, 1.0); _twinkle(bp + Vector2(sin(i * 2.4) * 15.0, -ph * hh * .8), 3.2 * sin(ph * PI), bc.lightened(.5))
	# 금빛 짐승 반짝임
	for m in mons:
		if not m.def.get("gold", false) or m.dying >= 0 or not r.has_point(Vector2i(m.x, m.y)): continue
		if not m.get("seen", false) and r.grow(-3).has_point(Vector2i(m.x, m.y)):
			m.seen = true; snd("rare", "quest"); ui.log_msg("%s이(가) 나타났습니다!" % m.def.name, Color("#ffe27a"))
			for n in npcs: if n.has("mate") and absi(n.x - m.x) + absi(n.y - m.y) < 12: say(n, S.mates.gold[randi() % 2]); break
		for i in 6:
			var ph := fmod(now / 900.0 + i / 6.0, 1.0); _twinkle(_actor_px(m) + Vector2(cos(i * 2.1) * 26.0, -10.0 - fmod(i * 17.0, 40.0)), 4.5 * sin(ph * PI), Color("#fff6b0"))
	# 횃불 빛
	for t in torches:
		if not r.has_point(t): continue
		var c := Vector2(t.x * T + T / 2.0, (t.y + 1) * T - (62 if map.get("fx", "") != "dark" else 40))
		var rr := (38.0 if map.get("interior", false) else 54.0) + sin(now / 90.0 + t.x) * 5
		for i in 6:
			var k := 1.0 - i / 6.0
			fx.draw_circle(c, rr * k, Color(1, .75, .35, .06))
	# 구름 그림자
	for c in (clouds if cfg.fx and map.get("fx", "") != "dark" else []):
		var ct := tex("res://img/fx/cloud%d.png" % int(c.get("k", 1)))
		if ct == null:
			_ellipse(Vector2(c.x, c.y), c.rx, c.ry, Color(.04, .08, .12, .10)); continue
		var cw: float = c.rx * 2.6; var csz := Vector2(cw, cw * ct.get_height() / ct.get_width())
		# 땅에 지는 구름 그림자 + 하늘의 반투명 구름
		fx.draw_texture_rect(ct, Rect2(Vector2(c.x, c.y) - csz / 2, csz), false, Color(0, .06, .12, .08))   # 하늘 구름은 주인공을 가려서 그림자만
	# 낙엽·꽃잎
	for p in parts:
		# 네모 조각 대신 팔랑이는 잎 모양
		var pa: float = now / 420.0 + p.ph; var ax := Vector2.from_angle(sin(pa) * 1.1 + p.ph) * 4.2; var ay := ax.orthogonal() * (.18 + .3 * absf(sin(pa * 1.7))); var pp := Vector2(p.x, p.y)
		fx.draw_colored_polygon(PackedVector2Array([pp - ax, pp - ax * .2 + ay, pp + ax, pp - ax * .2 - ay]), p.c)
		fx.draw_line(pp - ax * .8, pp + ax * .6, Color(p.c.darkened(.25), .7), .7)
	# 몬스터 체력 띠 (맞은 뒤 4초)
	for m in mons:
		if m.dying >= 0 or now - m.hpshow > 4000 or m.node.modulate.a < .5: continue
		# 머리 바로 위(그림 칸의 빈 윗줄은 빼고) — 예전엔 칸 꼭대기 기준이라 머리에서 한참 떠 있었음
		var ms: Sprite2D = m.node.get_node("S")
		var bw := 64.0 if m.def.get("boss", false) else 40.0
		var p := (_actor_px(m) + Vector2(-bw / 2.0, ms.position.y + _tex_top(ms.texture) * ms.scale.y - 10 - float(m.get("lift", 0.0)))).round()
		var hr := clampf(float(m.hp) / float(m.def.hp), 0.0, 1.0)
		fx.draw_rect(Rect2(p - Vector2(1, 1), Vector2(bw + 2, 7)), Color(0, 0, 0, .85))
		fx.draw_rect(Rect2(p, Vector2(bw, 5)), Color("#3a0d08"))
		fx.draw_rect(Rect2(p, Vector2(roundf(bw * hr), 5)), Color("#d8321f"))
		fx.draw_rect(Rect2(p, Vector2(roundf(bw * hr), 1)), Color("#ff8a6a"))
	# 레벨업·부활 빛기둥
	var lk: float = (now - lvl_fx) / 1200.0
	if state == "play" and lk >= 0 and lk < 1:
		var c := _player_px()
		if not _fx_frame("fx_level", c + Vector2(0, -36), lk, 1.0, 0.0, Color(1, 1, 1, .45)):
			for i in 5:
				var rr := 14.0 + i * 7 + lk * 30
				fx.draw_arc(c + Vector2(0, -24 - lk * 50), rr, 0, TAU, 32, Color(1, .9, .4, (1 - lk) * (.5 - i * .08)), 3)
	# 혼령: 동글동글 귀여운 유령
	var gt := tex("res://img/chr/ghost_%s.png" % ("f" if pl.get("gender", "") == "f" else "m"))
	if state == "play" and pl.dead and gt != null:
		var gp := _player_px() + Vector2(-24, -72 + sin(now / 260.0) * 4)
		var gf: int = int(now / 400) % 2
		fx.draw_texture_rect_region(gt, Rect2(gp, Vector2(48, 72)), Rect2(gf * 96, pl.dir * 144, 96, 144), Color(1, 1, 1, .85))
	elif state == "play" and pl.dead:
		var c := _player_px() + Vector2(0, -34 + sin(now / 260.0) * 4)
		var wc := Color(.97, .98, 1, .9)
		fx.draw_circle(c + Vector2(0, 40 - sin(now / 260.0) * 4), 12, Color(0, 0, 0, .18))   # 바닥 그림자
		fx.draw_circle(c, 17, wc)
		fx.draw_rect(Rect2(c + Vector2(-17, 0), Vector2(34, 16)), wc)
		for i in 3:   # 물결치는 아랫단
			var bx := -11.3 + i * 11.3
			fx.draw_circle(c + Vector2(bx, 16 + sin(now / 150.0 + i * 2) * 1.5), 5.7, wc)
		var side := -1.0 if pl.dir == 1 else (1.0 if pl.dir == 2 else 0.0)
		if pl.dir != 3:
			fx.draw_circle(c + Vector2(-6 + side * 4, -2), 3.2, Color("#2a2a3a")); fx.draw_circle(c + Vector2(6 + side * 4, -2), 3.2, Color("#2a2a3a"))
			fx.draw_circle(c + Vector2(-5 + side * 4, -3), 1.1, Color.WHITE); fx.draw_circle(c + Vector2(7 + side * 4, -3), 1.1, Color.WHITE)
			fx.draw_circle(c + Vector2(-11 + side * 4, 5), 3, Color(1, .6, .7, .7)); fx.draw_circle(c + Vector2(11 + side * 4, 5), 3, Color(1, .6, .7, .7))
			fx.draw_arc(c + Vector2(side * 4, 3), 2.5, 0.3, PI - 0.3, 8, Color("#2a2a3a"), 1.5)
		fx.draw_circle(c + Vector2(-19, 6 + sin(now / 200.0) * 2), 4, wc); fx.draw_circle(c + Vector2(19, 6 - sin(now / 200.0) * 2), 4, wc)   # 팔
	# 촌장 머리 위 표시 (! 받을 의뢰, ? 보고할 의뢰)
	var qs := quest_state() if state == "play" else "none"
	if qs == "offer" or qs == "ready":
		for n in npcs:
			if not quest_is(n): continue
			var p := _actor_px(n) + Vector2(0, -96 + sin(now / 250.0) * 4)
			# 이름표 바로 위에 띄움 (이름표와 겹치지 않게)
			if n.has("node") and n.node and n.node.has_node("L"):
				var L: Label = n.node.get_node("L")
				p = Vector2(n.node.position.x + T / 2.0, n.node.position.y + L.position.y - 14 + sin(now / 250.0) * 3)
			fx.draw_circle(p, 13, Color(0, 0, 0, .7)); fx.draw_circle(p, 11, Color("#ffd23f") if qs == "offer" else Color("#7dff8a"))
			fx.draw_string(ThemeDB.fallback_font, p + Vector2(-10, 7), "!" if qs == "offer" else "?", HORIZONTAL_ALIGNMENT_CENTER, 20, 20, Color("#3a2a00"))
	# 말풍선
	for n in npcs: _draw_bubble(n, (-(n.node.get_node("L") as Label).position.y + 3.0) if n.node.has_node("L") else 60.0)
	for p in pets: _draw_bubble(p, 40.0)
	if knock_e.has("say_t"): _draw_bubble(knock_e, 70.0)
	# 기술·공격 효과 (그림 띠 4칸)
	for i in range(skill_fx.size() - 1, -1, -1):
		var e: Dictionary = skill_fx[i]
		if not e.has("snd"): e.snd = 1; _fx_snd(e)
		var dur: float = {"bolt": 260.0, "arrow": 220.0, "slash": 260.0, "punch": 220.0, "hit": 260.0, "spark": 200.0, "heart": 900.0, "ring": 420.0, "strike": 460.0, "puff": 380.0, "quake": 420.0}.get(e.kind, 450.0)
		var k: float = (now - e.t0) / dur
		if k >= 1.0: skill_fx.remove_at(i); continue
		if k < 0.0: continue
		match String(e.kind):
			"bolt", "arrow":
				var p: Vector2 = e.a.lerp(e.b, k); var ang: float = (e.b - e.a).angle()
				var nm: String = "fx_arrow" if e.kind == "arrow" else ("fx_water" if Color(e.col).b > Color(e.col).r else "fx_fire")
				if e.get("blade", false): _fx_pic("knife", p, ang, .5)
				elif e.get("orb", false): _fx_pic("spirit", p, ang, .55)
				elif not _fx_frame(nm, p, min(k, .74), .55, ang):
					fx.draw_circle(p, 6, e.get("col", Color.WHITE))
			"slash": _fx_frame("fx_slash", e.p, k, float(e.get("sc", .46)), [PI / 2, PI, 0.0, -PI / 2][int(e.get("d", 0))] + PI * .75)
			"heart":
				var hp: Vector2 = e.p + Vector2(sin(k * 6.0 + float(e.t0)) * 5.0, -k * 26.0); var ha: float = minf(1.0, (1.0 - k) * 2.0); var hr := 6.0 * minf(1.0, k * 5.0)
				_heart(hp, hr + 1.6, Color("#7a1f3a", ha)); _heart(hp, hr, Color("#ff6f9c", ha))
			"spark":   # 맞은 자리 반짝임
				var sc: float = sin(k * PI) * (1.6 if e.get("big", false) else 1.0); var sp: Vector2 = e.p
				for ri in 8:
					var a: float = ri * PI / 4 + float(e.get("rot", 0.0))
					var ln: float = (18.0 if ri % 2 == 0 else 10.0) * sc
					fx.draw_line(sp + Vector2.from_angle(a) * 3, sp + Vector2.from_angle(a) * (3 + ln), Color(1, .97, .8, 1 - k), 2.5 if ri % 2 == 0 else 1.5)
				fx.draw_circle(sp, 6 * sc, Color(1, 1, .9, (1 - k) * .9))
			"ring":   # 둘레로 퍼지는 기술
				var rr: float = float(e.r)
				if e.sheet == "fx_slash":
					for j in 3: _fx_frame("fx_slash", e.p + Vector2.from_angle(k * TAU + j * TAU / 3) * rr * .62, .3 + k * .5, .5, k * TAU + j * TAU / 3 + PI * .75)
				else:
					var gk: float = 1.0 - pow(1.0 - minf(1.0, k * 1.8), 3); _fx_pic("frost", e.p + Vector2(0, 14), 0.0, rr * 2.3 / 256.0 * (.35 + .65 * gk), minf(1.0, (1.0 - k) * 2.2))
			"strike":
				var sa: float = 1.0 - k; var top: Vector2 = e.p + Vector2(0, -330); var sc2: Color = e.col
				_ellipse(e.p + Vector2(0, -4), 44 * (.6 + k * .6), 17 * (.6 + k * .6), Color(sc2, .4 * sa))
				var sw2: float = minf(1.0, k * 5.0)
				_fx_pic("thunder" if e.zig else "heaven", e.p + Vector2(0, -150 if e.zig else -124), 0.0, 1.25 if e.zig else 1.15, minf(1.0, sa * 2.0) * (1.0 if not e.zig or int(k * 9) != 3 else .35), Vector2(.6 + .4 * sw2, 1))
			"puff":
				_fx_pic("puff", e.p, 0.0, .35 + .4 * sqrt(k), minf(1.0, (1.0 - k) * 1.6))
			"quake":
				_fx_frame("fx_hit", e.p + Vector2(0, -26), k, .72)
				for j in 8:
					var qa := j * TAU / 8 + .3; var q0 := Vector2(cos(qa), sin(qa) * .5)
					fx.draw_line(e.p + q0 * 10, e.p + q0 * (16 + 44 * minf(1.0, k * 2.5)), Color(.25, .16, .08, 1 - k), 3)
			"punch": _fx_frame("fx_punch", e.p, k, .38)
			"hit": _fx_frame("fx_hit", e.p, k, .42)
			"heal":
				var hc: Color = e.get("col", Color.WHITE)
				if not _fx_frame("fx_heal", _player_px() + Vector2(0, -8), k, .55, 0.0, hc):
					fx.draw_circle(_player_px() + Vector2(0, -30), 20 * k, Color(hc, 1 - k))
	# 손에 든 무기: 휘두르기 세 칸에 맞춰 손 위치에서 돌아감
	var sw: float = (now - pe.swing) / 300.0
	var wid = pl.eq.get("weapon") if state == "play" else null
	if wid != null and sw >= 0 and sw < 1 and not pl.dead and act_frames(player_key()).is_empty():   # 동작 시트에 칼이 있으면 따로 안 그림
		var wt := tex("res://img/item/%s.png" % String(G.ITEMS.get(wid, {}).get("held", "w_woodsword_held")))
		if wt != null:
			var f: int = mini(2, int(sw * 3))
			var base := _player_px()
			var musa: bool = player_key() == "musa"
			# 아래·왼·오른·위 방향별 주먹 위치(발 기준)와 칼 각도(0=위, 시계방향) — 휘두르기 1→2→3
			var HAND: Array = [[Vector2(-14, -48), Vector2(8, -9), Vector2(5, -8)], [Vector2(8, -47), Vector2(-14, -12), Vector2(-11, -7)],
				[Vector2(-8, -47), Vector2(14, -11), Vector2(11, -7)], [Vector2(16, -47), Vector2(12, -17), Vector2(12, -10)]]
			if not musa:
				HAND = [[Vector2(-16, -37), Vector2(-8, -7), Vector2(-18, -7)], [Vector2(14, -36), Vector2(-16, -10), Vector2(-15, -8)],
					[Vector2(-14, -38), Vector2(17, -10), Vector2(16, -8)], [Vector2(14, -40), Vector2(15, -20), Vector2(13, -23)]]
			var ANG := [[-0.5, 2.3, 2.9], [0.6, -1.5, -2.1], [-0.6, 1.5, 2.1], [1.0, 0.3, -0.2]]
			var hp: Vector2 = base + HAND[pl.dir][f]
			var sz := wt.get_size() * 0.5
			fx.draw_set_transform(hp, float(ANG[pl.dir][f]), Vector2.ONE)
			fx.draw_texture_rect(wt, Rect2(Vector2(-sz.x / 2, -sz.y + 8), sz), false)
			fx.draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	# 굴 안: 둘레가 어둡고 주인공 둘레만 밝음 (횃불을 들면 넓게)
	if map.get("fx", "") == "dark":
		var rad: float = (330.0 if buff("light") > 0 else 230.0) + sin(now / 300.0) * 4
		var c := _player_px() + Vector2(0, -24)
		if _dark_tex == null:
			var gr := Gradient.new(); gr.set_color(0, Color(0, 0, 0, 0)); gr.set_color(0, Color(1, .78, .42, .13)); gr.set_color(1, Color(0.03, 0.03, 0.07, .42)); gr.add_point(.55, Color(.35, .22, .1, .06))
			_dark_tex = GradientTexture2D.new(); _dark_tex.gradient = gr; _dark_tex.fill = GradientTexture2D.FILL_RADIAL
			_dark_tex.fill_from = Vector2(.5, .5); _dark_tex.fill_to = Vector2(1, .5); _dark_tex.width = 256; _dark_tex.height = 256
		var R2 := Rect2(c - Vector2(rad, rad), Vector2(rad, rad) * 2)
		fx.draw_texture_rect(_dark_tex, R2, false)
		var big := 4000.0; var dc := Color(0.03, 0.03, 0.07, .42)
		fx.draw_rect(Rect2(R2.position.x - big, R2.position.y - big, big * 2 + R2.size.x, big), dc)
		fx.draw_rect(Rect2(R2.position.x - big, R2.end.y, big * 2 + R2.size.x, big), dc)
		fx.draw_rect(Rect2(R2.position.x - big, R2.position.y, big, R2.size.y), dc)
		fx.draw_rect(Rect2(R2.end.x, R2.position.y, big, R2.size.y), dc)

var _dark_tex: GradientTexture2D = null
# 효과 그림 띠(192px × 4칸)의 k(0~1) 시점 칸을 그림
func _fx_frame(name: String, p: Vector2, k: float, scl: float, ang := 0.0, col := Color.WHITE) -> bool:
	var t := tex("res://img/fx/%s.png" % name)
	if t == null: return false
	var f: int = clampi(int(k * 4), 0, 3)
	var a: float = (1.0 if k < .75 else (1.0 - k) * 4) * col.a
	fx.draw_set_transform(p, ang, Vector2(scl, scl))
	fx.draw_texture_rect_region(t, Rect2(-96, -96, 192, 192), Rect2(f * 192, 0, 192, 192), Color(col, a))
	fx.draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	return true

func _fx_pic(n: String, p: Vector2, ang: float, scl: float, a := 1.0, st := Vector2.ONE) -> void:   # 한 장짜리 효과 그림
	var t := tex("res://img/fx/s_%s.png" % n)
	fx.draw_set_transform(p, ang, st * scl); fx.draw_texture(t, -t.get_size() / 2, Color(1, 1, 1, a)); fx.draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)

func _ellipse_on(ci: CanvasItem, c: Vector2, rx: float, ry: float, col: Color) -> void:
	var pts := PackedVector2Array()
	for i in 20:
		var a := i / 20.0 * TAU
		pts.append(c + Vector2(cos(a) * rx, sin(a) * ry))
	ci.draw_colored_polygon(pts, col)

func _ellipse(c: Vector2, rx: float, ry: float, col: Color) -> void:
	var pts := PackedVector2Array()
	for i in 24:
		var a := i / 24.0 * TAU
		pts.append(c + Vector2(cos(a) * rx, sin(a) * ry))
	fx.draw_colored_polygon(pts, col)

# ───────── 게임 시작 / 저장 ─────────
func start_game(is_new: bool) -> void:
	state = "play"; _map_music()
	if is_new:
		var s: Dictionary = maps[HOME].start
		enter_map(HOME, int(s.x), int(s.y), int(s.dir), true)
		ui.log_msg("%s님, 사비성에 오신 걸 환영합니다." % pl.name, Color("#ffd166"))
		ui.log_msg("북쪽 사비궁 앞 좌평(머리 위 ! 표시)에게 말을 걸어 보세요.", Color("#cccccc"))
		ui.log_msg("방향키로 걷고, 사람 앞에서 행동 버튼을 누르면 말을 겁니다.", Color("#cccccc"))
		ui.banner(map.name); get_tree().create_timer(3.0).timeout.connect(func(): if int(pl.qi) == 0 and not pl.qon: ui.chapter(cur_quest()))
	else:
		var m: String = pl.map if maps.has(pl.map) else HOME
		map = maps[m]
		if solid(int(pl.x), int(pl.y)):
			var s: Dictionary = maps[HOME].start
			enter_map(HOME, int(s.x), int(s.y), int(s.dir))
		else: enter_map(m, int(pl.x), int(pl.y), int(pl.dir))
	player_node.visible = true
	if pl.job != "peasant": _learn_skills()   # 새로 생긴 기술도 바로 익힘
	ui.refresh_skill_btns()
	save_game()

func save_game() -> void:
	if state != "play": return
	_write_safe(SAVE_PATH, JSON.stringify(pl))

func load_save() -> Variant:
	var d = _read_safe(SAVE_PATH)
	return _migrate(d) if d != null else null

# 저장하다 앱이 꺼져도 안 깨지게: 새 파일에 다 쓴 다음 바꿔 넣고, 바로 앞 저장은 .bak 으로 남김
func _write_safe(path: String, text: String) -> bool:
	var f := FileAccess.open(path + ".new", FileAccess.WRITE)
	if f == null: return false
	f.store_string(text); f.flush(); var ok := f.get_error() == OK; f.close()
	if not ok: return false
	if _parse_save(path) != null: DirAccess.rename_absolute(path, path + ".bak")   # 멀쩡한 것만 남겨 둠
	return DirAccess.rename_absolute(path + ".new", path) == OK

func _parse_save(path: String) -> Variant:
	if not FileAccess.file_exists(path): return null
	var j := JSON.new()
	if j.parse(FileAccess.get_file_as_string(path)) != OK: return null
	return j.data if j.data is Dictionary and j.data.has("name") else null

func _read_safe(path: String) -> Variant:
	for x in [path, path + ".bak"]:
		var d = _parse_save(x)
		if d != null: return d
	return null

func _migrate(d: Dictionary) -> Dictionary:   # 의뢰가 4개이던 때의 저장 → 새 의뢰 순서로
	if not d.has("qv"):
		d["qi"] = [0, 2, 4, 6, 7][clampi(int(d.get("qi", 0)), 0, 4)]; d["qv"] = 2
	if int(d.qv) < 3:   # 의뢰 22개 → 7장 39개: 끝낸 의뢰는 그대로 끝낸 것으로
		d["qd"] = (G.QOLD as Array).slice(0, int(d.get("qi", 0))); d["qv"] = 3; d["qi"] = 0; d["qon"] = false; d["qcnt"] = 0; d["qf"] = []
		while int(d.qi) < G.QUESTS.size() and (d.qd as Array).has(G.QUESTS[int(d.qi)].id): d.qi = int(d.qi) + 1
	return d

const SLOTS := 3
func slot_path(i: int) -> String: return "user://sabi_slot%d.json" % i

func slot_info(i: int) -> Variant:
	var d = _read_safe(slot_path(i))
	return _migrate(d) if d != null else null

func save_slot(i: int) -> void:
	if state != "play": return
	var d: Dictionary = pl.duplicate(true); d["saved_at"] = Time.get_datetime_string_from_system(false, true)
	if _write_safe(slot_path(i), JSON.stringify(d)): ui.log_msg("%d번 칸에 저장했어요." % i, Color("#99ff99"))

func load_slot(i: int) -> void:
	var d = slot_info(i)
	if d == null: return
	pl = new_player(); pl.merge(d, true)
	ui.close_panels(); ui.close_menu()
	start_game(false)
	ui.hud_key = ""; ui.refresh_skill_btns()
	ui.log_msg("%d번 칸을 불러왔어요." % i, Color("#99ff99"))

func reset_save() -> void:
	DirAccess.remove_absolute(ProjectSettings.globalize_path(SAVE_PATH)); DirAccess.remove_absolute(SAVE_PATH + ".bak")
	get_tree().reload_current_scene()

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_WM_CLOSE_REQUEST: save_game()
	if what == NOTIFICATION_WM_GO_BACK_REQUEST: ui.close_panels()

var _save_t := 0.0
func _physics_process(delta: float) -> void:
	_save_t += delta
	if _save_t > 10: _save_t = 0; save_game()

# ───────── 컨트롤러(게임패드) ─────────
# 왼쪽 스틱·십자키: 이동 / A: 공격·말 걸기(누르고 있으면 계속) / B: 달리기, 창 닫기 / X·Y: 기술 1·2
# LB: 체력 물약 / RB: 마력 물약 / START: 장비·가방 / BACK(SELECT): 지도 / 창이 뜨면 십자키로 고르고 A로 누름
var _pad_dir := -1
func _pad_on() -> void:
	if not pad_used: pad_used = true; ui.set_touch_visible(false)

func _poll_pad() -> void:
	var pads := Input.get_connected_joypads()
	if pads.is_empty(): return
	var d := -1
	for j in pads:
		if Input.is_joy_button_pressed(j, JOY_BUTTON_DPAD_DOWN): d = 0
		elif Input.is_joy_button_pressed(j, JOY_BUTTON_DPAD_LEFT): d = 1
		elif Input.is_joy_button_pressed(j, JOY_BUTTON_DPAD_RIGHT): d = 2
		elif Input.is_joy_button_pressed(j, JOY_BUTTON_DPAD_UP): d = 3
		else:
			var v := Vector2(Input.get_joy_axis(j, JOY_AXIS_LEFT_X), Input.get_joy_axis(j, JOY_AXIS_LEFT_Y))
			if v.length() > .5: d = (0 if v.y > 0 else 3) if absf(v.y) > absf(v.x) else (2 if v.x > 0 else 1)
		if d >= 0: break
	if d >= 0: _pad_on()
	if ui.panel_open(): d = -1
	if d != _pad_dir:
		if d >= 0 or input_dir == _pad_dir: input_dir = d
		_pad_dir = d

func _pad_button(e: InputEventJoypadButton) -> void:
	_pad_on()
	var b := e.button_index
	if ui.menu_is_open() or ui.panel_open():
		if e.pressed and b in [JOY_BUTTON_B, JOY_BUTTON_START] and not (b == JOY_BUTTON_START and ui.panel_open()):
			ui.close_panels(); get_viewport().set_input_as_handled()
		return
	if state != "play":
		if get_viewport().gui_get_focus_owner() == null: ui.focus_first(ui.title_layer)
		return
	if b == JOY_BUTTON_A: input_act = e.pressed; return
	if not e.pressed: return
	match b:
		JOY_BUTTON_B: toggle_run()
		JOY_BUTTON_X: use_skill(0)
		JOY_BUTTON_Y: use_skill(1)
		JOY_BUTTON_LEFT_STICK: use_skill(2)
		JOY_BUTTON_RIGHT_STICK: use_skill(3)
		JOY_BUTTON_LEFT_SHOULDER: quick_use("hp")
		JOY_BUTTON_RIGHT_SHOULDER: quick_use("mp")
		JOY_BUTTON_START: ui.open_menu("gear")
		JOY_BUTTON_BACK: ui.open_world()

func _input(ev: InputEvent) -> void:
	if ev is InputEventJoypadButton: _pad_button(ev)
	elif ev is InputEventJoypadMotion and absf(ev.axis_value) > .5: _pad_on()

# ───────── 키보드 (PC 테스트용) ─────────
func _unhandled_input(ev: InputEvent) -> void:
	if state != "play" or not (ev is InputEventKey): return
	var k := {KEY_DOWN: 0, KEY_LEFT: 1, KEY_RIGHT: 2, KEY_UP: 3, KEY_S: 0, KEY_A: 1, KEY_D: 2, KEY_W: 3}
	var e := ev as InputEventKey
	if k.has(e.keycode):
		if e.pressed: input_dir = k[e.keycode]
		elif input_dir == k[e.keycode]: input_dir = -1
	if e.keycode == KEY_SPACE or e.keycode == KEY_Z: input_act = e.pressed
	if e.pressed and not e.echo and e.keycode == KEY_SHIFT: toggle_run()
	if e.pressed and e.keycode == KEY_ESCAPE: ui.close_panels()
	if e.pressed and e.keycode == KEY_I: ui.open_menu("gear")
	if e.pressed and e.keycode == KEY_C: ui.open_menu("stat")
	if e.pressed and e.keycode == KEY_M: ui.open_world()

# ───────── 자동 화면 찍기 (확인용: BUYEO_SHOT=폴더 로 실행) ─────────
func _enter_tree() -> void:
	if OS.get_environment("BUYEO_SHOT") != "": call_deferred("_shots")
	if OS.get_environment("BUYEO_BOT") != "":
		bot = preload("res://scripts/bot.gd").new(); bot.g = self; add_child.call_deferred(bot)

func _snap(dir: String, name: String) -> void:
	await get_tree().create_timer(1.2).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(dir + "/" + name + ".png")

# 움직이는 그림용 연속 장면 (n장, 간격 ms) → 서버가 GIF로 묶음
func _frames(dir: String, name: String, n := 30, gap := 100) -> void:
	DirAccess.make_dir_recursive_absolute(dir + "/gif_" + name)
	for i in n:
		await get_tree().create_timer(gap / 1000.0).timeout
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(dir + "/gif_%s/%03d.png" % [name, i])

func _auto_hit(n: int) -> void:
	for k in n:
		act_cd = 0; do_action()
		await get_tree().create_timer(0.38).timeout

func _shots() -> void:
	var dir := OS.get_environment("BUYEO_SHOT")
	await get_tree().create_timer(1.0).timeout
	await _snap(dir, "01_title")
	ui.title_menu.get_child(ui.title_menu.get_child_count() - 1).emit_signal("pressed")
	ui.name_edit.text = "주몽"
	await _snap(dir, "02_create")
	ui._on_start()
	if OS.has_environment("BUYEO_NEW"):   # 새 지역·의뢰 화면만
		if OS.get_environment("BUYEO_NEW") == "boss":
			for t in [["geumgang", "sangun"], ["dogul_2", "dogul_boss"], ["haejeok_2", "haejeok_boss"]]:
				var bs: Dictionary = maps[t[0]].spawns.filter(func(q): return q.mon == t[1])[0]; pl.lv = 30; pl.maxHp = 972; pl.hp = 972; pl.qi = 1
				var spot := Vector2i(int(bs.x), int(bs.y))
				for v: Vector2i in [Vector2i(-2, 1), Vector2i(2, 1), Vector2i(-2, 0), Vector2i(2, 0), Vector2i(0, 2)]: if maps[t[0]].solid[spot.y + v.y][spot.x + v.x] == "0": spot += v; break
				enter_map(t[0], spot.x, spot.y, 0, true)
				for m in mons: if m.id == t[1]: m.dir = 1; m.next = now + 99999.0; m.x = int(bs.x); m.y = int(bs.y); m.fx = float(m.x); m.fy = float(m.y)
				await get_tree().create_timer(3.2 if t[1] == "sangun" else .4).timeout; await _snap(dir, "b_" + t[1])
			get_tree().quit(); return
		if OS.get_environment("BUYEO_NEW") == "story":   # 이야기 장면 녹화(0.5초마다 한 장)
			pl.lv = 35; pl.maxHp = 972; pl.hp = 972; pl.eq.weapon = "haeryong_sword"; pl.qi = 0; while G.QUESTS[int(pl.qi)].id != "sangun": pl.qi = int(pl.qi) + 1
			for q in G.QUESTS.slice(0, int(pl.qi)): pl.qd.append(q.id)
			var nn := [0]; var rec := func(tag: String):
				var w0 := 0
				while (scene.on or w0 < 60) and nn[0] < 1400:   # 초당 10장
					for z in 3: await get_tree().process_frame
					await RenderingServer.frame_post_draw; w0 += 1; get_viewport().get_texture().get_image().save_jpg(dir + "/s%04d_%s.jpg" % [nn[0], tag], .9); nn[0] += 1
			var only2 := OS.get_environment("BUYEO_ONLY")
			for t in [] if not only2 in ["", "boss"] else [["sangun", "geumgang", "sangun"], ["shark", "haejeok_2", "haejeok_boss"]]:
				pl.qi = 0; while G.QUESTS[int(pl.qi)].id != t[0]: pl.qi = int(pl.qi) + 1
				pl.qon = true; pl.qcnt = 0; var bq: Dictionary = maps[t[1]].spawns.filter(func(q): return q.mon == t[2])[0]; pl.dead = false; pl.hp = 972
				enter_map(t[1], int(bq.x) + 2, int(bq.y), 1, true); await get_tree().create_timer(.3).timeout
				for m in mons: if m.id == t[2]: m.x = int(bq.x); m.y = int(bq.y); m.fx = float(m.x); m.fy = float(m.y); m.t = 1.0; kill_mon(m); break
				await rec.call(t[0])
			for t in ([only2] if not only2 in ["", "boss"] else ([] if only2 == "boss" else ["home", "feast"])):
				pl.qi = 0; while G.QUESTS[int(pl.qi)].id != t: pl.qi = int(pl.qi) + 1
				if t == "feast": pl.qd.append("home")
				pl.qon = true; pl.qcnt = 1; enter_map("sabi", 56, 28, 3, true); quest_complete(); await rec.call(t)
			enter_map("sabi", 56, 18, 3, true); await get_tree().create_timer(1.0).timeout; await _snap(dir, "s_after"); print("장면 끝 qi=", pl.qi, " on=", scene.on); get_tree().quit(); return
		if OS.get_environment("BUYEO_NEW") == "skill":   # 기술 스무 개를 한 번씩
			pl.lv = 36; pl.maxHp = 9999; pl.hp = 5000; pl.maxMp = 9999; pl.eq.weapon = "haeryong_sword"; pl.qi = 1; pl.int = 60; pl.str = 60; pl.dex = 50
			for jb in ["warrior", "rogue", "mage", "priest"]:
				pl.job = jb; pl.skills = []; _learn_skills(); enter_map("geumgang", 38, 17, 2, true); mons = mons.filter(func(m): return m.id == "jaetwolf"); for m in mons: m.home = Vector2i(38, 17)
				for i in pl.skills.size():
					pl.mp = 9999; pl.hp = 5000; act_cd = 0; skill_fx.clear(); buffs = {}; pl.x = 38; pl.y = 17; pl.dir = 2; pe.t = 1.0; var pz := [Vector2i(39, 17), Vector2i(37, 17), Vector2i(38, 18), Vector2i(40, 18), Vector2i(36, 16)]
					for j in mini(5, mons.size()):
						var m: Dictionary = mons[j]; m.x = pz[j].x + (1 if j == 0 and G.SKILLS[pl.skills[i]].kind in ["ranged", "leap", "strike"] else 0); m.y = pz[j].y; m.fx = float(m.x); m.fy = float(m.y); m.t = 1.0; m.hp = 9999; m.aggro = true; m.atk_t = now + 9999.0; m.next = now + 9999.0
					var h0 := mons.map(func(m): return int(m.hp))
					await get_tree().create_timer(.1).timeout; use_skill(i)
					for z in 5: await get_tree().process_frame
					await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_png(dir + "/k_%s_%d_%s.png" % [jb, i, pl.skills[i]])
					print("끝 ", G.SKILLS[pl.skills[i]].name, " 피해 ", range(mons.size()).map(func(q): return h0[q] - int(mons[q].hp)))
			ui.open_menu("stat"); await _snap(dir, "u_stat"); get_tree().quit(); return
		if OS.get_environment("BUYEO_NEW") == "face":   # 대화창 얼굴·글 넘침
			pl.qi = 1
			for k in (G.NPCS if not OS.has_environment("BUYEO_ONLY") else ["shrine", "chief"]):
				var mp2 := ""; for mk in maps: if maps[mk].get("npcs", []).any(func(q): return q[0] == k): mp2 = mk
				if mp2 == "": print("없음 ", k); continue
				enter_map(mp2, int(pl.x), int(pl.y), 0, true)
				for n in npcs: if n.id == k: ui.open_dialog(n); await get_tree().create_timer(.1).timeout; await _snap(dir, "f_" + k); ui.close_panels(); break
			for qi2 in G.QUESTS.size():   # 가장 긴 글만 골라 확인
				var q3: Dictionary = G.QUESTS[qi2]; if (q3.start as String).length() < 46: continue
				pl.qi = qi2; pl.qon = false; var mp3 := ""; for mk in maps: if maps[mk].get("npcs", []).any(func(z): return z[0] == q3.giver): mp3 = mk
				enter_map(mp3, int(pl.x), int(pl.y), 0, true)
				for n in npcs: if n.id == q3.giver: ui.open_dialog(n); await get_tree().create_timer(.1).timeout; await _snap(dir, "q_" + q3.id); ui.close_panels(); break
			get_tree().quit(); return
		if OS.get_environment("BUYEO_NEW") == "blade":
			pl.lv = 30; pl.maxHp = 972; pl.hp = 972; pl.qi = 1
			for gd in ["m", "f"]:
				pl.gender = gd
				for w in ["wood_sword", "bronze_sword", "iron_sword", "ring_sword", "chil_sword", "yongbong_sword", "geumdong_sword", "sangun_sword", "haeryong_sword"]:
					pl.eq.weapon = w; enter_map("ungjin", 41, 35, 0 if gd == "m" else 1, true); await get_tree().create_timer(.35).timeout; await _snap(dir, "w_%s_%s" % [gd, w])
			pl.gender = "m"; enter_map("ungjin", 38, 45, 0, true); await get_tree().create_timer(3.4).timeout; await _snap(dir, "x_tree")
			for t in [["dogul_2", "dogul_boss"], ["haejeok_2", "haejeok_boss"]]:
				var bz: Dictionary = maps[t[0]].spawns.filter(func(q): return q.mon == t[1])[0]; pl.maxHp = 99999; pl.hp = 99999; enter_map(t[0], int(bz.x), int(bz.y) + 1, 0, true); await get_tree().create_timer(.4).timeout; await _snap(dir, "x_" + t[1])
			get_tree().quit(); return
		if OS.get_environment("BUYEO_NEW") == "look":
			for mid in maps:
				if String(mid).begins_with("in_"): continue
				map = maps[mid]; print("끝 이정표 ", map.name, " → ", _sign_text())
			pl.lv = 9; pl.eq.weapon = "ring_sword"
			for t in [["ungjin", 45, 36], ["ungjin", 40, 34], ["gogunsan", 38, 26], ["ungjin", 30, 35]]:
				enter_map(t[0], t[1], t[2], 3, true); await get_tree().create_timer(.3).timeout; act_cd = 0; do_action(); await _snap(dir, "l_%s_%d" % [t[0], t[1]]); ui.close_panels()
			get_tree().quit(); return
		if OS.get_environment("BUYEO_NEW") == "newq":   # 새 의뢰 대화창 + 찾을 물건
			pl.lv = 34; ui.visible = true
			for qi2 in G.QUESTS.size():
				var q3: Dictionary = G.QUESTS[qi2]; if not q3.id in ["wolfq", "cargo", "snakesea", "arrows", "loot", "seal"]: continue
				pl.qi = qi2; pl.qon = false; pl.qcnt = 0; var sp3 := npc_spot(q3.giver, q3.get("at"))
				enter_map(sp3[0], sp3[1].x, sp3[1].y + 1, 3, true); ui.log_msg("")
				for n in npcs: if n.id == q3.giver and int(n.x) == sp3[1].x and int(n.y) == sp3[1].y: ui.open_dialog(n); await get_tree().create_timer(.3).timeout; await _snap(dir, "w_" + q3.id); ui.close_panels(); break
				if q3.kind == "find": pl.qon = true; pl.qf = []; enter_map(q3.spots[0][0], int(q3.spots[0][1]), int(q3.spots[0][2]) + 1, 3, true); await get_tree().create_timer(3.0).timeout; await _snap(dir, "x_" + q3.id)
			get_tree().quit(); return
		if OS.get_environment("BUYEO_NEW") == "deco":
			pl.lv = 30; pl.maxHp = 972; pl.hp = 972; pl.qi = 1
			for t in [] if OS.has_environment("BUYEO_ONLY") else [["sabi", 53, 34], ["ungjin", 39, 35], ["gogunsan", 38, 10], ["geumgang", 30, 34], ["gogunsan", 50, 45], ["ungjin", 24, 32], ["ungjin", 42, 45], ["ungjin", 36, 39], ["ungjin", 12, 47], ["geumgang", 37, 21], ["geumgang", 18, 39], ["geumgang", 62, 29], ["gogunsan", 36, 6], ["gogunsan", 45, 28], ["gogunsan", 27, 25]]:
				pl.dead = false; pl.hp = 972; enter_map(t[0], t[1], t[2], 0, true); await get_tree().create_timer(.5).timeout; await _snap(dir, "d_%s_%d_%d" % t)
			for id in ["haejeok_1", "haejeok_2", "bear_3", "snake_2", "tomb_1", "dogul_2"]:
				enter_map(id, int(maps[id].start.x), int(maps[id].start.y), 0, true); amb.visible = false; set_process(false); ui.visible = false; var z9 := cam.zoom
				var f9: float = minf(2340.0 / (map.w * T), 1080.0 / (map.h * T)); cam.zoom = Vector2(f9, f9); cam.position = Vector2(map.w, map.h) * T / 2.0; cam.reset_smoothing(); _update_chunks(true); await get_tree().create_timer(.3).timeout; _update_chunks(true); await _snap(dir, "e_" + id); ui.visible = true; set_process(true); cam.zoom = z9
			for kb in ["house", "fisher"]:
				var hb: Array = maps.sabi.blds.filter(func(q): return q[0] == kb)[0 if kb == "house" else 1]
				enter_map("sabi", int(hb[1]) + int(hb[3]) / 2, int(hb[2]) + int(hb[4]), 3, true); await get_tree().create_timer(.4).timeout; try_step(3); await get_tree().create_timer(1.1).timeout; await _snap(dir, "k_" + kb)
			get_tree().quit(); return
		pl.dead = false; pl.hp = pl.maxHp
		var z0: Vector2 = cam.zoom
		for t in [["ungjin", 41, 35], ["ungjin", 41, 15], ["ungjin", 67, 30], ["ungjin", 22, 30], ["ungjin", 12, 48], ["geumgang", 38, 17], ["geumgang", 30, 34], ["geumgang", 62, 27], ["geumgang", 54, 48], ["gogunsan", 35, 9], ["gogunsan", 35, 24], ["gogunsan", 49, 42], ["dogul_1", 20, 24], ["dogul_2", 32, 9], ["haejeok_1", 19, 24], ["haejeok_2", 6, 10], ["sabi", 53, 35]]:
			pl.dead = false; pl.lv = 30; pl.maxHp = 99999; pl.hp = 99999; pl.qi = 1; enter_map(t[0], t[1], t[2], 0, true); await get_tree().create_timer(1.3).timeout; await _snap(dir, "n_%s_%d_%d" % t)
		pl.dead = false; pl.lv = 1; pl.maxHp = 50; pl.hp = 50
		for t in ["ungjin", "geumgang", "gogunsan"]:   # 전체 모습
			enter_map(t, 36, 27, 0, true); set_process(false); ui.visible = false
			var f: float = minf(2340.0 / (map.w * T), 1080.0 / (map.h * T)); cam.zoom = Vector2(f, f); cam.position = Vector2(map.w, map.h) * T / 2.0; cam.reset_smoothing()
			_update_chunks(true); await get_tree().create_timer(.4).timeout; _update_chunks(true); await _snap(dir, "a_" + t); ui.visible = true; set_process(true); cam.zoom = z0
		enter_map("sabi", 56, 30, 0, true); ui.open_world(); await _snap(dir, "u_world"); ui.close_panels(); pl.lv = 9; ui.open_board(); await _snap(dir, "u_board"); side_take(board_offers()[0]); ui.close_panels()
		pl.qd = ["rabbit", "nabi", "squirrel", "lunch", "pancake", "chicks", "muwu"]; pl.qi = 7; ui.chapter(cur_quest()); await get_tree().create_timer(.5).timeout; await _snap(dir, "u_chapter")
		ui.open_menu("quest"); await _snap(dir, "u_quest"); ui.close_menu(); for old in [{"name": "a", "qi": 5, "qon": true}, {"name": "b", "qi": 5, "qv": 2}, {"name": "c", "qi": 22, "qv": 2}]:   # 예전 저장이 이어지는지
			var md := _migrate(old); print("끝낸 의뢰 ", (md.qd as Array).size(), " → 다음: ", G.QUESTS[int(md.qi)].title)
		print("새 지역 끝"); get_tree().quit(); return
	# 문 드나들기 확인 (BUYEO_DOOR 면 이것만)
	if OS.has_environment("BUYEO_DOOR"):
		pl.dead = false; pl.hp = pl.maxHp
		var gi := [0]; var ggrab := func(lim: int, dd: int, stop: int):
			for k in lim:
				if int(pl.y) != stop and pe.t >= 1.0: input_dir = dd; try_step(dd)
				elif int(pl.y) == stop: input_dir = -1
				await RenderingServer.frame_post_draw
				get_viewport().get_texture().get_image().get_region(Rect2i(720, 60, 900, 900)).save_jpg(dir + "/gate_%03d.jpg" % gi[0], .88); gi[0] += 1
		var only := OS.get_environment("BUYEO_DOOR")   # 1=전부, gate=성문만, 건물 이름=그 건물만
		for go in [] if DOOR.has(only) and only != "gate" else [[26, 3, 19], [19, 0, 27]]:
			enter_map("sabi", 56, go[0], go[1], true); await get_tree().create_timer(.8).timeout
			await ggrab.call(110, go[1], go[2]); input_dir = -1; print("성문 끝 ", pl.x, ",", pl.y, " v=", doors.filter(func(q): return q.b[0] == "gate")[0].v)
		if OS.get_environment("BUYEO_DOOR") == "gate": get_tree().quit(); return
		for bd in maps.sabi.blds:
			if bd[0] == "gate" or (DOOR.has(only) and bd[0] != only): continue
			if not DOOR.has(bd[0]) or (bd[0] == "shop" and int(bd[1]) > 50): continue
			var ddx := int(bd[1]) + int(bd[3]) / 2; var ddy := int(bd[2]) + int(bd[4])
			enter_map("sabi", ddx, ddy, 3, true); await get_tree().create_timer(.8).timeout
			if doors.is_empty(): print("문 없음 ", bd); continue
			var i := [0]; var grab := func(lim: int):
				for k in lim:
					await RenderingServer.frame_post_draw
					get_viewport().get_texture().get_image().get_region(Rect2i(820, 60, 700, 760)).save_jpg(dir + "/%s_%03d.jpg" % [bd[0], i[0]], .88); i[0] += 1
			try_step(3); await grab.call(66 if DOOR[bd[0]].spd < .8 else 88)
			await get_tree().create_timer(2.2).timeout
			if not map.get("interior", false): print("못 들어감 ", bd)
			pl.dir = 0; pl.x = IN_W / 2; pl.y = IN_H - 1; pe.fx = float(pl.x); pe.fy = float(pl.y); pe.t = 1.0; arrive(); await grab.call(66 if DOOR[bd[0]].spd < .8 else 88)
			await get_tree().create_timer(.8).timeout; print(bd[0], " 끝 ", map.id, " ", pl.x, ",", pl.y, " fading=", fading, " par=", player_node.get_parent() == ents)
		get_tree().quit(); return
	for s in [["03_start", "sabi", 56, 27], ["05_market", "sabi", 53, 43], ["09_beach", "sabi", 15, 58], ["11_homes", "sabi", 52, 62], ["12_temple", "sabi", 75, 54], ["13_palace", "sabi", 56, 19], ["14_noble", "sabi", 80, 37], ["10_field", "baekma", 58, 12], ["06_buso", "busosan", 40, 10], ["07_getbeol", "getbeol", 30, 20], ["08_jat", "jat_1", 19, 27], ["04_tomb", "tomb_2", 24, 24]]:
		enter_map(s[1], s[2], s[3], 0, true)
		await _snap(dir, s[0])
	enter_map("sabi", 56, 27, 0, true); await get_tree().create_timer(1.0).timeout
	await _frames(dir, "village", 36, 110)
	for k in maps.keys():
		if String(k).begins_with("in_sabi"): enter_map(k, 5, 5, 3, true); await _snap(dir, "10c_in_" + String(maps[k].npcs[0][0]))
	# 사냥터 확인
	for hh in [["baekma", "40_herd_a"], ["busosan", "41_herd_b"], ["getbeol", "42_herd_c"], ["fox_1", "43_cave"]]:
		enter_map(hh[0], 35 if hh[0] != "fox_1" else 19, 25, 0, true)
		for n in npcs:
			if n.has("mate"): pl.x = n.x + 2; pl.y = n.y + 1; pe.fx = float(pl.x); pe.fy = float(pl.y); break
		await get_tree().create_timer(5.0).timeout; await _snap(dir, hh[1])
	enter_map("baekma", 20, 10, 0, true); gold_next = true
	var gs: Dictionary = map.spawns[0]; _spawn_mon(gs); var gm: Dictionary = mons[-1]
	pl.x = gm.x + 2; pl.y = gm.y; pe.fx = float(pl.x); pe.fy = float(pl.y); gm.next = now + 99999
	drops.append({"x": gm.x + 4, "y": gm.y, "id": "iron_sword__2", "n": 1, "q": 2, "t0": now}); drops.append({"x": gm.x + 6, "y": gm.y + 1, "id": "leather__3", "n": 1, "q": 3, "t0": now}); drops.append({"x": gm.x + 2, "y": gm.y + 2, "id": "wood_shield", "n": 1, "q": 1, "t0": now})
	await _snap(dir, "44_gold")
	pl.x = gm.x + 4; pl.y = gm.y; pe.fx = float(pl.x); pick_up(); await _snap(dir, "45_get")
	pl.inv = pl.inv.filter(func(v): return v.id != "iron_sword__2")
	# 걷기·창·짐승 크기 확인
	pl.dead = false; pl.hp = pl.maxHp
	enter_map("sabi", 68, 60, 0, true); pl.inv.append({"id": "makgeolli", "n": 3})
	for nm in ["jumo", "v_child"]:
		talk({"id": nm, "def": G.NPCS[nm], "li": 0, "dir": 0, "talking": 0.0, "say_t": 0.0, "home": Vector2i(0, 0), "x": 0, "y": 0}); await _snap(dir, "50_dlg_" + nm)
	ui.open_shop("jumo", "buy") if G.SHOPS.has("jumo") else ui.open_shop(G.SHOPS.keys()[0], "buy"); await _snap(dir, "51_shop"); ui.open_shop(G.SHOPS.keys()[0], "sell"); await _snap(dir, "52_sell"); ui.close_panels()
	enter_map("baekma", 24, 14, 0, true)
	for m in mons: m.node.queue_free()
	mons.clear(); for n in npcs: n.node.visible = false
	var Z0 := ["rat", "squirrel", "rabbit", "kkwong", "dukkeobi", "snake", "neoguri", "sudal", "salkwaengi", "fox", "wild_dog", "ojeori", "bakjwi", "galmaegi", "kkotge", "gaetgajae", "gorani", "wolf", "bulyeou", "seasnake", "big_squirrel", "old_squirrel", "baeksa", "sekkori", "boar", "bear_m", "bear", "heukgom", "muneo", "jinmyosu", "haegol_byeongsa"]
	for i in Z0.size():
		_spawn_mon({"mon": Z0[i], "n": 1, "x": pl.x, "y": pl.y - 1, "w": 1, "h": 1}) if false else _zoo(Z0[i], i)
	ui.play_ui.visible = false; await _snap(dir, "53_size"); ui.play_ui.visible = true
	enter_map("sabi", 60, 60, 3, true); pl.gender = "m"
	pl.dead = false; pl.hp = pl.maxHp
	for d in 4:
		pl.dir = d; await _snap(dir, "54_dir%d" % d)
	place_name()
	for q in _doors.sabi: if q[1] == "수성당": enter_map("sabi", q[0].x, q[0].y + 2, 0, true); await _snap(dir, "56_place")
	enter_map("sabi", 60, 60, 3, true)
	for i in 8:
		pl.dir = 2; pe.fx = float(pl.x); pl.x += 1; pe.t = 0.0; await get_tree().create_timer(.1).timeout; await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(dir + "/55_walk%d.png" % i); pe.t = 1.0
	# 새 이야기·동물·도감 확인
	enter_map("sabi", 68, 59, 3, true)
	for n in npcs: if absi(n.x - 68) < 6 and absi(n.y - 59) < 6: say(n, S.chat[n.id][0], 9000); break
	for p in pets: if absi(p.x - 68) < 4: pet_touch(p); break
	await get_tree().create_timer(.4).timeout; await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(dir + "/30_pets.png")
	pl.qi = 1; pl.qon = false; enter_map("sabi", 63, 30, 3, true); await _snap(dir, "31_mark")
	for n in npcs: if quest_is(n): talk(n)
	await _snap(dir, "32_nabi"); quest_accept(); ui.close_panels(); enter_map("sabi", 15, 49, 3, true); await _snap(dir, "33_find")
	for id in ["rabbit", "squirrel", "fox", "gorani", "snake", "kkwong", "old_squirrel"]: pl.dexk[id] = 7
	pl.dexk.rabbit = 31; pl.dexi.herb = 1; pl.qi = 4; pl.qon = true; ui.dex_sel = "fox"
	ui.open_menu("dex"); await _snap(dir, "34_dex"); ui.open_menu("quest"); await _snap(dir, "35_story"); ui.close_menu()
	pl.qi = 0; pl.qon = false; pl.dexk = {}
	enter_map("sabi", 56, 27, 0, true)
	for n in npcs:
		if n.id == "chief": talk(n)
	await _snap(dir, "11_dialog")
	ui.open_world(); await _snap(dir, "12_world")
	ui.open_equip(); await _snap(dir, "13_equip")
	ui.close_panels()
	input_dir = 2; await get_tree().create_timer(1.0).timeout; input_dir = -1
	await _snap(dir, "14_walk")
	# 전투 확인: 솔숲에서 몬스터 하나를 바로 오른쪽에 세우고 때림
	enter_map("baekma", 48, 52, 2, true); pl.eq.weapon = "wood_sword"
	var m: Dictionary = mons[0]
	for o in mons:
		if o.id == "squirrel": m = o
	m.x = 49; m.y = 52; m.fx = 49.0; m.fy = 52.0; m.t = 1.0; m.next = now + 99999
	drops.append({"x": 48, "y": 53, "id": "money", "n": 12}); drops.append({"x": 47, "y": 52, "id": "pine_nut", "n": 1})
	# 싸움 움직이는 그림: 3연타·치명타·몬스터 공격 예고
	m.hp = 9999; m.aggro = true; m.atk_t = now + 300
	_auto_hit(9)
	await _frames(dir, "fight", 40, 90)
	m.hp = int(m.def.hp); m.aggro = false; m.next = now + 99999; pl.hp = pl.maxHp
	for k in 3:
		act_cd = 0; do_action(); await get_tree().create_timer(0.3).timeout
	act_cd = 0; do_action(); await get_tree().create_timer(0.12).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(dir + "/15a_swing.png")
	m.atk_t = 0; await get_tree().create_timer(0.3).timeout
	await _snap(dir, "15_fight")
	gain_exp(exp_need(pl.lv)); await get_tree().create_timer(0.3).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(dir + "/16_levelup.png")
	ui.open_bag(1); await _snap(dir, "17_bag")
	ui.show_item_pop(0); await _snap(dir, "17b_pop")
	ui.close_panels(); ui.open_menu("quest"); await _snap(dir, "17c_quest")
	ui.open_shop("tavern", "buy"); await _snap(dir, "18_shop")
	ui.close_panels()
	player_die(m); await _snap(dir, "19_ghost")
	revive()
	# 직업·기술 확인: 5레벨로 올려 술사 입문 → 불씨
	while int(pl.lv) < 5: gain_exp(exp_need(pl.lv))
	enter_map("sabi", 56, 30, 3, true)
	for n in npcs:
		if n.id == "m_mage": talk(n)
	ui.open_job("mage"); await _snap(dir, "20_job")
	join_job("mage"); ui.close_panels()
	enter_map("baekma", 36, 10, 2, true)
	var t: Dictionary = mons[0]
	t.x = 52; t.y = 52; t.fx = 52.0; t.fy = 52.0; t.t = 1.0; t.next = now + 99999
	use_skill(0); await get_tree().create_timer(0.08).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(dir + "/21_skill.png")
	ui.open_menu("stat"); await _snap(dir, "22_skills")
	ui.open_menu("set"); await _snap(dir, "25_settings")
	ui.open_menu("av"); await _snap(dir, "25b_av")
	pl.qi = 0; quest_accept(); for k in 5: quest_on_kill("rabbit")
	enter_map("sabi", 56, 27, 3, true); ui.close_panels()
	for n in npcs:
		if n.id == "chief": talk(n)
	await _snap(dir, "23_quest_ready")
	ui.open_storage(); await _snap(dir, "24_storage")
	get_tree().quit()

