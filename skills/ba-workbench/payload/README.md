---
id: ba-workbench-readme
title: "商业分析超级工作台 · 说明文档"
layer: meta
version: 2.0.0
updated: 2026-11-19
volatility: static
owner_gates: [G12]
related:
  - SKILL.md
  - CHANGELOG.md
  - _meta.json
---

# 商业分析超级工作台 · 活体专家系统

商业分析（BA）全场景五支柱活体专家系统。深度融合 IIBA BABOK V3 + PMI-PBA + MBB 咨询方法论 + 中国头部企业实战体系。

## 核心定位

面向商业分析全场景的**活体专家系统**：方法论驱动、五支柱保障、闸门守质量、自迭代保鲜、实战可回流。

## 五支柱

| 支柱 | 机制 | 保障目标 |
|------|------|---------|
| ① 交叉引用网 | frontmatter related + 导航块 + 0断链校验 | 零断链、零孤岛 |
| ② 检索驱动保鲜 | :::dynamic-hook + 新鲜度账本 | 快变内容不写死 |
| ③ 严谨性闸门 | G1-G12 + DG1-DG6 + 对抗共识总闸 | 不过闸不出稿 |
| ④ 自迭代引擎 | 七步流水线 + 哈希链 + 黄金问答 | 可自愈、可审计 |
| ⑤ 现场知识闭环 | 现场日志→模式→模板→验证→回灌 | 实战经验回流 |

## 目录结构

```
ba-workbench/
├── SKILL.md              # 主入口（定位/骨架/路由/闸门/铁律）
├── README.md             # 本文件
├── CHANGELOG.md          # 哈希链变更记录
├── _meta.json            # 元数据
├── references/           # 深度参考（方法论/角色/框架/基准/政策）
├── data/                 # 结构化数据（硬不变量/新鲜度账本/黄金问答等）
├── tools/                # 决策工具（闸门检查/动态闸/对抗门等）
├── templates/            # 8 套标准交付模板
├── playbooks/            # 现场剧本
├── examples/             # 案例
├── workflows/            # 工作流
└── scripts/              # 自迭代引擎
```

## 快速开始

直接描述需求，Skill 自动匹配阶段、方法论、框架、模板与闸门。

**触发示例**：
- "帮我做一份行业分析报告"
- "写一份商业论证 Business Case"
- "做竞品分析"
- "帮我做 ROI 测算"
- "做利益相关者分析"

## 自检命令

```bash
# 校验交叉引用网（0 断链）
python3 scripts/self_iterate.py --check-links

# 校验哈希链
python3 scripts/self_iterate.py --verify-chain

# 黄金问答自测
python3 scripts/self_iterate.py --golden-qa

# 内置自检
python3 scripts/self_iterate.py --self-test
```

## 版本

当前版本 V2.0.0（五支柱活体专家系统）。变更历史见 `CHANGELOG.md`。

## 许可

免费开源，仅供个人使用。未经作者书面授权，禁止任何商业用途。

---

> **下一步去哪**：→ [SKILL.md](SKILL.md) | → [架构规格总纲](references/00-架构规格总纲.md) | → [自迭代引擎](scripts/self_iterate.py)
