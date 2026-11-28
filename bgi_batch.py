# -*- coding: utf-8 -*-
"""
BetterGI 调度器 · 地图追踪批量添加工具
==========================================
按材料名称批量扫描 User/AutoPathing 下的采集路线，并写入一个新的调度器分组。

用法：双击运行，或 python BetterGI批量添加.py
依赖：仅 Python 标准库（tkinter / json / os / re / shutil / datetime）
"""

import os
import re
import json
import shutil
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------
DEFAULT_BASE = r"D:\Program Files (x86)\BetterGI"

# 生成 project 时使用的默认调度字段（与软件现有格式一致）
PROJECT_TEMPLATE = {
    "jsScriptSettingsObject": None,
    "type": "Pathing",
    "status": "Enabled",
    "schedule": "Daily",
    "runNum": 1,
    "allowJsNotification": True,
    "allowJsHTTPHash": "",
}

# 归一化时要去掉的括号/符号（材料名常带 「」【】 等）
STRIP_CHARS = "「」『』【】[]()（）  \t\r\n·-_—+"

# 怪物掉落材料 -> AutoPathing 路线目录（由 AutoHoeingOneDragon/monsterInfo.json 归纳）
# 输入掉落物名时，若直接匹配不到路线，会用这里的怪物目录去匹配。
DROP_MATERIAL_MAP = {
    '不祥的面具': ['丘丘人射手', '丘丘萨满', '奇怪的丘丘人'],
    '休眠菌核': ['蕈兽'],
    '何人所珍藏之花': ['丘丘游侠'],
    '偏光棱镜': ['冬国仕女'],
    '元素花蜜': ['骗骗花'],
    '冷裂壳块': ['炉壳山鼬'],
    '初生的浊水幻灵': ['浊水幻灵'],
    '加固机轴': ['巡陆艇'],
    '卫从的木哨': ['部族龙形武士'],
    '卷心菜': ['奇怪的丘丘人'],
    '历战的箭簇': ['丘丘人射手'],
    '史莱姆凝液': ['史莱姆'],
    '史莱姆原浆': ['史莱姆'],
    '史莱姆清': ['史莱姆'],
    '名刀镡': ['野伏众'],
    '啮合齿轮': ['发条机关'],
    '地脉的新芽': ['深渊法师'],
    '地脉的旧枝': ['深渊法师'],
    '地脉的枯叶': ['深渊法师'],
    '士官的徽记': ['债务处理人', '愚人众先遣队', '萤术士'],
    '外世突触': ['隙境原体'],
    '夤夜刻像': ['黑蛇众'],
    '失光块骨': ['蕴光异兽'],
    '失活菌核': ['蕈兽'],
    '失色的焰剑': ['辖域守护者'],
    '奇械机芯齿轮': ['发条机关'],
    '孢囊晶尘': ['蕈兽'],
    '宝饰的焰剑': ['辖域守护者'],
    '密固的横脊': ['圣骸兽'],
    '寻宝鸦印': ['盗宝团'],
    '导能绘卷': ['丘丘萨满'],
    '封魔绘卷': ['丘丘萨满'],
    '尉官的徽记': ['债务处理人', '愚人众先遣队', '萤术士'],
    '嵌合种': ['纳塔龙众和部族龙形武士'],
    '并生嵌合胞': ['纳塔龙众和部族龙形武士'],
    '幻造晶鳞石': ['兽怪暴徒'],
    '幻造萤屑': ['兽怪暴徒'],
    '幻造裂晶': ['兽怪暴徒'],
    '幽邃刻像': ['黑蛇众'],
    '幽雾兜盔': ['荒野狂猎'],
    '幽雾化形': ['荒野狂猎'],
    '幽雾片甲': ['荒野狂猎'],
    '异海之块': ['原海异种'],
    '异海凝珠': ['原海异种'],
    '异界生命核': ['隙境原体'],
    '异色结晶石': ['原海异种'],
    '影打刀镡': ['野伏众'],
    '役人的制式怀表': ['愚人众风役人'],
    '役人的时时刻刻': ['愚人众风役人'],
    '微光花蜜': ['骗骗花'],
    '惑光的阔叶': ['深邃拟覆叶'],
    '意志巡游的符像': ['大灵显化身'],
    '意志明晰的寄偶': ['大灵显化身'],
    '意志破碎的残片': ['大灵显化身'],
    '战士的铁哨': ['部族龙形武士'],
    '折光的胚芽': ['深邃拟覆叶'],
    '攫金鸦印': ['盗宝团'],
    '新兵的徽记': ['债务处理人', '愚人众先遣队', '萤术士'],
    '无秽的月铁': ['先驱秘源统辖阵列'],
    '明燃的棱状壳': ['炉壳山鼬'],
    '晦暗刻像': ['黑蛇众'],
    '月色鳍翅': ['玄文兽'],
    '未熄的剑柄': ['魔像禁卫'],
    '机关正齿轮': ['发条机关'],
    '来自何处的待放之': ['丘丘游侠'],
    '横行霸者的利齿': ['纳塔龙众'],
    '残失的焰剑': ['辖域守护者'],
    '残损的月铁': ['先驱秘源统辖阵列'],
    '残毀的橫脊': ['圣骸兽'],
    '残毁的剑柄': ['魔像禁卫'],
    '毁损机轴': ['巡陆艇'],
    '水晶棱镜': ['冬国仕女'],
    '污秽的面具': ['丘丘人射手', '丘丘萨满', '奇怪的丘丘人'],
    '沉积增生物': ['兽怪暴徒'],
    '沉积残片': ['兽怪暴徒'],
    '沉积结块': ['兽怪暴徒'],
    '沉重号角': ['丘丘王'],
    '浊水的一掬': ['浊水幻灵'],
    '浊水的一滴': ['浊水幻灵'],
    '浑浊棱晶': ['元能构装体'],
    '浮游干核': ['飘浮灵'],
    '浮游幽核': ['飘浮灵'],
    '浮游晶化核': ['飘浮灵'],
    '深黯的怪核': ['深黯钓客'],
    '深黯的裂眼': ['深黯钓客'],
    '深黯的钩喙': ['深黯钓客'],
    '混沌回路': ['遗迹守卫'],
    '混沌容器': ['遗迹龙兽'],
    '混沌机关': ['遗迹机兵'],
    '混沌枢纽': ['遗迹机兵'],
    '混沌模块': ['遗迹龙兽'],
    '混沌炉心': ['遗迹守卫'],
    '混沌真眼': ['遗迹机兵'],
    '混沌装置': ['遗迹守卫'],
    '混沌锚栓': ['遗迹龙兽'],
    '渊光鳍翅': ['玄文兽'],
    '源生嵌合体': ['纳塔龙众和部族龙形武士'],
    '漫游者的盛放之花': ['丘丘游侠'],
    '灵生分蘖节': ['荒野树妖'],
    '灵生盘枝心': ['荒野树妖'],
    '灵生空根': ['荒野树妖'],
    '牢固的箭簇': ['丘丘人射手'],
    '石化的骨片': ['龙蜥'],
    '破损的面具': ['丘丘人射手', '丘丘萨满', '奇怪的丘丘人'],
    '破旧的刀镡': ['野伏众'],
    '破缺棱晶': ['元能构装体'],
    '磨损的执凭': ['愚人众特辖队'],
    '禁咒绘卷': ['丘丘萨满'],
    '秘源机鞘': ['秘源机兵'],
    '秘源真芯': ['秘源机兵'],
    '秘源轴': ['秘源机兵'],
    '稀光遗骼': ['蕴光异兽'],
    '稚嫩的尖齿': ['纳塔龙众'],
    '空竭的月铁': ['先驱秘源统辖阵列'],
    '精制机轴': ['巡陆艇'],
    '精致的执凭': ['愚人众特辖队'],
    '繁光躯外骸': ['蕴光异兽'],
    '织金红绸': ['镀金旅团'],
    '结实的骨片': ['龙蜥'],
    '羽状鳍翅': ['玄文兽'],
    '老旧的役人怀表': ['愚人众风役人'],
    '老练的坚齿': ['纳塔龙众'],
    '聚燃的命种': ['熔岩游像'],
    '聚燃的游像眼': ['熔岩游像'],
    '聚燃的石块': ['熔岩游像'],
    '脆弱的骨片': ['龙蜥'],
    '茁壮菌核': ['蕈兽'],
    '荧光孢粉': ['蕈兽'],
    '蕈兽孢子': ['蕈兽'],
    '蕴热的背壳': ['炉壳山鼬'],
    '藏银鸦印': ['盗宝团'],
    '裂断的剑柄': ['魔像禁卫'],
    '褪色红绸': ['镀金旅团'],
    '辉光棱晶': ['元能构装体'],
    '迷光的蜷叶之心': ['深邃拟覆叶'],
    '锐利的箭簇': ['丘丘人射手'],
    '锲纹的横脊': ['圣骸兽'],
    '镶边红绸': ['镀金旅团'],
    '隐兽利爪': ['兽境之狼'],
    '隐兽指爪': ['兽境之狼'],
    '隐兽鬼爪': ['兽境之狼'],
    '隙间之核': ['隙境原体'],
    '雪结无明心': ['无智的凝冰体'],
    '雪结片心': ['无智的凝冰体'],
    '雪结镜心': ['无智的凝冰体'],
    '雾虚灯芯': ['萤术士'],
    '雾虚花粉': ['萤术士'],
    '雾虚草囊': ['萤术士'],
    '霜夜的柔辉': ['霜夜灵嗣'],
    '霜夜的残照': ['霜夜灵嗣'],
    '霜夜的煌荣': ['霜夜灵嗣'],
    '霜镌的执凭': ['愚人众特辖队'],
    '骗骗花蜜': ['骗骗花'],
    '黑晶号角': ['丘丘王'],
    '黑铜号角': ['丘丘王'],
    '黯淡棱镜': ['冬国仕女'],
    '龙冠武士的金哨': ['部族龙形武士'],
}

# ---------------------------------------------------------------------------
# 核心逻辑（与界面分离，便于测试）
# ---------------------------------------------------------------------------

def detect_base():
    """自动探测 BetterGI 安装目录。"""
    candidates = [
        DEFAULT_BASE,
        os.environ.get("BetterGI", ""),
        r"C:\Program Files (x86)\BetterGI",
        r"C:\Program Files\BetterGI",
    ]
    for c in candidates:
        if c and os.path.isfile(os.path.join(c, "BetterGI.exe")):
            return c
    return DEFAULT_BASE


def validate_base(base):
    """检查安装目录是否有效，返回 (ok, msg)。"""
    if not os.path.isdir(base):
        return False, "安装目录不存在：" + base
    if not os.path.isdir(os.path.join(base, "User", "AutoPathing")):
        return False, "未找到 User\\AutoPathing 目录，请确认安装路径是否正确。"
    if not os.path.isdir(os.path.join(base, "User", "ScriptGroup")):
        return False, "未找到 User\\ScriptGroup 目录，请确认安装路径是否正确。"
    return True, ""


def norm(s):
    """字符串归一化：去空格与常见括号符号，用于匹配。"""
    s = s or ""
    for ch in STRIP_CHARS:
        s = s.replace(ch, "")
    return s.strip()


def parse_names(text):
    """解析用户输入的材料名，支持换行/逗号/中文逗号/分号分隔，去重保序。"""
    parts = re.split(r"[\n\r,，;；、]+", text or "")
    result, seen = [], set()
    for p in parts:
        name = p.strip()
        if not name:
            continue
        key = norm(name)
        if not key or key in seen:
            continue
        seen.add(key)
        result.append(name)
    return result


def scan_routes(base):
    """
    扫描 AutoPathing 下所有路线 json。
    返回列表：[{'name': 文件名, 'folderName': 相对目录(反斜杠), 'rel': 相对路径,
                'segs': [归一化后的各路径段(含文件名)]}]
    """
    root = os.path.join(base, "User", "AutoPathing")
    routes = []
    for dirpath, _dirs, files in os.walk(root):
        for f in files:
            if not f.lower().endswith(".json"):
                continue
            full = os.path.join(dirpath, f)
            rel = os.path.relpath(full, root)
            parts = rel.split(os.sep)
            folder = "\\".join(parts[:-1])
            segs = [norm(x) for x in parts]
            routes.append({
                "name": f,
                "folderName": folder,
                "rel": rel,
                "segs": segs,
                "category": parts[0] if parts else "",
            })
    return routes


def match_routes(routes, names, scope="全部"):
    """
    双阶段匹配：
      1) 直接匹配：材料名/地区名作为路径段子串（兼容采集材料等原有用法）
      2) 掉落物转换：若直接匹配无果，查 DROP_MATERIAL_MAP 得到怪物目录，
         用怪物目录名匹配路线（解决"史莱姆凝液"找不到"史莱姆"路线的问题）
    返回 [(名称, hits, 来源说明), ...]，按输入顺序。
    """
    def direct_hits(key):
        out = []
        for r in routes:
            if scope != "全部" and r["category"] != scope:
                continue
            if any(key in seg for seg in r["segs"]):
                out.append(r)
        return out

    def convert_hits(name):
        targets = DROP_MATERIAL_MAP.get(name, [])
        if not targets:
            # 尝试用归一化后的 key 再查一次
            for k, v in DROP_MATERIAL_MAP.items():
                if norm(k) == norm(name):
                    targets = v
                    break
        out, seen = [], set()
        for t in targets:
            tk = norm(t)
            for r in routes:
                if scope != "全部" and r["category"] != scope:
                    continue
                if any(tk in seg for seg in r["segs"]):
                    k = (r["folderName"], r["name"])
                    if k not in seen:
                        seen.add(k)
                        out.append(r)
        return out, targets

    result = []
    for name in names:
        hits = direct_hits(norm(name))
        source = "直接匹配"
        if not hits:
            conv, targets = convert_hits(name)
            if conv:
                hits = conv
                source = "掉落物→怪物：" + "、".join(targets[:3])
        result.append((name, hits, source))
    return result


def dedupe_routes(hits_list):
    """合并多个材料名的命中，按 (folderName, name) 去重，保留首次顺序。"""
    seen, out = set(), []
    for item in hits_list:
        hits = item[1]
        for r in hits:
            k = (r["folderName"], r["name"])
            if k in seen:
                continue
            seen.add(k)
            out.append(r)
    return out


def build_group(base, group_name, routes, config_template=None):
    """构造分组 dict。"""
    sg_dir = os.path.join(base, "User", "ScriptGroup")
    # 新分组 index = 现有最大 index + 1
    max_index = 0
    for fn in os.listdir(sg_dir):
        if fn.lower().endswith(".json"):
            try:
                d = json.load(open(os.path.join(sg_dir, fn), encoding="utf-8"))
                idx = d.get("index", 0)
                if isinstance(idx, int):
                    max_index = max(max_index, idx)
            except Exception:
                pass

    if config_template is None:
        src = os.path.join(sg_dir, "地图追踪.json")
        if os.path.isfile(src):
            config_template = json.load(open(src, encoding="utf-8")).get("config")
        else:
            config_template = {}

    projects = []
    for i, r in enumerate(routes, start=1):
        p = dict(PROJECT_TEMPLATE)
        p["name"] = r["name"]
        p["folderName"] = r["folderName"]
        p["index"] = i
        projects.append(p)

    return {
        "index": max_index + 1,
        "name": group_name,
        "config": config_template,
        "projects": projects,
    }


def safe_filename(name):
    """把分组名转成安全文件名。"""
    name = re.sub(r'[\\/:*?"<>|]', "", name).strip()
    return (name or "新建分组") + ".json"


def write_group(base, group_name, group_data, overwrite=False):
    """写入分组文件，返回 (路径, 是否新建, 备份路径或None)。"""
    sg_dir = os.path.join(base, "User", "ScriptGroup")
    filename = safe_filename(group_name)
    path = os.path.join(sg_dir, filename)
    existed = os.path.isfile(path)
    if existed and not overwrite:
        raise FileExistsError(path)

    backup = None
    if existed:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = path + ".bak_" + ts
        shutil.copy2(path, backup)

    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(group_data, f, ensure_ascii=False, indent=2)
    if existed:
        os.replace(tmp, path)
    else:
        os.rename(tmp, path)
    return path, (not existed), backup


# ---------------------------------------------------------------------------
# 图形界面
# ---------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("BetterGI · 地图追踪批量添加目标")
        self.geometry("1000x720")
        self.minsize(880, 620)

        self.base = tk.StringVar(value=detect_base())
        self.group_name = tk.StringVar(value="批量采集")
        self.scope = tk.StringVar(value="全部")
        self.schedule = tk.StringVar(value="Daily")
        self.status = tk.StringVar(value="Enabled")
        self.run_num = tk.StringVar(value="1")
        self.selected = []   # [(材料名, hits)]
        self.all_routes = []

        self._build_ui()

    # ---------- UI 构建 ----------
    def _build_ui(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass

        # 顶部标题
        head = ttk.Frame(self, padding=(12, 10))
        head.pack(fill="x")
        ttk.Label(head, text="按材料名称批量添加采集路线到调度器新分组",
                  font=("Microsoft YaHei UI", 14, "bold")).pack(anchor="w")
        ttk.Label(head, text="输入材料名 → 扫描匹配 → 一键生成分组（自动生成、去重、备份）",
                  foreground="#666").pack(anchor="w", pady=(2, 0))

        # 安装路径
        f_path = ttk.LabelFrame(self, text=" 1. BetterGI 安装目录 ", padding=10)
        f_path.pack(fill="x", padx=12, pady=(4, 6))
        ttk.Entry(f_path, textvariable=self.base, font=("Consolas", 10)).pack(side="left", fill="x", expand=True)
        ttk.Button(f_path, text="浏览…", command=self._browse).pack(side="left", padx=6)
        ttk.Button(f_path, text="检查路径", command=self._check_path).pack(side="left")

        # 中间左右分栏
        mid = ttk.Frame(self)
        mid.pack(fill="both", expand=True, padx=12, pady=6)

        left = ttk.LabelFrame(mid, text=" 2. 输入材料名称（每行一个，或用逗号分隔） ", padding=8)
        left.pack(side="left", fill="both", expand=True, padx=(0, 6))
        self.txt_names = tk.Text(left, height=12, wrap="word", font=("Microsoft YaHei UI", 10))
        self.txt_names.pack(fill="both", expand=True)
        self.txt_names.insert("1.0", "清心\n琉璃袋\n史莱姆凝液\n破损的面具\n混沌装置\n刀镡\n星银矿石")
        tip = ttk.Label(left, text="采集物(清心)与怪物掉落物(史莱姆凝液/刀镡/面具)均可；掉落物自动转怪物路线。逗号/分号/换行分隔",
                        foreground="#888", wraplength=380, justify="left")
        tip.pack(anchor="w", pady=(6, 0))

        opt = ttk.LabelFrame(left, text="匹配范围", padding=8)
        opt.pack(fill="x", pady=(8, 0))
        ttk.Label(opt, text="分类：").grid(row=0, column=0, sticky="w")
        categories = ["全部", "地方特产", "矿物", "敌人与魔物", "食材与炼金", "自用", "锄地专区", "其他"]
        ttk.Combobox(opt, textvariable=self.scope, values=categories, state="readonly", width=14).grid(row=0, column=1, sticky="w", padx=4)
        ttk.Button(opt, text="扫描预览", command=self._scan).grid(row=0, column=2, padx=10)

        right = ttk.LabelFrame(mid, text=" 3. 匹配结果预览 ", padding=8)
        right.pack(side="right", fill="both", expand=True, padx=(6, 0))

        cols = ("material", "count", "source")
        self.tree = ttk.Treeview(right, columns=cols, show="headings", height=14)
        self.tree.heading("material", text="材料名称")
        self.tree.heading("count", text="命中")
        self.tree.heading("source", text="匹配来源")
        self.tree.column("material", width=150, anchor="w")
        self.tree.column("count", width=50, anchor="center")
        self.tree.column("source", width=180, anchor="w")
        self.tree.pack(fill="both", expand=True)
        sb = ttk.Scrollbar(right, orient="vertical", command=self.tree.yview)
        sb.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        self.lbl_detail = ttk.Label(right, text="点击左侧条目查看路线明细", foreground="#666", wraplength=380, justify="left")
        self.lbl_detail.pack(fill="x", pady=(6, 0))

        # 底部生成
        f_gen = ttk.LabelFrame(self, text=" 4. 生成新分组 ", padding=10)
        f_gen.pack(fill="x", padx=12, pady=6)
        ttk.Label(f_gen, text="分组名称：").grid(row=0, column=0, sticky="w")
        ttk.Entry(f_gen, textvariable=self.group_name, width=20).grid(row=0, column=1, sticky="w")
        ttk.Label(f_gen, text="调度：").grid(row=0, column=2, sticky="w", padx=(16, 0))
        ttk.Combobox(f_gen, textvariable=self.schedule, values=["Daily", "Weekly", "Monthly", "Once"], state="readonly", width=10).grid(row=0, column=3, sticky="w")
        ttk.Label(f_gen, text="状态：").grid(row=0, column=4, sticky="w", padx=(16, 0))
        ttk.Combobox(f_gen, textvariable=self.status, values=["Enabled", "Disabled"], state="readonly", width=10).grid(row=0, column=5, sticky="w")
        ttk.Label(f_gen, text="次数：").grid(row=0, column=6, sticky="w", padx=(16, 0))
        ttk.Entry(f_gen, textvariable=self.run_num, width=6).grid(row=0, column=7, sticky="w")
        ttk.Button(f_gen, text="生成分组文件", command=self._generate).grid(row=0, column=8, padx=(20, 0))

        # 日志
        f_log = ttk.LabelFrame(self, text="日志", padding=6)
        f_log.pack(fill="both", expand=False, padx=12, pady=(2, 10))
        self.txt_log = tk.Text(f_log, height=7, wrap="word", font=("Consolas", 9), state="disabled")
        self.txt_log.pack(fill="both", expand=True)
        self._log("就绪。请先确认安装目录，输入材料名后点击「扫描预览」。")

    # ---------- 工具方法 ----------
    def _log(self, msg):
        self.txt_log.configure(state="normal")
        self.txt_log.insert("end", datetime.now().strftime("%H:%M:%S") + "  " + msg + "\n")
        self.txt_log.see("end")
        self.txt_log.configure(state="disabled")

    def _browse(self):
        d = filedialog.askdirectory(initialdir=self.base.get(), title="选择 BetterGI 安装目录")
        if d:
            self.base.set(d)

    def _check_path(self):
        ok, msg = validate_base(self.base.get())
        if ok:
            n = len(scan_routes(self.base.get()))
            messagebox.showinfo("路径有效", "目录检查通过，共发现 %d 条采集路线。" % n)
            self._log("路径检查通过：%d 条路线" % n)
        else:
            messagebox.showerror("路径无效", msg)
            self._log("路径检查失败：" + msg)

    def _scan(self):
        base = self.base.get()
        ok, msg = validate_base(base)
        if not ok:
            messagebox.showerror("路径无效", msg)
            return
        names = parse_names(self.txt_names.get("1.0", "end"))
        if not names:
            messagebox.showwarning("未输入材料名", "请至少输入一个材料名称。")
            return

        self._log("开始扫描（范围：%s）…" % self.scope.get())
        self.all_routes = scan_routes(base)
        self.selected = match_routes(self.all_routes, names, self.scope.get())

        for i in self.tree.get_children():
            self.tree.delete(i)
        total = 0
        for name, hits, source in self.selected:
            self.tree.insert("", "end", values=(name, len(hits), source))
            total += len(hits)
        self.lbl_detail.configure(text="共 %d 个材料名，命中 %d 条路线（去重后见日志）" % (len(names), total))
        merged = dedupe_routes(self.selected)
        self._log("扫描完成：%d 个材料名，命中 %d 条，去重后 %d 条。" % (len(names), total, len(merged)))
        conv = [(n, s) for n, h, s in self.selected if h and s.startswith("掉落物")]
        if conv:
            self._log("掉落物已转怪物匹配：" + "；".join("%s→%s" % (n, s.replace("掉落物→怪物：", "")) for n, s in conv))
        zero = [n for n, h, s in self.selected if not h]
        if zero:
            self._log("未命中：%s" % "、".join(zero))

    def _on_select(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        idx = self.tree.index(sel[0])
        if idx >= len(self.selected):
            return
        name, hits, source = self.selected[idx]
        if not hits:
            self.lbl_detail.configure(text="「%s」未匹配到路线" % name)
            return
        preview = "；".join(h["rel"] for h in hits[:4])
        if len(hits) > 4:
            preview += "；… 等共 %d 条" % len(hits)
        self.lbl_detail.configure(text="「%s」(%s)：%s" % (name, source, preview))

    def _generate(self):
        base = self.base.get()
        ok, msg = validate_base(base)
        if not ok:
            messagebox.showerror("路径无效", msg)
            return
        if not self.selected:
            messagebox.showwarning("尚未扫描", "请先点击「扫描预览」。")
            return
        merged = dedupe_routes(self.selected)
        if not merged:
            messagebox.showwarning("无路线", "没有匹配到任何路线，未生成分组。")
            return
        group_name = self.group_name.get().strip() or "新建分组"
        try:
            run_num = int(self.run_num.get().strip() or "1")
        except ValueError:
            messagebox.showerror("输入错误", "执行次数必须是整数。")
            return

        # 应用调度字段
        PROJECT_TEMPLATE["schedule"] = self.schedule.get()
        PROJECT_TEMPLATE["status"] = self.status.get()
        PROJECT_TEMPLATE["runNum"] = run_num

        group = build_group(base, group_name, merged)
        path = safe_filename(group_name)
        full = os.path.join(base, "User", "ScriptGroup", path)
        if os.path.isfile(full):
            ans = messagebox.askyesno("分组已存在",
                "已存在同名分组：%s\n\n选择「是」覆盖并自动备份，选择「否」取消。" % path)
            if not ans:
                return
        try:
            saved, created, backup = write_group(base, group_name, group, overwrite=True)
        except Exception as e:
            messagebox.showerror("写入失败", str(e))
            self._log("写入失败：" + str(e))
            return

        self._log("已生成分组「%s」：%s（%d 条路线）" % (group_name, saved, len(merged)))
        if backup:
            self._log("已备份原文件：" + backup)
        messagebox.showinfo("完成",
            "已生成新分组「%s」，包含 %d 条路线。\n\n文件：%s\n\n"
            "⚠ 请先完全关闭 BetterGI，再重新启动，分组才会出现在调度器中。"
            % (group_name, len(merged), saved))


if __name__ == "__main__":
    App().mainloop()
