extends CanvasLayer
# 이야기 장면: 위아래 검은 띠 + 아래 글, 화면을 누르면 다음으로. 장면 동안 짐승·조작·메뉴는 멈춤
var g                      # main.gd
var on := false
var focus = null           # 카메라가 볼 곳(월드 좌표). null 이면 주인공
var root: Control; var top_bar: ColorRect; var bot_bar: ColorRect; var txt: Label; var more: Label; var black: ColorRect; var night: ColorRect; var sky: Node2D; var skip_btn: Button
var _tap := false; var _skip := false
var extra: Array = []      # 장면용으로 부른 사람들
var works: Array = []      # 불꽃놀이 {p, t0, c, n}
var warm: Array = []       # 밤 장면 불빛 자리(월드)

func setup(game) -> void:
	g = game; layer = 30; visible = false
	root = Control.new(); root.set_anchors_preset(Control.PRESET_FULL_RECT); root.mouse_filter = Control.MOUSE_FILTER_STOP; add_child(root)
	root.theme = g.ui.root.theme
	night = _rect(Color.WHITE); var mm := CanvasItemMaterial.new(); mm.blend_mode = CanvasItemMaterial.BLEND_MODE_MUL; night.material = mm; night.visible = false   # 밤: 곱하기로 어둡게
	sky = Node2D.new(); root.add_child(sky); var ma := CanvasItemMaterial.new(); ma.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD; sky.material = ma; sky.draw.connect(_draw_sky); black = _rect(Color(0, 0, 0, 0))
	top_bar = _rect(Color.BLACK); top_bar.set_anchors_preset(Control.PRESET_TOP_WIDE); bot_bar = _rect(Color.BLACK); bot_bar.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	txt = g.ui.lbl("", 25, Color("#fff1cf"), g.ui.serif); txt.set_anchors_preset(Control.PRESET_BOTTOM_WIDE); txt.offset_top = -78; txt.offset_bottom = -8; txt.offset_left = 60; txt.offset_right = -60
	txt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; txt.vertical_alignment = VERTICAL_ALIGNMENT_CENTER; txt.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; txt.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(txt)
	more = g.ui.lbl("▼", 14, Color("#d9b45a")); more.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT); more.position += Vector2(-56, -34); root.add_child(more)
	skip_btn = g.ui.btn("건너뛰기", func(): _skip = true; _tap = true); skip_btn.set_anchors_preset(Control.PRESET_TOP_RIGHT); skip_btn.offset_left = -108; skip_btn.offset_right = -16; skip_btn.offset_top = 10; skip_btn.offset_bottom = 48; root.add_child(skip_btn)
	root.gui_input.connect(func(e): if (e is InputEventMouseButton and e.pressed) or (e is InputEventScreenTouch and e.pressed): _tap = true)

func _rect(c: Color) -> ColorRect:
	var r := ColorRect.new(); r.color = c; r.set_anchors_preset(Control.PRESET_FULL_RECT); r.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(r); return r

func _input(e: InputEvent) -> void:
	if on and ((e is InputEventKey and e.pressed) or (e is InputEventJoypadButton and e.pressed)): _tap = true; get_viewport().set_input_as_handled()

func begin() -> void:
	on = true; _skip = false; visible = true; g.input_dir = -1; g.input_act = false; g.ui.close_panels(); g.ui.visible = false; txt.text = ""; more.visible = false; night.visible = false; black.color.a = 0.0; works.clear(); warm.clear()
	for n in g.npcs: n.say_t = -1.0
	top_bar.offset_bottom = 0; bot_bar.offset_top = 0
	var tw := create_tween().set_parallel(true); tw.tween_property(top_bar, "offset_bottom", 58.0, .5); tw.tween_property(bot_bar, "offset_top", -86.0, .5); await tw.finished

func finish() -> void:
	txt.text = ""; more.visible = false; works.clear(); warm.clear()
	for n in extra:
		if is_instance_valid(n.node): n.node.queue_free()
		g.npcs.erase(n)
	extra.clear(); focus = null
	var tw := create_tween().set_parallel(true); tw.tween_property(top_bar, "offset_bottom", 0.0, .4); tw.tween_property(bot_bar, "offset_top", 0.0, .4); tw.tween_property(black, "color:a", 0.0, .5); await tw.finished
	visible = false; night.visible = false; g.ui.visible = true; g.ui.hud_key = ""; on = false; g._map_music()

func wait(sec: float) -> void:
	if not _skip: await get_tree().create_timer(sec).timeout

func fade(to: float, sec := .6) -> void:
	var tw := create_tween(); tw.tween_property(black, "color:a", to, .15 if _skip else sec); await tw.finished

func line(s: String) -> void:   # 글이 차례로 써지고, 누르거나 잠시 지나면 다음
	if _skip: return
	txt.text = g.ui.keep(s); g.say_voice(g.voice_of("scene", s)); txt.visible_ratio = 0.0; _tap = false; more.visible = false; var L: float = s.length(); var t := 0.0
	while txt.visible_ratio < 1.0 and not _tap: t += get_process_delta_time(); txt.visible_ratio = minf(1.0, t * 22.0 / L); await get_tree().process_frame
	txt.visible_ratio = 1.0; _tap = false; more.visible = true; t = 0.0
	while not _tap and (t < 1.6 + L * .07 or g.voice_id != ""): t += get_process_delta_time(); more.modulate.a = .5 + .5 * sin(t * 6.0); await get_tree().process_frame
	more.visible = false; txt.text = ""; g.stop_voice()

func look(p, sec := .9) -> void:
	if focus == null: focus = g.cam.position
	var tw := create_tween(); tw.tween_method(func(v: Vector2): focus = v, focus, p, .05 if _skip else sec).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT); await tw.finished

func at(x: float, y: float) -> Vector2: return Vector2(x + .5, y + .5) * 48.0

func actor(id: String, x: int, y: int, dir := 0, hop := false) -> Dictionary:
	var def: Dictionary = (g.G.NPCS[id] as Dictionary).duplicate(); def["wander"] = 0
	var nd: Node2D = g.make_actor(def.name, Color("#9fe0ff")); g.ents.add_child(nd)
	if def.has("up"): nd.set_meta("up", float(def.up))
	if def.has("scale"): nd.set_meta("k", g.ART_K * float(def.scale))
	var e := {"id": id, "def": def, "x": x, "y": y, "fx": float(x), "fy": float(y), "t": 1.0, "dir": dir, "home": Vector2i(x, y), "say": "", "say_t": -1.0, "li": 0, "next": g.now + 999999.0, "talking": 0.0, "node": nd, "frames": g.char_frames(String(def.sprite)), "hop": hop, "ph": randf() * 6.0}
	g.npcs.append(e); extra.append(e); return e

func walk(e: Dictionary, d: int, n: int) -> void:
	for i in n:
		e.dir = d; e.fx = float(e.x); e.fy = float(e.y); e.x += g.DIRS[d].x; e.y += g.DIRS[d].y; e.t = 0.0
		while e.t < 1.0 and not _skip: await get_tree().process_frame
	e.fx = float(e.x); e.fy = float(e.y); e.t = 1.0

func glow(p: Vector2, r := 70.0) -> Sprite2D:   # 금빛 후광
	var gr := Gradient.new(); gr.set_color(0, Color(1, .86, .42, .85)); gr.set_color(1, Color(1, .7, .2, 0)); var gt := GradientTexture2D.new(); gt.gradient = gr; gt.fill = GradientTexture2D.FILL_RADIAL; gt.fill_from = Vector2(.5, .5); gt.fill_to = Vector2(1, .5); gt.width = 128; gt.height = 128
	var s := Sprite2D.new(); s.texture = gt; s.scale = Vector2.ONE * r / 64.0; s.position = p; s.z_index = 5; var m := CanvasItemMaterial.new(); m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD; s.material = m; g.ents.add_child(s); return s

func burner(p: Vector2) -> Sprite2D:
	var s := Sprite2D.new(); s.texture = g.tex("res://img/obj2/burner.png"); s.scale = Vector2(.5, .5); s.offset = Vector2(0, -s.texture.get_height() / 2.0); s.position = p; s.z_index = 6; g.ents.add_child(s); return s

# ───────── 장면들 ─────────
func play(id: String, data = null) -> void:
	if on or g.bot != null: return
	match id:
		"tiger": await _tiger(data)
		"found": await _found(data)
		"bulga": await _bulga(data)
		"home": await _home()
		"feast": await _feast()

func _tiger(m: Dictionary) -> void:   # 산군: 죽지 않고 덫을 벗고 숲으로
	g.mons.erase(m); await begin(); var nd: Node2D = m.node; nd.modulate = Color.WHITE; var lay: Dictionary = g.MON_NEW[String(m.def.sprite)]; var dn: int = 1 + int(lay.walk) + int(lay.atk) + 1
	if nd.has_node("L"): nd.get_node("L").visible = false
	var d := 1 if g.pl.x > m.x else 2; g.set_actor_frame(nd, m.frames[d][dn]); await look(nd.position + Vector2(24, -30))
	await line("산군이 무릎을 꿇었다. 앞발에 녹슨 덫이 깊이 박혀 있다.")
	await line("숨을 고르고, 조심스레 덫을 벗겨 냈다. 산군은 으르렁대지 않았다."); g.sfx("equip", 0.0); await wait(.5)
	g.set_actor_frame(nd, m.frames[d][0]); await wait(.9)
	var a := nd.position; var t := 0.0; var dist := 5.5 * 48.0; var dx := -1.0 if d == 1 else 1.0
	while t < 1.0 and not _skip:
		t = minf(1.0, t + get_process_delta_time() / 4.2); nd.position = a + Vector2(dx * dist * t, 0); g.set_actor_frame(nd, m.frames[d][1 + int(t * dist / 13.0) % int(lay.walk)])
		focus = (focus as Vector2).lerp(nd.position + Vector2(24 - dx * 60, -30), .04); await get_tree().process_frame
	g.set_actor_frame(nd, m.frames[d][0]); await wait(.7)
	g.set_actor_frame(nd, m.frames[3 - d][0]); await wait(.4)
	await line("숲 어귀에서, 산군이 한 번 돌아보았다.")
	g.set_actor_frame(nd, m.frames[d][0]); await wait(.3); a = nd.position; t = 0.0
	while t < 1.0 and not _skip:
		t = minf(1.0, t + get_process_delta_time() / 1.8); nd.position = a + Vector2(dx * 110.0 * t, 0); nd.modulate.a = 1.0 - t; g.set_actor_frame(nd, m.frames[d][1 + int(t * 110.0 / 13.0) % int(lay.walk)]); await get_tree().process_frame
	nd.queue_free(); await look(g.player_node.position + Vector2(24, -24), .6); await finish()

func _bulga(m: Dictionary) -> void:   # 불가사리: 불씨 앞에서 쇠를 뱉고 처음 크기로 돌아감
	g.mons.erase(m); await begin(); var nd: Node2D = m.node; nd.modulate = Color.WHITE; var lay: Dictionary = g.MON_NEW[String(m.def.sprite)]; var dn: int = 1 + int(lay.walk) + int(lay.atk)
	if nd.has_node("L"): nd.get_node("L").visible = false
	var d: int = m.dir; var c := nd.position + Vector2(24, 0); g.set_actor_frame(nd, m.frames[d][dn]); await look(c + Vector2(0, -40)); g.set_actor_frame(nd, m.frames[d][dn + 1])
	await line("쿵. 불가사리가 주저앉았다. 산만 한 몸이 들썩들썩 숨을 몰아쉰다.")
	await line("마루가 준 불씨를 가만히 내밀었다. 그 눈에 비친 것은 두려움이 아니라, 오래된 기다림이었다.")
	var gl := glow(c + Vector2(0, -40), 24.0); var t1 := create_tween().set_parallel(true); t1.tween_property(gl, "scale", Vector2.ONE * 3.4, 1.4); t1.tween_property(nd, "modulate", Color(2.2, 1.5, .8), 1.4); g.snd("s_ember", "fire"); await wait(1.5)
	g.snd("sell", "coin"); g.sfx("quest", 0.0); nd.visible = false; var iron := []
	for i in 5:
		var s := Sprite2D.new(); s.texture = g.tex("res://img/item/%s.png" % ["rust_plate", "iron_sword", "iron_helm", "rust_plate", "iron_shield"][i]); s.scale = Vector2.ONE * 30.0 / s.texture.get_width(); s.position = c + Vector2(0, -30); g.ents.add_child(s); iron.append(s)
		var tw := create_tween().set_parallel(true); tw.tween_property(s, "position:x", c.x + [-92, -52, 60, 100, 20][i], .6); tw.tween_property(s, "position:y", c.y + [-14, 16, 20, -10, 34][i], .6).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
	var b: Node2D = g.make_actor("", Color.WHITE); g.ents.add_child(b); b.set_meta("up", 2.0); b.set_meta("k", g.ART_K); b.position = nd.position; var bf: Array = g.mon_frames("bapul"); g.set_actor_frame(b, bf[0][0])
	create_tween().tween_property(gl, "modulate:a", 0.0, 1.2); await look(c + Vector2(0, -18), .8); await wait(.5)
	await line("쇠붙이가 와르르 쏟아지고, 그 자리에… 주먹만 한 짐승 하나가 눈을 끔벅인다.")
	await line("밥풀로 빚어졌던, 처음 그 크기 그대로.")
	var t := 0.0; var a := b.position; var to: Vector2 = g.player_node.position; var v := to - a; var dr := (2 if v.x > 0 else 1) if absf(v.x) > absf(v.y) else (0 if v.y > 0 else 3); to = a + v * maxf(0.0, 1.0 - 40.0 / maxf(1.0, v.length())); var sec := maxf(.6, v.length() / 60.0)
	while t < 1.0 and not _skip: t = minf(1.0, t + get_process_delta_time() / sec); b.position = a.lerp(to, t); g.set_actor_frame(b, bf[dr][1 + int(t * sec * 9.0) % 4]); await get_tree().process_frame
	b.position = to; g.set_actor_frame(b, bf[dr][0])
	for i in 3: g.skill_fx.append({"kind": "heart", "t0": g.now + i * 160.0, "p": b.position + Vector2(14 + i * 10, -40)})
	await wait(.6); await line("주머니에서 주먹밥을 꺼내 주자, 오물오물 먹는다. 아주 오래전, 누군가 그랬던 것처럼.")
	nd.queue_free(); b.queue_free(); gl.queue_free(); for s in iron: s.queue_free()
	await finish(); g._spawn_pets(); g.ui.log_msg("작은 불가사리가 옷자락을 물고 놓지 않습니다. 마루에게 데려가 보세요.", Color("#ffe066"))

func _found(c: Vector2i) -> void:   # 해적 두목을 이기고 향로를 찾음
	await begin(); var p := Vector2((c.x + .5) * 48.0, (c.y + 1) * 48.0); await look(p + Vector2(0, -40))
	await line("흑상어가 쓰러지자, 짐더미 사이로 금빛이 새어 나온다.")
	var gl := glow(p + Vector2(0, -44), 20.0); var b := burner(p + Vector2(0, 8)); b.modulate.a = 0.0; g.sfx("quest", 0.0)
	var tw := create_tween().set_parallel(true); tw.tween_property(b, "modulate:a", 1.0, .9); tw.tween_property(b, "position:y", p.y - 6.0, 1.2).set_trans(Tween.TRANS_SINE); tw.tween_property(gl, "scale", Vector2.ONE * 2.2, 1.2); await wait(1.3)
	await line("봉황이 날개를 펴고, 용이 연꽃을 받쳐 들었다. 백제의 보물, 금동향로다.")
	await line("왕릉에서 사라져 금강을 건너 이 먼 섬까지. 참 긴 길이었다.")
	await line("이제 집으로 돌아갈 시간이다.")
	var to: Vector2 = g.player_node.position + Vector2(24, -26); var t2 := create_tween().set_parallel(true); t2.tween_property(b, "position", to, .6).set_trans(Tween.TRANS_QUAD); t2.tween_property(b, "scale", Vector2(.05, .05), .6); t2.tween_property(gl, "position", to, .6); t2.tween_property(gl, "scale", Vector2.ZERO, .7); await t2.finished
	b.queue_free(); gl.queue_free(); g.sfx("pickup", 0.0); await finish(); g.ui.log_msg("금동향로를 되찾았습니다. 섬 촌장에게 알려 주세요.", Color("#ffe066"))

const COURT := Vector2i(56, 18)
func _stage() -> Vector2i:   # 사비궁 앞마당으로 옮김. 돌아갈 자리를 돌려줌
	var back := Vector2i(int(g.pl.x), int(g.pl.y)); var bm: String = g.map.id; await fade(1.0)
	g.enter_map("sabi", COURT.x, COURT.y + 1, 3, true); focus = at(COURT.x, COURT.y - 2.2); g.cam.position = g._clamp_cam(focus); set_meta("back", [bm, back, int(g.pl.dir)]); return back

func _leave() -> void:
	await fade(1.0); var bk: Array = get_meta("back"); g.enter_map(bk[0], bk[1].x, bk[1].y, 0, true); await finish()

func _home() -> void:   # 향로가 돌아온 날
	await begin(); await _stage()
	for a: Array in [["chief", 54, 17, 2], ["v_guard", 52, 16, 0], ["v_guard", 60, 16, 0], ["shrine", 58, 17, 1], ["m_priest", 53, 19, 3], ["v_elder", 59, 19, 3], ["v_girl", 58, 20, 3], ["v_child", 54, 20, 3], ["smith", 51, 18, 2], ["jumo", 61, 18, 1], ["v_farmer", 51, 20, 3], ["v_woman", 61, 20, 3]]: actor(a[0], a[1], a[2], a[3])
	await fade(0.0, .9)
	await line("사비궁 앞마당. 금동향로가 제자리로 돌아왔다.")
	var gl := glow(at(56, 16) + Vector2(0, -34), 60.0); gl.modulate.a = 0.0; create_tween().tween_property(gl, "modulate:a", .8, 1.2); await look(at(56, 15.4), 1.2)
	await line("무녀가 향을 사르자, 봉황의 가슴에서 가느다란 연기가 피어오른다."); g.sfx("quest", 0.0)
	for q: Array in [[0, "오오…!"], [2, "봉황이 돌아왔소!"], [6, "예쁘다…"], [8, "고맙소, 참말 고맙소!"], [10, "봉황이 돌아왔구먼!"]]: g.say(extra[q[0]], q[1], 2400.0)
	await wait(1.6); await look(at(56, 17.4), 1.0)
	await line("연기는 산과 바다 모양으로 번지며 하늘로 올랐다.")
	await line("좌평은 오래도록 말이 없다가, 그대에게 깊이 고개를 숙였다.")
	for n in extra: n.hop = true
	for q: Array in [[1, "사비성 만세!"], [5, "만세!"], [6, "만세, 만세!"], [7, "우와아!"], [9, "나그네 만세!"]]: g.say(extra[q[0]], q[1], 2200.0)
	await wait(1.8); await _leave()

func _feast() -> void:   # 잔칫날: 모두가 모임
	await begin(); await _stage(); night.color = Color(.40, .38, .70); night.visible = true; g.play_bgm("bgm_feast"); g.play_amb("a_night" if g.has_snd("a_night") else g.cur_amb)
	var F := [["chief", 54, 17, 0], ["u_lord", 58, 17, 0], ["shrine", 52, 17, 0], ["u_shrine", 60, 17, 0], ["jumo", 51, 19, 2], ["u_granny", 61, 19, 1], ["smith", 50, 18, 2], ["herbalist", 62, 18, 1], ["m_priest", 50, 20, 2], ["m_mage", 62, 20, 1], ["g_hermit", 49, 19, 2], ["u_hunter", 63, 19, 1], ["i_chief", 63, 21, 1], ["diver", 49, 21, 2], ["diver2", 50, 21, 2], ["ferry", 62, 21, 1], ["v_girl", 55, 20, 0], ["i_girl", 57, 20, 0], ["v_child", 54, 21, 0], ["gate", 52, 21, 3]]
	for a: Array in F: actor(a[0], a[1], a[2], a[3], randf() < .55)
	var props := []
	for q: Array in [["feast", 53.0, 19], ["feast", 59.0, 19], ["drum", 51.0, 16], ["drum", 61.0, 16]]:
		var s := Sprite2D.new(); s.texture = g.tex("res://img/obj2/%s.png" % q[0]); s.scale = Vector2(.5, .5); s.offset = Vector2(0, -s.texture.get_height() / 2.0); s.position = Vector2((q[1] + .5) * 48.0, (q[2] + 1) * 48.0 - 2.0); s.flip_h = q[0] == "drum" and q[1] > 56.0; g.ents.add_child(s); props.append(s)
	for w: Array in [[56, 15], [50, 14.6], [62, 14.6], [53, 18.4], [59, 18.4], [51, 15], [61, 15]]: warm.append(at(w[0], w[1]))
	for a in ["catsit0", "pup0"]: g._add_pet(a, 55 if a == "catsit0" else 59, 21)
	focus = at(56, 16.5); await fade(0.0, 1.0); _fireworks(); _drums(); g.snd("cheer")
	await line("그날 밤, 사비성에 등불이 켜졌다. 산에서도, 강에서도, 섬에서도 사람들이 모여들었다.")
	await look(at(52, 18.2), 1.3); g.say(extra[4], "자, 꿩알 부침 나갑니다!", 2600.0); g.say(extra[6], "우리 쇠돌이가 벼린 칼이오!", 2600.0)
	await line("주막 솥에선 꽃게 된장찌개가 끓고, 쇠돌이의 삐뚠 첫 칼은 대장간에서 가장 좋은 자리에 걸렸다.")
	await look(at(60.5, 18.4), 1.6); g.say(extra[5], "웅진 떡이 더 쫄깃하다니까!", 1500.0); await wait(1.5); g.say(extra[11], "산군도 오늘은 푹 자겠지.", 3000.0)
	await line("늙은 사냥꾼은 산군이 다시 산마루를 걷는 걸 보았다고 했다. 절뚝이지 않더라고.")
	await look(at(56, 18.6), 1.4); g.say(extra[17], "뿌우우— 약속했잖아요!", 1600.0); await wait(1.6); g.say(extra[16], "나비야, 생선은 하나만!", 3000.0)
	await line("파랑이는 약속대로 제일 먼저 소라 피리를 불었고, 나비는 또 생선을 훔쳤다.")
	await look(at(56, 16.3), 1.2); for n in extra: n.hop = true
	await line("향로의 연기 너머로, 처음 이 바닷가에 닿던 날의 나그네를 모두가 떠올렸다.")
	for q: Array in [[0, "고맙네!"], [1, "고맙소!"], [4, "고맙수!"], [10, "고맙네!"], [12, "고맙소!"], [16, "고마워요!"], [18, "고마워요!"]]: g.say(extra[q[0]], q[1], 3000.0)
	await line("그대는 이제 나그네가 아니다. 사비성 사람이다."); await wait(1.2)
	await fade(1.0, 1.2); var ttl: Label = g.ui.lbl("사비의 바다", 54, Color("#ffe39a"), g.ui.serif); var sub: Label = g.ui.lbl("여기까지 함께 걸어 주셔서 고맙습니다", 20, Color("#fff1cf"), g.ui.serif); var bx := VBoxContainer.new(); bx.set_anchors_preset(Control.PRESET_FULL_RECT); bx.alignment = BoxContainer.ALIGNMENT_CENTER; bx.add_theme_constant_override("separation", 10); bx.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for l: Label in [ttl, sub]: l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; bx.add_child(l)
	root.add_child(bx); bx.modulate.a = 0.0; var tw := create_tween(); tw.tween_property(bx, "modulate:a", 1.0, .9); _tap = false; await tw.finished; set_meta("end_shown", true); var t := 0.0
	while not _tap and t < 6.0: t += get_process_delta_time(); await get_tree().process_frame
	set_meta("end_shown", false); bx.queue_free(); night.visible = false; for s in props: s.queue_free()
	await _leave(); g.ui.big("모험은 계속됩니다", "방(榜)의 일거리와 금빛 짐승이 그대를 기다립니다", Color("#ffe39a"))

# ───────── 밤하늘: 불꽃놀이와 등불 ─────────
func _drums() -> void:   # 잔칫날 북: 쿵 · 쿵 · 쿵더쿵
	while on and night.visible and black.color.a < .95:
		for w: float in [.62, .62, .31, .31, .62, 1.24]:
			g.snd("drum", "", .02, -8.0 if w > .5 else -11.0); await get_tree().create_timer(w).timeout
		await get_tree().create_timer(2.5).timeout

func _fireworks() -> void:
	var C := [Color("#ffb020"), Color("#ff4a3a"), Color("#2f9cff"), Color("#a04aff"), Color("#3fd85a")]
	while on and night.visible and black.color.a < .95:
		var vs := get_viewport().get_visible_rect().size
		if randf() < .7: g.snd("firework", "", .15, -5.0)
		works.append({"p": Vector2(randf_range(.12, .88) * vs.x, randf_range(.16, .42) * vs.y), "t0": g.now, "c": C[randi() % C.size()] * Color(.75, .75, .75), "n": 18 + randi() % 10, "r": randf_range(75, 135)}); pass
		await get_tree().create_timer(randf_range(.5, 1.1)).timeout

func _process(_dt: float) -> void: if on: sky.queue_redraw()

func _draw_sky() -> void:
	var tf: Transform2D = g.get_viewport().get_canvas_transform()
	for w: Vector2 in warm:   # 등불: 밤빛을 걷어 내는 따뜻한 동그라미
		var p: Vector2 = tf * w; var f := 1.0 + .06 * sin(g.now / 130.0 + w.x)
		for k in 12: sky.draw_circle(p, (190.0 - k * 15.0) * f, Color(1.0, .62, .24, .030))
	for i in range(works.size() - 1, -1, -1):
		var b: Dictionary = works[i]; var k: float = (g.now - float(b.t0)) / 1500.0
		if k >= 1.0: works.remove_at(i); continue
		var e := 1.0 - pow(1.0 - k, 3.0); var a := clampf((1.0 - k) * 1.6, 0.0, 1.0) * clampf((k - .03) / .08, 0.0, 1.0)
		for j in int(b.n):
			var ang: float = TAU * j / int(b.n); var q: Vector2 = b.p + Vector2(cos(ang), sin(ang)) * float(b.r) * e + Vector2(0, 46.0 * k * k)
			var q0: Vector2 = b.p + Vector2(cos(ang), sin(ang)) * float(b.r) * maxf(0.0, e - .16) + Vector2(0, 40.0 * k * k)
			sky.draw_line(q0, q, Color(b.c.r, b.c.g, b.c.b, a * .7), 2.5); sky.draw_circle(q, 5.0, Color(b.c.r, b.c.g, b.c.b, a * .45)); sky.draw_circle(q, 2.4, Color(b.c.r, b.c.g, b.c.b, a))
