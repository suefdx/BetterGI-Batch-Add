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
    按材料名匹配路线。
    规则：归一化后的材料名是任一路径段（含文件名）的子串即命中。
    返回 [(材料名, [route, ...]), ...]，按输入顺序。
    """
    result = []
    for name in names:
        key = norm(name)
        hits = []
        for r in routes:
            if scope != "全部" and r["category"] != scope:
                continue
            if any(key in seg for seg in r["segs"]):
                hits.append(r)
        result.append((name, hits))
    return result


def dedupe_routes(hits_list):
    """合并多个材料名的命中，按 (folderName, name) 去重，保留首次顺序。"""
    seen, out = set(), []
    for _name, hits in hits_list:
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
        self.txt_names.insert("1.0", "清心\n琉璃袋\n钩钩果\n慕风蘑菇\n绝云椒椒\n夜泊石\n星银矿石")
        tip = ttk.Label(left, text="示例：清心 / 钩钩果 / 星银矿石 / 「冷鲜肉」 等；支持中英文逗号、分号、换行分隔",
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

        cols = ("material", "count")
        self.tree = ttk.Treeview(right, columns=cols, show="headings", height=14)
        self.tree.heading("material", text="材料名称")
        self.tree.heading("count", text="命中路线数")
        self.tree.column("material", width=260, anchor="w")
        self.tree.column("count", width=100, anchor="center")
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
        for name, hits in self.selected:
            self.tree.insert("", "end", values=(name, len(hits)))
            total += len(hits)
        self.lbl_detail.configure(text="共 %d 个材料名，命中 %d 条路线（去重后见日志）" % (len(names), total))
        merged = dedupe_routes(self.selected)
        self._log("扫描完成：%d 个材料名，命中 %d 条，去重后 %d 条。" % (len(names), total, len(merged)))
        zero = [n for n, h in self.selected if not h]
        if zero:
            self._log("未命中：%s" % "、".join(zero))

    def _on_select(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        idx = self.tree.index(sel[0])
        if idx >= len(self.selected):
            return
        name, hits = self.selected[idx]
        if not hits:
            self.lbl_detail.configure(text="「%s」未匹配到路线" % name)
            return
        preview = "；".join(h["rel"] for h in hits[:5])
        if len(hits) > 5:
            preview += "；… 等共 %d 条" % len(hits)
        self.lbl_detail.configure(text="「%s」示例：%s" % (name, preview))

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
