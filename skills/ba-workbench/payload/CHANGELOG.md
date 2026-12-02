---
id: ba-changelog
title: "CHANGELOG（哈希链账本）"
layer: meta
version: 2.0.0
updated: 2026-11-19
volatility: dynamic
owner_gates: [G12, G13, DG1, DG4, DG5]
related:
  - SKILL.md
  - scripts/self_iterate.py
  - data/02-新鲜度账本.md
  - tools/08-AI对抗共识门.md
  - playbooks/01-现场知识闭环playbook.md
---

# CHANGELOG（哈希链 · Tamper-Proof）

> 本 Skill 所有变更留痕，采用**哈希链**防篡改：每条 `this_hash = SHA-256(prev_hash + 本条目正文)`。任一历史条目被改，其后哈希全部失配，可在巡检时自动检出。
> 自迭代引擎（`playbooks/01-现场知识闭环playbook.md`）每次运行后追加条目；v2.0 起 L0-L3 变更经 `tools/08` 对抗门自动落地。
> 版本语义：patch=L0 修正 · minor=L1 增补/L2 结构变更 · major=L3 合规/架构变更（均经对抗门自动落地）

---

> **哈希链规范（自 2026-11-19 由 `scripts/self_iterate.py` 锚定，可由 `--verify-chain` 复算）**：
> `this_hash = SHA-256(prev_hash_hex + "\n" + body)`，其中 body = 本条目从 `## [version]` 起到下一个 `---` 之前的正文，去除 `- **prev_hash**` / `- **this_hash**` 两行、并剔除末尾统一页脚后的内容 `.strip()`；首条 prev = 64 个 0。
---

## [2.0.0] - 2026-11-19 · 五支柱活体专家系统架构升级

- **prev_hash**: `0000000000000000000000000000000000000000000000000000000000000000`
- **this_hash**: `2993141d47711928dfc85d6bb0ba44da3a50baa09b6f87ae3c72c104420a7973`

**类型**：major（L3 架构变更）

**变更概述**：将原方法论驱动但五支柱全缺的单体 skill 去知识库化，升级为五支柱活体专家系统。SKILL.md 大幅瘦身（2336 行→约 450 行），100+分析框架、8种BA角色枚举、方法论细节下沉 references/；落地支柱一交叉引用网（全部 .md frontmatter 含 id/title/layer/version/updated/volatility/owner_gates/related + 文末导航块，0断链0孤岛）；落地支柱二检索驱动保鲜（行业基准/财务基准/政策 :::dynamic-hook 化，11字段，新鲜度账本）；落地支柱三严谨性闸门（G1-G12静态+G13-G14现场闭环+DG1-DG6动态+AI对抗共识总闸，BA领域适配）；落地支柱四自迭代引擎（scripts/self_iterate.py 七步流水线+SHA-256哈希链+黄金问答+快照回滚，仅标准库）；落地支柱五现场知识闭环（现场日志→模式提取→模板沉淀→交叉验证≥3→回灌，G13/G14）。8套交付模板保留并全部带 frontmatter 与导航块。新增 data/、tools/、workflows/、playbooks/、examples/ 目录。

**影响文件**：SKILL.md, README.md, CHANGELOG.md, _meta.json, references/*, data/*, tools/*, templates/*, playbooks/*, examples/*, workflows/*, scripts/self_iterate.py, scripts/params.json, scripts/freshness_state.json

**审核人**：AI 对抗共识门（tools/08）自动核验 · yinjianheng（殷健恒）监管

---


---


---


---

## [1.2.0] - 2026-07-07 · 例行迭代升级

- **prev_hash**: `2993141d47711928dfc85d6bb0ba44da3a50baa09b6f87ae3c72c104420a7973`
- **this_hash**: `b539bcd948efeb80df8a0ad786d16043346d165d32988fe16e408c2c4c6217dd`

**类型**：patch（L1 增补）

**变更概述**：补AI前沿范式、刷新时效数据、修正失效引用。PESTLE环境维度数据源修正为生态环境部(2018年由环保部改组)；补双碳/ESG披露新规(2024-2026)；NEST框架"Web3"→"Agents/生成式AI"；阿里"数据中台"→"Data+AI一体"；工具映射表同步真实skill名；阶段12数据分析与商业智能从空壳补全为数据分析层次/北极星指标/OKR-KPI/BI需求模板；阶段13新增AI治理与合规BA检查清单(PIPL/数据安全法/生成式AI暂行办法/等保2.0+NFR模板)。

**影响文件**：SKILL.md

**审核人**：yinjianheng（殷健恒）

---


---


---


---

## [1.1.0] - 2026-06-16 · 深度升级

- **prev_hash**: `b539bcd948efeb80df8a0ad786d16043346d165d32988fe16e408c2c4c6217dd`
- **this_hash**: `56731c067e12fa4dd2091182496fc7b0ed1b33c67bc6420ddc859afafdf680c6`

**类型**：minor（L2 结构变更）

**变更概述**：新增BABOK v3.0六大知识领域（30任务+五大视角+SFIA v9）、BABOK敏捷扩展（BA角色转变+七大原则）、User Story Mapping（三级+MVP切片+CJM互补）、Impact Mapping（四层+Story Map协同）、Spec by Example+BDD（Three Amigos+Gherkin+工具）、Event Storming（三层+六元素+DDD协同）、AI辅助BA（NLP获取→拆分→验收标准→变更影响）、MoSCoW+Kano深化（Better-Worse系数+优先级矩阵）、需求管理全生命周期（五阶段+RTM+变更控制）。统一版权+免责声明。基于四轮深度研究（IIBA BABOK/Agile Extension/Gojko Adzic/Alberto Brandolini等）。

**影响文件**：SKILL.md

**审核人**：yinjianheng（殷健恒）

---


---


---


---

## [1.0] - 2026-06-02 · 初始版本

- **prev_hash**: `56731c067e12fa4dd2091182496fc7b0ed1b33c67bc6420ddc859afafdf680c6`
- **this_hash**: `360d710a24efe89b185b1bb5e994239d565bcd5b6a53e69233c57b18b7feee49`

**类型**：major（初始发布）

**变更概述**：初始版本，覆盖14阶段+100+框架+50+交付物+8种BA角色。深度融合IIBA BABOK V3 + PMI-PBA + McKinsey/BCG/Bain/Deloitte顶级咨询方法论 + 华为/阿里/第三方/字节实战体系。

**影响文件**：SKILL.md

**审核人**：yinjianheng（殷健恒）

---
> 变更记录由自迭代引擎（v2.0 零人为干预）维护。L3 安全合规类变更经 AI 对抗共识门 `tools/08` 自动核验后计入本日志，隔离项以 `QUARANTINED`、回滚项以 `ROLLBACK` 标记。人仅作可选 digest 监督，非阻塞。

---

> **下一步去哪**：→ [SKILL.md](SKILL.md) | → [新鲜度账本](data/02-新鲜度账本.md) | → [AI对抗共识门](tools/08-AI对抗共识门.md) | → [现场知识闭环playbook](playbooks/01-现场知识闭环playbook.md) | → [自迭代引擎](scripts/self_iterate.py)

> **法律声明**：本 Skill 为个人原创作品，仅供个人学习使用。未经作者书面授权，禁止任何商业用途。
>
> **免责声明**：变更记录仅供参考，不构成专业意见。自动更新可能因来源偏差、检索失败等产生误差；已由 AI 对抗共识门 + 隔离区 + 自愈合多重保障质量，仍建议用户定期复核 digest。
>
> **温馨提示**：每一次变更，都是信任的延续。让来源可溯，让变更可查，让回滚有路，让篡改现形。—— yinjianheng（殷健恒）
>
> **作者信息**：yinjianheng（殷健恒）| yinjianheng@foxmail.com | 微信：YJH-yinjianheng
