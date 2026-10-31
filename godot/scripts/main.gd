extends Node2D
## 부여전기 — 게임 본체 (월드·이동·NPC·몬스터·분위기). 화면 UI는 ui.gd

const T := 48
const CHUNK := 16
const WALK_MS := 250.0   # 걷기: 한 칸에 0.25초 (바람의나라보다 살짝 빠르게)
const RUN_MS := 160.0    # 달리기
const DIRS := [Vector2i(0, 1), Vector2i(-1, 0), Vector2i(1, 0), Vector2i(0, -1)] # 아래 왼 오른 위
const CLOTH_COLORS := ["#4a7ab0", "#b5523b", "#3f8a5a", "#8a5aa8"]
const SAVE_PATH := "user://save.json"

var G: Dictionary = {}          # game.json (ITEMS, NPCS, MONSTERS ...)
var maps: Dictionary = {}       # id → 맵 데이터
var map: Dictionary = {}
var state := "title"
var now := 0.0                  # ms
var pl: Dictionary = {}
var pe := {"fx": 0.0, "fy": 0.0, "t": 1.0, "swing": -9999.0}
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

# ───────── 시작 ─────────
func _ready() -> void:
	randomize()
	G = _load_json("res://data/game.json")
	for id in ["buyeo", "solsup", "namfield", "westhill", "eastroad", "gungnae"]:
		maps[id] = _load_json("res://data/map_%s.json" % id)
	ground_layer = Node2D.new(); ground_layer.z_index = -20; add_child(ground_layer)
	ground_fx = Node2D.new(); ground_fx.z_index = -15; ground_fx.draw.connect(_draw_ground_fx); add_child(ground_fx)
	flat_layer = Node2D.new(); flat_layer.z_index = -10; add_child(flat_layer)
	ents = Node2D.new(); ents.y_sort_enabled = true; add_child(ents)
	fx = Node2D.new(); fx.z_index = 20; fx.draw.connect(_draw_fx); add_child(fx)
	cam = Camera2D.new(); add_child(cam); cam.make_current()
	ui = preload("res://scripts/ui.gd").new(); ui.game = self; add_child(ui)
	get_viewport().size_changed.connect(_update_zoom)
	_update_zoom()
	pl = new_player()
	enter_map("buyeo", int(maps.buyeo.start.x), int(maps.buyeo.start.y), 0, true)
	ui.show_title(load_save() != null)

func _load_json(p: String) -> Variant:
	return JSON.parse_string(FileAccess.get_file_as_string(p))

func tex(path: String) -> Texture2D:
	if not tex_cache.has(path):
		tex_cache[path] = load(path) if ResourceLoader.exists(path) else null
	return tex_cache[path]

func new_player() -> Dictionary:
	return {"name": "나그네", "gender": "m", "color": 0, "job": "peasant", "lv": 1, "exp": 0,
		"hp": 50, "maxHp": 50, "mp": 20, "maxMp": 20, "str": 5, "dex": 5, "int": 5, "con": 5, "money": 100,
		"inv": [{"id": "acorn", "n": 5}, {"id": "herb", "n": 3}, {"id": "return_bell", "n": 1}],
		"eq": {"weapon": "wood_sword", "helm": null, "armor": "hemp_cloth", "shield": null, "boots": "straw_shoes", "acc": null},
		"map": "buyeo", "x": 0, "y": 0, "dir": 0, "visited": ["buyeo"]}

func exp_need(lv: int) -> int:
	return int(floor(30.0 * pow(lv, 1.8)))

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
func mon_frames(key: String) -> Array:
	if MON_ART.is_empty(): MON_ART = JSON.parse_string(FileAccess.get_file_as_string("res://data/mon_art.json"))
	var ck := "mon:" + key
	if tex_cache.has(ck): return tex_cache[ck]
	var t := tex("res://img/mon/%s.png" % key)
	var out := []
	# 4줄(아래·왼·오른·위) × 걷기 n칸 (n 은 data/mon_art.json)
	var nf: int = int(MON_ART.get(key, 1))
	var fw := t.get_width() / float(nf); var fh := t.get_height() / 4.0
	for d in 4:
		var row := []
		for f in nf:
			var a := AtlasTexture.new(); a.atlas = t; a.region = Rect2(f * fw, d * fh, fw, fh); row.append(a)
		out.append(row)
	tex_cache[ck] = out
	return out

func player_key() -> String:
	return "player_%s_%d" % ["f" if pl.gender == "f" else "m", int(pl.color)]

# 사람/몬스터 노드: 원점 = 발밑(정렬 기준), 자식 스프라이트와 이름표
func make_actor(name_text: String, name_col: Color) -> Node2D:
	var n := Node2D.new()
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

const ART_K := 0.5   # 캐릭터·동물 그림은 2배 해상도 → 반으로 줄여 그림

func set_actor_frame(n: Node2D, t: Texture2D, flip := false, bob := 0.0) -> void:
	var s: Sprite2D = n.get_node("S")
	s.texture = t; s.flip_h = flip; s.scale = Vector2(ART_K, ART_K)
	var sz := t.get_size() * ART_K
	s.position = Vector2(T / 2.0 - sz.x / 2.0, 1 - sz.y - bob)   # 원점이 칸 아래 끝(-1)
	if n.has_node("L"): (n.get_node("L") as Label).position = Vector2(-80, 1 - sz.y - 18)

# ───────── 맵 진입 ─────────
func enter_map(id: String, x: int, y: int, dir: int, quiet := false) -> void:
	map = maps[id]
	pl.map = id; pl.x = x; pl.y = y; pl.dir = dir
	pe.fx = float(x); pe.fy = float(y); pe.t = 1.0
	_build_world()
	if not pl.visited.has(id): pl.visited.append(id)
	last_zone = zone_name()
	ui.set_zone(last_zone)
	var c := Vector2(x * T + T / 2.0, y * T + T / 2.0)
	cam.position = _clamp_cam(c)
	if state == "play" and not quiet:
		ui.log_msg("〈%s〉에 들어섰습니다." % map.name, Color("#ffd166"))
		ui.banner(map.name)

func _clear(n: Node) -> void:
	for c in n.get_children(): c.queue_free()

func _build_world() -> void:
	_clear(ground_layer); _clear(flat_layer); _clear(ents)
	chunk_nodes.clear(); anim_objs.clear(); torches.clear(); water_tiles.clear(); floats.clear(); parts.clear()
	var od: Dictionary = G.OBJ_DEF
	for o in map.objs:
		var kind: String = o[0]; var ox: int = o[1]; var oy: int = o[2]; var ow: int = o[3]
		var d: Dictionary = od.get(kind, {})
		var frames := []
		if kind == "waterfall": frames = [tex("res://img/obj/waterfall_0.png"), tex("res://img/obj/waterfall_1.png")]
		else: frames = [tex("res://img/obj/%s.png" % kind)]
		var t: Texture2D = frames[0]
		if t == null: continue
		var dx := (ox + ow / 2.0) * T - t.get_width() / 2.0
		var dy := (oy + 1) * T - t.get_height()
		var s := Sprite2D.new(); s.centered = false; s.texture = t
		if d.get("flat", 0):
			s.position = Vector2(dx, dy); flat_layer.add_child(s)
		else:
			var sy := oy * T + T - 1 + float(d.get("dy", 0))
			s.position = Vector2(dx, sy); s.offset = Vector2(0, dy - sy); ents.add_child(s)
		if frames.size() > 1: anim_objs.append([s, frames])
		if kind == "torch": torches.append(Vector2i(ox, oy))
	for b in map.blds:
		var t := tex("res://img/bld/%s.png" % b[0])
		if t == null: continue
		var by: int = b[2] + b[4]
		var s := Sprite2D.new(); s.centered = false; s.texture = t
		var sy := by * T - 1.0
		s.position = Vector2(b[1] * T, sy); s.offset = Vector2(0, by * T - t.get_height() - sy)
		ents.add_child(s)
		if b[5] != "":
			var l := Label.new(); l.text = b[5]
			l.add_theme_font_size_override("font_size", 13)
			l.add_theme_color_override("font_color", Color("#ffd166"))
			l.add_theme_color_override("font_outline_color", Color(0, 0, 0, .9)); l.add_theme_constant_override("outline_size", 4)
			l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; l.size = Vector2(200, 20)
			l.position = Vector2(b[3] * T / 2.0 - 100, s.offset.y + 14)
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
		var e := {"id": n[0], "def": def, "x": int(n[1]), "y": int(n[2]), "fx": float(n[1]), "fy": float(n[2]), "t": 1.0, "dir": int(n[3]),
			"home": Vector2i(n[1], n[2]), "next": now + randf() * 3000, "talking": 0.0, "node": node, "frames": char_frames("npc_" + n[0])}
		npcs.append(e)
	# 몬스터
	mons.clear()
	for sp in map.spawns:
		for i in int(sp.n): _spawn_mon(sp)
	# 플레이어
	player_node = make_actor(pl.name, Color.WHITE); ents.add_child(player_node)
	player_node.visible = state == "play"
	# 구름
	clouds.clear()
	for i in 4:
		clouds.append({"x": randf() * map.w * T, "y": randf() * map.h * T, "rx": 150 + randf() * 150, "ry": 78 + randf() * 60, "v": 12 + randf() * 12})
	_update_chunks(true)

func _spawn_mon(sp: Dictionary) -> void:
	for k in 40:
		var x := int(sp.x) + randi() % int(sp.w)
		var y := int(sp.y) + randi() % int(sp.h)
		if not blocked(x, y, null):
			var def: Dictionary = G.MONSTERS[sp.mon]
			var node := make_actor(def.name if def.get("boss", false) else "", Color("#ff8a6a")); ents.add_child(node)
			mons.append({"id": sp.mon, "def": def, "x": x, "y": y, "fx": float(x), "fy": float(y), "t": 1.0,
				"dir": randi() % 4, "next": now + randf() * 2000, "home": Vector2i(x, y), "node": node, "frames": mon_frames(def.sprite)})
			return

# ───────── 바닥 조각 (화면 근처만 불러옴) ─────────
func _update_chunks(force := false) -> void:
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

# ───────── 칸 판정 ─────────
func solid(x: int, y: int) -> bool:
	if x < 0 or y < 0 or x >= map.w or y >= map.h: return true
	return (map.solid[y] as String)[x] == "1"

func blocked(x: int, y: int, self_e) -> bool:
	if solid(x, y): return true
	if state == "play" and int(pl.x) == x and int(pl.y) == y and not (self_e is String and self_e == "pl"): return true
	for n in npcs:
		if n.x == x and n.y == y: return true
	for m in mons:
		if m != self_e and m.x == x and m.y == y: return true
	return false

func is_exit(x: int, y: int) -> Array:
	for e in map.exits:
		if e[0] == x and e[1] == y: return e
	return []

func zone_name() -> String:
	for z in map.zones:
		if pl.y >= z.y0 and pl.y <= z.y1: return z.name
	return map.name

# ───────── 이동 ─────────
func step_ms() -> float:
	return RUN_MS if pl.get("run", false) else WALK_MS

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
	if blocked(nx, ny, "pl"): return
	pe.fx = float(pl.x); pe.fy = float(pl.y); pl.x = nx; pl.y = ny; pe.t = 0.0

func arrive() -> void:
	var ex := is_exit(pl.x, pl.y)
	if ex.size() > 0:
		fade_to(func(): enter_map(ex[2], int(ex[3]), int(ex[4]), int(ex[5])))
		return
	var z := zone_name()
	if z != last_zone:
		last_zone = z; ui.set_zone(z); ui.banner(z)

func fade_to(cb: Callable) -> void:
	fading = true
	ui.fade(true)
	await get_tree().create_timer(0.26).timeout
	cb.call()
	ui.fade(false)
	await get_tree().create_timer(0.25).timeout
	fading = false

func do_action() -> void:
	if now < act_cd: return
	act_cd = now + 380
	var f: Vector2i = Vector2i(pl.x, pl.y) + DIRS[pl.dir]
	for n in npcs:
		if n.x == f.x and n.y == f.y: talk(n); return
	pe.swing = now
	for m in mons:
		if m.x == f.x and m.y == f.y:
			add_float(m.x, m.y, "Lv%d %s" % [m.def.lv, m.def.name], Color.WHITE)
			if not combat_notice:
				ui.log_msg("전투는 다음 빌드에서 열려요. 지금은 둘러보기만!", Color("#aaaaaa")); combat_notice = true

func talk(n: Dictionary) -> void:
	n.dir = [3, 2, 1, 0][pl.dir]; n.talking = now + 8000
	ui.open_dialog(n)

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
	var dt: float = min(50.0, delta * 1000.0); now += dt
	if map.is_empty(): return
	if state == "play":
		if pe.t < 1.0:
			pe.t = min(1.0, pe.t + dt / step_ms())
			if pe.t >= 1.0: arrive()
		if pe.t >= 1.0 and input_dir >= 0 and not fading and not ui.panel_open(): try_step(input_dir)
		if input_act and not ui.panel_open(): do_action()
		var target := Vector2(lerp(pe.fx, float(pl.x), pe.t) * T + T / 2.0, lerp(pe.fy, float(pl.y), pe.t) * T + T / 2.0)
		cam.position = _clamp_cam(cam.position.lerp(target, min(1.0, dt / 90.0)))
		ui.update_hud()
	elif state == "title":
		title_pan += dt * 0.012
		var c := Vector2(map.w * T / 2.0 + sin(title_pan / 40.0) * 180, map.h * T / 2.0 + cos(title_pan / 55.0) * 240)
		cam.position = _clamp_cam(c)
	_update_mons(dt); _update_npcs(dt); _update_atmos(dt)
	_update_chunks()
	_sync_nodes()
	ground_fx.queue_redraw(); fx.queue_redraw()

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
		set_actor_frame(player_node, char_frames(player_key())[pl.dir][fr])
	for n in npcs:
		var px: float = lerp(n.fx, float(n.x), n.t) * T; var py: float = lerp(n.fy, float(n.y), n.t) * T
		n.node.position = Vector2(px, py + T - 1)
		var fr: int = [1, 0, 2, 0][int(now / 140) % 4] if n.t < 1.0 else 0
		set_actor_frame(n.node, n.frames[n.dir][fr])
	for m in mons:
		var px: float = lerp(m.fx, float(m.x), m.t) * T; var py: float = lerp(m.fy, float(m.y), m.t) * T
		m.node.position = Vector2(px, py + T - 1)
		var row: Array = m.frames[m.dir]
		if row.size() == 1:
			# 그림이 방향마다 한 장 → 걸을 때 깡충깡충 흔들어 걷는 느낌
			var bob: float = abs(sin(m.t * PI * 2.0)) * 3.0 if m.t < 1.0 else 0.0
			set_actor_frame(m.node, row[0], false, bob)
		else:
			var fr: int = [1, 0, 2, 0][int(now / 120) % 4] if m.t < 1.0 else 0
			set_actor_frame(m.node, row[fr])
	for a in anim_objs:
		a[0].texture = a[1][int(now / 200) % a[1].size()]

func _update_mons(dt: float) -> void:
	for m in mons:
		if m.t < 1.0: m.t = min(1.0, m.t + dt / 320.0); continue
		if now < m.next: continue
		m.next = now + 700 + randf() * 1800
		if randf() < .35: continue
		var d := randi() % 4
		var nx: int = m.x + DIRS[d].x; var ny: int = m.y + DIRS[d].y
		if abs(nx - m.home.x) > 6 or abs(ny - m.home.y) > 6: continue
		m.dir = d
		if is_exit(nx, ny).size() > 0: continue
		if not blocked(nx, ny, m): m.fx = float(m.x); m.fy = float(m.y); m.x = nx; m.y = ny; m.t = 0.0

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
		if is_exit(nx, ny).size() > 0 or solid(nx, ny) or (pl.x == nx and pl.y == ny): continue
		var busy := false
		for o in npcs:
			if o != n and o.x == nx and o.y == ny: busy = true
		for m in mons:
			if m.x == nx and m.y == ny: busy = true
		if busy: continue
		n.fx = float(n.x); n.fy = float(n.y); n.x = nx; n.y = ny; n.t = 0.0

# ───────── 분위기 ─────────
func _update_atmos(dt: float) -> void:
	for c in clouds:
		c.x += c.v * dt / 1000.0; c.y += c.v * .3 * dt / 1000.0
		if c.x - c.rx > map.w * T: c.x = -c.rx; c.y = randf() * map.h * T
	var vs := view_size(); var tl := cam.position - vs / 2
	if map.fx != "none" and parts.size() < 26 and randf() < dt / 160.0:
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
	for w in water_tiles:
		if not r.has_point(w): continue
		var ph: int = (w.x * 37 + w.y * 91) % 100
		var t2: float = fmod(now / 1600.0 + ph / 100.0, 1.0)
		if t2 < .5:
			var a: float = sin(t2 * PI * 2) * .8
			ground_fx.draw_rect(Rect2(w.x * T + (ph % 30) + 8 + t2 * 10, w.y * T + ((ph * 7) % 32) + 8, 6, 2), Color(1, 1, 1, .55 * a))
	# 출구 빛
	var pt := tex("res://img/tile/portal_%d.png" % (int(now / 150) % 4))
	for e in map.exits:
		if r.has_point(Vector2i(e[0], e[1])) and pt: ground_fx.draw_texture(pt, Vector2(e[0] * T, e[1] * T))

func _draw_fx() -> void:
	if map.is_empty(): return
	var r := _view_rect_tiles()
	# 횃불 빛
	for t in torches:
		if not r.has_point(t): continue
		var c := Vector2(t.x * T + T / 2.0, (t.y + 1) * T - 62)
		var rr := 54 + sin(now / 90.0 + t.x) * 5
		for i in 6:
			var k := 1.0 - i / 6.0
			fx.draw_circle(c, rr * k, Color(1, .75, .35, .06))
	# 구름 그림자
	for c in clouds:
		_ellipse(Vector2(c.x, c.y), c.rx, c.ry, Color(.04, .08, .12, .10))
		_ellipse(Vector2(c.x + c.rx * .55, c.y - c.ry * .3), c.rx * .6, c.ry * .7, Color(.04, .08, .12, .10))
	# 낙엽·꽃잎
	for p in parts:
		var w := 6.0 if sin(now / 200.0 + p.ph) > 0 else 3.0
		fx.draw_rect(Rect2(round(p.x), round(p.y), w, 3), p.c)
	# 칼 휘두르기
	var sw: float = (now - pe.swing) / 200.0
	if state == "play" and sw >= 0 and sw < 1:
		var d: Vector2i = DIRS[pl.dir]
		var base := Vector2(lerp(pe.fx, float(pl.x), pe.t) * T, lerp(pe.fy, float(pl.y), pe.t) * T)
		var a0 := atan2(d.y, d.x)
		fx.draw_arc(base + Vector2(24 + d.x * 18, 18 + d.y * 18), 27, a0 - 1.2 + sw * 1.4, a0 - .2 + sw * 1.4, 12, Color(1, 1, 1, 1 - sw), 4.5)

func _ellipse(c: Vector2, rx: float, ry: float, col: Color) -> void:
	var pts := PackedVector2Array()
	for i in 24:
		var a := i / 24.0 * TAU
		pts.append(c + Vector2(cos(a) * rx, sin(a) * ry))
	fx.draw_colored_polygon(pts, col)

# ───────── 게임 시작 / 저장 ─────────
func start_game(is_new: bool) -> void:
	state = "play"
	if is_new:
		var s: Dictionary = maps.buyeo.start
		enter_map("buyeo", int(s.x), int(s.y), int(s.dir), true)
		ui.log_msg("%s님, 부여성에 오신 걸 환영합니다." % pl.name, Color("#ffd166"))
		ui.log_msg("왕궁 안 촌장(보라 옷, 절풍)에게 말을 걸어 보세요.", Color("#cccccc"))
		ui.banner(map.name)
	else:
		var m: String = pl.map if maps.has(pl.map) else "buyeo"
		map = maps[m]
		if solid(int(pl.x), int(pl.y)):
			var s: Dictionary = maps.buyeo.start
			enter_map("buyeo", int(s.x), int(s.y), int(s.dir))
		else: enter_map(m, int(pl.x), int(pl.y), int(pl.dir))
	player_node.visible = true
	save_game()

func save_game() -> void:
	if state != "play": return
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f: f.store_string(JSON.stringify(pl))

func load_save() -> Variant:
	if not FileAccess.file_exists(SAVE_PATH): return null
	var d = JSON.parse_string(FileAccess.get_file_as_string(SAVE_PATH))
	if d is Dictionary and d.has("name"): return d
	return null

func reset_save() -> void:
	DirAccess.remove_absolute(ProjectSettings.globalize_path(SAVE_PATH))
	get_tree().reload_current_scene()

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_WM_CLOSE_REQUEST: save_game()
	if what == NOTIFICATION_WM_GO_BACK_REQUEST: ui.close_panels()

var _save_t := 0.0
func _physics_process(delta: float) -> void:
	_save_t += delta
	if _save_t > 10: _save_t = 0; save_game()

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
	if e.pressed and e.keycode == KEY_I: ui.open_bag()
	if e.pressed and e.keycode == KEY_M: ui.open_world()

# ───────── 자동 화면 찍기 (확인용: BUYEO_SHOT=폴더 로 실행) ─────────
func _enter_tree() -> void:
	if OS.get_environment("BUYEO_SHOT") != "": call_deferred("_shots")

func _snap(dir: String, name: String) -> void:
	await get_tree().create_timer(1.2).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(dir + "/" + name + ".png")

func _shots() -> void:
	var dir := OS.get_environment("BUYEO_SHOT")
	await get_tree().create_timer(1.0).timeout
	await _snap(dir, "01_title")
	ui.title_menu.get_child(ui.title_menu.get_child_count() - 1).emit_signal("pressed")
	ui.name_edit.text = "주몽"
	await _snap(dir, "02_create")
	ui._on_start()
	for s in [["03_start", "buyeo", 63, 76], ["04_palace", "buyeo", 63, 46], ["05_tavern", "buyeo", 36, 96], ["06_north_gate", "buyeo", 63, 17], ["07_gungnae", "gungnae", 30, 22], ["08_solsup", "solsup", 48, 52], ["09_westhill", "westhill", 16, 90], ["10_eastroad", "eastroad", 123, 23]]:
		enter_map(s[1], s[2], s[3], 0, true)
		await _snap(dir, s[0])
	enter_map("buyeo", 63, 46, 0, true)
	for n in npcs:
		if n.id == "chief": talk(n)
	await _snap(dir, "11_dialog")
	ui.open_world(); await _snap(dir, "12_world")
	ui.open_equip(); await _snap(dir, "13_equip")
	ui.close_panels()
	input_dir = 2; await get_tree().create_timer(1.0).timeout; input_dir = -1
	await _snap(dir, "14_walk")
	get_tree().quit()
