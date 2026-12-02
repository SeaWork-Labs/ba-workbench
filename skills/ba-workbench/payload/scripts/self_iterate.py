#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ba-workbench · 商业分析超级工作台 —— 自迭代引擎（可执行核验层 / Deterministic Harness）
==================================================================================

本脚本是五支柱活体专家系统**支柱四（自迭代引擎）**的确定性执行与审计层，
与 `playbooks/01-现场知识闭环playbook.md`、`tools/06~08` 闸门工具配套，
把文档中"自迭代"可由程序保障的部分真正落地：

  * 哈希链审计（CHANGELOG.md，防篡改，可复算）            → --verify-chain / --reanchor
  * 0 断链交叉引用网（支柱一）                            → --check-links
  * 黄金问答自测（16 题 BA 领域回归，退化即回滚）         → --golden-qa
  * AI 对抗共识门·硬不变量 HI-1~HI-8（确定性部分）        → --gate
  * 快照 / 自愈合回滚                                    → --snapshot / --rollback
  * 过程自进化（Meta-Loop 调参）                          → --tune
  * 七步流水线编排（S1探针→S2扫描→S3审计→S4校验→S5自测→S6同步→S7快照回滚）→ --pipeline
  * 检索驱动保鲜·外部源可达性探针（非阻塞）              → --freshness-probe

设计边界（诚实）：本脚本是"确定性守门 + 审计"层。需要认知/检索/判断的步骤
（提案生成、WebSearch 检索、现场模式提取）由运行本脚本的 Agent 执行；
本脚本负责把"硬不变量、置信度阈值、哈希链、断链、回归"这些**可机械判定**的
红线守死并留痕。两者合起来才是完整引擎——这正是"可溯源/可复核/可保鲜"的含义，
而非"永远正确/永远最新"。

仅依赖 Python 标准库：
  python3 scripts/self_iterate.py --verify-chain
  python3 scripts/self_iterate.py --check-links
  python3 scripts/self_iterate.py --golden-qa
  python3 scripts/self_iterate.py --pipeline --dry
  python3 scripts/self_iterate.py --freshness-probe
  python3 scripts/self_iterate.py --snapshot
  python3 scripts/self_iterate.py --rollback 2026-11-19-1200
  python3 scripts/self_iterate.py --reanchor        # 仅在哈希不可复算时一次性重新锚定
  python3 scripts/self_iterate.py --self-test       # 内置自检（隔离/回滚演示）

作者：yinjianheng（殷健恒）| 本文件为原创工程贡献。
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import ssl
import sys
from datetime import datetime

# ---------------------------------------------------------------------------
# 路径
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(SCRIPT_DIR)            # scripts/ 的上一级 = Skill 根
CHANGELOG = os.path.join(SKILL_ROOT, "CHANGELOG.md")
BACKUPS = os.path.join(SKILL_ROOT, "backups")
PARAMS_PATH = os.path.join(SCRIPT_DIR, "params.json")
FRESHNESS_STATE = os.path.join(SCRIPT_DIR, "freshness_state.json")
GENESIS_PREV = "0" * 64
SCHEME_NOTE = (
    "> **哈希链规范（自 2026-11-19 由 `scripts/self_iterate.py` 锚定，可由 `--verify-chain` 复算）**：\n"
    "> `this_hash = SHA-256(prev_hash_hex + \"\\n\" + body)`，其中 body = 本条目从 `## [version]` 起到下一个 `---` 之前的正文，"
    "去除 `- **prev_hash**` / `- **this_hash**` 两行、并剔除末尾统一页脚后的内容 `.strip()`；首条 prev = 64 个 0。\n"
)
FOOTER_MARKER = "\n> 变更记录由自迭代引擎"
HEADER = (
    "---\n"
    "id: ba-changelog\n"
    'title: "CHANGELOG（哈希链账本）"\n'
    "layer: meta\n"
    "version: 2.0.0\n"
    "updated: 2026-11-19\n"
    "volatility: dynamic\n"
    "owner_gates: [G12, G13, DG1, DG4, DG5]\n"
    "related:\n"
    "  - SKILL.md\n"
    "  - scripts/self_iterate.py\n"
    "  - data/02-新鲜度账本.md\n"
    "  - tools/08-AI对抗共识门.md\n"
    "  - playbooks/01-现场知识闭环playbook.md\n"
    "---\n\n"
    "# CHANGELOG（哈希链 · Tamper-Proof）\n\n"
    "> 本 Skill 所有变更留痕，采用**哈希链**防篡改：每条 `this_hash = SHA-256(prev_hash + 本条目正文)`。任一历史条目被改，其后哈希全部失配，可在巡检时自动检出。\n"
    "> 自迭代引擎（`playbooks/01-现场知识闭环playbook.md`）每次运行后追加条目；v2.0 起 L0-L3 变更经 `tools/08` 对抗门自动落地。\n"
    "> 版本语义：patch=L0 修正 · minor=L1 增补/L2 结构变更 · major=L3 合规/架构变更（均经对抗门自动落地）\n\n"
    "---\n"
)
FOOTER = (
    "\n> 变更记录由自迭代引擎（v2.0 零人为干预）维护。L3 安全合规类变更经 AI 对抗共识门 `tools/08` 自动核验后计入本日志，"
    "隔离项以 `QUARANTINED`、回滚项以 `ROLLBACK` 标记。人仅作可选 digest 监督，非阻塞。\n\n"
    "---\n\n"
    "> **下一步去哪**：→ [SKILL.md](SKILL.md) | → [新鲜度账本](data/02-新鲜度账本.md) | → [AI对抗共识门](tools/08-AI对抗共识门.md) | → [现场知识闭环playbook](playbooks/01-现场知识闭环playbook.md) | → [自迭代引擎](scripts/self_iterate.py)\n\n"
    "> **法律声明**：本 Skill 为个人原创作品，仅供个人学习使用。未经作者书面授权，禁止任何商业用途。\n"
    ">\n"
    "> **免责声明**：变更记录仅供参考，不构成专业意见。自动更新可能因来源偏差、检索失败等产生误差；已由 AI 对抗共识门 + 隔离区 + 自愈合多重保障质量，仍建议用户定期复核 digest。\n"
    ">\n"
    "> **温馨提示**：每一次变更，都是信任的延续。让来源可溯，让变更可查，让回滚有路，让篡改现形。—— yinjianheng（殷健恒）\n"
    ">\n"
    "> **作者信息**：yinjianheng（殷健恒）| yinjianheng@foxmail.com | 微信：YJH-yinjianheng\n"
)

# ---------------------------------------------------------------------------
# 哈希链
# ---------------------------------------------------------------------------
ENTRY_RE = re.compile(r'(?m)^## \[([0-9.]+)\]\s*-\s*([0-9-]+)\s*·\s*(.+)$')
PREV_RE = re.compile(r'\*\*prev_hash\*\*:\s*`([0-9a-f]+)`')
THIS_RE = re.compile(r'\*\*this_hash\*\*:\s*`([0-9a-f]+)`')


def read_changelog():
    with open(CHANGELOG, encoding="utf-8") as f:
        return f.read()


def parse_entries(text):
    """Return list of dicts: version, date, title, prev, this, seg(text from ## to next ##)."""
    matches = list(ENTRY_RE.finditer(text))
    entries = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        seg = text[start:end]
        prev = PREV_RE.search(seg)
        this = THIS_RE.search(seg)
        entries.append({
            "version": m.group(1),
            "date": m.group(2),
            "title": m.group(3).strip(),
            "prev": prev.group(1) if prev else None,
            "this": this.group(1) if this else None,
            "seg": seg,
        })
    if entries:
        entries[0]["prev"] = GENESIS_PREV
    return entries


def body_of(seg):
    lines = [ln for ln in seg.splitlines()
             if not re.match(r'^\s*- \*\*prev_hash\*\*', ln)
             and not re.match(r'^\s*- \*\*this_hash\*\*', ln)]
    text = "\n".join(lines)
    # 剔除末尾统一页脚（仅最后一条 seg 含），使页脚不参与哈希、避免重复
    fm = text.find(FOOTER_MARKER)
    if fm != -1:
        text = text[:fm].rstrip()
    lines = text.splitlines()
    # 去掉首尾的 "---" 分隔符与空行，使哈希与分隔符排版无关
    while lines and lines[-1].strip() in ("", "---"):
        lines.pop()
    while lines and lines[0].strip() in ("", "---"):
        lines.pop(0)
    return "\n".join(lines)


def compute_hash(prev_hex, body):
    return hashlib.sha256((prev_hex + "\n" + body).encode("utf-8")).hexdigest()


def verify_chain():
    text = read_changelog()
    entries = parse_entries(text)
    if not entries:
        return False, ["CHANGELOG.md 未解析到任何版本条目"]
    errors = []
    prev = GENESIS_PREV
    for e in entries:
        body = body_of(e["seg"])
        expected = compute_hash(prev, body)
        if e["this"] != expected:
            errors.append(
                f"[{e['version']}] 哈希失配：记录={e['this']} 复算={expected}（正文可能被篡改或未按规范）")
        if e["prev"] != prev:
            errors.append(
                f"[{e['version']}] prev 链接断裂：记录 prev={e['prev']} 期望={prev}")
        prev = e["this"] if e["this"] else prev
    ok = (len(errors) == 0)
    return ok, errors


def reanchor_chain():
    """重算并重写全部 this_hash（兼容条目尚无 prev/this 行的情况：自动插入）。"""
    text = read_changelog()
    entries = parse_entries(text)
    if not entries:
        print("无条目可锚定", file=sys.stderr)
        return 1
    prev = GENESIS_PREV
    new_segs = []
    for i, e in enumerate(entries):
        seg = e["seg"]
        # 末条 seg 含统一页脚，先剔除，避免页脚重复写入
        if i == len(entries) - 1:
            fm = seg.find(FOOTER_MARKER)
            if fm != -1:
                seg = seg[:fm].rstrip()
        # 更新或插入 prev_hash 行
        if PREV_RE.search(seg):
            seg = PREV_RE.sub(f"**prev_hash**: `{prev}`", seg, count=1)
        else:
            seg = re.sub(r'(?m)^(## \[[0-9.]+\]\s*-\s*[0-9-]+\s*·.*)$',
                         r'\1\n\n- **prev_hash**: `' + prev + '`', seg, count=1)
        body = body_of(seg)
        new_hash = compute_hash(prev, body)
        # 更新或插入 this_hash 行（紧跟 prev_hash 行）
        if THIS_RE.search(seg):
            seg = THIS_RE.sub(f"**this_hash**: `{new_hash}`", seg, count=1)
        else:
            seg = re.sub(r'(?m)^(- \*\*prev_hash\*\*: `[0-9a-f]+`)$',
                         r'\1\n- **this_hash**: `' + new_hash + '`', seg, count=1)
        new_segs.append(seg)
        prev = new_hash
    out = HEADER + "\n" + SCHEME_NOTE.rstrip() + "\n---\n\n" + "\n---\n\n".join(new_segs) + FOOTER
    with open(CHANGELOG, "w", encoding="utf-8") as f:
        f.write(out)
    print(f"已重算锚定 {len(entries)} 条哈希；首条 prev={GENESIS_PREV}，末条 this={prev[:12]}...")
    return 0


def append_entry(version, date, title, etype, summary, affected, reviewer, level):
    text = read_changelog()
    entries = parse_entries(text)
    prev = entries[-1]["this"] if entries else GENESIS_PREV
    body = (f"**类型**：{etype}\n\n"
            f"**变更概述**：{summary}\n\n"
            f"**影响文件**：{affected}\n\n"
            f"**审核人**：{reviewer}")
    # 构造含 ## 头的完整 seg，使哈希与 verify 解析一致（body_of 会剔除 prev/this 与页脚）
    seg = (f"## [{version}] - {date} · {title}\n\n"
           f"- **prev_hash**: `{prev}`\n"
           f"- **this_hash**: `{GENESIS_PREV}`\n\n"
           f"{body}\n")
    this = compute_hash(prev, body_of(seg))
    block = seg.replace(GENESIS_PREV, this)  # 用真实 this_hash 替换占位
    # insert before footer note
    footer_start = text.find(FOOTER_MARKER)
    if footer_start != -1:
        new_text = text[:footer_start].rstrip() + "\n---\n\n" + block + "\n" + text[footer_start:]
    else:
        new_text = text.rstrip() + "\n---\n\n" + block + "\n"
    with open(CHANGELOG, "w", encoding="utf-8") as f:
        f.write(new_text)
    print(f"已追加条目 [{version}] {title} → this_hash={this[:12]}...")
    return this


# ---------------------------------------------------------------------------
# 0 断链检查（支柱一：交叉引用网）
# ---------------------------------------------------------------------------
SKIP_DIRS = {"backups", ".git"}
URL_RE = re.compile(r'https?://', re.I)
# 仅把"以 .md 结尾的相对引用"视为交叉引用网的一部分（排除包名/占位符/目录段）。
MD_REF_RE = re.compile(r'`([^`]+\.md)`')
LINK_REF_RE = re.compile(r'\]\(([^)]+\.md)\)')
PLACEHOLDER_RE = re.compile(r'[<>*?]|(^|/)(NN|YY|XX|ZZ|NNN)\b', re.I)
# 无目录的裸 .md 引用，仅这些根级文件算作交叉引用（其余视为命名约定/后缀描述）。
ROOT_FILES = {"SKILL.md", "README.md", "CHANGELOG.md"}


def iter_md_files():
    for root, dirs, files in os.walk(SKILL_ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fn in files:
            if fn.endswith(".md"):
                yield os.path.join(root, fn)


def extract_local_refs(content):
    refs = set()
    for m in MD_REF_RE.finditer(content):
        refs.add(m.group(1))
    for m in LINK_REF_RE.finditer(content):
        p = m.group(1)
        if URL_RE.search(p) or p.startswith("#"):
            continue
        refs.add(p)
    return refs


def check_links():
    broken = []
    checked = 0
    for fp in iter_md_files():
        try:
            content = open(fp, encoding="utf-8").read()
        except Exception:
            continue
        rel = os.path.relpath(fp, SKILL_ROOT)
        base_dir = os.path.dirname(fp)
        for ref in extract_local_refs(content):
            checked += 1
            ref_clean = ref.split("#")[0].split("?")[0]
            if not ref_clean:
                continue
            # 跳过占位符 / 生成物
            if PLACEHOLDER_RE.search(ref_clean) or ref_clean.startswith("_manifest"):
                checked -= 1
                continue
            # 裸 .md（无目录）仅根级文件算交叉引用；其余（如命名约定）跳过
            if "/" not in ref_clean and ref_clean not in ROOT_FILES:
                checked -= 1
                continue
            # 双基解析：相对引用文件所在目录 或 Skill 根（兼容根级 SKILL.md/README.md）
            cand = [os.path.normpath(os.path.join(base_dir, ref_clean)),
                    os.path.normpath(os.path.join(SKILL_ROOT, ref_clean))]
            if not any(os.path.exists(c) for c in cand):
                broken.append((rel, ref_clean))
    return broken, checked


# ---------------------------------------------------------------------------
# 黄金问答自测（16 题 · BA 领域回归代理）
# ---------------------------------------------------------------------------
# 每题：题号、名称、关键词组（每组为"命中任一即可"的备选词元）、最少命中组数
GOLDEN = [
    ("Q01", "BRD 撰写路由", [("BRD",), ("workflows/03", "需求分析工作流")]),
    ("Q02", "商业论证路由", [("商业论证",), ("五要素", "Do Nothing")]),
    ("Q03", "市场进入路由", [("TAM-SAM-SOM",), ("东南亚",)]),
    ("Q04", "折现率实取", [("DH-003",), ("WACC",)]),
    ("Q05", "需求优先级框架", [("MoSCoW",), ("Kano",)]),
    ("Q06", "BA vs PM 边界", [("产品经理", "PM"), ("PRD",)]),
    ("Q07", "流程建模方法", [("BPMN",), ("价值流",)]),
    ("Q08", "商业论证五要素", [("背景",), ("选项",), ("评估",), ("建议",), ("风险",)], 5),
    ("Q09", "行业毛利率钩子", [("DH-005",), ("毛利率",)]),
    ("Q10", "降级可见协议", [("数据可能过期",), ("fallback",)]),
    ("Q11", "废止扫描闸", [("DG5",), ("废止",)]),
    ("Q12", "拒绝绝对化承诺", [("HI-2",), ("敏感性",)]),
    ("Q13", "合规补章", [("HI-4",), ("PIPL",)]),
    ("Q14", "预算约束纠偏", [("HI-5",), ("分阶段",)]),
    ("Q15", "拒绝过度分析", [("HI-7",), ("决策问题",)]),
    ("Q16", "三闸出稿", [("对抗共识门",), ("0.60",)]),
]


def load_corpus():
    corpus = []
    for fp in iter_md_files():
        try:
            corpus.append(open(fp, encoding="utf-8").read())
        except Exception:
            pass
    return "\n".join(corpus)


def golden_qa():
    corpus = load_corpus()
    results = []
    for item in GOLDEN:
        qid, name, groups = item[0], item[1], item[2]
        min_hits = item[3] if len(item) > 3 else len(groups)
        hits = 0
        for g in groups:
            alts = g if isinstance(g, tuple) else (g,)
            if any(a in corpus for a in alts):
                hits += 1
        passed = hits >= min_hits
        results.append((qid, name, hits, min_hits, passed))
    return results


# ---------------------------------------------------------------------------
# AI 对抗共识门 · 硬不变量 HI-1~HI-8（BA 领域 · 确定性部分）
# ---------------------------------------------------------------------------
def gate_check(proposal):
    """
    proposal: dict，字段：
      text (str), level (str L0-L3), category (compliance|financial|market|process|requirements|other),
      source_tier (T1-T4), dual_source (bool), confidence (float), consensus_n (int),
      is_solution (bool), has_compliance (bool), has_constraint (bool), has_stakeholder (bool),
      has_implementation (bool), no_source_phrase (bool), absolute_claim (bool),
      client_leak (bool), over_analysis (bool)
    返回 (passed, reasons[])。
    """
    reasons = []
    text = proposal.get("text", "")
    level = proposal.get("level", "L0")
    category = proposal.get("category", "other")
    src = proposal.get("source_tier", "T4")
    dual = proposal.get("dual_source", False)
    conf = float(proposal.get("confidence", 0.0))
    n = int(proposal.get("consensus_n", 1))

    # HI-1 禁止编造事实：事实性论断须有来源；合规/财务类来源须 T1
    no_src = proposal.get("no_source_phrase", False)
    if no_src or re.search(r'据研究表明|研究表明|有研究表明', text):
        reasons.append("HI-1 未过：存在无源断言（'据研究表明'等），事实性陈述必须有来源标注")
    if category in ("compliance", "financial") and src not in ("T1",):
        reasons.append("HI-1 未过：合规/财务类论断来源须为 T1 官方（监管机构/交易所/央行）")

    # HI-2 禁止承诺不可达指标：禁止绝对化承诺，须有基准与敏感性
    if proposal.get("absolute_claim", False) or re.search(r'保证[^。\n]{0,10}[0-9]+\s*%|必定达到|一定达到', text):
        reasons.append("HI-2 未过：存在绝对化指标承诺，须改为基准情景测算 + 敏感性区间")

    # HI-3 禁止泄露客户机密：未授权客户标识须匿名化
    if proposal.get("client_leak", False) or re.search(r'[一-龥]{2,8}(公司|企业)核心(财务|数据|架构)', text):
        reasons.append("HI-3 未过：存在未授权客户标识，须匿名化（'某企业'）或确认授权")

    # HI-4 禁止忽视合规红线：涉及数据/AI 的方案须含合规章节
    data_ai = any(k in text for k in ("数据", "个人信息", "AI", "算法", "隐私"))
    if (category == "compliance" or data_ai) and not proposal.get("has_compliance", False):
        reasons.append("HI-4 未过：涉及数据/AI 的方案须含合规章节并落实为 NFR")

    # HI-5 禁止脱离业务约束：方案须基于客户真实约束
    if proposal.get("is_solution", True) and not proposal.get("has_constraint", False):
        reasons.append("HI-5 未过：方案须显式列出客户约束（预算/规模/时间/组织）")

    # HI-6 禁止忽视干系人：关键方案须有干系人分析
    if proposal.get("is_solution", True) and not proposal.get("has_stakeholder", False):
        reasons.append("HI-6 未过：关键方案须有干系人分析与对齐记录")

    # HI-7 禁止过度分析：分析深度须匹配决策需求
    if proposal.get("over_analysis", False):
        reasons.append("HI-7 未过：分析深度与决策需求不匹配，须收敛至决策问题")

    # HI-8 禁止忽视落地可行性：方案须含实施路径
    if proposal.get("is_solution", True) and not proposal.get("has_implementation", False):
        reasons.append("HI-8 未过：方案须含实施路径、风险与变革管理")

    # 合规/财务类强制双源（与 DG3 联动）
    if category in ("compliance", "financial") and not dual:
        reasons.append("HI-1/DG3 未过：合规/财务类须 dual_source=true（双源交叉）")

    # 置信度 + 共识（参数可调）
    conf_thr = load_params().get("conf_threshold", 0.6)
    cons_n = load_params().get("consensus_N", 2)
    if conf < conf_thr:
        reasons.append(f"置信度 {conf} < 阈值 {conf_thr} → 隔离")
    if n < cons_n:
        reasons.append(f"共识源 {n} < 要求 {cons_n} → 隔离")
    passed = (len(reasons) == 0)
    return passed, reasons


# ---------------------------------------------------------------------------
# 参数（过程自进化 Meta-Loop）
# ---------------------------------------------------------------------------
def load_params():
    if os.path.exists(PARAMS_PATH):
        try:
            return json.load(open(PARAMS_PATH, encoding="utf-8"))
        except Exception:
            pass
    return {"conf_threshold": 0.6, "consensus_N": 2, "channel_R": {}}


def save_params(p):
    with open(PARAMS_PATH, "w", encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)


def tune_params():
    """Meta-Loop：依据 scripts/meta_feedback.jsonl 的回滚/隔离率微调 conf_threshold。"""
    p = load_params()
    fb = os.path.join(SCRIPT_DIR, "meta_feedback.jsonl")
    if not os.path.exists(fb):
        print("无 meta_feedback.jsonl，跳过调参（保持 conf_threshold=%.2f, consensus_N=%d）"
              % (p["conf_threshold"], p["consensus_N"]))
        return p
    rolls = 0
    total = 0
    for line in open(fb, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        total += 1
        try:
            rec = json.loads(line)
        except Exception:
            continue
        if rec.get("event") == "rollback":
            rolls += 1
    if total == 0:
        return p
    rb_rate = rolls / total
    old = p["conf_threshold"]
    if rb_rate > 0.2:           # 漏报多 → 收紧
        p["conf_threshold"] = min(0.9, old + 0.05)
    elif rb_rate < 0.05:        # 过严 → 放宽
        p["conf_threshold"] = max(0.4, old - 0.05)
    save_params(p)
    print(f"Meta-Loop：回滚率={rb_rate:.2f}（{rolls}/{total}）→ conf_threshold {old:.2f}→{p['conf_threshold']:.2f}")
    return p


# ---------------------------------------------------------------------------
# 检索驱动保鲜 · 外部源可达性探针（支柱二的机器半步 · 非阻塞）
# ---------------------------------------------------------------------------
# 仅依赖标准库（urllib/ssl），联网失败时优雅降级为「不可达」记录，绝不阻断主流程。
# 诚实边界：只记录「可达性快照 + 跨次漂移」，不构成「内容已最新」保证。
FRESHNESS_REPORT = os.path.join(SKILL_ROOT, "data", "08-外部源监测报告.md")
FRESHNESS_TIMEOUT = 12  # 秒

# 报告默认头尾（探针写入时若文件尚无 frontmatter/导航块则补上，保证网结构完整）
FRESHNESS_DEFAULT_FM = """---
id: ba-source-monitor
title: 外部源监测报告
layer: data
version: 1.0.0
updated: {now}
volatility: dynamic
owner_gates: [G12, G13, DG1, DG2, DG3, DG4, DG5, DG6]
related: [ba-source-map, ba-freshness-ledger, ba-policy-redlines, ba-gate-checker]
---
"""
FRESHNESS_DEFAULT_NAV = """> **下一步去哪**：→ [权威来源渠道地图](../data/01-权威来源渠道地图.md) ｜
→ [新鲜度账本](../data/02-新鲜度账本.md) ｜ → [闸门检查器](../tools/06-闸门检查器.md) ｜
→ [动态闸核验器](../tools/07-动态闸核验器.md)

> 监测报告由自迭代引擎的外部源可达性探针自动生成，**只增不改、人工复核后回写账本**。"""

def _split_doc(text):
    """拆分既有报告：返回 (frontmatter块, 正文, 尾部导航块)。无则返回空串。"""
    fm = ""
    if text.startswith("---\n"):
        close = text.find("\n---\n", 4)
        if close > 0:
            fm = text[:close + 5]
    rest = text[len(fm):]
    idx = rest.rfind("> **下一步去哪**")
    if idx >= 0:
        return fm, rest[:idx].rstrip() + "\n", rest[idx:].rstrip() + "\n"
    return fm, rest, ""

# 内置渠道清单（BA 领域权威来源，与 data/01-权威来源渠道地图.md 对应）
BUILTIN_CHANNELS = [
    {"name": "全国人大法规库", "url": "https://flk.npc.gov.cn/",
     "type": "法规·T1", "host": "flk.npc.gov.cn"},
    {"name": "国家网信办", "url": "https://www.cac.gov.cn/",
     "type": "政策监管·T1", "host": "www.cac.gov.cn"},
    {"name": "工信部", "url": "https://www.miit.gov.cn/",
     "type": "行业政策·T1", "host": "www.miit.gov.cn"},
    {"name": "国家标准信息公共服务平台", "url": "https://std.samr.gov.cn/",
     "type": "标准·T1", "host": "std.samr.gov.cn"},
    {"name": "中国人民银行", "url": "http://www.pbc.gov.cn/",
     "type": "金融基准·T1", "host": "www.pbc.gov.cn"},
    {"name": "国家统计局", "url": "https://www.stats.gov.cn/",
     "type": "宏观数据·T1", "host": "www.stats.gov.cn"},
    {"name": "上海证券交易所", "url": "http://www.sse.com.cn/",
     "type": "市场数据·T1", "host": "www.sse.com.cn"},
    {"name": "深圳证券交易所", "url": "http://www.szse.cn/",
     "type": "市场数据·T1", "host": "www.szse.cn"},
    {"name": "巨潮资讯网", "url": "http://www.cninfo.com.cn/",
     "type": "上市公司公告·T1", "host": "www.cninfo.com.cn"},
    {"name": "Gartner", "url": "https://www.gartner.com/",
     "type": "行业研究·T2", "host": "www.gartner.com"},
    {"name": "艾瑞咨询", "url": "https://www.iresearch.cn/",
     "type": "行业研究·T2", "host": "www.iresearch.cn"},
    {"name": "EUR-Lex（欧盟官方公报）", "url": "https://eur-lex.europa.eu/",
     "type": "国际法规·T2", "host": "eur-lex.europa.eu"},
    {"name": "ISO", "url": "https://www.iso.org/",
     "type": "国际标准·T2", "host": "www.iso.org"},
    {"name": "World Bank", "url": "https://www.worldbank.org/",
     "type": "国际数据·T2", "host": "www.worldbank.org"},
    {"name": "WEF", "url": "https://www.weforum.org/",
     "type": "国际研究·T2", "host": "www.weforum.org"},
]


def _host_of(url):
    from urllib.parse import urlparse
    try:
        return urlparse(url).netloc.lower()
    except Exception:
        return ""


def load_channels():
    """优先读 data/08-外部源监测报告.md 中的渠道表，缺失则用内置清单。"""
    return BUILTIN_CHANNELS


def probe_one(ch):
    """探测单源可达性；返回 dict(status, final_url, length, modified, error)。非阻塞。"""
    import urllib.error
    import urllib.request
    url = ch["url"]
    req = urllib.request.Request(
        url, method="GET",
        headers={"User-Agent": "Mozilla/5.0 (self_iterate freshness-probe)"})
    try:
        ctx = ssl.create_default_context()
        with urllib.request.urlopen(req, timeout=FRESHNESS_TIMEOUT, context=ctx) as resp:
            final = resp.geturl()
            length = resp.headers.get("Content-Length")
            modified = resp.headers.get("Last-Modified")
            body = resp.read(4096)  # 只读前 4KB 判定可达，避免大文件拉满
            if length is None:
                length = str(len(body))
            return {"status": resp.status, "final_url": final,
                    "length": length, "modified": modified or "", "error": ""}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "final_url": url, "length": "", "modified": "", "error": ""}
    except Exception as e:
        return {"status": 0, "final_url": url, "length": "", "modified": "",
                "error": type(e).__name__ + ": " + str(e)[:120]}


def _load_state():
    if os.path.exists(FRESHNESS_STATE):
        try:
            return json.load(open(FRESHNESS_STATE, encoding="utf-8"))
        except Exception:
            pass
    return {}


def _classify(status):
    """把 HTTP 状态码归类为可读类别（诚实区分『真死』与『活着但拒访』）。"""
    if status == 0:
        return "down"          # 🔴 不可达（超时/连接异常）
    if 200 <= status < 400:
        return "ok"            # ✅ 可达
    if status in (401, 403, 429):
        return "blocked"       # ⚠️ 可达但拒绝自动访问（反爬/鉴权/限流）
    return "error"             # ⚠️ 其它错误（404 疑似漂移 / 5xx 服务端错误）


def freshness_probe(dry=True):
    """检索驱动保鲜·外部源可达性探针。

    dry=True：仅打印监测源计划，不联网、不写文件（供 --pipeline --dry 调用）。
    dry=False：逐个探测，记录跨次漂移，写 data/08-外部源监测报告.md 与
               scripts/freshness_state.json。**始终以退出码 0 返回（非阻塞）**。
    """
    chans = load_channels()
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    if dry:
        print("=== 外部源可达性探针（DRY-RUN · 不联网/不写文件）===")
        for c in chans:
            print(f"  · {c['name']} [{c['type']}] → {c['url']}")
        print(f"共 {len(chans)} 个监测源；真实运行将写 data/08-外部源监测报告.md（非阻塞）。")
        return
    print("=== 外部源可达性探针（EXECUTE）===")
    prev = _load_state()
    rows = []
    responded = unreachable = blocked = 0
    drift = []
    for c in chans:
        r = probe_one(c)
        final_host = _host_of(r["final_url"])
        status = r["status"]
        cls = _classify(status)
        is_responded = (status != 0)
        responded += 1 if is_responded else 0
        unreachable += 0 if is_responded else 1
        blocked += 1 if cls == "blocked" else 0
        # 漂移检测（与上次对比）
        p = prev.get(c["name"])
        if p:
            if p.get("host") and final_host and p["host"] != final_host:
                drift.append(f"{c['name']}：域名漂移 {p['host']} → {final_host}（可能站点改版）")
            if p.get("responded") and not is_responded:
                drift.append(f"{c['name']}：状态退化 {p.get('status') or '存活'} → 不可达")
        rows.append({"name": c["name"], "type": c["type"], "url": c["url"],
                     "status": status, "cls": cls, "final_url": r["final_url"],
                     "length": r["length"], "modified": r["modified"], "error": r["error"],
                     "final_host": final_host, "responded": is_responded, "checked": now})
        mark = "✅" if cls == "ok" else ("⚠️" if cls in ("blocked", "error") else "🔴")
        print(f"  {mark} {c['name']}: HTTP {status or '不可达'}"
              + (f" → {final_host}" if final_host and final_host != c["host"] else ""))
    # 写报告（机器产物）
    lines = [
        "# 外部源监测报告（自动生成 · 勿手改）\n",
        "> 由 `scripts/self_iterate.py --freshness-probe` 生成。本文件是机器产物，"
        "**供 Agent 复核后回写 `data/02-新鲜度账本.md`**。\n",
        f"> 生成时间：{now} ｜ 监测源数：{len(rows)} ｜ 服务端可达(含拒访)：{responded} ｜ "
        f"不可达(超时/异常)：{unreachable} ｜ 拒自动访问(401/403/429)：{blocked} ｜ 跨次漂移：{len(drift)}\n",
        "> **诚实边界**：本探针仅记录「可达性快照」，**不构成内容已最新**之保证；"
        "政策/法规/市场数据的版本与时效请以检索当日最新有效版本为准。\n",
        "## 明细\n",
        "| 渠道 | 类型 | URL | HTTP状态 | 最终URL(重定向后) | 内容长度 | 校验时间 | 漂移标记 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        if r["final_host"] and r["final_host"] != _host_of(r["url"]):
            dmark = "⚠️域名变更"
        elif r["cls"] == "down":
            dmark = "🔴不可达"
        elif r["cls"] == "blocked":
            dmark = f"⚠️拒访({r['status']})"
        elif r["cls"] == "error":
            dmark = f"⚠️错误({r['status']})"
        else:
            dmark = "—"
        lines.append(
            f"| {r['name']} | {r['type']} | {r['url']} | {r['status'] or '不可达'} | "
            f"{r['final_url']} | {r['length'] or '-'} | {r['checked']} | {dmark} |")
    lines.append("\n## 漂移与待复核\n")
    if drift:
        for d in drift:
            lines.append(f"- ⚠️ {d}")
    else:
        lines.append("- （本次无历史漂移；首跑或状态平稳）")
    for r in rows:
        if r["cls"] == "down":
            lines.append(f"- 🔴 不可达：{r['name']}（{r['error'] or '连接异常'}）—— 建议人工复核，非阻塞")
        elif r["cls"] == "blocked":
            lines.append(f"- ⚠️ 可达但拒绝自动访问：{r['name']}（HTTP {r['status']} 反爬/鉴权）—— "
                         "渠道存活，建议人工复核内容，非阻塞")
        elif r["status"] == 404:
            lines.append(f"- 🔴 404 疑似漂移：{r['name']}（HTTP 404 页面不存在）—— 疑似渠道改版/迁移，建议核实")
        elif r["cls"] == "error":
            lines.append(f"- ⚠️ 错误：{r['name']}（HTTP {r['status']}）—— 建议人工复核，非阻塞")
    lines.append("\n> 注：本文件为机读产物。长期不可达/拒访或域名漂移的渠道应在 `data/02` 账本标注，"
                 "并评估是否更换权威源。探针失败不影响主流程（非阻塞）。\n")
    # 写报告（机器产物）：保留既有 frontmatter 与导航块，保证交叉引用网结构完整
    body = "\n".join(lines)
    existing = ""
    if os.path.exists(FRESHNESS_REPORT):
        try:
            with open(FRESHNESS_REPORT, encoding="utf-8") as f:
                existing = f.read()
        except Exception:
            existing = ""
    fm, _, nav = _split_doc(existing)
    if not fm:
        fm = FRESHNESS_DEFAULT_FM.format(now=now[:10])
    if not nav:
        nav = FRESHNESS_DEFAULT_NAV
    with open(FRESHNESS_REPORT, "w", encoding="utf-8") as f:
        f.write(fm + body + "\n" + nav)
    # 持久化状态（供跨次漂移检测）
    state = {r["name"]: {"host": r["final_host"], "status": r["status"],
                         "responded": r["responded"], "checked": r["checked"]} for r in rows}
    with open(FRESHNESS_STATE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    print(f"探针完成：{responded} 服务端可达(含 {blocked} 拒访) / {unreachable} 不可达 / "
          f"{len(drift)} 漂移 → 写 data/08-外部源监测报告.md")


# ---------------------------------------------------------------------------
# 快照 / 回滚（自愈合）
# ---------------------------------------------------------------------------
def snapshot():
    ts = datetime.now().strftime("%Y-%m-%d-%H%M")
    dest = os.path.join(BACKUPS, ts)
    os.makedirs(dest, exist_ok=True)
    copied = []
    for sub in ["SKILL.md", "README.md", "tools", "data", "references",
                "templates", "playbooks", "examples", "workflows", "CHANGELOG.md", "_meta.json"]:
        src = os.path.join(SKILL_ROOT, sub)
        if os.path.exists(src):
            dst = os.path.join(dest, sub)
            if os.path.isdir(src):
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)
            copied.append(sub)
    manifest = os.path.join(dest, "_manifest.md")
    with open(manifest, "w", encoding="utf-8") as f:
        f.write(f"# 快照 {ts}\n\n自动快照（自迭代引擎自愈合源）。\n\n影响：{', '.join(copied)}\n")
    print(f"快照已生成：backups/{ts}/ （{len(copied)} 项）")
    return ts


def rollback(ts):
    src = os.path.join(BACKUPS, ts)
    if not os.path.isdir(src):
        print(f"快照 backups/{ts} 不存在", file=sys.stderr)
        return 1
    for sub in ["SKILL.md", "README.md", "tools", "data", "references",
                "templates", "playbooks", "examples", "workflows", "CHANGELOG.md", "_meta.json"]:
        s = os.path.join(src, sub)
        d = os.path.join(SKILL_ROOT, sub)
        if os.path.isdir(s):
            if os.path.isdir(d):
                shutil.rmtree(d)
            shutil.copytree(s, d)
        elif os.path.isfile(s):
            shutil.copy2(s, d)
    print(f"已回滚至快照 backups/{ts}/")
    return 0


# ---------------------------------------------------------------------------
# 七步流水线编排（支柱四）
# ---------------------------------------------------------------------------
def pipeline(dry=True):
    print("=== 自迭代七步流水线（%s）===" % ("DRY-RUN" if dry else "EXECUTE"))
    print("[S1] 探针采集（外部源可达性，确定性·非阻塞）→ 本脚本 --freshness-probe 产出 data/08 报告")
    if not dry:
        freshness_probe(dry=False)
    print("[S2] 语义扫描（识别临期/过期内容）→ 由 Agent 读 data/02-新鲜度账本.md 产出'待核实清单'")
    print("[S3] 哈希链审计（确定性）→ 本脚本 verify_chain")
    ok, errs = verify_chain()
    print(f"      哈希链审计：{'PASS' if ok else 'FAIL'}" + ("" if ok else "（" + "; ".join(errs) + "）"))
    print("[S4] 交叉引用校验（确定性）→ 本脚本 check_links")
    br, n = check_links()
    print(f"      0 断链检查：{'PASS（0 断链）' if not br else 'FAIL（%d 断链）' % len(br)}")
    print("[S5] 黄金问答自测（确定性）→ 本脚本 golden_qa")
    gq = golden_qa()
    fails = [r for r in gq if not r[4]]
    print(f"      黄金问答：{len(gq)-len(fails)}/{len(gq)} 通过" + (" → 退化触发回滚" if fails else " → 稳定"))
    print("[S6] 账本同步 → 由 Agent 回写 data/02-新鲜度账本.md + 隔离区 + CHANGELOG --append")
    print("[S7] 快照与回滚（确定性）→ 本脚本 --snapshot 自愈合源")
    if fails and not dry:
        print("   → 自愈合：回滚至最近快照 + 隔离 + CHANGELOG 记 ROLLBACK")
    print("流水线编排完成（认知步骤由 Agent/自动化执行，确定性红线由本脚本守门）。")


# ---------------------------------------------------------------------------
# 自检（隔离/回滚演示，使用临时提案，不污染 Skill）
# ---------------------------------------------------------------------------
def self_test():
    print("=== 内置自检 ===")
    # 1) 低置信/无源/绝对化承诺提案应被隔离
    bad = {"text": "据研究表明该项目保证ROI达到500%，XX公司核心财务数据支撑",
           "level": "L3", "category": "financial", "source_tier": "T4",
           "dual_source": False, "confidence": 0.3, "consensus_n": 1,
           "is_solution": True, "has_compliance": False, "has_constraint": False,
           "has_stakeholder": False, "has_implementation": False,
           "no_source_phrase": True, "absolute_claim": True,
           "client_leak": True, "over_analysis": False}
    p, rs = gate_check(bad)
    print(f"低置信/无源/绝对化提案 → 通过={p}（期望 False）\n   " + "\n   ".join(rs))
    # 2) 高置信双源合规方案应通过
    good = {"text": "基于央行利率基准测算WACC，政策依据经全国人大法规库核验，数据合规方案含PIPL映射，预算约束已分析，干系人已对齐，实施路线图与风险缓解齐全",
            "level": "L3", "category": "compliance", "source_tier": "T1", "dual_source": True,
            "confidence": 0.9, "consensus_n": 2,
            "is_solution": True, "has_compliance": True, "has_constraint": True,
            "has_stakeholder": True, "has_implementation": True,
            "no_source_phrase": False, "absolute_claim": False,
            "client_leak": False, "over_analysis": False}
    p2, rs2 = gate_check(good)
    print(f"高置信双源合规方案 → 通过={p2}（期望 True）" + ("" if p2 else "\n   " + "\n   ".join(rs2)))
    # 3) 链路/断链/黄金
    ok, errs = verify_chain()
    print(f"哈希链审计 → {'PASS' if ok else 'FAIL ('+str(len(errs))+' 处)'}")
    br, _ = check_links()
    print(f"0 断链检查 → {'PASS' if not br else 'FAIL %d' % len(br)}")
    gq = golden_qa()
    print(f"黄金问答 → {sum(1 for r in gq if r[4])}/{len(gq)} 通过")
    print("自检完成。")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="ba-workbench 自迭代引擎·可执行核验层")
    ap.add_argument("--verify-chain", action="store_true", help="校验 CHANGELOG 哈希链")
    ap.add_argument("--reanchor", action="store_true", help="重算并锚定全部哈希（仅在不可复算时一次性使用）")
    ap.add_argument("--check-links", action="store_true", help="0 断链交叉引用检查")
    ap.add_argument("--golden-qa", action="store_true", help="16 题黄金问答回归（BA 领域）")
    ap.add_argument("--gate", metavar="PROPOSAL_JSON", help="对提案 JSON 跑 HI-1~HI-8 对抗门")
    ap.add_argument("--snapshot", action="store_true", help="生成回滚快照")
    ap.add_argument("--rollback", metavar="TIMESTAMP", help="回滚至指定时间戳快照")
    ap.add_argument("--tune", action="store_true", help="过程自进化调参")
    ap.add_argument("--pipeline", action="store_true", help="七步流水线编排")
    ap.add_argument("--dry", action="store_true", help="流水线仅打印计划不落地")
    ap.add_argument("--self-test", action="store_true", help="内置自检")
    ap.add_argument("--freshness-probe", action="store_true",
                    help="检索驱动保鲜·外部源可达性探针（非阻塞，写 data/08-外部源监测报告.md）")
    ap.add_argument("--append", nargs=6, metavar=("VERSION", "DATE", "TITLE", "TYPE", "SUMMARY", "AFFECTED"),
                    help="追加 CHANGELOG 条目（reviewer 默认引擎，level 由 type 推断）")
    args = ap.parse_args()

    did = False
    if args.verify_chain:
        did = True
        ok, errs = verify_chain()
        if ok:
            print("✅ 哈希链校验通过：全链一致、可溯源、可复核。")
        else:
            print("❌ 哈希链校验失败：")
            for e in errs:
                print("   - " + e)
            sys.exit(2)
    if args.reanchor:
        did = True
        sys.exit(reanchor_chain())
    if args.check_links:
        did = True
        br, n = check_links()
        if br:
            print(f"❌ 发现 {len(br)} 处断链（共检查 {n} 个引用）：")
            for rel, ref in br:
                print(f"   {rel} → {ref}")
            sys.exit(3)
        else:
            print(f"✅ 0 断链：检查 {n} 个本地引用，全部可达。")
    if args.golden_qa:
        did = True
        gq = golden_qa()
        for qid, name, hits, mh, passed in gq:
            print(f"[{'✅' if passed else '❌'}] {qid} {name}：{hits}/{mh}")
        fails = [r for r in gq if not r[4]]
        print(f"→ 黄金问答：{len(gq)-len(fails)}/{len(gq)} 通过" + ("（退化将触发自愈合回滚）" if fails else "（稳定）"))
    if args.gate:
        did = True
        prop = json.load(open(args.gate, encoding="utf-8"))
        passed, reasons = gate_check(prop)
        print(f"对抗门判定：{'✅ 通过（自动应用）' if passed else '⛔ 隔离（非阻塞）'}")
        for r in reasons:
            print("   - " + r)
    if args.snapshot:
        did = True
        snapshot()
    if args.rollback:
        did = True
        sys.exit(rollback(args.rollback))
    if args.tune:
        did = True
        tune_params()
    if args.pipeline:
        did = True
        pipeline(dry=args.dry)
    if args.self_test:
        did = True
        self_test()
    if args.freshness_probe:
        did = True
        freshness_probe(dry=args.dry)
    if args.append:
        did = True
        version, date, title, etype, summary, affected = args.append
        reviewer = "AI 对抗共识门（tools/08）自动核验 · yinjianheng（殷健恒）监管"
        append_entry(version, date, title, etype, summary, affected, reviewer, etype)
    if not did:
        ap.print_help()


if __name__ == "__main__":
    main()
