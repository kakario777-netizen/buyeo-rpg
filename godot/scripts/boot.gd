extends Control
# 시작할 때 GitHub 최신 빌드를 확인해서 게임 내용(pck)만 받아 바로 적용 — 앱 재설치 없이 업데이트
const REPO := "kakario777-netizen/buyeo-rpg"
var msg: Label
var bar: ProgressBar
var dl: HTTPRequest

func _ready() -> void:
	var bg := ColorRect.new(); bg.color = Color(0.07, 0.05, 0.03); bg.set_anchors_preset(Control.PRESET_FULL_RECT); add_child(bg)
	msg = Label.new(); msg.text = "업데이트 확인 중…"; msg.set_anchors_preset(Control.PRESET_CENTER)
	msg.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; msg.position = Vector2(-200, -30); msg.size = Vector2(400, 30)
	msg.add_theme_color_override("font_color", Color("#f0e0b0")); msg.add_theme_font_size_override("font_size", 20); add_child(msg)
	bar = ProgressBar.new(); bar.set_anchors_preset(Control.PRESET_CENTER); bar.position = Vector2(-160, 12); bar.size = Vector2(320, 14)
	bar.show_percentage = false; bar.visible = false; add_child(bar)
	var base := _num(_read("res://version.txt"))
	var have := _num(_read("user://patch_ver.txt")) if FileAccess.file_exists("user://patch.pck") else 0
	if have <= base:   # 앱을 새로 깔았으면 예전 패치는 버림
		have = 0; DirAccess.remove_absolute("user://patch.pck")
	var latest := await _latest()
	if not latest.is_empty() and int(latest.n) > maxi(base, have):
		msg.text = "새 버전(%d) 받는 중…" % int(latest.n); bar.visible = true
		if await _download(latest.url):
			DirAccess.remove_absolute("user://patch.pck")
			DirAccess.rename_absolute("user://patch_dl.pck", "user://patch.pck")
			var f := FileAccess.open("user://patch_ver.txt", FileAccess.WRITE); f.store_string(str(latest.n)); f.close()
			have = int(latest.n)
		else:
			msg.text = "업데이트를 못 받았어요. 그대로 시작합니다."
			await get_tree().create_timer(1.0).timeout
	if have > base: ProjectSettings.load_resource_pack("user://patch.pck")
	get_tree().change_scene_to_file.call_deferred("res://main.tscn")

func _process(_dt: float) -> void:
	if dl and bar.visible and dl.get_body_size() > 0:
		bar.value = 100.0 * dl.get_downloaded_bytes() / dl.get_body_size()

func _read(p: String) -> String:
	if not FileAccess.file_exists(p): return ""
	return FileAccess.get_file_as_string(p).strip_edges()

func _num(s: String) -> int:
	return int(s) if s.is_valid_int() else 0

func _latest() -> Dictionary:
	var h := HTTPRequest.new(); h.timeout = 6; add_child(h)
	if h.request("https://api.github.com/repos/%s/releases/latest" % REPO, ["User-Agent: buyeo-rpg", "Accept: application/vnd.github+json"]) != OK: return {}
	var r: Array = await h.request_completed
	h.queue_free()
	if r[0] != HTTPRequest.RESULT_SUCCESS or r[1] != 200: return {}
	var j = JSON.parse_string((r[3] as PackedByteArray).get_string_from_utf8())
	if typeof(j) != TYPE_DICTIONARY: return {}
	var tag: String = j.get("tag_name", "")
	var n := _num(tag.get_slice("-", 1))
	for a in j.get("assets", []):
		if String(a.get("name", "")) == "buyeo.pck": return {"n": n, "url": a.browser_download_url}
	return {}

func _download(url: String) -> bool:
	dl = HTTPRequest.new(); dl.timeout = 300; dl.download_file = "user://patch_dl.pck"; dl.max_redirects = 10; add_child(dl)
	if dl.request(url, ["User-Agent: buyeo-rpg"]) != OK: return false
	var r: Array = await dl.request_completed
	dl.queue_free(); dl = null
	return r[0] == HTTPRequest.RESULT_SUCCESS and r[1] == 200
