import os
import sys

MAIN_FILE = "main.py"

DEV_PANEL_SRC = '''
# ============ 开发数据面板（dev_trainer.py 注入）============
DEV_PANEL_H = 480
DEV_EDITS = {}
DEV_ACTIVE_KEY = ""
DEV_BUFFER = ""
DEV_MSG = ""
DEV_MSG_TIMER = 0

def _dev_load_normal():
    try:
        with open("./temp/character/normal.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def _dev_get_current_data():
    try:
        if not fight_chars:
            return None, {}, {}
        c = fight_chars[0]
        name = c.name
        if not name or name == "None":
            return None, {}, {}
    except Exception:
        return None, {}, {}
    data = {}
    try:
        with open(f"./temp/character/{name}/character_data.json", "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        data = {}
    norm = _dev_load_normal()
    defaults = {
        "speed": norm.get("speed", 10),
        "jump_speed": norm.get("jump_speed", -18),
        "attack_0": (norm.get("attack") or [500])[0],
        "stand_up": norm.get("stand_up", 10),
        "normal_recovery": ((norm.get("skills") or {}).get("normal") or {}).get("recovery", 12),
    }
    return name, data, defaults

def _dev_parse_skill_seg(seg):
    if isinstance(seg, str):
        return [x.strip() for x in seg.split(",") if x.strip()]
    if isinstance(seg, (int, float)):
        return [str(seg)]
    return []

def _dev_get_fields(name, data, defaults):
    """动态构建字段列表：[(key, label, cur_val, def_val), ...]"""
    fields = []
    if not name:
        return fields
    fields.append(("speed", "速度",
                   data.get("speed", defaults.get("speed")),
                   defaults.get("speed")))
    fields.append(("jump_speed", "跳跃",
                   data.get("jump_speed", defaults.get("jump_speed")),
                   defaults.get("jump_speed")))
    av = data.get("attack", [])
    if not isinstance(av, list):
        av = [av]
    for i, v in enumerate(av):
        fields.append((f"attack_{i}", f"普攻伤害{i+1}", v,
                       defaults.get("attack_0") if i == 0 else None))
    fields.append(("stand_up", "起身",
                   data.get("stand_up", defaults.get("stand_up")),
                   defaults.get("stand_up")))
    fields.append(("normal_recovery", "后摇",
                   ((data.get("skills") or {}).get("normal") or {}).get(
                       "recovery", defaults.get("normal_recovery")),
                   defaults.get("normal_recovery")))
    sd = data.get("skill_damage", [])
    for i, seg in enumerate(sd):
        vals = _dev_parse_skill_seg(seg)
        for j, v in enumerate(vals):
            if len(vals) > 1:
                label = f"技能{i+1}第{j+1}段"
            else:
                label = f"技能{i+1}伤害"
            fields.append((f"skill{i+1}_{j}", label, v, None))
    return fields

def _dev_field_rect(i):
    return pygame.Rect(180, H + 60 + i * 32, 200, 28)

def _dev_apply_button_rect(n_fields):
    return pygame.Rect(500, H + 60 + n_fields * 32 + 10, 160, 40)

def _dev_panel_handle_event(event, mouse_pos):
    global DEV_ACTIVE_KEY, DEV_BUFFER, DEV_MSG_TIMER
    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        if mouse_pos[1] < H:
            if DEV_ACTIVE_KEY:
                DEV_ACTIVE_KEY = ""
                DEV_BUFFER = ""
            return False
        name, data, defaults = _dev_get_current_data()
        fields = _dev_get_fields(name, data, defaults)
        for i, (key, _label, _cur, _def) in enumerate(fields):
            if _dev_field_rect(i).collidepoint(mouse_pos):
                DEV_ACTIVE_KEY = key
                DEV_BUFFER = str(DEV_EDITS.get(key, ""))
                return True
        if _dev_apply_button_rect(len(fields)).collidepoint(mouse_pos):
            _dev_apply_overwrite()
            return True
        DEV_ACTIVE_KEY = ""
        DEV_BUFFER = ""
        return True
    if DEV_ACTIVE_KEY and event.type == pygame.KEYDOWN:
        if event.key == pygame.K_RETURN:
            DEV_EDITS[DEV_ACTIVE_KEY] = DEV_BUFFER
            DEV_ACTIVE_KEY = ""
            DEV_BUFFER = ""
            return True
        if event.key == pygame.K_ESCAPE:
            DEV_ACTIVE_KEY = ""
            DEV_BUFFER = ""
            return True
        if event.key == pygame.K_BACKSPACE:
            DEV_BUFFER = DEV_BUFFER[:-1]
            return True
        ch = event.unicode
        if ch and (ch.isdigit() or ch in ".-"):
            if len(DEV_BUFFER) < 14:
                DEV_BUFFER += ch
            return True
    return False

def _dev_fmt_num(v):
    try:
        f = float(v)
        if f == int(f):
            return int(f)
        return f
    except (ValueError, TypeError):
        return v

def _dev_apply_overwrite():
    global DEV_MSG, DEV_MSG_TIMER
    name, data, defaults = _dev_get_current_data()
    if not name:
        DEV_MSG = "未进入训练，无法覆写"
        DEV_MSG_TIMER = 180
        return
    if not data:
        DEV_MSG = f"读取 {name} 的 json 失败，未覆写"
        DEV_MSG_TIMER = 180
        return
    fields = _dev_get_fields(name, data, defaults)
    valid_keys = set(k for k, _l, _c, _d in fields)
    # 简单字段
    for key in ("speed", "jump_speed", "stand_up"):
        if key in DEV_EDITS and key in valid_keys and DEV_EDITS[key] != "":
            try:
                data[key] = _dev_fmt_num(DEV_EDITS[key])
            except ValueError:
                DEV_MSG = f"{key} 不是有效数字"
                DEV_MSG_TIMER = 180
                return
    # normal_recovery
    if ("normal_recovery" in DEV_EDITS and "normal_recovery" in valid_keys
            and DEV_EDITS["normal_recovery"] != ""):
        try:
            v = _dev_fmt_num(DEV_EDITS["normal_recovery"])
        except ValueError:
            DEV_MSG = "后摇不是有效数字"
            DEV_MSG_TIMER = 180
            return
        if "skills" not in data:
            data["skills"] = {}
        if "normal" not in data["skills"]:
            data["skills"]["normal"] = {}
        data["skills"]["normal"]["recovery"] = v
    # attack 多段
    av = data.get("attack", [])
    if not isinstance(av, list):
        av = [av]
    for i in range(len(av)):
        k = f"attack_{i}"
        if k in DEV_EDITS and k in valid_keys and DEV_EDITS[k] != "":
            try:
                av[i] = _dev_fmt_num(DEV_EDITS[k])
            except ValueError:
                DEV_MSG = f"{k} 不是有效数字"
                DEV_MSG_TIMER = 180
                return
    if av:
        data["attack"] = av
    # skill_damage 多段
    sd = data.get("skill_damage", [])
    new_sd = list(sd)
    for i, seg in enumerate(sd):
        parts = _dev_parse_skill_seg(seg)
        changed = False
        for j in range(len(parts)):
            k = f"skill{i+1}_{j}"
            if k in DEV_EDITS and k in valid_keys and DEV_EDITS[k] != "":
                try:
                    parts[j] = str(_dev_fmt_num(DEV_EDITS[k]))
                    changed = True
                except ValueError:
                    DEV_MSG = f"{k} 不是有效数字"
                    DEV_MSG_TIMER = 180
                    return
        if changed:
            new_sd[i] = ",".join(parts)
    if new_sd:
        data["skill_damage"] = new_sd
    try:
        with open(f"./temp/character/{name}/character_data.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        DEV_MSG = f"已覆写 {name} 的 character_data.json"
        DEV_MSG_TIMER = 300
        DEV_EDITS.clear()
    except Exception as e:
        DEV_MSG = f"覆写失败：{e}"
        DEV_MSG_TIMER = 300

def _dev_panel_draw(mouse_pos):
    global DEV_MSG_TIMER
    pygame.draw.rect(screen, (25, 25, 35), pygame.Rect(0, H, W, DEV_PANEL_H))
    pygame.draw.line(screen, (100, 100, 130), (0, H), (W, H), 2)
    bordered_text("角色数据编辑（当前训练 1P，每个伤害段可单独修改）",
                  (W // 2, H + 20), "center", size=18)
    name, data, defaults = _dev_get_current_data()
    if not name:
        bordered_text("请先选人开始训练", (W // 2, H + 150), "center", size=22)
        return
    bordered_text(f"当前角色：{name}", (20, H + 40), "topleft", size=16)
    fields = _dev_get_fields(name, data, defaults)
    max_rows = (DEV_PANEL_H - 60 - 10 - 40 - 25) // 32
    for i, (key, label, cur_val, def_val) in enumerate(fields):
        if i >= max_rows:
            bordered_text(f"还有 {len(fields) - max_rows} 项未显示",
                          (W // 2, H + DEV_PANEL_H - 45), "center", size=14)
            break
        r = _dev_field_rect(i)
        edit_val = DEV_EDITS.get(key, "")
        if key == DEV_ACTIVE_KEY:
            show = DEV_BUFFER + "|"
            border = (255, 220, 0)
        elif edit_val != "":
            show = edit_val
            border = (100, 200, 255)
        else:
            show = str(cur_val)
            border = (180, 180, 180)
        bordered_text(label, (80, r.centery), "center", size=16)
        pygame.draw.rect(screen, (15, 15, 25), r)
        pygame.draw.rect(screen, border, r, 2)
        bordered_text(show, (r.x + 8, r.centery - 8), "topleft", size=16)
        if def_val is not None:
            bordered_text(f"默认 {def_val}", (r.right + 10, r.centery),
                          "topleft", size=14)
    btn = _dev_apply_button_rect(len(fields))
    hover = btn.collidepoint(mouse_pos)
    pygame.draw.rect(screen, (60, 140, 60) if hover else (40, 100, 40), btn)
    pygame.draw.rect(screen, (255, 255, 255), btn, 2)
    bordered_text("确认覆写", btn.center, "center", size=20)
    if DEV_MSG and DEV_MSG_TIMER > 0:
        DEV_MSG_TIMER -= 1
        bordered_text(DEV_MSG, (W // 2, H + DEV_PANEL_H - 12), "center", size=14)
    else:
        bordered_text("回车确认修改 / ESC取消 / 修改后点确认覆写写回 json",
                      (W // 2, H + DEV_PANEL_H - 12), "center", size=14)
# ============ 开发数据面板结束 ============
'''


def _inject(src, needle, payload, label):
    if needle not in src:
        print(f"注入点 {label} 未找到：{needle[:60]}")
        return None
    return src.replace(needle, payload, 1)


def main():
    if not os.path.exists(MAIN_FILE):
        print(f"找不到文件：{MAIN_FILE}")
        input("按回车键退出...")
        return
    with open(MAIN_FILE, "r", encoding="utf-8") as f:
        src = f.read()

    src = _inject(src, "W, H = 800, 600\n",
                  "W, H = 800, 600\n" + DEV_PANEL_SRC, "1 (W, H)")
    if src is None:
        input("按回车键退出...")
        return
    src = _inject(src,
                  "screen = pygame.display.set_mode((W, H))",
                  "screen = pygame.display.set_mode((W, H + DEV_PANEL_H))",
                  "2 (screen)")
    if src is None:
        input("按回车键退出...")
        return
    src = _inject(src, "\nSTATE = MENU\n", "\nSTATE = SINGLE_SELECT\n", "3 (STATE)")
    if src is None:
        input("按回车键退出...")
        return
    src = _inject(
        src,
        "    for event in pygame.event.get():\n        if event.type == pygame.QUIT:",
        "    for event in pygame.event.get():\n"
        "        if _dev_panel_handle_event(event, mouse_pos):\n"
        "            continue\n"
        "        if event.type == pygame.QUIT:",
        "4 (event loop)",
    )
    if src is None:
        input("按回车键退出...")
        return
    src = _inject(
        src,
        "    pygame.display.flip()\n    clock.tick(FPS)\n\n    # 自动更新",
        "    _dev_panel_draw(mouse_pos)\n"
        "    pygame.display.flip()\n"
        "    clock.tick(FPS)\n\n"
        "    # 自动更新",
        "5 (flip)",
    )
    if src is None:
        input("按回车键退出...")
        return

    try:
        exec(compile(src, MAIN_FILE, "exec"),
             {"__name__": "__main__", "__file__": MAIN_FILE})
    except SystemExit:
        pass


if __name__ == "__main__":
    main()