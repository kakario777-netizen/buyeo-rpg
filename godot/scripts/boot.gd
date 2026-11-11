extends Control
# 받아 둔 새 게임 내용(pck)을 불러와 처음 화면으로. 업데이트 확인·받기는 처음 화면에서 함(main.gd check_update)
func _ready() -> void:
	var bg := ColorRect.new(); bg.color = Color(0.07, 0.05, 0.03); bg.set_anchors_preset(Control.PRESET_FULL_RECT); add_child(bg)
	var has := FileAccess.file_exists("user://patch.pck")
	if Engine.get_process_frames() < 5:   # 앱을 막 켰을 때만: 앱을 새로 깔았으면 예전 패치는 버림
		if has and _num("user://patch_ver.txt") <= _num("res://version.txt"):
			DirAccess.remove_absolute("user://patch.pck"); has = false
	if has: ProjectSettings.load_resource_pack("user://patch.pck")
	get_tree().change_scene_to_file.call_deferred("res://main.tscn")

func _num(p: String) -> int:
	if not FileAccess.file_exists(p): return 0
	var t := FileAccess.get_file_as_string(p).strip_edges()
	return int(t) if t.is_valid_int() else 0
