extends CanvasLayer
## 부여전기 — 화면 UI (단청 느낌, 가로 배치)

var game  # main.gd

const GOLD := Color("#e8c46a")
const GOLD2 := Color("#9a7a3a")
const LAC := Color("#1d1510")
const LAC2 := Color("#2c2016")
const INK := Color("#f2e8d2")
const DIM := Color("#a99b80")
const RED := Color("#a3352a")

var serif: Font = preload("res://fonts/YeonSung-Regular.ttf")      # 창 제목·이름 (연성)
var brush: Font = preload("res://fonts/EastSeaDokdo-Regular.ttf")  # 큰 알림 붓글씨 (동해독도)
var num_font: Font = preload("res://fonts/Galmuri11.ttf")           # 숫자 (갈무리11, 11의 배수 크기로)
var band_tex: Texture2D

var root: Control
var hud: Control
var hp_fill: ColorRect; var mp_fill: ColorRect; var exp_fill: ColorRect
var hp_lbl: Label; var mp_lbl: Label; var name_lbl: Label; var job_lbl: Label; var lv_lbl: Label; var money_lbl: Label
var zone_lbl: Label
var quest_lbl: Label; var quest_box: PanelContainer; var quest_head: Button; var quest_open := true
var log_box: VBoxContainer
var banner_lbl: Label
var fade_rect: ColorRect
var pad: Control; var act_btn: Control; var pot_btn: Control; var run_btn: Control
var sk_btns: Array = []
var mp_btn: Control
var panel: PanelContainer; var panel_title: Label; var panel_body: VBoxContainer
var panel_head: HBoxContainer; var panel_sc: ScrollContainer
var dlg: PanelContainer; var dlg_face: TextureRect; var dlg_name: Label; var dlg_text: Label; var dlg_btns: HBoxContainer
var title_layer: Control; var title_menu: VBoxContainer; var create_box: PanelContainer
var name_edit: LineEdit; var preview: TextureRect; var gender_btns := []; var color_btns := []
var play_ui: Control
var touches := {}   # 손가락 번호 → "pad"/"act"
var pad_dir := -1
var hud_key := ""
var prev_dir := 0; var prev_f := 0; var prev_t := 0.0

func _ready() -> void:
	layer = 10
	band_tex = _make_band()
	root = Control.new(); root.set_anchors_preset(Control.PRESET_FULL_RECT); root.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(root)
	var th := Theme.new()
	th.default_font_size = 16
	root.theme = th
	_build_play_ui()
	_build_panels()
	_build_menu()
	_build_title()
	fade_rect = ColorRect.new(); fade_rect.color = Color(0, 0, 0, 0); fade_rect.set_anchors_preset(Control.PRESET_FULL_RECT); fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(fade_rect)

# ───────── 공통 모양 ─────────
func _make_band() -> Texture2D:
	var img := Image.create(36, 6, false, Image.FORMAT_RGBA8)
	var segs := [[0, 10, "#2f7a5e"], [10, 12, "#e8c46a"], [12, 22, "#a3352a"], [22, 24, "#f2e8d2"], [24, 34, "#2a5a9a"], [34, 36, "#e8c46a"]]
	for s in segs:
		for x in range(s[0], s[1]):
			for y in 6: img.set_pixel(x, y, Color(s[2]) if y < 5 else Color.BLACK)
	return ImageTexture.create_from_image(img)

func sb(bg: Color, border := GOLD2, bw := 2, radius := 6, pad_px := 10) -> StyleBoxFlat:
	var s := StyleBoxFlat.new(); s.bg_color = bg; s.border_color = border
	s.set_border_width_all(bw); s.set_corner_radius_all(radius)
	s.content_margin_left = pad_px; s.content_margin_right = pad_px; s.content_margin_top = pad_px; s.content_margin_bottom = pad_px
	s.shadow_color = Color(0, 0, 0, .5); s.shadow_size = 6
	return s

# 새 UI 재료(늘려도 모서리 장식은 그대로인 9칸 나눔 그림)
func tbox(path: String, m: Vector4, pad: Vector4, mod := Color.WHITE) -> StyleBox:
	var t: Texture2D = load(path) if ResourceLoader.exists(path) else null
	if t == null: return sb(LAC2)
	var s := StyleBoxTexture.new(); s.texture = t
	s.texture_margin_left = m.x; s.texture_margin_top = m.y; s.texture_margin_right = m.z; s.texture_margin_bottom = m.w
	s.content_margin_left = pad.x; s.content_margin_top = pad.y; s.content_margin_right = pad.z; s.content_margin_bottom = pad.w
	s.modulate_color = mod
	return s

func framed(size_px := Vector2.ZERO) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", tbox("res://img/ui/f_panel.png", Vector4(30, 30, 30, 30), Vector4(20, 18, 20, 18)))
	if size_px != Vector2.ZERO: p.custom_minimum_size = size_px
	return p

func lbl(text: String, size := 16, col := INK, font: Font = null) -> Label:
	var l := Label.new(); l.text = text
	l.add_theme_font_size_override("font_size", size); l.add_theme_color_override("font_color", col)
	if font: l.add_theme_font_override("font", font)
	return l

const BTN := Vector2(92, 38)
func btn(text: String, cb: Callable, kind := "wood", size := 15) -> Button:
	var b := Button.new(); b.text = text; b.add_theme_font_size_override("font_size", size)
	var path := "res://img/ui/f_btn_red.png" if kind == "red" or kind == "green" else "res://img/ui/f_btn.png"
	var mg := Vector4(20, 18, 20, 18)
	var pad := Vector4(16, 8, 16, 9)
	var tint := Color.WHITE
	var s := tbox(path, mg, pad, tint)
	var h := tbox(path, mg, pad, tint.lightened(.15))
	var p := tbox(path, mg, pad, tint.darkened(.25))
	b.add_theme_stylebox_override("normal", s); b.add_theme_stylebox_override("hover", h); b.add_theme_stylebox_override("pressed", p)
	var d := tbox(path, mg, pad, Color(.4, .4, .4)); b.add_theme_stylebox_override("disabled", d)
	b.add_theme_color_override("font_color", Color("#fbeccb")); b.add_theme_color_override("font_disabled_color", Color("#888"))
	b.add_theme_color_override("font_hover_color", Color("#ffffff")); b.add_theme_color_override("font_focus_color", Color("#ffffff"))
	b.add_theme_color_override("font_outline_color", Color(0, 0, 0, .55)); b.add_theme_constant_override("outline_size", 3)
	var fo := tbox(path, mg, pad, Color(1.25, 1.15, .9)); b.add_theme_stylebox_override("focus", fo)   # 컨트롤러로 고른 버튼은 밝게
	b.custom_minimum_size = BTN   # 모든 창의 버튼은 같은 크기(글이 길면 그만큼만 옆으로)
	b.pressed.connect(func(): game.sfx("click", 0.0)); b.pressed.connect(cb); b.mouse_filter = Control.MOUSE_FILTER_PASS   # 창 안에서 끌어 스크롤되게
	return b

func _bar(parent: Control, col: Color, title := "") -> Array:
	# 체력·마력 띠: 틀 그림(f_bar 480×39)을 가로세로 같은 배율로만 줄여 그림(장식이 찌그러지지 않게),
	# 색 채움과 글자는 틀 안쪽 창(원본 x 20~460, y 7~32)에만 — 밖으로 삐져나오지 않게 잘라 냄
	const H := 32.0
	var k: float = H / 39.0
	var bg := Control.new(); bg.custom_minimum_size = Vector2(0, H); bg.mouse_filter = Control.MOUSE_FILTER_IGNORE; parent.add_child(bg)
	var hole := Control.new(); hole.clip_contents = true; hole.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hole.anchor_right = 1; hole.anchor_bottom = 1
	hole.offset_left = roundf(20 * k); hole.offset_right = -roundf(20 * k); hole.offset_top = roundf(7 * k); hole.offset_bottom = -roundf(7 * k)
	bg.add_child(hole)
	var dark := ColorRect.new(); dark.color = Color("#160d08"); dark.set_anchors_preset(Control.PRESET_FULL_RECT); dark.mouse_filter = Control.MOUSE_FILTER_IGNORE; hole.add_child(dark)
	var f := ColorRect.new(); f.color = col; f.anchor_bottom = 1; f.size = Vector2(10, 0); f.mouse_filter = Control.MOUSE_FILTER_IGNORE; hole.add_child(f)
	var gl := ColorRect.new(); gl.color = Color(1, 1, 1, .16); gl.anchor_right = 1; gl.size = Vector2(0, 3); gl.mouse_filter = Control.MOUSE_FILTER_IGNORE; f.add_child(gl)   # 윗면 광택
	var sh := ColorRect.new(); sh.color = Color(0, 0, 0, .22); sh.anchor_right = 1; sh.anchor_top = 1; sh.anchor_bottom = 1; sh.offset_top = -3; sh.mouse_filter = Control.MOUSE_FILTER_IGNORE; f.add_child(sh)   # 아랫면 그늘
	var fr := NinePatchRect.new(); fr.texture = _uitex("f_bar"); fr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fr.patch_margin_left = 22; fr.patch_margin_right = 22; fr.patch_margin_top = 0; fr.patch_margin_bottom = 0
	fr.scale = Vector2(k, k); fr.size = Vector2(100, 39)
	if fr.texture != null:
		bg.add_child(fr)
		bg.resized.connect(func(): fr.size = Vector2(bg.size.x / k, 39))
	# 글자: 왼쪽에 이름(연성·금빛), 오른쪽에 수치(고운바탕) — 진한 밤색 테두리
	var edge := Color("#2a1408")
	if title != "":
		var t := lbl(title, 15, Color("#ffe39a")); t.set_anchors_preset(Control.PRESET_FULL_RECT); t.offset_left = 6
		t.vertical_alignment = VERTICAL_ALIGNMENT_CENTER; t.add_theme_color_override("font_outline_color", edge); t.add_theme_constant_override("outline_size", 4); hole.add_child(t)
	var l := lbl("", 15, Color("#ffffff")); l.set_anchors_preset(Control.PRESET_FULL_RECT); l.offset_right = -6
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT; l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER; hole.add_child(l)
	l.add_theme_color_override("font_outline_color", edge); l.add_theme_constant_override("outline_size", 4)
	return [bg, f, l]

# ───────── 플레이 화면 ─────────
func _build_play_ui() -> void:
	play_ui = Control.new(); play_ui.set_anchors_preset(Control.PRESET_FULL_RECT); play_ui.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(play_ui)
	play_ui.visible = false
	# 체력창
	var h := framed(Vector2(232, 0)); h.position = Vector2(8, 6); h.mouse_filter = Control.MOUSE_FILTER_IGNORE; play_ui.add_child(h)
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 4); h.add_child(v)
	var top := HBoxContainer.new(); v.add_child(top)
	var pad_l := Control.new(); pad_l.custom_minimum_size = Vector2(10, 0); top.add_child(pad_l)   # 왼쪽 위 장식 피하기
	name_lbl = lbl("", 18, Color("#f8ecd0"), serif); top.add_child(name_lbl)
	job_lbl = lbl("", 12, Color.WHITE)
	var jp := PanelContainer.new(); var js := StyleBoxFlat.new(); js.bg_color = RED; js.set_corner_radius_all(3); js.content_margin_left = 5; js.content_margin_right = 5
	jp.add_theme_stylebox_override("panel", js); jp.add_child(job_lbl); jp.size_flags_vertical = Control.SIZE_SHRINK_CENTER; top.add_child(jp)
	var sp := Control.new(); sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL; top.add_child(sp)
	lv_lbl = lbl("", 16, GOLD, serif); top.add_child(lv_lbl)
	var pad_r := Control.new(); pad_r.custom_minimum_size = Vector2(10, 0); top.add_child(pad_r)
	var hb := _bar(v, Color("#c0352a"), "체력"); hp_fill = hb[1]; hp_lbl = hb[2]
	var mb := _bar(v, Color("#2a56c0"), "마력"); mp_fill = mb[1]; mp_lbl = mb[2]
	var mrow := HBoxContainer.new(); v.add_child(mrow)
	var pad_m := Control.new(); pad_m.custom_minimum_size = Vector2(14, 0); mrow.add_child(pad_m)   # 왼쪽 아래 장식 피하기
	money_lbl = lbl("", 14, GOLD); mrow.add_child(money_lbl)
	# 의뢰 알림 (왼쪽 상시 · 머리를 누르면 접기/펴기)
	quest_box = PanelContainer.new(); var qsb := sb(Color(.07, .05, .03, .62), Color(.79, .62, .3, .55), 1, 6, 6); qsb.content_margin_left = 10; qsb.content_margin_right = 10
	quest_box.add_theme_stylebox_override("panel", qsb); quest_box.position = Vector2(8, 152); quest_box.custom_minimum_size = Vector2(216, 0); play_ui.add_child(quest_box)
	var qv := VBoxContainer.new(); qv.add_theme_constant_override("separation", 2); quest_box.add_child(qv)
	quest_head = Button.new(); quest_head.flat = true; quest_head.alignment = HORIZONTAL_ALIGNMENT_LEFT; quest_head.add_theme_font_size_override("font_size", 14)
	quest_head.add_theme_font_override("font", serif); quest_head.add_theme_color_override("font_color", GOLD); quest_head.add_theme_color_override("font_hover_color", GOLD)
	quest_head.add_theme_color_override("font_pressed_color", GOLD); quest_head.add_theme_color_override("font_focus_color", GOLD)
	for st in ["normal", "hover", "pressed", "focus"]: quest_head.add_theme_stylebox_override(st, StyleBoxEmpty.new())
	quest_head.focus_mode = Control.FOCUS_NONE; quest_head.pressed.connect(func(): quest_open = not quest_open; hud_key = ""; update_hud()); qv.add_child(quest_head)
	quest_lbl = lbl("", 13, Color("#f2e6c8")); quest_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; quest_lbl.custom_minimum_size = Vector2(196, 0); quest_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	quest_lbl.add_theme_color_override("font_outline_color", Color.BLACK); quest_lbl.add_theme_constant_override("outline_size", 3); qv.add_child(quest_lbl)
	# 지역 이름
	var zp := PanelContainer.new(); var zs := sb(Color("#2a1e12"), GOLD2, 1, 3, 6); zs.content_margin_left = 16; zs.content_margin_right = 18
	zp.add_theme_stylebox_override("panel", zs); zp.set_anchors_preset(Control.PRESET_TOP_RIGHT); zp.position = Vector2(-142, 10); zp.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	zone_lbl = lbl("", 15, Color("#f8ecd0"), serif); zp.add_child(zone_lbl); play_ui.add_child(zp)
	# 메뉴 6개
	more_btn = btn("◀ 더보기", _toggle_more, "red", 14); more_btn.custom_minimum_size = Vector2(92, 42)
	more_btn.set_anchors_preset(Control.PRESET_TOP_RIGHT); more_btn.position = Vector2(-104, 138); play_ui.add_child(more_btn)
	more_box = HBoxContainer.new(); more_box.add_theme_constant_override("separation", 6); more_box.visible = false
	more_box.set_anchors_preset(Control.PRESET_TOP_RIGHT); more_box.position = Vector2(-110, 138); more_box.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	for it in [["능력·기술", func(): open_menu("stat")], ["장비·가방", func(): open_menu("gear")], ["지도", func(): more_box.visible = false; more_btn.text = "◀ 더보기"; open_world()], ["설정", func(): open_menu("set")]]:
		var b := btn(it[0], it[1], "wood", 14); b.custom_minimum_size = Vector2(0, 42); more_box.add_child(b)
	play_ui.add_child(more_box)
	mini_ctrl = Control.new(); mini_ctrl.set_anchors_preset(Control.PRESET_TOP_RIGHT); mini_ctrl.position = Vector2(-132, 8); mini_ctrl.size = Vector2(124, 124)
	mini_ctrl.mouse_filter = Control.MOUSE_FILTER_IGNORE; mini_ctrl.draw.connect(_draw_mini); play_ui.add_child(mini_ctrl)
	# 방향키
	pad = Control.new(); pad.custom_minimum_size = Vector2(190, 190); pad.size = Vector2(190, 190)
	pad.set_anchors_preset(Control.PRESET_BOTTOM_LEFT); pad.position = Vector2(20, -214); pad.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pad.draw.connect(_draw_pad); play_ui.add_child(pad)
	# 행동·물약 버튼
	act_btn = Control.new(); act_btn.size = Vector2(110, 110); act_btn.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT); act_btn.position = Vector2(-136, -136)
	act_btn.mouse_filter = Control.MOUSE_FILTER_IGNORE; act_btn.draw.connect(_draw_round.bind(act_btn, Color("#b8452f"), "공격")); play_ui.add_child(act_btn)
	pot_btn = Control.new(); pot_btn.size = Vector2(58, 58); pot_btn.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT); pot_btn.position = Vector2(-212, -88)
	pot_btn.mouse_filter = Control.MOUSE_FILTER_IGNORE; pot_btn.draw.connect(_draw_quick.bind(pot_btn, "hp")); play_ui.add_child(pot_btn)
	mp_btn = Control.new(); mp_btn.size = Vector2(58, 58); mp_btn.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT); mp_btn.position = Vector2(-278, -88)
	mp_btn.mouse_filter = Control.MOUSE_FILTER_IGNORE; mp_btn.draw.connect(_draw_quick.bind(mp_btn, "mp")); play_ui.add_child(mp_btn)
	run_btn = Control.new(); run_btn.size = Vector2(66, 66); run_btn.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT); run_btn.position = Vector2(-114, -216)
	run_btn.mouse_filter = Control.MOUSE_FILTER_IGNORE; run_btn.draw.connect(_draw_round.bind(run_btn, Color("#3a6aa8"), "달리기")); play_ui.add_child(run_btn)
	# 기술 버튼 5개 (익힌 기술만 보임)
	for i in 5:
		var sbt := Control.new(); sbt.size = Vector2(68, 68); sbt.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
		sbt.position = [Vector2(-220, -222), Vector2(-292, -150), Vector2(-292, -222), Vector2(-364, -150), Vector2(-364, -222)][i]; sbt.mouse_filter = Control.MOUSE_FILTER_IGNORE; sbt.visible = false
		sbt.set_meta("i", i); sbt.draw.connect(_draw_skill.bind(sbt)); play_ui.add_child(sbt); sk_btns.append(sbt)
	for c in [pad, act_btn, run_btn, pot_btn, mp_btn] + sk_btns: c.modulate.a = float(game.cfg.get("pad", .8))
	# 대화 기록
	log_box = VBoxContainer.new(); log_box.set_anchors_preset(Control.PRESET_BOTTOM_LEFT); log_box.position = Vector2(220, -150); log_box.size = Vector2(520, 130)
	log_box.alignment = BoxContainer.ALIGNMENT_END; log_box.mouse_filter = Control.MOUSE_FILTER_IGNORE; log_box.add_theme_constant_override("separation", 2); play_ui.add_child(log_box)
	# 경험치 띠
	var eb := ColorRect.new(); eb.color = Color("#111111"); eb.set_anchors_preset(Control.PRESET_BOTTOM_WIDE); eb.offset_top = -6; eb.mouse_filter = Control.MOUSE_FILTER_IGNORE; play_ui.add_child(eb)
	exp_fill = ColorRect.new(); exp_fill.color = Color("#e8c46a"); exp_fill.size = Vector2(0, 6); eb.add_child(exp_fill)
	# 지역 이름 띄우기
	banner_lbl = lbl("", 50, Color.WHITE, brush); banner_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	banner_lbl.set_anchors_preset(Control.PRESET_CENTER_TOP); banner_lbl.position = Vector2(-300, 100); banner_lbl.size = Vector2(600, 60)
	banner_lbl.add_theme_color_override("font_outline_color", Color(0, 0, 0, .9)); banner_lbl.add_theme_constant_override("outline_size", 10)
	banner_lbl.modulate.a = 0; banner_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(banner_lbl)

func _draw_pad() -> void:
	var base := _uitex("dpad_base"); var arr := _uitex("dpad_arrow")
	var sz := pad.size; var c := sz / 2
	if base == null or arr == null:
		for d in 4: pad.draw_circle(c + Vector2(game.DIRS[d]) * 56, 26, Color("#4a3a28") if pad_dir != d else Color("#7a5e3e"))
		return
	pad.draw_texture_rect(base, Rect2(Vector2.ZERO, sz), false)
	var aw := sz.x * .3
	for d in 4:
		var ang: float = [PI, -PI / 2, PI / 2, 0.0][d]
		var on: bool = pad_dir == d
		pad.draw_set_transform(c + Vector2(game.DIRS[d]) * sz.x * .29, ang, Vector2.ONE * (.92 if on else 1.0))
		pad.draw_texture_rect(arr, Rect2(-aw / 2, -aw / 2, aw, aw), false, Color(1.3, 1.2, .9) if on else Color.WHITE)
	pad.draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)

func refresh_skill_btns() -> void:
	for b in sk_btns: b.visible = b.get_meta("i") < game.pl.get("skills", []).size()

func _draw_skill(c: Control) -> void:
	var i: int = c.get_meta("i")
	if i >= game.pl.skills.size(): return
	var k: String = game.pl.skills[i]; var sk: Dictionary = game.G.SKILLS[k]
	var col := Color(game.G.JOBS[game.pl.job].get("color", "#666666"))
	var r := c.size.x / 2
	var spath := "res://img/skill/%s.png" % k
	if ResourceLoader.exists(spath):
		# 그림에 둥근 틀이 이미 있음 → 어두운 바탕만 깔고 그림을 단추 크기로. (그림을 잡아 두지 않으면 그리는 도중 풀려 하얀 네모로 나옴 → game.tex)
		c.draw_circle(Vector2(r, r), r * .86, col.darkened(.6))
		c.draw_texture_rect(game.tex(spath), Rect2(Vector2.ZERO, c.size), false)
	else:
		_draw_round(c, col, sk.short)
	var cd: float = game.skill_ready(k)
	if cd > 0:   # 다시 쓰기 대기: 둥근 틀 안쪽만 부채꼴로 어둡게
		var pts := PackedVector2Array([Vector2(r, r)]); var nn: int = maxi(2, int(40 * cd))
		for j in nn + 1: pts.append(Vector2(r, r) + Vector2.from_angle(-PI / 2 - TAU * minf(cd, .999) * j / nn) * r * .84)
		c.draw_colored_polygon(pts, Color(0, 0, 0, .62))
	if int(game.pl.mp) < int(sk.mp): c.draw_circle(Vector2(r, r), r - 3, Color(0, 0, .2, .45))
	c.draw_string_outline(root.get_theme_default_font(), Vector2(0, c.size.y - 6), "%d" % int(sk.mp), HORIZONTAL_ALIGNMENT_CENTER, c.size.x, 11, 5, Color(0, 0, 0, .85))
	c.draw_string(root.get_theme_default_font(), Vector2(0, c.size.y - 6), "%d" % int(sk.mp), HORIZONTAL_ALIGNMENT_CENTER, c.size.x, 11, Color("#9fd0ff"))

var _uit := {}
func _uitex(n: String) -> Texture2D:
	if not _uit.has(n):
		var p := "res://img/ui/%s.png" % n
		_uit[n] = load(p) if ResourceLoader.exists(p) else null
	return _uit[n]

func _draw_round(c: Control, col: Color, text: String) -> void:
	var r := c.size.x / 2
	var pressed: bool = touches.values().has("act") if c == act_btn else (c == run_btn and game.pl.get("run", false))
	var full := _uitex("f_attack") if c == act_btn else (_uitex("f_run") if c == run_btn else null)
	if full != null:
		# 완성 그림 버튼(공격·달리기): 누르면 살짝 작고 밝게
		var k: float = .94 if pressed and c == act_btn else 1.0
		var m := Color(1.15, 1.1, 1.0) if pressed else (Color(.8, .8, .8) if c == run_btn else Color.WHITE)
		c.draw_texture_rect(full, Rect2(c.size * (1 - k) / 2, c.size * k), false, m)
		if c == run_btn and pressed: c.draw_arc(Vector2(r, r), r + 2, 0, TAU, 40, Color("#ffe9a0"), 3)
		return
	c.draw_circle(Vector2(r, r), r * .86, col.darkened(.55))
	var rt := _uitex("f_round")
	if rt != null: c.draw_texture_rect(rt, Rect2(Vector2.ZERO, c.size), false)
	else: c.draw_arc(Vector2(r, r), r - 2, 0, TAU, 48, GOLD2, 3)
	if text != "":
		var fs := int(r * .42) if text.length() <= 2 else int(r * .36)
		c.draw_string(serif, Vector2(0, r + fs * .35), text, HORIZONTAL_ALIGNMENT_CENTER, c.size.x, fs, Color("#fff6e0"))


func _draw_quick(c: Control, kind: String) -> void:
	# 물약 단축칸: 고른 물약 그림 + 남은 개수
	_draw_round(c, Color("#a0352a") if kind == "hp" else Color("#2a56a0"), "")
	if game.state != "play": return
	var id: String = game.quick_id(kind)
	var t := item_tex(id)
	if t != null: c.draw_texture_rect(t, Rect2(Vector2(11, 11), c.size - Vector2(22, 22)), false)
	else: c.draw_string(serif, Vector2(0, c.size.y / 2 + 6), game.G.ITEMS[id].name, HORIZONTAL_ALIGNMENT_CENTER, c.size.x, 14, Color("#fff6e0"))
	var n: int = game.item_count(id)
	c.draw_circle(Vector2(c.size.x - 7, 9), 12, Color.BLACK); c.draw_circle(Vector2(c.size.x - 7, 9), 10, Color("#7a1e14") if n == 0 else Color("#2c5a2a"))
	c.draw_string(root.get_theme_default_font(), Vector2(c.size.x - 19, 14), str(n), HORIZONTAL_ALIGNMENT_CENTER, 24, 12, Color.WHITE)
	var qf := root.get_theme_default_font(); var qs := "체력" if kind == "hp" else "마력"
	_pill.bg_color = Color("#1c120a"); _pill.set_corner_radius_all(6); c.draw_style_box(_pill, Rect2(c.size.x / 2 - 20, c.size.y + 1, 40, 17))
	c.draw_string(qf, Vector2(0, c.size.y + 13), qs, HORIZONTAL_ALIGNMENT_CENTER, c.size.x, 13, Color("#ffd0c4") if kind == "hp" else Color("#c4e0ff"))
var _pill := StyleBoxFlat.new()

# ───────── 창 ─────────
func _build_panels() -> void:
	panel = framed(Vector2(700, 0)); panel.set_anchors_preset(Control.PRESET_CENTER); panel.visible = false; root.add_child(panel)
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 8); panel.add_child(v)
	var head := HBoxContainer.new(); v.add_child(head)
	var hp := Control.new(); hp.custom_minimum_size = Vector2(14, 0); head.add_child(hp)   # 모서리 장식 피하기
	panel_title = lbl("", 20, GOLD, serif); panel_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL; head.add_child(panel_title)
	var xb := btn("✕", close_panels); xb.custom_minimum_size = Vector2(44, 38); head.add_child(xb)
	panel_head = HBoxContainer.new(); panel_head.add_theme_constant_override("separation", 8); v.add_child(panel_head)   # 탭·소지금: 스크롤에 안 딸려 감
	var sc := ScrollContainer.new(); panel_sc = sc; slim_bar(sc); sc.custom_minimum_size = Vector2(680, 330); sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; v.add_child(sc)
	panel_body = VBoxContainer.new(); panel_body.size_flags_horizontal = Control.SIZE_EXPAND_FILL; panel_body.add_theme_constant_override("separation", 6); sc.add_child(panel_body)
	# 대화창
	dlg = framed(Vector2(700, 0)); dlg.set_anchors_preset(Control.PRESET_CENTER_BOTTOM); dlg.visible = false; root.add_child(dlg)
	# 대화·가게 창이 뜬 동안엔 방향키·단추·기록을 숨겨 겹치지 않게
	for w: Control in [dlg, panel]: w.visibility_changed.connect(func():
		var op: bool = dlg.visible or panel.visible
		for c: Control in [pad, act_btn, run_btn, pot_btn, mp_btn, log_box]: c.visible = not op
		if op:
			for c in sk_btns: c.visible = false
		elif game.state == "play": refresh_skill_btns())
	dlg.add_theme_stylebox_override("panel", tbox("res://img/ui/f_chat.png", Vector4(70, 40, 90, 40), Vector4(26, 18, 34, 18)))
	var dv := VBoxContainer.new(); dlg.add_child(dv)
	var row := HBoxContainer.new(); row.add_theme_constant_override("separation", 12); dv.add_child(row)
	var fp := PanelContainer.new(); fp.add_theme_stylebox_override("panel", sb(Color("#3a2c1a"), GOLD2, 1, 6, 2)); row.add_child(fp)
	dlg_face = TextureRect.new(); dlg_face.custom_minimum_size = Vector2(72, 72); dlg_face.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; dlg_face.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; fp.add_child(dlg_face)
	var tv := VBoxContainer.new(); tv.size_flags_horizontal = Control.SIZE_EXPAND_FILL; row.add_child(tv)
	dlg_name = lbl("", 18, GOLD, serif); tv.add_child(dlg_name)
	dlg_text = lbl("", 19); dlg_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; dlg_text.custom_minimum_size = Vector2(560, 0); tv.add_child(dlg_text)
	dlg_btns = HBoxContainer.new(); dlg_btns.alignment = BoxContainer.ALIGNMENT_CENTER; dlg_btns.add_theme_constant_override("separation", 6); dv.add_child(dlg_btns)

# 가는 금빛 스크롤 막대(기본 회색 막대가 모서리 장식을 덮던 것)
func slim_bar(sc: ScrollContainer) -> void:
	var vb := sc.get_v_scroll_bar(); vb.custom_minimum_size = Vector2(8, 0)
	for q: Array in [["scroll", Color(0, 0, 0, .35)], ["grabber", Color("#8a6a34")], ["grabber_highlight", Color("#c79e4e")], ["grabber_pressed", Color("#e0b85e")]]:
		var x := StyleBoxFlat.new(); x.bg_color = q[1]; x.set_corner_radius_all(4); x.content_margin_left = 4; x.content_margin_right = 4; vb.add_theme_stylebox_override(q[0], x)

func _center(c: Control) -> void:
	await get_tree().process_frame
	var vs := root.size
	if c == dlg: c.position = Vector2((vs.x - c.size.x) / 2, vs.y - c.size.y - 14)
	else: c.position = (vs - c.size) / 2

func panel_open() -> bool:
	return panel.visible or dlg.visible

func close_panels() -> void:
	if item_pop != null and is_instance_valid(item_pop):
		item_pop.queue_free(); item_pop = null; focus_first.call_deferred(menu_cols); return   # 물건 창이 떠 있으면 그것만 닫음
	panel.visible = false; dlg.visible = false; game.stop_voice()
	if menu_layer: menu_layer.visible = false

func open_panel(title: String) -> VBoxContainer:
	dlg.visible = false
	if panel_title.text != title or not panel.visible: panel_sc.scroll_vertical = 0
	panel_title.text = title
	for c in panel_head.get_children(): c.queue_free()
	for c in panel_body.get_children(): c.queue_free()
	panel.visible = true; panel.size = Vector2.ZERO; _center(panel); _pass_all.call_deferred(panel_body)
	focus_first.call_deferred(panel)
	return panel_body

# ───────── 컨트롤러: 창이 뜨면 첫 버튼에 초점 (십자키로 옮기고 A로 누름) ─────────
func focus_first(n: Node) -> void:
	if not game.pad_used or n == null or not n.is_visible_in_tree(): return
	var b := _first_btn(n)
	if b != null: b.grab_focus()

func _first_btn(n: Node) -> Control:
	for c in n.get_children():
		if c is BaseButton and c.is_visible_in_tree() and not c.disabled and c.text != "✕": return c
		var r := _first_btn(c)
		if r != null: return r
	return null

func set_touch_alpha(a: float) -> void:
	if pad == null: return
	for c in [pad, act_btn, run_btn, pot_btn, mp_btn] + sk_btns: c.modulate.a = a

func set_touch_visible(v: bool) -> void:
	for c in [pad, act_btn, run_btn, pot_btn, mp_btn] + sk_btns: c.self_modulate.a = 1.0 if v else 0.0
	for c in [pad, act_btn, run_btn]: c.visible = v

func hint(text: String) -> Label:
	var l := lbl(text, 13, DIM); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; return l

# 대화
func open_dialog(n: Dictionary) -> void:
	panel.visible = false
	var d: Dictionary = n.def
	var face := AtlasTexture.new(); var fr: AtlasTexture = n.frames[0][0]
	var fk: float = fr.region.size.x / 48.0
	face.atlas = fr.atlas; face.region = Rect2(fr.region.position + Vector2(6, 2) * fk, Vector2(36, 36) * fk)
	dlg_face.texture = face
	# 초상 그림이 있으면 (godot/img/portrait/<npc>.png) 그걸로, 크게
	dlg_face.texture = n.frames[0][0]; dlg_face.custom_minimum_size = Vector2(110, 120)
	var alias := {"g_ferry": "ferry", "i_boat": "ferry", "diver2": "diver"}
	for fk2 in [alias.get(String(n.get("id", "")), String(n.get("id", ""))), String(d.get("sprite", ""))]:
		var pp := "res://img/portrait/%s.png" % fk2
		if fk2 != "" and ResourceLoader.exists(pp): dlg_face.texture = load(pp); dlg_face.custom_minimum_size = Vector2(134, 147); break
	var qs: String = game.quest_state()
	if qs in ["offer", "active", "ready"] and game.quest_is(n) and not game.pl.dead:
		var q: Dictionary = game.cur_quest()
		dlg_name.text = d.name
		for c in dlg_btns.get_children(): c.queue_free()
		if qs == "offer":
			dlg_text.text = keep("〈%s〉  권장 Lv %d\n%s" % [q.title, int(q.lv), q.start])
			dlg_btns.add_child(btn("맡겠습니다", func(): game.quest_accept(); close_panels(), "green"))
			dlg_btns.add_child(btn("다음에", close_panels))
		elif qs == "active":
			dlg_text.text = keep("〈%s〉 %d/%d\n%s" % [q.title, game.quest_progress(), int(q.n), q.wait])
			dlg_btns.add_child(btn("닫기", close_panels))
		else:
			dlg_text.text = keep("〈%s〉\n%s" % [q.title, q.done])
			dlg_btns.add_child(btn("선물 받기", func(): close_panels(); game.quest_complete(), "green"))
		if d.has("shop"): dlg_btns.add_child(btn("가게", func(): open_shop(d.shop, "buy")))
		if d.has("job"): dlg_btns.add_child(btn("수련 안내", func(): open_job(d.job)))
		if d.get("storage", false): dlg_btns.add_child(btn("창고", open_storage))
		dlg.visible = true; dlg.size = Vector2.ZERO; _center(dlg)
		focus_first.call_deferred(dlg)
		game.say_voice("q_%s_%s" % [q.id, {"offer": "s", "active": "w", "ready": "d"}[qs]])
		return
	if d.get("board", false) and not game.pl.dead: open_board(); return
	n.li = (int(n.get("li", 0)) + 1) % d.lines.size()   # 말 걸 때마다 다른 이야기
	var i := [int(n.li)]
	var show := func(): pass
	show = func():
		dlg_name.text = d.name; dlg_text.text = keep(d.lines[i[0]]); game.say_voice("n_%s_%d" % [n.id, i[0]])
		for c in dlg_btns.get_children(): c.queue_free()
		if d.lines.size() > 1: dlg_btns.add_child(btn("더 듣기", func(): i[0] = (i[0] + 1) % d.lines.size(); n.li = i[0]; show.call()))
		if d.has("shop"):
			dlg_btns.add_child(btn("사기", func(): open_shop(d.shop, "buy")))
			dlg_btns.add_child(btn("팔기", func(): open_shop(d.shop, "sell")))
		if d.has("job"): dlg_btns.add_child(btn("수련 안내", func(): open_job(d.job)))
		if d.get("storage", false): dlg_btns.add_child(btn("창고", open_storage, "green"))
		dlg_btns.add_child(btn("닫기", close_panels))
	show.call()
	dlg.visible = true; dlg.size = Vector2.ZERO; _center(dlg)
	focus_first.call_deferred(dlg)

func item_info(it: Dictionary) -> String:
	if it.has("atk"): return "공격 %d~%d" % [it.atk[0], it.atk[1]]
	if it.get("def", 0): return "방어 %d" % it.def
	if it.has("heal"): return "체력 +%d" % it.heal
	if it.has("mana"): return "마력 +%d" % it.mana
	return it.get("desc", "")

var _icon_cache: Dictionary = {}
func item_tex(id: String) -> Texture2D:
	# 물건 그림 (godot/img/item/<id>.png) — 없으면 null 이고 이름 글자로 보여 줌
	if not _icon_cache.has(id):
		var path := "res://img/item/%s.png" % id.get_slice("__", 0)
		_icon_cache[id] = load(path) if ResourceLoader.exists(path) else null
	return _icon_cache[id]

var _fit_cache := {}
func _icon_fit(id: String) -> Texture2D:   # 그림 둘레 빈칸을 잘라 어떤 물건이든 칸을 비슷하게 채움
	if not _fit_cache.has(id):
		var t := item_tex(id); var out: Texture2D = t
		if t != null:
			var im := t.get_image()
			if im != null and not im.is_compressed():
				var r := Rect2i(); var lo := Vector2i(9999, 9999); var hi := Vector2i(-1, -1)
				for yy in im.get_height():
					for xx in im.get_width():
						if im.get_pixel(xx, yy).a > .35: lo = Vector2i(mini(lo.x, xx), mini(lo.y, yy)); hi = Vector2i(maxi(hi.x, xx), maxi(hi.y, yy))
				if hi.x >= 0: r = Rect2i(lo, hi - lo + Vector2i.ONE)
				if r.size.x > 0:
					var q: int = maxi(r.size.x, r.size.y) + 4; var a := AtlasTexture.new(); a.atlas = t; a.region = Rect2(r); a.filter_clip = true
					a.margin = Rect2((q - r.size.x) / 2.0, (q - r.size.y) / 2.0, q - r.size.x, q - r.size.y); out = a
		_fit_cache[id] = out
	return _fit_cache[id]

func icon_rect(id: String, sz := 34) -> Control:
	var t := TextureRect.new(); t.custom_minimum_size = Vector2(sz, sz)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.texture = _icon_fit(id); t.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	return t

func _row(parts: Array) -> HBoxContainer:
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 10)
	for p in parts: h.add_child(p)
	return h

func open_shop(id: String, mode: String) -> void:
	var sh: Dictionary = game.G.SHOPS[id]
	var b := open_panel(sh.title)
	var tabs := panel_head
	var tb := btn("사기", func(): open_shop(id, "buy"), "red" if mode == "buy" else "wood"); tabs.add_child(tb)
	var ts := btn("팔기", func(): open_shop(id, "sell"), "red" if mode == "sell" else "wood"); tabs.add_child(ts)
	var ml := lbl("소지금 %s 전" % _comma(game.pl.money), 15, GOLD); ml.size_flags_horizontal = Control.SIZE_EXPAND_FILL; ml.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT; tabs.add_child(ml)
	if mode == "buy":
		for k in sh.sells:
			var it: Dictionary = game.G.ITEMS[k]
			var nm := lbl(it.name + ("  Lv%d" % it.lv if it.has("lv") else ""), 15); nm.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			if int(it.get("lv", 0)) > int(game.pl.lv): nm.add_theme_color_override("font_color", Color("#c08070"))
			var info := lbl(item_info(it), 12, DIM); info.custom_minimum_size = Vector2(170, 0)
			var pr := lbl("%d 전" % int(it.price), 14, GOLD); pr.custom_minimum_size = Vector2(80, 0)
			var bt := btn("사기", func(): game.buy(k); open_shop(id, "buy"), "green")
			bt.disabled = game.pl.money < int(it.price)
			b.add_child(_row([icon_rect(k), nm, info, pr, bt]))
	else:
		var any := false
		for i in game.pl.inv.size():
			var s: Dictionary = game.pl.inv[i]; var it: Dictionary = game.G.ITEMS[s.id]
			var price: int = game.sell_price(s.id)
			if price <= 0: continue
			any = true
			var nm := lbl("%s  ×%d" % [it.name, s.n], 15); nm.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			var pr := lbl("개당 %d 전" % price, 14, GOLD); pr.custom_minimum_size = Vector2(110, 0)
			var row := _row([icon_rect(s.id), nm, pr, btn("1개 팔기", func(): game.sell(i); open_shop(id, "sell"))])
			if int(s.n) > 1: row.add_child(btn("모두", func(): game.sell(i, true); open_shop(id, "sell")))
			else:
				var gap := Control.new(); gap.custom_minimum_size = BTN; row.add_child(gap)   # 가격 줄 맞춤
			b.add_child(row)
		if not any: b.add_child(hint("팔 물건이 없어요."))

func open_storage() -> void:
	var b := open_panel("창고")
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 16); b.add_child(h)
	for side in ["bag", "store"]:
		var v := VBoxContainer.new(); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; v.add_theme_constant_override("separation", 4); h.add_child(v)
		var arr: Array = game.pl.inv if side == "bag" else game.pl.get("store", [])
		v.add_child(lbl("가방 (%d/%d)" % [arr.size(), game.bag_max()] if side == "bag" else "창고 (%d/40)" % arr.size(), 16, GOLD, serif))
		if arr.is_empty(): v.add_child(hint("비어 있어요."))
		for i in arr.size():
			var it: Dictionary = game.G.ITEMS[arr[i].id]
			var nm := lbl(it.name + ("  ×%d" % arr[i].n if int(arr[i].n) > 1 else ""), 14); nm.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			var bt := btn("맡기기 ▶" if side == "bag" else "◀ 찾기", (func(): game.store_put(i); open_storage()) if side == "bag" else (func(): game.store_take(i); open_storage()))
			v.add_child(_row([icon_rect(arr[i].id, 36), nm, bt]))

const EQ_SLOTS := [["helm", "머리"], ["weapon", "무기"], ["armor", "몸"], ["shield", "방패"], ["boots", "발"], ["acc", "장신구"]]
func _job_card(k: String) -> PanelContainer:
	var j: Dictionary = game.G.JOBS[k]
	var p := PanelContainer.new(); var s := sb(Color("#2a2014"), Color(j.color), 0, 6, 10); s.border_width_left = 4; s.shadow_size = 0
	p.add_theme_stylebox_override("panel", s)
	var v := VBoxContainer.new(); p.add_child(v)
	v.add_child(lbl("%s  · %s" % [j.name, j.hall], 17, Color(j.color), serif))
	var d := lbl(j.desc, 13, DIM); d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; v.add_child(d)
	v.add_child(lbl("배우는 기술: " + ", ".join(j.skills), 13, Color("#bbbbaa")))
	return p

func open_job(k: String) -> void:
	var j: Dictionary = game.G.JOBS[k]
	var b := open_panel(j.hall)
	b.add_child(_job_card(k))
	if game.pl.job == "peasant":
		if int(game.pl.lv) >= 5:
			b.add_child(btn("%s의 길을 택하기 (한 번 정하면 바꿀 수 없어요)" % j.name, func(): game.join_job(k); close_panels(), "red", 16))
		else:
			b.add_child(hint("5레벨이 되면 여기서 %s의 길을 택할 수 있어요. (지금 %d레벨)" % [j.name, int(game.pl.lv)]))
	elif game.pl.job == k:
		b.add_child(hint("이미 %s입니다. 레벨이 오르면 새 기술을 익혀요." % j.name))
	else:
		b.add_child(hint("이미 다른 길을 걷고 있어요."))

# 방(榜): 일거리 고르기·일삯 받기
func open_board() -> void:
	for n in game.npcs: if n.def.get("board", false) and not n.get("obj", false): game.say_voice(game.voice_of(String(n.id), String(n.def.lines[0]))); break
	var b := open_panel("방(榜) · 일거리"); var o: Dictionary = game.pl.get("side", {})
	if not o.is_empty():
		var c := _card(Color("#2a2014"), GOLD2); c.custom_minimum_size = Vector2(560, 0); b.add_child(c); var v := VBoxContainer.new(); c.add_child(v)
		v.add_child(lbl(_side_name(o), 19, GOLD, serif)); v.add_child(lbl("지금까지 %d / %d" % [int(o.c), int(o.n)], 16, Color("#9fe0ff"))); v.add_child(lbl(_side_pay(o), 14, Color("#e8dcc0")))
		var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 10); b.add_child(h)
		if game.side_ready(): h.add_child(btn("일삯 받기", func(): close_panels(); game.side_done(), "green"))
		else: h.add_child(btn("그만두기", func(): game.pl["side"] = {}; hud_key = ""; open_board()))
		h.add_child(btn("닫기", close_panels)); return
	b.add_child(hint("하나를 골라 맡으세요. 마치면 사비성·웅진성 어느 나졸에게나 일삯을 받을 수 있어요."))
	for q: Dictionary in game.board_offers():
		var c := _card(); c.custom_minimum_size = Vector2(560, 0); b.add_child(c); var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 12); c.add_child(h)
		var v := VBoxContainer.new(); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(v); var m: Dictionary = game.G.MONSTERS[q.t]
		v.add_child(lbl(_side_name(q), 18, GOLD, serif)); var wh := mon_where(q.t)
		v.add_child(lbl("Lv %d · %s" % [int(m.lv), wh], 13, Color("#9fe0ff"))); v.add_child(lbl(_side_pay(q), 13, Color("#e8dcc0")))
		var bt := btn("맡기", func(): game.side_take(q); close_panels(), "green"); bt.size_flags_vertical = Control.SIZE_SHRINK_CENTER; h.add_child(bt)

func _side_name(o: Dictionary) -> String: return ("두목 겨루기 · %s" % game.G.MONSTERS[o.t].name) if game.G.MONSTERS[o.t].get("boss", false) else "%s %d마리 잡기" % [game.G.MONSTERS[o.t].name, int(o.n)]
func _side_pay(o: Dictionary) -> String: return "일삯 · 엽전 %s전 · 경험치 %s · %s ×%d" % [_comma(int(o.money)), _comma(int(o.exp)), game.G.ITEMS[o.item[0]].name, int(o.item[1])]

func mon_where(id: String) -> String:
	var out := []
	for mid in game.G.MAPS: for sp in game.maps[mid].spawns: if sp.mon == id and not out.has(game.maps[mid].name): out.append(game.maps[mid].name)
	return ", ".join(out.slice(0, 2))

func open_world() -> void:
	var b := open_panel("세계 지도")
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 14); b.add_child(h)
	var tip := hint("장소를 누르면 설명이 나와요.")
	var gmap := Control.new(); gmap.custom_minimum_size = Vector2(440, 320)   # 이름이 긴 곳(7글자)도 안 겹치게 넓힘
	var W: Dictionary = game.G.WORLD
	const NW := 88.0; const NH := 28.0
	var pos := func(k): return Vector2(10 + W[k].gx * 110, 30 + W[k].gy * 78)
	gmap.draw.connect(func():
		gmap.draw_style_box(sb(Color("#26301c"), GOLD2, 1, 8, 0), Rect2(Vector2.ZERO, gmap.custom_minimum_size))
		if ResourceLoader.exists("res://img/ui/worldmap.png"):
			gmap.draw_texture_rect(game.tex("res://img/ui/worldmap.png"), Rect2(Vector2(2, 2), gmap.custom_minimum_size - Vector2(4, 4)), false, Color(1, 1, 1, .55))
		for l in game.G.WORLD_LINKS:   # 길은 칸 가장자리에서 가장자리로, 꺾은 선으로만 (글자를 안 지나감)
			var col := Color("#8a8478") if W[l[1]].get("locked", false) else Color("#e0b850")
			var a: Vector2 = pos.call(l[0]); var c: Vector2 = pos.call(l[1]); var dx: int = signi(int(W[l[1]].gx) - int(W[l[0]].gx)); var dy: int = signi(int(W[l[1]].gy) - int(W[l[0]].gy))
			var h2 := Vector2(NW / 2, NH / 2); var p0 := a + h2; var p3 := c + h2; var key := PackedVector2Array([p0])
			if dy == 0 and absi(int(W[l[1]].gx) - int(W[l[0]].gx)) > 1: key.append(p0 + Vector2(0, -29)); key.append(p3 + Vector2(0, -29))   # 사이의 다른 곳은 위로 돌아감
			elif dx != 0 and dy != 0: key.append(Vector2(p0.x, p3.y))
			key.append(p3)
			var pts := PackedVector2Array([p0])   # 가로·세로로 곧게, 모서리만 둥글게
			for q in range(1, key.size() - 1):
				var u := (key[q - 1] - key[q]).normalized(); var v := (key[q + 1] - key[q]).normalized(); var r := 13.0
				for e in 9:
					var th := e / 8.0 * PI / 2; pts.append(key[q] + (u + v) * r - v * r * cos(th) - u * r * sin(th))
			pts.append(p3)
			gmap.draw_polyline(pts, Color(.16, .1, .05, .75), 7, true); gmap.draw_polyline(pts, col.darkened(.25), 4.5, true); gmap.draw_polyline(pts, col.lightened(.18), 1.6, true))
	for k in W:
		var w: Dictionary = W[k]
		var col := Color("#444444") if w.get("locked", false) else (Color("#c0392b") if w.kind == "town" else (Color("#5a4a6a") if w.kind == "dungeon" else Color("#3f8a3a")))
		var seen: bool = game.pl.visited.has(k) and not w.get("locked", false)
		if not seen: col = col.darkened(.35)
		var nb := Button.new(); nb.text = w.name; nb.add_theme_font_size_override("font_size", 12 if String(w.name).length() < 7 else 11); nb.position = pos.call(k); nb.size = Vector2(NW, NH); nb.custom_minimum_size = Vector2(NW, NH); nb.clip_text = true
		if not seen: nb.add_theme_color_override("font_color", Color("#c8c0b0"))
		var here: bool = k == game.pl.map
		var st := sb(col, GOLD if here else Color("#1a120a"), 2, 5, 1); st.shadow_size = 0
		nb.add_theme_stylebox_override("normal", st); nb.add_theme_stylebox_override("hover", st); nb.add_theme_stylebox_override("pressed", st); nb.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
		nb.pressed.connect(func(): tip.text = "%s%s\n%s" % [w.name, ("  · 권장 Lv " + w.lv) if w.lv != "" else "", w.desc])
		gmap.add_child(nb)
	h.add_child(gmap)
	var mini := TextureRect.new(); mini.texture = _minimap(); mini.custom_minimum_size = Vector2(270, 290); mini.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; mini.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	mini.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST; h.add_child(mini)
	b.add_child(tip)

func _mdot(img: Image, x: float, y: float, r: float, c: Color) -> void:
	for yy in range(int(y - r), int(y + r) + 1):
		for xx in range(int(x - r), int(x + r) + 1):
			if xx >= 0 and yy >= 0 and xx < img.get_width() and yy < img.get_height() and Vector2(xx + .5 - x, yy + .5 - y).length() <= r: img.set_pixel(xx, yy, c)

func _minimap_real(m: Dictionary, gp: String, with_player: bool) -> Texture2D:
	# 진짜 바닥 그림을 줄인 것(한 칸 4px) 위에 담·나무·지붕을 얹음 → 길이 화면과 똑같이 굽음
	const K := 4
	var src := (load(gp) as Texture2D).get_image(); if src.is_compressed(): src.decompress()
	src.convert(Image.FORMAT_RGBA8); var img := src
	for y in m.h:   # 성벽
		for x in m.w:
			if (m.g[y] as String)[x] == "W": img.fill_rect(Rect2i(x * K, y * K, K, K), Color("#5d5a55"))
	for o: Array in m.objs:
		var kd: String = o[0]; var ox: float = (o[1] + o[3] / 2.0) * K; var oy: float = (o[2] + .5) * K
		if kd.begins_with("cwall") or kd.begins_with("gwall") or kd.begins_with("ewall") or kd.begins_with("fence") or kd.contains("wall"):
			img.fill_rect(Rect2i(o[1] * K, o[2] * K, maxi(1, int(o[3])) * K, K).intersection(Rect2i(Vector2i.ZERO, img.get_size())), Color("#5d5a55") if not kd.begins_with("fence") else Color("#7a5a34"))
		elif kd in ["pine", "pine2", "oak", "willow", "bigtree", "cherry", "ytree_c", "ytree_o"]:
			var big: float = 3.6 if kd == "bigtree" else 2.6
			_mdot(img, ox + .7, oy - 1.3, big, Color("#22401c")); _mdot(img, ox, oy - 2, big - .5, Color("#e0a9b4") if kd in ["cherry", "ytree_c"] else Color("#3f6b2c"))
		elif kd == "cave": _mdot(img, ox, oy - 3, 6.5, Color("#6f6a60")); _mdot(img, ox, oy - 1, 3, Color("#15110d"))
		elif kd.begins_with("stall"): img.fill_rect(Rect2i(o[1] * K, o[2] * K, 7, 4), Color("#9a4a34"))
	for bd in m.blds:
		var r := Rect2i(bd[1] * K, bd[2] * K, bd[3] * K, bd[4] * K); var thatch: bool = bd[0] in ["house", "house2", "fisher", "storage", "smith", "hideout"]
		img.fill_rect(r.grow(1), Color("#2a1d12")); img.fill_rect(r, Color("#c99a4e") if thatch else Color("#5b6672"))
		img.fill_rect(Rect2i(r.position.x, r.position.y + r.size.y / 2, r.size.x, 1), Color("#8a6630") if thatch else Color("#3b444d"))
	for e in m.exits: img.fill_rect(Rect2i(e[0] * K, e[1] * K, K, K), Color("#ffd34d"))
	if with_player: _mdot(img, (game.pl.x + .5) * K, (game.pl.y + .5) * K, 6, Color.BLACK); _mdot(img, (game.pl.x + .5) * K, (game.pl.y + .5) * K, 4.6, Color("#ff3b3b"))
	return ImageTexture.create_from_image(img)

func _minimap(with_player := true) -> Texture2D:
	var m: Dictionary = game.map
	var gp := "res://ground/%s/mini.webp" % m.id
	if ResourceLoader.exists(gp): return _minimap_real(m, gp, with_player)
	var img := Image.create(m.w, m.h, false, Image.FORMAT_RGBA8)
	var col := {"y": "#c4a575", "D": "#8a867c", ".": "#4f8a30", "*": "#5f9a40", "g": "#467d2a", ",": "#c9a46b", "p": "#aaa497", "h": "#7a5636", "r": "#6f8f78", "s": "#dfc994", "~": "#2f6db0", "=": "#9a6b3a", "W": "#777777", "K": "#6e604c", "F": "#8a5a2e", "o": "#888888", "C": "#111111", "Y": "#c4a575", "c": "#9a8d7a", "O": "#ffd34d", "v": "#1d1a17"}
	for y in m.h:
		var row: String = m.g[y]; var so: String = m.solid[y]
		for x in m.w:
			var c: String = row[x]
			var cc: String = col.get(c, "#000000")
			if so[x] == "1" and not ("Wr~DKCFov".contains(c)): cc = "#24532a" if ".*g".contains(c) else ("#6a5f52" if "cp".contains(c) and m.get("fx", "") == "dark" else "#8f6d44")
			img.set_pixel(x, y, Color(cc))
	for bd in m.blds:
		for yy in range(bd[2], bd[2] + bd[4]):
			for xx in range(bd[1], bd[1] + bd[3]): img.set_pixel(xx, yy, Color("#cc9966"))
	for e in m.exits: img.set_pixel(e[0], e[1], Color("#ffd34d"))
	for dy in (range(-1, 2) if with_player else []):
		for dx in range(-1, 2):
			var px: int = game.pl.x + dx; var py: int = game.pl.y + dy
			if px >= 0 and py >= 0 and px < m.w and py < m.h: img.set_pixel(px, py, Color("#ff3b3b"))
	return ImageTexture.create_from_image(img)

func _comma(n: int) -> String:
	var s := str(n); var out := ""
	while s.length() > 3: out = "," + s.substr(s.length() - 3) + out; s = s.substr(0, s.length() - 3)
	return s + out

func update_hud() -> void:
	var pl: Dictionary = game.pl
	var k := "%s/%s/%s/%s/%s/%s/%s/%s/%s" % [pl.hp, pl.mp, pl.lv, pl.money, pl.exp, pl.inv.size(), pl.dead, game.quest_hint() + str(pl.get("side", {}).get("c", "")) + str(pl.get("side", {}).get("t", "")), JSON.stringify(pl.get("quick", {}))]
	if k == hud_key: return
	hud_key = k; pot_btn.queue_redraw(); mp_btn.queue_redraw()
	name_lbl.text = pl.name; job_lbl.text = game.G.JOBS[pl.job].name; lv_lbl.text = "Lv %d" % pl.lv
	var js := StyleBoxFlat.new(); js.bg_color = Color(game.G.JOBS[pl.job].get("color", "#a3352a")); js.set_corner_radius_all(3); js.content_margin_left = 5; js.content_margin_right = 5
	job_lbl.get_parent().add_theme_stylebox_override("panel", js)
	var bw: float = hp_fill.get_parent().size.x   # 틀 안쪽 창 폭
	hp_fill.size.x = roundf(bw * float(pl.hp) / pl.maxHp); hp_lbl.text = "%d / %d" % [pl.hp, pl.maxHp]
	mp_fill.size.x = roundf(bw * float(pl.mp) / pl.maxMp); mp_lbl.text = "%d / %d" % [pl.mp, pl.maxMp]
	money_lbl.text = "엽전 %s 전" % _comma(pl.money)
	var qt := _quest_track()
	quest_box.visible = qt[0] != ""
	quest_head.text = ("▾ " if quest_open else "▸ ") + String(qt[0])
	var sd: Dictionary = pl.get("side", {}); var qtx: String = qt[1]
	if not sd.is_empty(): qtx += "%s방 · %s %s" % ["\n" if qtx != "" else "", game.G.MONSTERS[sd.t].name, "✓ 나졸에게 일삯 받기" if game.side_ready() else "%d / %d" % [int(sd.c), int(sd.n)]]
	if qt[0] == "" and qtx != "": quest_box.visible = true; quest_head.text = "일거리"
	quest_lbl.text = keep(qtx); quest_lbl.visible = quest_open and qtx != ""
	quest_box.reset_size()
	exp_fill.size.x = exp_fill.get_parent().size.x * float(pl.exp) / game.exp_need(pl.lv)

# 왼쪽 의뢰 알림: [제목, 내용]
func _quest_track() -> Array:
	var pl: Dictionary = game.pl
	if pl.dead: return ["혼령", "사비성 수성당이나 웅진 곰사당 무녀에게 가세요"]
	var q: Dictionary = game.cur_quest()
	var st: String = game.quest_state()
	match st:
		"offer": return ["새 의뢰 · " + String(q.title), "%s에게 말 걸기" % game.quest_place(q.giver, q.get("at"))]
		"locked": return ["수련", "사비성 수련처에서 직업 고르기" if int(pl.lv) >= 5 else "5레벨까지 사냥하기 (지금 %d레벨)" % int(pl.lv)]
		"active": return [q.title, "%s  %d / %d\n%s" % [_q_target(q), game.quest_progress(), int(q.n), q.get("wait", "")]]
		"ready":
			var w: Array = game.quest_who()
			return [q.title + ("" if q.kind == "talk" else " ✓"), "%s에게 가기" % game.quest_place(w[0], w[1])]
	return ["이야기 뒤의 이야기", "나졸의 방(榜)에서 두목과 다시 겨룰 수 있어요"] if (pl.get("side", {}) as Dictionary).is_empty() else ["", ""]

func _q_target(q: Dictionary) -> String:
	match q.kind:
		"kill": return game.G.MONSTERS[q.target].name
		"collect": return game.G.ITEMS[q.target].name
		"talk": return game.G.NPCS[q.target].name
	return String(q.get("find", ""))

func set_zone(s: String) -> void:
	zone_lbl.text = s

# 받침에 맞춰 을/를·이/가·은/는·과/와 고르기
# 한글 낱말이 줄 끝에서 "가세/요"처럼 잘리지 않게: 글자 사이에 안 보이는 '붙임' 글자를 넣음
func keep(s: String) -> String:
	var o := ""
	for i in s.length():
		o += s[i]
		if i + 1 < s.length() and s.unicode_at(i) > 32 and s.unicode_at(i + 1) > 32 and (s.unicode_at(i) >= 0xAC00 or s.unicode_at(i + 1) >= 0xAC00): o += String.chr(0x2060)
	return o

func josa(s: String) -> String:
	for j: Array in [["을(를)", "을", "를"], ["이(가)", "이", "가"], ["은(는)", "은", "는"], ["과(와)", "과", "와"]]:
		var i := s.find(j[0])
		while i > 0:
			var u := s.unicode_at(i - 1); var jong: bool = u >= 0xAC00 and u <= 0xD7A3 and (u - 0xAC00) % 28 != 0
			s = s.substr(0, i) + (j[1] if jong else j[2]) + s.substr(i + 4); i = s.find(j[0])
	return s

func log_msg(s: String, c := Color("#eeeeee")) -> void:
	s = josa(s)
	var t := lbl(s, 14, c); t.add_theme_color_override("font_outline_color", Color.BLACK); t.add_theme_constant_override("outline_size", 4)
	var room: float = maxf(300.0, root.size.x - 220.0 - (380.0 if game.pl.get("skills", []).size() > 1 else 300.0))   # 기술 단추를 덮지 않게 넘치면 줄바꿈
	if t.get_theme_font("font").get_string_size(t.text, 0, -1, 14).x > room: t.text = keep(t.text); t.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; t.custom_minimum_size.x = room
	# 글자 뒤에 옅은 그늘(땅 무늬 위에서도 읽히게), 글자 폭만큼만
	var l := PanelContainer.new(); l.mouse_filter = Control.MOUSE_FILTER_IGNORE; l.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	var sb := StyleBoxFlat.new(); sb.bg_color = Color(0.06, 0.04, 0.03, 0.80); sb.set_corner_radius_all(4)
	sb.content_margin_left = 8; sb.content_margin_right = 8; sb.content_margin_top = 0; sb.content_margin_bottom = 1
	l.add_theme_stylebox_override("panel", sb); l.add_child(t)
	log_box.add_child(l)
	while log_box.get_child_count() > 5: log_box.get_child(0).free()
	var tw := l.create_tween(); tw.tween_interval(6.0); tw.tween_property(l, "modulate:a", 0.0, 1.5); tw.tween_callback(l.queue_free)

func log_rect() -> Rect2:   # 지금 보이는 알림 글이 차지한 화면 자리
	var r := Rect2()
	if log_box == null or not log_box.is_visible_in_tree(): return r
	for c: Control in log_box.get_children():
		if c.modulate.a > .2: r = c.get_global_rect() if r.size.y == 0 else r.merge(c.get_global_rect())
	return r

func banner(s: String) -> void:
	banner_lbl.text = s
	var dg := false
	for ch in s: if ch.is_valid_int(): dg = true
	banner_lbl.add_theme_font_override("font", serif if dg else brush)   # 붓글씨체 숫자는 2가 ㄹ처럼 보여서 숫자가 있으면 바탕체
	var tw := create_tween(); banner_lbl.modulate.a = 0
	tw.tween_property(banner_lbl, "modulate:a", 1.0, .4); tw.tween_interval(1.4); tw.tween_property(banner_lbl, "modulate:a", 0.0, .4)

# 큰 알림(레벨 오름·의뢰 완료): 금빛 글씨 + 아래 한 줄
var _big: Control
func big(title: String, sub: String, c := Color("#ffd75e")) -> void:
	if _big != null and is_instance_valid(_big): _big.queue_free()
	var box := VBoxContainer.new(); _big = box; box.mouse_filter = Control.MOUSE_FILTER_IGNORE; box.add_theme_constant_override("separation", -2)
	box.set_anchors_preset(Control.PRESET_CENTER_TOP); box.position = Vector2(-300, 84); box.size = Vector2(600, 90); box.pivot_offset = Vector2(300, 45); root.add_child(box)
	for q: Array in [[title, 40, c, 12], [sub, 16, Color("#fff3d0"), 7]]:
		if q[0] == "": continue
		var l := lbl(q[0], q[1], q[2], serif if q[1] > 20 else null); l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; l.mouse_filter = Control.MOUSE_FILTER_IGNORE
		l.add_theme_color_override("font_outline_color", Color("#3a1606")); l.add_theme_constant_override("outline_size", q[3]); box.add_child(l)
	box.scale = Vector2(.5, .5); box.modulate.a = 0.0
	var tw := create_tween(); tw.tween_property(box, "scale", Vector2.ONE, .35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(box, "modulate:a", 1.0, .15); tw.tween_interval(1.9); tw.tween_property(box, "modulate:a", 0.0, .5); tw.tween_callback(box.queue_free)
func level_up(lv: int, sub: String) -> void: big("레벨 %d!" % lv, sub)
func chapter(q: Dictionary) -> void:
	big("%d장 · %s" % [int(q.ch), q.cht], String(q.get("chs", "")), Color("#ffe39a"))

func quest_done(q: Dictionary) -> void: big("의뢰 완료", String(q.title), Color("#ffb3cf"))

func fade(on: bool) -> void:
	var tw := create_tween(); tw.tween_property(fade_rect, "color:a", 1.0 if on else 0.0, .25)

# ───────── 타이틀 / 캐릭터 만들기 ─────────
func _build_title() -> void:
	title_layer = Control.new(); title_layer.set_anchors_preset(Control.PRESET_FULL_RECT); root.add_child(title_layer)
	if ResourceLoader.exists("res://img/ui/title.png"):   # 타이틀 큰 그림 (있으면)
		var art := TextureRect.new(); art.set_anchors_preset(Control.PRESET_FULL_RECT); art.mouse_filter = Control.MOUSE_FILTER_IGNORE
		art.texture = load("res://img/ui/title.png"); art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		art.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR; title_layer.add_child(art)
	var shade := TextureRect.new(); shade.set_anchors_preset(Control.PRESET_FULL_RECT); shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var gr := Gradient.new(); gr.set_color(0, Color(.05, .04, .02, .0)); gr.set_color(1, Color(.05, .04, .02, .7)); gr.add_point(.45, Color(.05, .04, .02, .05))
	var gt := GradientTexture2D.new(); gt.gradient = gr; gt.fill_from = Vector2(0, 0); gt.fill_to = Vector2(0, 1); shade.texture = gt; shade.stretch_mode = TextureRect.STRETCH_SCALE
	title_layer.add_child(shade)
	var col := VBoxContainer.new(); col.set_anchors_preset(Control.PRESET_FULL_RECT); col.alignment = BoxContainer.ALIGNMENT_CENTER; col.add_theme_constant_override("separation", 6); title_layer.add_child(col)
	var logo_row := HBoxContainer.new(); logo_row.alignment = BoxContainer.ALIGNMENT_CENTER; logo_row.add_theme_constant_override("separation", 14); col.add_child(logo_row)
	var logo := TextureRect.new(); logo.texture = load("res://img/ui/logo.png"); logo.custom_minimum_size = Vector2(420, 140)
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; logo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; logo.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR; logo_row.add_child(logo)
	var seal := PanelContainer.new(); var ss := StyleBoxFlat.new(); ss.bg_color = Color("#b0281e"); ss.set_corner_radius_all(4); ss.border_color = Color("#f8e8d0"); ss.set_border_width_all(2); ss.content_margin_left = 6; ss.content_margin_right = 6; ss.content_margin_top = 2; ss.content_margin_bottom = 2
	seal.add_theme_stylebox_override("panel", ss); var sl := lbl("扶餘\n傳記", 16, Color("#f8e8d0"), serif); sl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; seal.add_child(sl)
	seal.rotation_degrees = -6; seal.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var band := TextureRect.new(); band.texture = band_tex; band.stretch_mode = TextureRect.STRETCH_TILE; band.custom_minimum_size = Vector2(380, 6); band.size_flags_horizontal = Control.SIZE_SHRINK_CENTER; band.visible = false; col.add_child(band)
	var sub := lbl("백제의 바다, 사비에서 시작하는 이야기", 15, Color("#fff2d8")); sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; col.add_child(sub)
	title_menu = VBoxContainer.new(); title_menu.add_theme_constant_override("separation", 10); title_menu.size_flags_horizontal = Control.SIZE_SHRINK_CENTER; col.add_child(title_menu)
	var gap := Control.new(); gap.custom_minimum_size = Vector2(0, 14); title_menu.add_child(gap)
	# 버전 · 빌드 (오른쪽 아래)
	var bn: int = maxi(game._vnum("res://version.txt"), game._vnum("user://patch_ver.txt") if FileAccess.file_exists("user://patch.pck") else 0)
	var vl := lbl("v%s · 빌드 %d" % ["1.0", bn], 14, Color("#fff2d8"))
	vl.add_theme_color_override("font_outline_color", Color.BLACK); vl.add_theme_constant_override("outline_size", 4)
	vl.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT); vl.position = Vector2(-190, -34); vl.size = Vector2(176, 24); vl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	title_layer.add_child(vl)
	upd_lbl = lbl("", 14, Color("#fff2d8")); upd_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	upd_lbl.add_theme_color_override("font_outline_color", Color.BLACK); upd_lbl.add_theme_constant_override("outline_size", 4); col.add_child(upd_lbl)
	upd_bar = ProgressBar.new(); upd_bar.show_percentage = false; upd_bar.custom_minimum_size = Vector2(300, 10); upd_bar.size_flags_horizontal = Control.SIZE_SHRINK_CENTER; upd_bar.visible = false; upd_bar.max_value = 1.0; col.add_child(upd_bar)
	# 캐릭터 만들기
	create_box = framed(Vector2(500, 0)); create_box.size_flags_horizontal = Control.SIZE_SHRINK_CENTER; create_box.visible = false; col.add_child(create_box)
	var cv := VBoxContainer.new(); cv.add_theme_constant_override("separation", 8); create_box.add_child(cv)
	var ch := lbl("나그네 만들기", 20, GOLD, serif); ch.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; cv.add_child(ch)
	var row := HBoxContainer.new(); row.add_theme_constant_override("separation", 16); cv.add_child(row)
	var pp := PanelContainer.new(); pp.add_theme_stylebox_override("panel", sb(Color("#2a3a1e"), GOLD2, 1, 8, 2)); row.add_child(pp)
	preview = TextureRect.new(); preview.custom_minimum_size = Vector2(134, 144); preview.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; preview.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED; pp.add_child(preview)
	var rv := VBoxContainer.new(); rv.size_flags_horizontal = Control.SIZE_EXPAND_FILL; rv.add_theme_constant_override("separation", 10); rv.alignment = BoxContainer.ALIGNMENT_CENTER; row.add_child(rv)
	name_edit = LineEdit.new(); name_edit.placeholder_text = "이름 (8자까지)"; name_edit.max_length = 8; name_edit.alignment = HORIZONTAL_ALIGNMENT_CENTER
	name_edit.add_theme_stylebox_override("normal", sb(Color("#1a140c"), GOLD2, 1, 6, 8)); name_edit.add_theme_stylebox_override("focus", sb(Color("#1a140c"), GOLD, 1, 6, 8))
	name_edit.add_theme_font_size_override("font_size", 18); rv.add_child(name_edit)
	var gr2 := HBoxContainer.new(); rv.add_child(gr2)
	for g in [["m", "사내"], ["f", "아낙"]]:
		var b := btn(g[1], func(): game.pl.gender = g[0]; _refresh_create()); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; b.set_meta("g", g[0]); gr2.add_child(b); gender_btns.append(b)
	var cr := HBoxContainer.new(); cr.add_theme_constant_override("separation", 12); rv.add_child(cr)
	for i in 4:
		var b := Button.new(); b.custom_minimum_size = Vector2(40, 40); b.set_meta("i", i)
		b.pressed.connect(func(): game.pl.color = i; _refresh_create()); cr.add_child(b); color_btns.append(b)
	cv.add_child(btn("사비성으로", _on_start, "red", 18))
	var ver := lbl("고도 엔진 빌드 · 사냥과 성장", 12, Color("#998877")); ver.set_anchors_preset(Control.PRESET_CENTER_BOTTOM); ver.position = Vector2(-160, -26); ver.size = Vector2(320, 20); ver.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; title_layer.add_child(ver)
	create_box.visibility_changed.connect(func(): ver.visible = not create_box.visible)

var upd_lbl: Label; var upd_bar: ProgressBar
# 처음 화면 업데이트 표시 (busy면 시작 버튼 잠금)
func set_update_state(t: String, prog: float, busy: bool) -> void:
	if upd_lbl == null: return
	upd_lbl.text = t; upd_bar.visible = prog >= 0.0; upd_bar.value = maxf(prog, 0.0)
	for c in title_menu.get_children():
		if c is Button: c.disabled = busy
	if not busy: focus_first(title_menu)
	if t == "최신 버전이에요":
		get_tree().create_timer(2.0).timeout.connect(func():
			if is_instance_valid(upd_lbl) and upd_lbl.text == "최신 버전이에요": upd_lbl.text = "")

func show_title(has_save: bool) -> void:
	if has_save:
		var c := btn("이어하기", func(): game.pl = game.new_player(); game.pl.merge(game.load_save(), true); _go(false), "green", 18); c.custom_minimum_size = Vector2(260, 50); title_menu.add_child(c)
	var n := btn("새로 시작", func(): title_menu.visible = false; create_box.visible = true; game.pl = game.new_player(); _refresh_create(), "red", 18)
	n.custom_minimum_size = Vector2(260, 50); title_menu.add_child(n)

func _refresh_create() -> void:
	for b in gender_btns:
		var on: bool = b.get_meta("g") == game.pl.gender
		b.add_theme_stylebox_override("normal", sb(Color("#7a5a2a") if on else Color("#2a2014"), GOLD2, 1, 6, 8))
	for b in color_btns:
		var i: int = b.get_meta("i")
		var s := sb(Color(game.CLOTH_COLORS[i]), GOLD if i == game.pl.color else Color.BLACK, 3 if i == game.pl.color else 2, 20, 0); s.shadow_size = 0
		b.add_theme_stylebox_override("normal", s); b.add_theme_stylebox_override("hover", s); b.add_theme_stylebox_override("pressed", s); b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())

func _on_start() -> void:
	var n := name_edit.text.strip_edges()
	if n == "": name_edit.placeholder_text = "이름을 지어 주세요"; name_edit.grab_focus(); return
	game.pl.name = n.substr(0, 8); _go(true)

func _go(is_new: bool) -> void:
	title_layer.visible = false; play_ui.visible = true
	DisplayServer.virtual_keyboard_hide()
	game.start_game(is_new)

func _process(delta: float) -> void:
	for b in sk_btns: if b.visible: b.queue_redraw()
	mini_t += delta
	if mini_t > .25 and play_ui.visible: mini_t = 0; mini_ctrl.queue_redraw(); pot_btn.queue_redraw(); mp_btn.queue_redraw()
	if title_layer.visible and create_box.visible:
		prev_t += delta   # 게임 안과 같은 걷기 8칸. 방향마다 두 바퀴 걷고 다음 방향으로
		var k: String = game.player_key(); var w: Array = game.walk_frames(k); var n := 4 if w.is_empty() else 8
		if prev_t > .11 * 8.0 / n: prev_t = 0; prev_f += 1
		if prev_f >= n * 2: prev_f = 0; prev_dir = (prev_dir + 1) % 4
		var dr: int = [0, 1, 3, 2][prev_dir]
		preview.texture = game.char_frames(k)[dr][[0, 1, 0, 2][prev_f % 4]] if w.is_empty() else w[dr][prev_f % n]

# ───────── 터치: 방향키·행동 버튼 (여러 손가락) ─────────
func _pad_dir_at(p: Vector2) -> int:
	var c := pad.global_position + pad.size / 2
	var d := p - c
	if d.length() < 16: return -1
	if abs(d.x) > abs(d.y): return 1 if d.x < 0 else 2
	return 3 if d.y < 0 else 0

func _hit(c: Control, p: Vector2, grow := 20.0) -> bool:
	return c.visible and c.get_global_rect().grow(grow).has_point(p)

func _press(id: int, p: Vector2) -> bool:
	if game.pad_used: game.pad_used = false; set_touch_visible(true)
	if not play_ui.visible or menu_is_open() or panel.visible: return false
	if _hit(pad, p, 30): touches[id] = "pad"; _set_pad(_pad_dir_at(p)); return true
	if _hit(act_btn, p, 10): touches[id] = "act"; game.input_act = true; act_btn.queue_redraw(); return true
	if _hit(run_btn, p, 6): game.toggle_run(); return true
	for b in sk_btns:
		if _hit(b, p, 4): game.use_skill(b.get_meta("i")); return true
	if _hit(pot_btn, p, 4): game.quick_use("hp"); pot_btn.queue_redraw(); return true
	if _hit(mp_btn, p, 4): game.quick_use("mp"); mp_btn.queue_redraw(); return true
	if _hit(mini_ctrl, p, 0): open_world(); return true
	return false

func _release(id: int) -> void:
	if not touches.has(id): return
	var what: String = touches[id]; touches.erase(id)
	if what == "pad" and not touches.values().has("pad"): _set_pad(-1)
	if what == "act" and not touches.values().has("act"): game.input_act = false; act_btn.queue_redraw()

func _set_pad(d: int) -> void:
	pad_dir = d; game.input_dir = d; pad.queue_redraw()

func _input(ev: InputEvent) -> void:
	if ev is InputEventScreenTouch:
		if ev.pressed:
			if _press(ev.index, ev.position): get_viewport().set_input_as_handled()
		else: _release(ev.index)
	elif ev is InputEventScreenDrag:
		if touches.get(ev.index, "") == "pad": _set_pad(_pad_dir_at(ev.position))
	elif ev is InputEventMouseButton and ev.device != InputEvent.DEVICE_ID_EMULATION and ev.button_index == MOUSE_BUTTON_LEFT:
		if ev.pressed: _press(100, ev.position)
		else: _release(100)
	elif ev is InputEventMouseMotion and ev.device != InputEvent.DEVICE_ID_EMULATION and touches.get(100, "") == "pad":
		_set_pad(_pad_dir_at(ev.position))

# ───────── 전체 화면 메뉴 (게임 멈춤 · 위쪽 탭) ─────────
var menu_layer: Control; var menu_tabs: HBoxContainer; var menu_cols: HBoxContainer; var menu_tab := "stat"
const MENU_TABS := [["stat", "능력 · 기술"], ["gear", "장비 · 가방"], ["quest", "의뢰"], ["dex", "도감"], ["av", "소리 · 화면"], ["set", "저장 · 설정"]]

func _build_menu() -> void:
	menu_layer = Control.new(); menu_layer.set_anchors_preset(Control.PRESET_FULL_RECT); menu_layer.visible = false; root.add_child(menu_layer)
	var bg := ColorRect.new(); bg.color = Color(.06, .045, .03, 1.0); bg.set_anchors_preset(Control.PRESET_FULL_RECT); menu_layer.add_child(bg)
	var top := HBoxContainer.new(); top.set_anchors_preset(Control.PRESET_TOP_WIDE); top.offset_left = 12; top.offset_right = -12; top.offset_top = 8; top.offset_bottom = 54
	top.add_theme_constant_override("separation", 6); menu_layer.add_child(top)
	menu_tabs = HBoxContainer.new(); menu_tabs.add_theme_constant_override("separation", 4); top.add_child(menu_tabs)
	var sp := Control.new(); sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL; top.add_child(sp)
	var cb := btn("닫기 ✕", close_menu, "wood", 16); cb.custom_minimum_size = Vector2(96, 44); top.add_child(cb)
	var line := TextureRect.new(); line.texture = band_tex; line.stretch_mode = TextureRect.STRETCH_TILE; line.set_anchors_preset(Control.PRESET_TOP_WIDE); line.offset_top = 56; line.offset_bottom = 62; line.visible = false; menu_layer.add_child(line)
	menu_cols = HBoxContainer.new(); menu_cols.set_anchors_preset(Control.PRESET_FULL_RECT); menu_cols.offset_left = 12; menu_cols.offset_right = -12; menu_cols.offset_top = 70; menu_cols.offset_bottom = -10
	menu_cols.add_theme_constant_override("separation", 12); menu_layer.add_child(menu_cols)

func menu_is_open() -> bool:
	return menu_layer != null and menu_layer.visible

func close_menu() -> void:
	menu_layer.visible = false; hud_key = ""

func _menu_col(title: String, ratio := 1.0) -> VBoxContainer:
	var p := framed(); p.size_flags_horizontal = Control.SIZE_EXPAND_FILL; p.size_flags_vertical = Control.SIZE_EXPAND_FILL; p.size_flags_stretch_ratio = ratio
	menu_cols.add_child(p)
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 6); p.add_child(v)
	if title != "":   # 모서리 장식을 피해 안쪽으로
		var tm := MarginContainer.new(); tm.add_theme_constant_override("margin_left", 18); tm.add_theme_constant_override("margin_top", 6); tm.add_child(lbl(title, 18, GOLD, serif)); v.add_child(tm)
	var sc := ScrollContainer.new(); slim_bar(sc); sc.size_flags_vertical = Control.SIZE_EXPAND_FILL; sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; v.add_child(sc)
	var body := VBoxContainer.new(); body.size_flags_horizontal = Control.SIZE_EXPAND_FILL; body.add_theme_constant_override("separation", 6)
	if title == "":
		var bm := MarginContainer.new(); bm.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		for sd in ["margin_left", "margin_right"]: bm.add_theme_constant_override(sd, 18)
		bm.add_theme_constant_override("margin_top", 6); bm.add_theme_constant_override("margin_bottom", 10); bm.add_child(body); sc.add_child(bm)
	else: sc.add_child(body)
	return body

func open_menu(tab := "", sel := -1) -> void:
	if tab != "": menu_tab = tab
	panel.visible = false; dlg.visible = false; more_box.visible = false
	menu_layer.visible = true
	for c in menu_tabs.get_children(): c.queue_free()
	for t in MENU_TABS:
		var on: bool = t[0] == menu_tab
		var b := btn(t[1], func(): open_menu(t[0]), "wood", 16); b.custom_minimum_size = Vector2(136, 46); menu_tabs.add_child(b)
		# 탭: 같은 그림, 고른 탭은 밝게·나머지는 어둡게
		var ts := tbox("res://img/ui/f_tab.png", Vector4(24, 20, 24, 6), Vector4(16, 10, 16, 6), Color(1.15, 1.1, 1.0) if on else Color(.55, .5, .47))
		for st in ["normal", "hover", "pressed"]: b.add_theme_stylebox_override(st, ts)
		b.add_theme_color_override("font_color", Color("#ffe9b0") if on else Color("#b8a080"))
	for c in menu_cols.get_children(): c.queue_free()
	match menu_tab:
		"stat": _fill_stats(_menu_col("능력치", 1.0)); _fill_skills(_menu_col("기술", 1.1))
		"gear": _fill_equip(_menu_col("장비", 1.0)); _fill_bag(_menu_col("가방", 1.15), sel)
		"quest": _fill_quests(_menu_col("의뢰", 1.0))
		"dex": _fill_dex(_menu_col("짐승 도감", 1.25), _menu_col("", 1.0))
		"av": _fill_av(_menu_col("", 1.0))
		"set": _fill_settings(_menu_col("", 1.0))
	_pass_all.call_deferred(menu_cols)
	focus_first.call_deferred(menu_cols)

# 도감: 만난 짐승은 그림으로, 아직 못 만난 짐승은 그림자로
var dex_sel := ""
func _fill_dex(v: VBoxContainer, d: VBoxContainer) -> void:
	var K: Dictionary = game.pl.get("dexk", {}); var M: Dictionary = game.G.MONSTERS
	var ids: Array = M.keys().filter(func(i): return _dex_lives(i)); ids.sort_custom(func(a, b): return int(M[a].lv) < int(M[b].lv))
	var got: int = ids.filter(func(i): return K.has(i)).size()
	v.add_child(lbl("%d / %d 마리를 만났어요" % [got, ids.size()], 14, Color("#ffc2dd")))
	var g := GridContainer.new(); g.columns = 6; g.add_theme_constant_override("h_separation", 6); g.add_theme_constant_override("v_separation", 6); v.add_child(g)
	if dex_sel == "" or not K.has(dex_sel): dex_sel = ""; for i in ids: if K.has(i): dex_sel = i
	var show := func(id: String): pass
	show = func(id: String):
		for c in d.get_children(): c.queue_free()
		_dex_info(d, id)
	for id: String in ids:
		var known: bool = K.has(id)
		var b := Button.new(); b.custom_minimum_size = Vector2(82, 82); b.mouse_filter = Control.MOUSE_FILTER_PASS
		var done: bool = int(K.get(id, 0)) >= _dex_goal(id)
		for st: Array in [["normal", Color("#3a2c1a") if known else Color("#4d4030")], ["hover", Color("#4a3822")], ["pressed", Color("#5a4428")], ["focus", Color("#5a4428")]]:
			var bx := sb(st[1], Color("#ffd75e") if done else (GOLD2 if known else Color("#3a2e20")), 2, 6, 2); bx.shadow_size = 0; b.add_theme_stylebox_override(st[0], bx)
		var pic := _dex_pic(id, 74, known); pic.set_anchors_preset(Control.PRESET_FULL_RECT); pic.offset_left = 5; pic.offset_top = 5; pic.offset_right = -5; pic.offset_bottom = -5; b.add_child(pic)
		b.pressed.connect(func(): dex_sel = id; game.sfx("click", 0.0); show.call(id)); b.focus_entered.connect(func(): show.call(id)); g.add_child(b)
	show.call(dex_sel)

func _dex_lives(id: String) -> bool:
	for mid in game.maps: for sp in game.maps[mid].spawns: if sp.mon == id: return true
	return false
func _dex_goal(id: String) -> int: return 3 if game.G.MONSTERS[id].get("boss", false) else game.DEX_FRIEND
func _dex_pic(id: String, sz: float, known: bool) -> TextureRect:
	var f: AtlasTexture = game.mon_frames(game.G.MONSTERS[id].sprite)[0][0]
	var im: Image = f.atlas.get_image(); if im.is_compressed(): im.decompress()
	var sub := im.get_region(Rect2i(f.region)); var ur := sub.get_used_rect(); var a := AtlasTexture.new(); a.atlas = f.atlas; a.region = Rect2(f.region.position + Vector2(ur.position), ur.size)
	var t := TextureRect.new(); t.texture = a; t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST; t.custom_minimum_size = Vector2(sz, sz); t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	t.modulate = Color(game.G.MONSTERS[id].get("tint", "#ffffff")) if known else Color(.06, .04, .03, .8)
	return t

func _dex_info(d: VBoxContainer, id: String) -> void:
	var K: Dictionary = game.pl.get("dexk", {})
	if id == "" or not K.has(id):
		d.add_child(lbl("???", 24, GOLD, serif))
		var h := lbl("아직 만나지 못했어요." if id != "" else "짐승을 처음 쓰러뜨리면 그림과 이야기가 채워져요.", 15); h.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; d.add_child(h)
		if id != "": d.add_child(lbl("사는 곳 · " + _dex_where(id), 14, Color("#9fe0ff")))
	else:
		var m: Dictionary = game.G.MONSTERS[id]; var c: int = int(K[id]); var goal := _dex_goal(id)
		d.add_child(lbl("%s   Lv %d" % [m.name, int(m.lv)], 22, GOLD, serif))
		var cc := CenterContainer.new(); cc.add_child(_dex_pic(id, 130, true)); d.add_child(cc)
		var t := lbl(keep(String(game.S.dex.get(id, ""))), 15, Color("#fff3d8")); t.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; d.add_child(t)
		d.add_child(lbl("사는 곳 · " + _dex_where(id), 14, Color("#9fe0ff")))
		var nm := []; for dr in m.get("drops", []):
			var did: String = dr[0] if dr is Array else String(dr)
			nm.append(game.G.ITEMS[did].name if game.pl.get("dexi", {}).has(did) else "???")
		if nm.size() > 0:
			var dl := lbl("남기는 물건 · " + ", ".join(nm), 14, Color("#c8f0a0")); dl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; d.add_child(dl)
		d.add_child(lbl("만난 횟수 %d / %d%s" % [c, goal, "  · 완성!" if c >= goal else "  (채우면 선물)"], 14, Color("#ffc2dd")))
	d.add_child(lbl("쓰다듬은 마을 동물 %d번 · 모아 본 물건 %d가지" % [int(game.pl.get("pets", 0)), (game.pl.get("dexi", {}) as Dictionary).size()], 13, Color("#b8a080")))

func _dex_where(id: String) -> String:
	var out := []
	for mid in game.G.MAPS: for sp in game.maps[mid].spawns: if sp.mon == id and not out.has(game.maps[mid].name): out.append(game.maps[mid].name)
	return ", ".join(out.slice(0, 2)) + (" 등" if out.size() > 2 else "")

func _fill_av(b: VBoxContainer) -> void:
	b.add_child(lbl("소리", 18, GOLD, serif))
	_cfg_slider(b, "배경 음악", "bgm"); _cfg_slider(b, "주민 목소리", "voice"); _cfg_slider(b, "효과음", "sfx")
	b.add_child(lbl("화면", 18, GOLD, serif))
	_cfg_slider(b, "조작 버튼 진하기", "pad", .2)
	var gf := HFlowContainer.new(); gf.add_theme_constant_override("h_separation", 8); gf.add_theme_constant_override("v_separation", 6); b.add_child(gf)
	gf.add_child(btn("움직임 부드럽게 · %s" % ("60프레임" if int(game.cfg.fps) >= 60 else "30프레임(배터리 절약)"), func():
		game.cfg.fps = 30 if int(game.cfg.fps) >= 60 else 60; game.apply_cfg(); game.save_cfg(); open_menu("av")))
	gf.add_child(btn("꽃잎·구름·물결 효과 · %s" % ("켬" if game.cfg.fx else "끔"), func():
		game.cfg.fx = not game.cfg.fx; game.parts.clear(); game.apply_cfg(); game.save_cfg(); open_menu("av")))

# 설정 막대 (0~100%) — 터치로 끌거나 컨트롤러 좌우로 조절
func _cfg_slider(b: VBoxContainer, name: String, key: String, mn := 0.0) -> void:
	var row := HBoxContainer.new(); row.add_theme_constant_override("separation", 10); b.add_child(row)
	var n := lbl(name, 15, INK); n.custom_minimum_size = Vector2(150, 0); row.add_child(n)
	var sl := HSlider.new(); sl.min_value = mn; sl.max_value = 1.0; sl.step = .05; sl.value = float(game.cfg.get(key, .8))
	sl.size_flags_horizontal = Control.SIZE_EXPAND_FILL; sl.custom_minimum_size = Vector2(0, 36); sl.mouse_filter = Control.MOUSE_FILTER_STOP
	var gr := StyleBoxFlat.new(); gr.bg_color = Color("#120c08"); gr.border_color = GOLD2; gr.set_border_width_all(1); gr.set_corner_radius_all(4); gr.content_margin_top = 5; gr.content_margin_bottom = 5
	var fl := StyleBoxFlat.new(); fl.bg_color = Color("#b8452f"); fl.set_corner_radius_all(4); fl.content_margin_top = 5; fl.content_margin_bottom = 5
	sl.add_theme_stylebox_override("slider", gr); sl.add_theme_stylebox_override("grabber_area", fl); sl.add_theme_stylebox_override("grabber_area_highlight", fl)
	row.add_child(sl)
	var pv := lbl("%d%%" % int(round(sl.value * 100)), 14, GOLD); pv.custom_minimum_size = Vector2(52, 0); row.add_child(pv)
	sl.value_changed.connect(func(v):
		game.cfg[key] = v; pv.text = "%d%%" % int(round(v * 100)); game.apply_cfg()
		if key == "sfx": game.sfx("click", 0.0))
	sl.drag_ended.connect(func(_c): game.save_cfg())
	sl.focus_exited.connect(func(): game.save_cfg())

# 의뢰 화면: 마친 것 · 진행 중 · 앞으로
func _fill_quests(v: VBoxContainer) -> void:
	var qi: int = int(game.pl.get("qi", 0)); var Q: Array = game.G.QUESTS
	var dn: int = Q.filter(func(z): return (game.pl.get("qd", []) as Array).has(z.id)).size(); var cq: Dictionary = game.cur_quest()
	v.add_child(lbl(("%d장 · %s" % [int(cq.ch), cq.cht] if not cq.is_empty() else "모든 이야기를 마쳤습니다") + "   (이야기 %d / %d)" % [dn, Q.size()], 16, Color("#ffc2dd"), serif))
	if qi >= Q.size(): v.add_child(lbl("마을 사람들의 부탁을 모두 들어주었어요. 사비성이 활짝 웃습니다!", 16, Color("#c8f0a0")))
	var order := []   # 지금 것 → 다음 하나(제목만) → 지난 이야기(최근부터)
	if qi < Q.size(): order.append(qi)
	var nx := qi + 1
	while nx < Q.size() and (game.pl.get("qd", []) as Array).has(Q[nx].id): nx += 1
	if nx < Q.size(): order.append(nx)
	for i in range(Q.size() - 1, -1, -1): if i != qi and (game.pl.get("qd", []) as Array).has(Q[i].id): order.append(i)
	for i: int in order:
		var q: Dictionary = Q[i]; var cur := i == qi; var done: bool = (game.pl.get("qd", []) as Array).has(q.id)
		var c := _card(Color("#2a2014") if cur else Color("#1c150d"), GOLD2 if cur else Color("#4a3a26")); v.add_child(c)
		var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 12); c.add_child(h)
		if cur or done:
			var fc := TextureRect.new(); fc.texture = game.char_frames(String(game.G.NPCS[q.giver].get("sprite", "npc_" + q.giver)))[0][0]; fc.custom_minimum_size = Vector2(64, 72) if cur else Vector2(44, 50)
			fc.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; fc.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; fc.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST; h.add_child(fc)
		var cv := VBoxContainer.new(); cv.size_flags_horizontal = Control.SIZE_EXPAND_FILL; cv.add_theme_constant_override("separation", 4); h.add_child(cv)
		var head := HBoxContainer.new(); cv.add_child(head)
		var tag := "완료" if done and not cur else (("진행 중" if game.pl.get("qon", false) else "받을 수 있음") if cur else "다음 이야기")
		head.add_child(lbl(String(q.title) if cur or done else "???", 17, GOLD if cur else (Color("#a0b890") if done else Color("#7a6a50")), serif))
		var sp := Control.new(); sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL; head.add_child(sp)
		head.add_child(lbl(tag, 13, Color("#e8d8b0") if cur else Color("#8a7a60")))
		if not cur and not done: continue
		var tx := "%s — %s" % [game.G.NPCS[q.giver if cur else q.get("to", q.giver)].name, String(q.start if cur else q.done).replace("\n", " ")]
		var body := lbl(keep(tx), 14 if cur else 13, Color("#e8dcc0") if cur else Color("#a89878")); body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; cv.add_child(body)
		if cur:
			if game.pl.get("qon", false): cv.add_child(lbl("%s  %d / %d" % [_q_target(q), game.quest_progress(), int(q.n)], 15, Color("#9fe0ff")))
			else: cv.add_child(lbl("%s에게 말을 걸어 보세요 · 권장 Lv %d" % [game.quest_place(q.giver, q.get("at")), int(q.lv)], 14, Color("#9fe0ff")))
			var rw := "보상 · 엽전 %d전 · 경험치 %d" % [int(q.reward.money), int(q.reward.exp)]
			for it in q.reward.items: rw += " · %s ×%d" % [game.G.ITEMS[it[0]].name, int(it[1])]
			cv.add_child(lbl(rw, 13, GOLD))

# 스크롤 안의 칸·글자가 터치를 붙잡지 않게 → 어디를 잡고 끌어도 스크롤
func _pass_all(n: Node) -> void:
	for c in n.get_children():
		if c is ScrollContainer:
			c.scroll_deadzone = 6
		elif c is Control and not (c is BaseButton) and c.mouse_filter == Control.MOUSE_FILTER_STOP:
			c.mouse_filter = Control.MOUSE_FILTER_PASS
		_pass_all(c)

# 예전 이름으로 부르는 곳들
func open_bag(sel := -1) -> void: open_menu("gear", sel)
func open_equip() -> void: open_menu("gear")
func open_stats() -> void: open_menu("stat")
func open_skills() -> void: open_menu("stat")
func open_settings() -> void: open_menu("set")

func _card(bg := Color("#2a2014"), border := Color("#5a4630")) -> PanelContainer:
	var p := PanelContainer.new(); var s := sb(bg, border, 1, 6, 8); s.shadow_size = 0; p.add_theme_stylebox_override("panel", s); return p

func _meter(v: VBoxContainer, name: String, cur: float, mx: float, col: Color, text: String) -> void:
	var row := HBoxContainer.new(); row.add_theme_constant_override("separation", 8); v.add_child(row)
	var n := lbl(name, 14, Color("#c9b88a")); n.custom_minimum_size = Vector2(52, 0); row.add_child(n)
	var bg := Panel.new(); var st := StyleBoxFlat.new(); st.bg_color = Color("#120c08"); st.border_color = Color.BLACK; st.set_border_width_all(1); st.set_corner_radius_all(3)
	bg.add_theme_stylebox_override("panel", st); bg.custom_minimum_size = Vector2(0, 18); bg.size_flags_horizontal = Control.SIZE_EXPAND_FILL; row.add_child(bg)
	var k: float = clamp(cur / max(1.0, mx), 0.0, 1.0)
	bg.draw.connect(func(): bg.draw_rect(Rect2(1, 1, (bg.size.x - 2) * k, 16), col))
	var t := lbl(text, 12); t.position = Vector2(6, 0); t.add_theme_color_override("font_outline_color", Color.BLACK); t.add_theme_constant_override("outline_size", 3); bg.add_child(t)

func _fill_stats(b: VBoxContainer) -> void:
	var pl: Dictionary = game.pl
	var head := HBoxContainer.new(); head.add_theme_constant_override("separation", 12); b.add_child(head)
	var fp := _card(Color("#26301c"), GOLD2); head.add_child(fp)
	var fig := TextureRect.new(); fig.texture = game.char_frames(game.player_key())[0][0]; fig.custom_minimum_size = Vector2(64, 96)
	fig.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; fig.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; fp.add_child(fig)
	var hv := VBoxContainer.new(); hv.size_flags_horizontal = Control.SIZE_EXPAND_FILL; head.add_child(hv)
	var nr := HBoxContainer.new(); nr.add_theme_constant_override("separation", 8); hv.add_child(nr)
	nr.add_child(lbl(pl.name, 20, Color("#f8ecd0"), serif))
	var jp := PanelContainer.new(); var js := StyleBoxFlat.new(); js.bg_color = Color(game.G.JOBS[pl.job].get("color", "#a3352a")); js.set_corner_radius_all(3); js.content_margin_left = 6; js.content_margin_right = 6
	jp.add_theme_stylebox_override("panel", js); jp.add_child(lbl(game.G.JOBS[pl.job].name, 13, Color.WHITE)); jp.size_flags_vertical = Control.SIZE_SHRINK_CENTER; nr.add_child(jp)
	nr.add_child(lbl("Lv %d" % pl.lv, 18, GOLD, serif))
	_meter(hv, "체력", pl.hp, pl.maxHp, Color("#c0352a"), "%d / %d" % [pl.hp, pl.maxHp])
	_meter(hv, "마력", pl.mp, pl.maxMp, Color("#2a56c0"), "%d / %d" % [pl.mp, pl.maxMp])
	_meter(hv, "경험치", pl.exp, game.exp_need(pl.lv), Color("#d8b040"), "%d / %d" % [pl.exp, game.exp_need(pl.lv)])
	var g := GridContainer.new(); g.columns = 2; g.add_theme_constant_override("h_separation", 8); g.add_theme_constant_override("v_separation", 8); b.add_child(g)
	var ar: Vector2i = game.atk_range()
	var cards := [["힘", str(pl.str), "공격력", Color("#c0352a")], ["민첩", str(pl.dex), "명중·회피·속도", Color("#3f8a5e")], ["지력", str(pl.int), "마력·술법", Color("#2a56c0")], ["기골", str(pl.con), "체력·방어", Color("#a8742a")],
		["공격", "%d ~ %d" % [ar.x, ar.y], "무기 + 힘", GOLD], ["방어", str(game.def_total()), "장비 + 기골", GOLD]]
	for c in cards:
		var p := _card(); p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var cs: StyleBoxFlat = p.get_theme_stylebox("panel"); cs.border_width_left = 4; cs.border_color = c[3]
		var v := VBoxContainer.new(); p.add_child(v)
		var r := HBoxContainer.new(); v.add_child(r)
		var n := lbl(c[0], 15, Color("#c9b88a")); n.size_flags_horizontal = Control.SIZE_EXPAND_FILL; r.add_child(n)
		r.add_child(lbl(c[1], 20, INK, serif))
		v.add_child(lbl(c[2], 11, DIM))
		g.add_child(p)
	b.add_child(hint("레벨이 오르면 체력·마력과 능력치가 함께 오릅니다. 직업마다 오르는 능력치가 달라요."))

func _fill_skills(b: VBoxContainer) -> void:
	var pj: String = game.pl.job
	if pj == "peasant":
		b.add_child(hint("아직 직업이 없어요. 5레벨이 되면 사비성의 네 수련처(무사청·일관대·은신처·정림사)에서 길을 고를 수 있어요."))
		for k in ["warrior", "rogue", "mage", "priest"]: b.add_child(_job_card(k))
		return
	for k in game.G.SKILLS:
		var sk: Dictionary = game.G.SKILLS[k]
		if sk.job != pj: continue
		var have: bool = game.pl.skills.has(k)
		var p := _card(Color("#2a2014"), Color(game.G.JOBS[pj].color) if have else Color("#444"))
		var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 10); p.add_child(h)
		var ic := TextureRect.new(); ic.custom_minimum_size = Vector2(52, 52); ic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; ic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		var sp := "res://img/skill/%s.png" % k
		if ResourceLoader.exists(sp): ic.texture = load(sp)
		if not have: ic.modulate = Color(.4, .4, .4)
		h.add_child(ic)
		var v := VBoxContainer.new(); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(v)
		v.add_child(lbl("%s%s" % [sk.name, "" if have else "  (%d레벨에 익힘)" % int(sk.lv)], 16, INK if have else DIM))
		v.add_child(lbl("마력 %d · 다시 쓰기 %.1f초" % [int(sk.mp), float(sk.cd) / 1000.0], 12, Color("#9fd0ff")))
		var d := lbl(sk.desc, 12, DIM); d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; v.add_child(d)
		b.add_child(p)

func _fill_equip(b: VBoxContainer) -> void:
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 10); b.add_child(h)
	var fp := _card(Color("#26301c"), GOLD2); fp.size_flags_vertical = Control.SIZE_SHRINK_BEGIN; h.add_child(fp)
	var fig := TextureRect.new(); fig.texture = game.char_frames(game.player_key())[0][0]; fig.custom_minimum_size = Vector2(80, 120)
	fig.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; fig.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; fp.add_child(fig)
	var g := GridContainer.new(); g.columns = 2; g.size_flags_horizontal = Control.SIZE_EXPAND_FILL; g.add_theme_constant_override("h_separation", 6); g.add_theme_constant_override("v_separation", 6); h.add_child(g)
	for s in EQ_SLOTS:
		var p := _card(); p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var r := HBoxContainer.new(); r.add_theme_constant_override("separation", 6); p.add_child(r)
		var key = game.pl.eq.get(s[0])
		if key != null:
			var eslot: String = s[0]
			var hit := Button.new(); hit.flat = true; hit.set_anchors_preset(Control.PRESET_FULL_RECT); hit.mouse_filter = Control.MOUSE_FILTER_PASS
			for st in ["normal", "hover", "pressed"]: hit.add_theme_stylebox_override(st, StyleBoxEmpty.new())
			var fo := sb(Color(1, 1, 1, .06), GOLD, 2, 6, 0); hit.add_theme_stylebox_override("focus", fo)
			hit.pressed.connect(func(): show_item_pop(-1, eslot)); p.add_child(hit)
		var ic := icon_rect(key if key != null else "", 40); r.add_child(ic)
		var v := VBoxContainer.new(); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; v.add_theme_constant_override("separation", 0); r.add_child(v)
		v.add_child(lbl(s[1], 11, DIM))
		if key != null:
			var it: Dictionary = game.G.ITEMS[key]
			v.add_child(lbl(it.name, 14)); v.add_child(lbl(item_info(it), 11, DIM))
			var slot: String = s[0]
		else: v.add_child(lbl("비어 있음", 13, DIM))
		g.add_child(p)
	b.add_child(hint("장비를 누르면 설명과 벗기가 떠요. 가방의 장비는 빠르게 두 번 누르면 바로 갖춰요."))

func _fill_bag(b: VBoxContainer, sel: int) -> void:
	var grid := GridContainer.new(); grid.columns = 6; grid.add_theme_constant_override("h_separation", 6); grid.add_theme_constant_override("v_separation", 6); b.add_child(grid)
	for i in 24:
		var slot := Button.new(); slot.custom_minimum_size = Vector2(64, 64); slot.mouse_filter = Control.MOUSE_FILTER_PASS
		var st := sb(Color("#4a3418") if i == sel else Color("#2e2216"), GOLD if i == sel else Color("#5a4426"), 2 if i == sel else 1, 6, 4); st.shadow_size = 0
		slot.add_theme_stylebox_override("normal", st); slot.add_theme_stylebox_override("hover", st); slot.add_theme_stylebox_override("pressed", st); slot.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
		if i < game.pl.inv.size():
			var s: Dictionary = game.pl.inv[i]; var it: Dictionary = game.G.ITEMS[s.id]
			if item_tex(s.id) != null:
				var ic := icon_rect(s.id, 52); ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
				ic.set_anchors_preset(Control.PRESET_FULL_RECT); ic.offset_left = 5; ic.offset_top = 4; ic.offset_right = -5; ic.offset_bottom = -6
				slot.add_child(ic)
			else:
				slot.text = it.name; slot.add_theme_font_size_override("font_size", 11)
			if int(s.n) > 1:
				var cn := lbl("×%d" % s.n, 12); cn.mouse_filter = Control.MOUSE_FILTER_IGNORE
				cn.add_theme_color_override("font_outline_color", Color.BLACK); cn.add_theme_constant_override("outline_size", 4)
				cn.position = Vector2(34, 44); slot.add_child(cn)
			slot.pressed.connect(func(): _bag_tap(i))
		else: slot.modulate.a = .45
		grid.add_child(slot)
	b.add_child(lbl("소지금 %s 전   ·   %d / 24칸" % [_comma(game.pl.money), game.pl.inv.size()], 14, GOLD))
	b.add_child(hint("물건을 누르면 설명과 쓰기·갖추기가 떠요. 장비는 빠르게 두 번 누르면 바로 갖춰요."))

var item_pop: Control = null
var _tap_i := -1; var _tap_t := 0.0
# 가방 칸 누름: 장비를 빠르게 두 번 → 바로 갖추기, 아니면 설명 창
func _bag_tap(i: int) -> void:
	var t := Time.get_ticks_msec() / 1000.0
	var it: Dictionary = game.G.ITEMS[game.pl.inv[i].id]
	if _tap_i == i and t - _tap_t < .4 and game.pl.eq.has(it.type):
		_tap_i = -1
		if item_pop != null and is_instance_valid(item_pop): item_pop.queue_free(); item_pop = null
		game.equip(i); open_menu("gear"); return
	_tap_i = i; _tap_t = t
	show_item_pop(i)

# 물건 설명 창 (가방 칸 idx 또는 갖춘 장비 eslot)
func show_item_pop(idx: int, eslot := "") -> void:
	if item_pop != null and is_instance_valid(item_pop): item_pop.queue_free()
	var id: String = String(game.pl.eq.get(eslot)) if eslot != "" else String(game.pl.inv[idx].id)
	var n: int = 1 if eslot != "" else int(game.pl.inv[idx].n)
	var it: Dictionary = game.G.ITEMS[id]
	item_pop = Control.new(); item_pop.set_anchors_preset(Control.PRESET_FULL_RECT); menu_layer.add_child(item_pop)
	var dim := ColorRect.new(); dim.color = Color(0, 0, 0, .55); dim.set_anchors_preset(Control.PRESET_FULL_RECT); item_pop.add_child(dim)
	dim.gui_input.connect(func(e):
		if (e is InputEventMouseButton or e is InputEventScreenTouch) and e.pressed: close_panels())
	var box := framed(Vector2(420, 0)); item_pop.add_child(box)
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 8); box.add_child(v)
	var head := HBoxContainer.new(); head.add_theme_constant_override("separation", 12); v.add_child(head)
	var icp := _card(Color("#1c140c"), GOLD2); head.add_child(icp)
	icp.add_child(icon_rect(id, 72))
	var hv := VBoxContainer.new(); hv.size_flags_horizontal = Control.SIZE_EXPAND_FILL; hv.alignment = BoxContainer.ALIGNMENT_CENTER; head.add_child(hv)
	hv.add_child(lbl(it.name + ("  ×%d" % n if n > 1 else ""), 22, game.Q_COL[int(it.get("q", 1))], serif))
	var kind: String = {"weapon": "무기", "armor": "옷", "helm": "머리", "shield": "방패", "boots": "신발", "acc": "장신구", "use": "쓰는 물건"}.get(it.type, "전리품")
	hv.add_child(lbl(kind + ("  ·  갖춤" if eslot != "" else "") + ("  ·  %d레벨부터" % int(it.lv) if it.has("lv") else ""), 13, Color("#c9b88a")))
	var line := ColorRect.new(); line.color = Color(.79, .62, .3, .4); line.custom_minimum_size = Vector2(0, 1); v.add_child(line)
	var stat := item_info(it)
	if stat != "" and stat != it.get("desc", "") and not (it.type == "use" and it.has("desc")): v.add_child(lbl(stat, 16, Color("#9fe0ff")))
	var desc: String = it.get("desc", "잡동사니 — 상인에게 팔 수 있어요." if it.type == "loot" or not game.pl.eq.has(it.type) and it.type != "use" else "")
	if desc != "":
		var d := lbl(desc, 14, Color("#e8dcc0")); d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; d.custom_minimum_size = Vector2(380, 0); v.add_child(d)
	var sell: int = game.sell_price(String(game.G.ITEMS.find_key(it)))
	if sell > 0: v.add_child(lbl("팔면 %d전" % sell, 13, GOLD))
	var acts := HFlowContainer.new(); acts.add_theme_constant_override("h_separation", 6); acts.add_theme_constant_override("v_separation", 6); v.add_child(acts)
	var shut := func():
		if item_pop != null and is_instance_valid(item_pop): item_pop.queue_free()
		item_pop = null
	if eslot != "":
		acts.add_child(btn("벗기", func(): shut.call(); game.unequip(eslot); open_menu("gear"), "green"))
	elif it.type == "use":
		acts.add_child(btn("쓰기", func(): shut.call(); game.use_item(idx); open_menu("gear"), "green"))
		if it.has("heal"): acts.add_child(btn("체력 단축칸에", func(): shut.call(); game.set_quick("hp", id); open_menu("gear")))
		if it.has("mana"): acts.add_child(btn("마력 단축칸에", func(): shut.call(); game.set_quick("mp", id); open_menu("gear")))
	elif game.pl.eq.has(it.type):
		acts.add_child(btn("갖추기", func(): shut.call(); game.equip(idx); open_menu("gear"), "green"))
	if eslot == "": acts.add_child(btn("내려놓기", func(): shut.call(); game.drop_item(idx); open_menu("gear")))
	acts.add_child(btn("닫기", func(): close_panels()))
	# 가운데에 놓기
	box.reset_size()
	(func():
		box.reset_size(); box.position = (item_pop.size - box.size) / 2
		box.pivot_offset = box.size / 2; box.scale = Vector2(.9, .9); box.modulate.a = 0
		var tw := box.create_tween().set_parallel(); tw.tween_property(box, "scale", Vector2.ONE, .12); tw.tween_property(box, "modulate:a", 1.0, .12)
		focus_first(acts)).call_deferred()

func _fill_settings(b: VBoxContainer) -> void:
	b.add_child(lbl("저장", 18, GOLD, serif))
	b.add_child(hint("게임은 10초마다 자동 저장돼요(이어하기). 아래 칸에 따로 저장해 두고 언제든 불러올 수 있어요."))
	for i in range(1, game.SLOTS + 1):
		var d = game.slot_info(i)
		var p := _card(); b.add_child(p)
		var r := HBoxContainer.new(); r.add_theme_constant_override("separation", 10); p.add_child(r)
		r.add_child(lbl("%d번" % i, 18, GOLD, serif))
		var info := "비어 있음"
		if d != null: info = "%s · %s Lv %d · %s\n%s" % [d.name, game.G.JOBS.get(d.get("job", "peasant"), {}).get("name", ""), int(d.get("lv", 1)), game.G.WORLD.get(d.get("map", "sabi"), {}).get("name", ""), str(d.get("saved_at", ""))]
		var il := lbl(info, 13, INK if d != null else DIM); il.size_flags_horizontal = Control.SIZE_EXPAND_FILL; r.add_child(il)
		var sv := btn("저장", func(): game.save_slot(i); open_menu("set"), "green"); r.add_child(sv)
		var ld := btn("불러오기", func(): game.load_slot(i)); ld.disabled = d == null; r.add_child(ld)
	b.add_child(lbl("기타", 18, GOLD, serif))
	b.add_child(btn("저장하고 처음 화면으로", func(): game.save_and_title(), "green"))
	var confirm_btn: Button
	confirm_btn = btn("처음부터 다시 (한 번 더 누르면 자동 저장이 지워져요)", func():
		if confirm_btn.get_meta("armed", false): game.reset_save()
		else: confirm_btn.set_meta("armed", true); confirm_btn.text = "정말 지울까요? 다시 누르면 지워져요")
	b.add_child(confirm_btn)
	var cr := VBoxContainer.new(); cr.visible = false
	b.add_child(btn("만든 도구 · 그림 출처", func(): cr.visible = not cr.visible)); b.add_child(cr)
	cr.add_child(hint("사비의 바다 — 고도(Godot) 엔진 빌드 · 바람의나라 시스템 구조를 백제·수묵풍으로 새로 만드는 중"))
	cr.add_child(hint("동물 그림 일부 (OpenGameArt, CC BY 3.0 / CC BY-SA 3.0 / CC0)\n여우: patvanmackelberg, bleutailfly · 늑대·들개: Stephen Challener(Redshrike), William.Thompsonj\n토끼: Stephen Challener(Redshrike) · 들쥐: Tuomo Untinen(Reemax) · 독사: Jordan Irwin(AntumDeluge)\n사슴: Calciumtrice · 정리: Jordan Irwin(AntumDeluge) — 사비의 바다에서 크기·색 가공"))

# ───────── 미니맵 (오른쪽 위) ─────────
var mini_ctrl: Control; var mini_tex: Texture2D; var mini_for := ""; var mini_t := 0.0
func _draw_mini() -> void:
	if game.map.is_empty() or game.map.get("interior", false): return
	if mini_for != game.map.id: mini_tex = _minimap(false); mini_for = game.map.id
	var sz := mini_ctrl.size
	# 금테 안을 둥근 모서리까지 꽉 채움: 지도도 금테와 같은 둥근 네모로 오림(테두리는 금테 굵기 가운데에 숨음)
	var fr := sz + Vector2(12, 12); var mid := Vector2(-6, -6) + fr / 2; var half: Vector2 = fr * .475; var rad: float = fr.x * .195
	var vw: float = clampf(maxf(game.map.w, game.map.h) / 2.0, 24.0, minf(game.map.w, game.map.h)); var vh := vw
	var cx: float = clamp(game.pl.x + .5 - vw / 2, 0, game.map.w - vw); var cy: float = clamp(game.pl.y + .5 - vh / 2, 0, game.map.h - vh)
	var k: float = half.x * 2 / vw; var o := mid - half
	var pts := PackedVector2Array(); var uvs := PackedVector2Array(); var ms := Vector2(game.map.w, game.map.h)
	for q in 4:
		var cc: Vector2 = mid + (half - Vector2(rad, rad)) * [Vector2(1, 1), Vector2(-1, 1), Vector2(-1, -1), Vector2(1, -1)][q]
		for a in 9:
			var v := cc + Vector2.from_angle((q + a / 8.0) * PI / 2) * rad
			pts.append(v); uvs.append((Vector2(cx, cy) + (v - o) / (half * 2) * vw) / ms)
	mini_ctrl.draw_polygon(pts, PackedColorArray([Color.WHITE]), uvs, mini_tex)
	var pp: Vector2 = o + (Vector2(game.pl.x, game.pl.y) + Vector2(.5, .5) - Vector2(cx, cy)) * k
	var qp = game.quest_spot()
	if qp != null:   # 갈 곳: 노란 느낌표(지도 밖이면 가장자리에)
		var qv: Vector2 = o + (Vector2(qp) + Vector2(.5, .5) - Vector2(cx, cy)) * k
		var qb := half - Vector2(rad, rad); var qn := (qv - mid).clamp(-qb, qb); qv = mid + qn + (qv - mid - qn).limit_length(rad - 12)
		var qc := Color("#7dff8a") if game.quest_state() == "ready" else Color("#ffd23f")
		mini_ctrl.draw_circle(qv, 7.5, Color("#2a1606")); mini_ctrl.draw_circle(qv, 6.2, qc)
		mini_ctrl.draw_rect(Rect2(qv + Vector2(-1, -4), Vector2(2, 5)), Color("#3a2a00")); mini_ctrl.draw_rect(Rect2(qv + Vector2(-1, 2), Vector2(2, 2)), Color("#3a2a00"))
	var box := half - Vector2(rad, rad); var near := (pp - mid).clamp(-box, box); pp = mid + near + (pp - mid - near).limit_length(rad - 9)   # 지도 구석에 서도 점이 금테에 안 가려지게
	mini_ctrl.draw_circle(pp, 4.5, Color.BLACK); mini_ctrl.draw_circle(pp, 3.2, Color("#ff3b3b") if int(game.now / 400) % 2 == 0 else Color("#ffd166"))
	var ft := _uitex("f_mini")
	if ft != null: mini_ctrl.draw_texture_rect(ft, Rect2(Vector2(-6, -6), sz + Vector2(12, 12)), false)

# ───────── 더보기 (오른쪽 위 → 왼쪽으로 펼침) ─────────
var more_btn: Button; var more_box: HBoxContainer
func _toggle_more() -> void:
	more_box.visible = not more_box.visible
	more_btn.text = "닫기 ▶" if more_box.visible else "◀ 더보기"

