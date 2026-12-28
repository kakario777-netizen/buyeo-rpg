# 자동 플레이 시험 봇 (BUYEO_BOT=직업 으로 실행, 예: warrior)
# 실제 게임 코드(걷기·공격·물건·상점·의뢰·죽음/부활)를 그대로 써서 목표 레벨까지 혼자 키워 보고
# 레벨마다 걸린 시간·죽은 횟수·막힌 곳을 보고서(BUYEO_BOT_OUT, 기본 user://bot_report.txt)로 남긴다.
extends Node

var g                      # main.gd
var job := "warrior"
var target_lv := 28
var cap_ms := 14.0 * 3600000.0   # 게임 시간 14시간 넘으면 멈춤
var path: Array = []       # 지금 맵 안에서 갈 칸들
var path_goal := Vector2i(-1, -1)
var path_map := ""
var path_adj := false
var errand: Array = []     # 마을 볼일 [npc id, ...]
var last_town := -9e9
var stuck_n := 0
var last_pos := Vector2i(-1, -1)
var lv_t := {}             # 레벨 → 도달 시각(ms)
var lv_map := {}           # 레벨 → 그 레벨에 사냥한 맵
var deaths := {}           # 맵 → 죽은 횟수
var kills := 0
var notes: Array = []      # 문제 기록
var last_exp_t := 0.0
var last_exp := -1
var last_lv := 1
var started := false
var done := false
var frames := 0
var real_t0 := 0

func _ready() -> void:
	job = OS.get_environment("BUYEO_BOT")
	if not job in ["warrior", "rogue", "mage", "priest"]: job = "warrior"
	if OS.get_environment("BUYEO_BOT_LV") != "": target_lv = int(OS.get_environment("BUYEO_BOT_LV"))
	real_t0 = Time.get_ticks_msec()

# 두목 겨루기: BUYEO_DUEL="맵:두목:레벨:쓸 기술 수" → 직업마다 6번씩 싸워 승률 (판단 없이 옆에서 치고 물약만)
func duel() -> void:
	var base: Dictionary = g.pl.duplicate(true)
	for spec in OS.get_environment("BUYEO_DUEL").split(","):
		var a := spec.split(":")
		for jb in ["warrior", "rogue", "mage", "priest"]:
			g.pl = base.duplicate(true); var pl: Dictionary = g.pl
			while int(pl.lv) < 5: g.gain_exp(g.exp_need(pl.lv) - int(pl.exp))
			g.join_job(jb)
			while int(pl.lv) < int(a[2]): g.gain_exp(g.exp_need(pl.lv) - int(pl.exp))
			pl.skills = pl.skills.slice(0, int(a[3]))
			for slot in pl.eq:   # 제 레벨에 가게에서 살 수 있는 가장 좋은 것
				var bp := -1
				for id in g.G.ITEMS: var it: Dictionary = g.G.ITEMS[id]; if it.type == slot and int(it.get("lv", 0)) <= int(a[2]) and int(it.get("price", 0)) > bp and int(it.get("price", 0)) < 60000 and not "bisu" in id: bp = int(it.get("price", 0)); pl.eq[slot] = id
			var win := 0; var tm := 0.0; var used := 0; var left := 0.0
			for t in 6:
				var sp: Dictionary = g.maps[a[0]].spawns.filter(func(q): return q.mon == a[1])[0]; var bx := int(sp.x); var by := int(sp.y)
				pl.dead = false; pl.hp = pl.maxHp; pl.mp = pl.maxMp; pl.inv = [{"id": "insam", "n": 20}, {"id": "baekhwaju", "n": 20}]; g.buffs = {}; g.sk_cd = {}
				var spot := Vector2i(bx, by + 1)
				for v: Vector2i in g.DIRS: if g.maps[a[0]].solid[by + v.y][bx + v.x] == "0": spot = Vector2i(bx, by) + v; break
				g.enter_map(a[0], spot.x, spot.y, 0, true); await get_tree().process_frame
				g.mons = g.mons.filter(func(q): return q.id == a[1]); if g.mons.is_empty(): continue
				var m: Dictionary = g.mons[0]; var t0: float = g.now
				while m.dying < 0 and not pl.dead and g.now < t0 + 300000:
					if int(pl.hp) < int(pl.maxHp) * .45: g.quick_heal()
					if int(pl.mp) < 25: g.quick_use("mp")
					var adj := false
					for d in 4: if g._mon_at(Vector2i(int(pl.x), int(pl.y)) + g.DIRS[d]) == m: pl.dir = d; adj = true
					for i in range(pl.skills.size() - 1, -1, -1):
						if g.G.SKILLS[pl.skills[i]].kind == "heal" and int(pl.hp) > int(pl.maxHp) * .6: continue
						g.use_skill(i)
					if adj: g.do_action()
					elif g.pe.t >= 1.0: walk_to(Vector2i(m.x, m.y), true)
					await get_tree().process_frame
				if m.dying >= 0: win += 1; tm += g.now - t0; left += float(pl.hp) / pl.maxHp
				used += 20 - g.item_count("insam")
			print("겨루기 %s Lv%s %s 기술%d개: %d/6승 · %d초 · 인삼 %.1f · 체력 %d 공격 %s 방어 %d" % [a[1], a[2], jb, pl.skills.size(), win, tm / 1000 / maxi(1, win), used / 6.0, pl.maxHp, g.atk_range(), g.def_total()])
	get_tree().quit()

func note(s: String) -> void:
	var line := "[%s] Lv%d %s(%d,%d) %s" % [_tm(g.now), int(g.pl.lv), String(g.pl.map), int(g.pl.x), int(g.pl.y), s]
	notes.append(line); print("BOT ", line)

func _tm(ms: float) -> String:
	var m := int(ms / 60000.0)
	return "%d:%02d" % [m / 60, m % 60]

func _process(_d: float) -> void:
	frames += 1
	if done: return
	if not started:
		if frames < 5: return
		Engine.max_fps = 0
		g.ui.title_menu.get_child(g.ui.title_menu.get_child_count() - 1).emit_signal("pressed")
		g.ui.name_edit.text = "시험봇"; g.ui._on_start()
		started = true; lv_t[1] = g.now; last_exp_t = g.now
		if OS.has_environment("BUYEO_DUEL"): done = true; duel()
		return
	if g.state != "play" or g.fading: return
	if g.ui.panel_open(): g.ui.close_panels()
	var pl: Dictionary = g.pl
	# 진행 기록
	if int(pl.lv) != last_lv:
		for l in range(last_lv + 1, int(pl.lv) + 1): lv_t[l] = g.now; lv_map[l] = String(pl.map)
		last_lv = int(pl.lv)
		print("BOT Lv%d  %s  (%s) 이야기 %d 일거리 %d 전%d" % [last_lv, _tm(g.now), pl.map, (pl.get("qd", []) as Array).size(), int(pl.get("sn", 0)), int(pl.money)])
	var prog: int = int(pl.lv) * 1000000 + int(pl.exp)
	if prog != last_exp: last_exp = prog; last_exp_t = g.now; stuck_n = 0
	if int(pl.lv) >= target_lv: finish("목표 레벨 도달"); return
	if g.now > cap_ms: finish("게임 시간 한도 넘음"); return
	if g.now - last_exp_t > 40 * 60000.0: finish("40분 동안 경험치가 안 오름 (진행 막힘)"); return
	if g.pe.t < 1.0: return
	# 위치가 안 바뀌면 막힘 판정
	var here := Vector2i(int(pl.x), int(pl.y))
	if here == last_pos: stuck_n += 1
	else: stuck_n = 0; last_pos = here
	if stuck_n == 2400:   # 게임 시간 2분
		var gm = g._mon_at(path_goal)
		note("2분째 같은 칸에 멈춤 (목표 %s 물건%s 몹%s 막힘%s 가방%d 체력%d)" % [str(path_goal), str(g._drop_at(path_goal.x, path_goal.y)), (gm.id + (" 맞음%d" % int(gm.hp)) if gm != null else "-"), str(g.blocked(path_goal.x, path_goal.y, "pl")), pl.inv.size(), int(pl.hp)] + " 행동:" + _act + " 쿨" + str(g.act_cd - g.now) + " 물건:" + str(g.drops.filter(func(d): return d.x == path_goal.x and d.y == path_goal.y))); path.clear()
	if stuck_n > 2400 and stuck_n % 200 == 0: g.try_step(randi() % 4)
	think()

func finish(why: String) -> void:
	done = true
	var pl: Dictionary = g.pl
	var r := PackedStringArray()
	r.append("사비의 바다 자동 플레이 시험 — 직업 %s" % job)
	r.append("결과: %s / 최종 Lv%d, 게임 시간 %s, 실제 %d초, 잡은 몬스터 %d" % [why, int(pl.lv), _tm(g.now), (Time.get_ticks_msec() - real_t0) / 1000, kills])
	r.append("장비: %s / 엽전 %d / 체력 %d / 공격 %s / 방어 %d" % [str(pl.eq), int(pl.money), int(pl.maxHp), str(g.atk_range()), g.def_total()])
	r.append("")
	r.append("레벨  도달시각  걸린분  사냥터")
	var prev := 0.0
	for l in range(2, int(pl.lv) + 1):
		if not lv_t.has(l): continue
		r.append("%3d   %7s  %5.1f  %s" % [l, _tm(lv_t[l]), (lv_t[l] - prev) / 60000.0, lv_map.get(l, "")])
		prev = lv_t[l]
	r.append("")
	r.append("죽은 곳: %s" % str(deaths))
	r.append("마을 볼일 %d번 (마지막 15개):" % events.size())
	for e in events.slice(maxi(0, events.size() - 15)): r.append("  " + e)
	r.append("문제 기록 %d건:" % notes.size())
	for n in notes.slice(0, 60): r.append("  " + n)
	var out := OS.get_environment("BUYEO_BOT_OUT")
	if out == "": out = "user://bot_report.txt"
	var f := FileAccess.open(out, FileAccess.WRITE)
	f.store_string("\n".join(r)); f.close()
	print("\n".join(r))
	get_tree().quit()

# ───────── 판단 ─────────
func think() -> void:
	var pl: Dictionary = g.pl
	if g.quest_state() == "active" and g.cur_quest().kind == "find": pl.qcnt = int(g.cur_quest().n)
	if pl.dead:
		if String(pl.map) != "" and not _dead_noted:
			_dead_noted = true; deaths[pl.map] = int(deaths.get(pl.map, 0)) + 1
			if int(deaths[pl.map]) <= 3 or int(deaths[pl.map]) % 5 == 0: note("죽음 (%s에서 %d번째)" % [pl.map, deaths[pl.map]])
		go_npc(_near("shrine", "u_shrine"), func(n): g.talk(n))
		return
	_dead_noted = false
	# 직업 입문
	if pl.job == "peasant" and int(pl.lv) >= 5:
		go_npc("m_" + job, func(_n): g.join_job(job)); return
	# 마을 볼일
	if errand.is_empty() and need_town(): plan_town()
	if not errand.is_empty():
		if not String(pl.map) in ["sabi", "ungjin"] and not String(pl.map).begins_with("in_") and _has("return_bell") and g.now > _bell_t:
			_bell_t = g.now + 20000; _use("return_bell"); return
		var id: String = errand[0]
		var who: Array = g.quest_who()
		if id == "quest" and who.is_empty(): errand.pop_front(); return
		go_npc(who[0] if id == "quest" else id, func(n): do_errand(id, n)); return
	hunt()

var _dead_noted := false
var _bell_t := 0.0

func _has(id: String) -> bool: return g.item_count(id) > 0
func _use(id: String) -> void:
	for i in g.pl.inv.size():
		if g.pl.inv[i].id == id: g.use_item(i); return

func heals() -> int:
	var n := 0
	for id in ["herb", "jumeokbap", "boritteok", "insam", "kkuldanji", "pine_nut", "barley_pouch", "pheasant_egg", "crab_meat", "badger_oil"]:
		n += g.item_count(id)
	return n

func need_town() -> bool:
	var pl: Dictionary = g.pl
	var qs: String = g.quest_state()
	if qs == "ready" or qs == "offer" or g.side_ready(): return true
	if g.now - last_town < 4 * 60000.0: return false
	if heals() < 3 and int(pl.money) >= 60: return true
	if pl.inv.size() >= g.bag_max() - 2: return true
	var loot := 0
	for it in pl.inv: if g.G.ITEMS[it.id].type == "etc": loot += 1
	if loot >= 8: return true
	if best_buy() != "": return true
	return false

func plan_town() -> void:
	last_town = g.now
	errand = []
	var qs: String = g.quest_state()
	if qs == "ready" or qs == "offer": errand.append("quest")
	if g.side_ready() or (pl_side().is_empty() and int(g.pl.lv) >= 3): errand.append(_near("board1", "board2"))
	errand.append("jumo")
	if best_buy() != "": errand.append("smith" if best_buy() in g.G.SHOPS.smith.sells else "u_smith")
	if not _has("return_bell"): errand.append("shrine")

func pl_side() -> Dictionary: return g.pl.get("side", {})
func _near(a: String, b: String) -> String:
	var fa := find_npc(a); var fb := find_npc(b)
	return b if map_route(String(g.pl.map), fb[0]).size() < map_route(String(g.pl.map), fa[0]).size() else a
var events: Array = []
func ev(s: String) -> void:
	events.append("[%s] Lv%d %s" % [_tm(g.now), int(g.pl.lv), s])

func do_errand(id: String, _n) -> void:
	var pl: Dictionary = g.pl
	var m0: int = int(pl.money)
	var q0: int = int(pl.get("qi", 0))
	match id:
		"quest":   # 의뢰 준 사람을 찾아가 보고·새로 받기(찾기 의뢰는 바로 찾은 것으로)
			for k in 3:
				var qs: String = g.quest_state()
				if qs == "ready": g.quest_complete()
				elif qs == "offer": g.quest_accept()
				elif qs == "active" and g.cur_quest().kind == "find": g.pl.qcnt = int(g.cur_quest().n)
				else: break
		"jumo":
			# 쓸모없는 전리품 팔기 (의뢰 물건은 남김)
			var keep: String = String(g.cur_quest().get("target", ""))
			for i in range(pl.inv.size() - 1, -1, -1):
				var it: Dictionary = g.G.ITEMS[pl.inv[i].id]
				if it.type == "etc" and pl.inv[i].id != keep: g.sell(i, true)
				elif it.type in ["weapon", "armor", "helm", "shield", "boots", "acc"]: g.sell(i, true)
			# 회복약: 가장 좋은 것으로 엽전의 40%까지, 12개 정도
			var pick := "herb"
			if int(pl.lv) >= 6 and int(pl.money) > 600: pick = "jumeokbap"
			if int(pl.lv) >= 12 and int(pl.money) > 1500: pick = "boritteok"
			var budget: int = int(pl.money * 0.4)
			var price: int = int(g.G.ITEMS[pick].price)
			var n := 0
			while heals() < 14 and budget >= price and pl.inv.size() < g.bag_max() - 3 and n < 20:
				g.buy(pick); budget -= price; n += 1
			if g.quick_id("hp") == "": pass
		"board1", "board2":
			if g.side_ready(): g.side_done()
			if pl_side().is_empty():
				var of: Array = g.board_offers(); of.sort_custom(func(x, y): return int(g.G.MONSTERS[x.t].lv) < int(g.G.MONSTERS[y.t].lv)); g.side_take(of[of.size() / 2])
		"smith", "u_smith":
			var b := best_buy()
			var tries := 0
			while b != "" and tries < 5:
				g.buy(b)
				for i in range(pl.inv.size() - 1, -1, -1):
					if pl.inv[i].id == b: g.equip(i); break
				tries += 1; b = best_buy()
		"shrine":
			if int(pl.money) >= 100: g.buy("return_bell"); g.buy("return_bell")
	ev("%s: 엽전 %d→%d, 의뢰 %d→%d, 회복약 %d, 장비 %s" % [id, m0, int(pl.money), q0, int(pl.get("qi", 0)), heals(), str(pl.eq.weapon) + "/" + str(pl.eq.armor)])
	errand.pop_front()

func _gear_score(id) -> float:
	if id == null or not g.G.ITEMS.has(id): return 0.0
	var it: Dictionary = g.G.ITEMS[id]
	if it.has("atk"): return float(it.atk[0] + it.atk[1]) / 2.0
	return float(it.get("def", 0)) * 2.0 + 0.1

func best_buy() -> String:
	# 대장간·옷집에서 지금 살 수 있는 더 좋은 장비 (엽전은 회복약 몫 30% 남김)
	var pl: Dictionary = g.pl
	var best := ""; var gain := 0.0
	for shop in ["smith", "usmith"]:
		for id in g.G.SHOPS[shop].sells:
			var it: Dictionary = g.G.ITEMS[id]
			if not pl.eq.has(it.type): continue
			if int(it.get("lv", 0)) > int(pl.lv): continue
			if float(it.price) > float(pl.money) * 0.85: continue
			var d: float = _gear_score(id) - _gear_score(pl.eq[it.type])
			if d > gain: gain = d; best = id
	return best

func shop_of(id: String) -> String:
	if id == "": return ""
	return "smith" if id in g.G.SHOPS.smith.sells else "tailor"

# ───────── 사냥 ─────────
var _map_lv := {}
func map_level(mid: String) -> float:
	if _map_lv.has(mid): return _map_lv[mid]
	var sp: Array = g.maps[mid].get("spawns", [])
	var tot := 0.0; var n := 0.0
	for s in sp:
		var d: Dictionary = g.G.MONSTERS[s.mon]
		if d.get("boss", false): continue
		tot += float(d.lv) * float(s.n); n += float(s.n)
	_map_lv[mid] = tot / n if n > 0 else -1.0
	return _map_lv[mid]

func quest_map() -> String:
	# 진행 중인 의뢰 대상이 사는 맵 (너무 세지 않으면)
	var q: Dictionary = g.cur_quest()
	if g.quest_state() != "active" or int(q.lv) > int(g.pl.lv) + 1:   # 의뢰가 아직 버거우면 방의 일거리부터
		if pl_side().is_empty() or g.side_ready(): return ""
		q = {"kind": "kill", "target": pl_side().t, "lv": 0}
	var mons := []
	for k in g.G.MONSTERS:
		var d: Dictionary = g.G.MONSTERS[k]
		if q.kind == "kill" and k == q.target: mons.append(k)
		if q.kind == "collect":
			for dr in d.get("drops", []):
				if (dr[0] if dr is Array else String(dr)) == q.target: mons.append(k)
	var best := ""; var bl := 999.0
	for mid in g.G.MAPS:
		if q.lv == 0 and int(deaths.get(mid, 0)) >= 3: continue   # 일거리는 자주 죽은 곳을 피함
		for sp in g.maps[mid].get("spawns", []):
			if sp.mon in mons and float(g.G.MONSTERS[sp.mon].lv) <= float(g.pl.lv) + 1 and map_level(mid) < bl:
				bl = map_level(mid); best = mid
	return best

func pick_map() -> String:
	var qm := quest_map()
	if qm != "": return qm
	var lv: float = float(g.pl.lv)
	var best := "baekma"; var bl := -1.0
	for mid in g.G.MAPS:
		var ml := map_level(mid)
		if ml < 0: continue
		# 최근에 많이 죽은 곳은 한 단계 낮춤
		var pen: float = 2.0 if int(deaths.get(mid, 0)) >= 3 and int(deaths.get(mid, 0)) > int(g.pl.lv) / 4 else 0.0
		if ml <= lv + 0.5 - pen and ml > bl: bl = ml; best = mid
	return best

func hunt() -> void:
	var pl: Dictionary = g.pl
	if int(pl.hp) < int(pl.maxHp) * 0.45 and heals() > 0 and g.now >= g.pot_cd: g.quick_heal()
	var want := pick_map()
	_act = "hunt " + want
	if String(pl.map) != want:
		go_map(want); return
	# 바로 옆 몬스터는 때림
	var me := Vector2i(int(pl.x), int(pl.y))
	for d in 4:
		var m = g._mon_at(me + g.DIRS[d])
		if m != null:
			_act = "hit"
			pl.dir = d
			for i in range(pl.skills.size() - 1, -1, -1): g.use_skill(i)
			g.do_action(); return
	# 원거리 기술
	for i in pl.skills.size():
		var sk: Dictionary = g.G.SKILLS[pl.skills[i]]
		if sk.kind == "ranged" and g._ranged_target(int(sk.range)) != null:
			g.use_skill(i); return
		if sk.kind == "heal" and int(pl.hp) < int(pl.maxHp) * 0.6: g.use_skill(i)
	# 바닥 물건
	if g._drop_at(me.x, me.y): g.pick_up()
	for dr in g.drops:
		if dr.x == me.x and dr.y == me.y: continue
		if abs(dr.x - me.x) + abs(dr.y - me.y) <= 3 and pl.inv.size() < g.bag_max():
			_act = "drop"; walk_to(Vector2i(dr.x, dr.y), false); return
	# 가까운 몬스터 쪽으로 (보스는 레벨이 넉넉할 때만)
	var best = null; var bd := 99999
	for m in g.mons:
		if m.dying >= 0: continue
		if not m.def.get("boss", false) and int(m.def.lv) > int(pl.lv) + 2 and not m.aggro: continue
		if m.def.get("boss", false) and not m.aggro and (int(m.def.lv) > int(pl.lv) + 1 or heals() < 8): continue
		var dd: int = absi(m.x - me.x) + absi(m.y - me.y)
		if g.quest_state() == "active" and ((g.cur_quest().kind == "kill" and m.id == g.cur_quest().target) or (g.cur_quest().kind == "collect" and m.def.drops.any(func(z): return z[0] == g.cur_quest().target))): dd -= 60   # 의뢰 대상부터
		if dd < bd: bd = dd; best = m
	for m in g.mons: if m.dying < 0 and m.aggro and m.def.get("boss", false): best = m   # 쫓아오는 두목은 맞서 싸움
	if best == null: return
	walk_to(Vector2i(best.x, best.y), true)

# ───────── 길찾기 ─────────
func go_map(mid: String) -> void:
	var route := map_route(String(g.pl.map), mid)
	if route.size() < 2:
		note("맵 %s 으로 가는 길이 없음" % mid); errand.clear(); return
	var nxt: String = route[1]
	# 다음 맵으로 가는 출구 중 가까운 것
	var best := Vector2i(-1, -1); var bd := 1 << 30
	var me := Vector2i(int(g.pl.x), int(g.pl.y))
	for e in g.map.exits:
		if e[2] == nxt:
			var dd: int = absi(e[0] - me.x) + absi(e[1] - me.y)
			if dd < bd: bd = dd; best = Vector2i(e[0], e[1])
	_exit_to = nxt
	walk_to(best, false)
	_exit_to = ""

var _exit_to := ""   # 이 맵으로 가는 출구는 어느 것이든 목표로 침

func map_route(a: String, b: String) -> Array:
	var prev := {a: ""}; var q := [a]
	while not q.is_empty():
		var c: String = q.pop_front()
		if c == b: break
		for e in g.maps[c].exits:
			var n: String = e[2]
			if not prev.has(n): prev[n] = c; q.append(n)
	if not prev.has(b): return []
	var r := [b]
	while r[0] != a: r.push_front(prev[r[0]])
	return r

func find_npc(id: String) -> Array:
	# [맵, 칸]
	if String(g.pl.map) != "":
		for n in g.npcs:
			if n.id == id: return [String(g.pl.map), Vector2i(n.x, n.y), n]
	for mid in g.maps:
		for n in g.maps[mid].npcs:
			if n[0] == id: return [mid, Vector2i(n[1], n[2]), null]
	return []

func go_npc(id: String, act: Callable) -> void:
	var f := find_npc(id)
	if f.is_empty(): note("NPC %s 를 못 찾음" % id); if not errand.is_empty(): errand.pop_front(); return
	if f[0] != String(g.pl.map): go_map(f[0]); return
	var n = f[2]
	var me := Vector2i(int(g.pl.x), int(g.pl.y))
	var p: Vector2i = f[1]
	if absi(p.x - me.x) + absi(p.y - me.y) == 1:
		for d in 4:
			if me + g.DIRS[d] == p: g.pl.dir = d
		act.call(n); g.act_cd = g.now + 400
		if g.ui.panel_open(): g.ui.close_panels()
		return
	walk_to(p, true)

func walk_to(goal: Vector2i, adjacent: bool) -> void:
	var me := Vector2i(int(g.pl.x), int(g.pl.y))
	if goal == me and not adjacent: return
	if path_goal != goal or path_adj != adjacent or path_map != String(g.pl.map) or path.size() < 2 or path[0] != me:
		path = bfs(me, goal, adjacent); path_goal = goal; path_adj = adjacent; path_map = String(g.pl.map)
		if path.is_empty():
			_nopath += 1
			if _nopath % 50 == 1:
				var lk := 0
				for l in g.map.locks: lk += 1
				note("길 없음 → %s (출구%s, 막힘%s, 잠김%d)" % [str(goal), str(g.is_exit(goal.x, goal.y)), str(g.solid(goal.x, goal.y)), lk])
				if _nopath == 1: _dump_reach(me)
			g.try_step(randi() % 4); return
	_nopath = 0
	if path.size() < 2: _act += " short%s" % str(path); return
	var nx: Vector2i = path[1]
	var d: int = g.DIRS.find(nx - me)
	_act = "step%d->%s" % [d, str(nx)]
	var before := me
	g.try_step(d)
	if Vector2i(int(g.pl.x), int(g.pl.y)) == before:
		# 몬스터가 막고 있으면 때림, 아니면 길 다시 찾기
		var m = g._mon_at(nx)
		if m != null: g.do_action()
		path.clear()
	else:
		path.pop_front()
var _nopath := 0
var _act := ""
func _dump_reach(a: Vector2i) -> void:
	var prev := {a: a}; var q := [a]; var i := 0
	while i < q.size():
		var c: Vector2i = q[i]; i += 1
		for d in g.DIRS:
			var n: Vector2i = c + d
			if prev.has(n) or not _walkable(n) or not g.is_exit(n.x, n.y).is_empty(): continue
			prev[n] = c; q.append(n)
	var miny := 999
	for p in q: miny = mini(miny, p.y)
	print("BOT reach ", q.size(), " miny ", miny)
	for y in range(0, 12):
		var row := ""
		for x in range(76, 96):
			var v := Vector2i(x, y)
			row += "R" if prev.has(v) else ("E" if not g.is_exit(x, y).is_empty() else ("#" if g.solid(x, y) else ("N" if not _walkable(v) else ".")))
		print("BOT ", row)

func _walkable(p: Vector2i) -> bool:
	if g.solid(p.x, p.y): return false
	for l in g.map.locks:
		if l[0] == p.x and l[1] == p.y: return false
	for n in g.npcs:
		if n.x == p.x and n.y == p.y: return false
	return true

func bfs(a: Vector2i, b: Vector2i, adjacent: bool) -> Array:
	var prev := {a: a}; var q := [a]; var hit := Vector2i(-1, -1)
	var w: int = g.map.w; var h: int = g.map.h
	var i := 0
	while i < q.size():
		var c: Vector2i = q[i]; i += 1
		if (adjacent and absi(c.x - b.x) + absi(c.y - b.y) == 1) or (not adjacent and c == b): hit = c; break
		if _exit_to != "" and c != a:
			var ce: Array = g.is_exit(c.x, c.y)
			if not ce.is_empty() and ce[2] == _exit_to: hit = c; break
		for d in g.DIRS:
			var n: Vector2i = c + d
			if prev.has(n): continue
			if n != b and not _walkable(n): continue
			if n == b and adjacent: continue
			if n == b and g.solid(n.x, n.y): continue
			# 출구 칸은 목표일 때만 밟음 (다른 맵으로 새지 않게)
			if n != b and not g.is_exit(n.x, n.y).is_empty() and (_exit_to == "" or g.is_exit(n.x, n.y)[2] != _exit_to): continue
			prev[n] = c; q.append(n)
	if hit.x < 0: return []
	var r := [hit]
	while r[0] != a: r.push_front(prev[r[0]])
	return r
