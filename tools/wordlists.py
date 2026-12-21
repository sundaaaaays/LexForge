"""
考试词表加载器：把「词汇表」文件夹里的 CSV / XLS 转成构建期可用的三张表。

产出：
  levels[word]      -> set[str]   该词真实所属的考试等级（多标签）
  defs[word]        -> list[str]  按来源质量排序的中文释义（用于补缺词条）
  core_score[word]  -> int        跨表出现加权分，用于「核心」判定

设计要点：
  1. 等级只来自「完整/大纲词表」(weight=3)；核心版、高频版、轻量版是它的子集，
     只贡献权重，不产生新等级，避免把「托福轻量 572 词」误标成另一种等级。
  2. 同一个词出现在多个考试词表里，就该有多个标签——这是「准确」的含义，
     不是挑一个最高等级盖上去。
  3. XLS 是 BIFF8（OLE2），需要 xlrd；缺失时跳过并在报告里提示。
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

# 等级码 -> 中文显示名（Kotlin 侧需保持一致）
LEVEL_LABELS = {
    "JHS": "初中",
    "SHS": "高中",
    "CET4": "四级",
    "CET6": "六级",
    "TEM4": "专四",
    "TEM8": "专八",
    "KY": "考研",
    "TOEFL": "托福",
    "IELTS": "雅思",
}

# 词组专用标签（不参与单词等级，但会显示在短语词条上）
PHRASE_LEVEL = "EXAM_PHRASE"
PHRASE_LABEL = "考纲词组"

# 文件名 -> (等级, 权重)  权重 3=完整大纲  2=核心/高频  1=轻量
SOURCES = {
    "CET-4.xls":                 ("CET4", 3),
    "CET-4必背2000.csv":          ("CET4", 2),
    "四级核心词汇.csv":            ("CET4", 2),
    "CET-6.xls":                 ("CET6", 3),
    "CET-6高频词汇+短语.csv":      ("CET6", 2),
    "六级核心词汇.csv":            ("CET6", 2),
    "四六级核心词组.csv":          (PHRASE_LEVEL, 3),
    "初中词汇.csv":               ("JHS", 3),
    "高中英语.csv":               ("SHS", 3),
    "专四.csv":                   ("TEM4", 3),
    "专四核心轻量版.csv":          ("TEM4", 1),
    "专八.csv":                   ("TEM8", 3),
    "考研词汇.csv":                ("KY", 3),
    "硕士研究生英语词汇.csv":      ("KY", 3),
    "考研核心词汇.csv":            ("KY", 2),
    "托福核心.csv":                ("TOEFL", 3),
    "托福高频核心.csv":            ("TOEFL", 2),
    "托福轻量.csv":                ("TOEFL", 1),
    "雅思加强版.csv":              ("IELTS", 3),
    "雅思高频核心.csv":            ("IELTS", 2),
}

WORD_RE = re.compile(r"[a-z][a-z'\- .]*")
MAX_PHRASE_LEN = 42


def clean_word(raw: str) -> str:
    """与 build_dict.py 的词条正则保持一致"""
    w = (raw or "").strip().lower().replace("\u00a0", " ")
    w = re.sub(r"\s+", " ", w)
    if not w or len(w) > MAX_PHRASE_LEN:
        return ""
    if " " in w and len(w.split()) > 4:
        return ""
    if not WORD_RE.fullmatch(w):
        return ""
    return w


def _read_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.reader(f):
            if len(row) >= 2 and row[0].strip():
                yield clean_word(row[0]), (row[1] or "").strip()


def _read_xls(path: Path):
    try:
        import xlrd
    except ImportError:
        return
    wb = xlrd.open_workbook(str(path))
    for sh in wb.sheets():
        for i in range(sh.nrows):
            vals = sh.row_values(i)
            if len(vals) < 4:
                continue
            # 表头行：序号/单词/音标/释义
            if str(vals[0]).strip() in ("序号", "序 号"):
                continue
            w = clean_word(str(vals[1]))
            if w:
                yield w, (str(vals[3]) or "").strip(), (str(vals[2]) or "").strip("/[] ")


class WordLists:
    def __init__(self):
        self.levels: dict[str, set[str]] = {}
        self.defs: dict[str, list[tuple[int, str]]] = {}
        self.ipa: dict[str, str] = {}
        self.core_score: dict[str, int] = {}
        self.counts: dict[str, int] = {}
        self.missing_files: list[str] = []

    def load(self, folder: Path):
        for name, (level, weight) in SOURCES.items():
            p = folder / name
            if not p.exists():
                self.missing_files.append(name)
                continue
            rows = _read_xls(p) if p.suffix == ".xls" else _read_csv(p)
            n = 0
            for item in rows:
                w, definition = item[0], item[1]
                if not w:
                    continue
                n += 1
                # 完整大纲(3) 与核心/高频(2) 都代表「该考试的备考范围」，可标等级；
                # 轻量版(1) 是抽样子集，只贡献核心度权重，不作为等级依据。
                if weight >= 2:
                    self.levels.setdefault(w, set()).add(level)
                self.defs.setdefault(w, []).append((weight, definition))
                self.core_score[w] = self.core_score.get(w, 0) + weight
                if len(item) > 2 and item[2]:
                    self.ipa.setdefault(w, item[2])
            self.counts[name] = n

        for w, lst in self.defs.items():
            lst.sort(key=lambda x: -x[0])
        return self

    @property
    def words(self) -> set[str]:
        return {w for w in self.levels if " " not in w}

    @property
    def phrases(self) -> set[str]:
        return {w for w in self.levels if " " in w}

    def best_defs(self, w: str, max_n: int = 3) -> list[str]:
        """取质量最高的若干份不同释义，用来给补缺词条造义项"""
        out: list[str] = []
        for _weight, text in self.defs.get(w, []):
            if not text:
                continue
            text = text.replace("\\r", "").replace("\\n", "\n").strip()
            if text and all(text != x for x in out):
                out.append(text)
            if len(out) >= max_n:
                break
        return out

    def report(self) -> str:
        lines = [f"考试词表: {len(self.counts)} 份, 去重词/短语 {len(self.defs)} 条"]
        dist: dict[str, int] = {}
        for s in self.levels.values():
            for lv in s:
                dist[lv] = dist.get(lv, 0) + 1
        lines.append("等级分布: " + ", ".join(
            f"{LEVEL_LABELS.get(k, k)}={v}" for k, v in sorted(dist.items(), key=lambda x: -x[1])
        ))
        if self.missing_files:
            lines.append("缺失文件: " + ", ".join(self.missing_files))
        return "\n".join(lines)


def level_codes_for(levels: set[str]) -> list[str]:
    """按难度顺序输出，UI 上先显示低阶再显示高阶"""
    order = ["JHS", "SHS", "CET4", "CET6", "TEM4", "TEM8", "KY", "TOEFL", "IELTS", PHRASE_LEVEL]
    return [x for x in order if x in levels]
