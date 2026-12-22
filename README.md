# skill-audit

**Three skill-auditing engines, one deduplicated verdict.**
**三台技能审计引擎，一个去重裁决。**

[skillsaw](https://github.com/stbenjam/skillsaw) guards the gate (frontmatter,
hidden instructions, supply-chain), [Darwin Skill](https://github.com/alchaincyf/darwin-skill)
owns quality (routing, token budget, references), and
[SkillSpector](https://github.com/NVIDIA/SkillSpector) deep-scans security.
Overlapping findings are merged by category — strictest severity wins,
jointly-flagged issues are marked as such.

skillsaw 看门（frontmatter、隐藏指令、供应链），达尔文管质量（路由、
词元预算、引用），SkillSpector 深扫安全。重叠发现按类别合并，
保留最严结论，双引擎共同命中的单独标注。

## Quick start / 快速开始

```bash
pip install skillsaw            # gatekeeper
# Darwin Skill: clone alchaincyf/darwin-skill, set DARWIN_PY to its scripts/darwin.py
# SkillSpector (optional, for --deep): install per NVIDIA/SkillSpector

python3 scripts/audit.py <skill-dir>          # install gate, seconds, zero LLM tokens
python3 scripts/audit.py --deep <skill-dir>   # + security deep scan
```

Exit 1 = BLOCK, exit 0 = PASS. JSON verdict on stdout.

入库门禁秒级零词元；陌生来源或带脚本的技能加 `--deep`。
退出码 1 拦截、0 放行，裁决以 JSON 输出。

## Why / 为什么

Each engine alone is noisy: linters flag naming conventions, quality
checkers miss supply-chain payloads, security scanners cry wolf with
machine scores. Merged with deduplication, the signal survives and the
noise doesn't. A machine score is a lead for human review — never a
reason to delete a skill.

单台引擎都吵：linter 误报命名惯例，质量体检漏供应链载荷，
安全扫描的机器分狼来了。去重融合后信号留下、噪音去掉。
机器分只是人工复核的线索，永不构成删除技能的理由。

## License

MIT. The three engines keep their own licenses (skillsaw Apache-2.0,
Darwin Skill MIT, SkillSpector Apache-2.0); this project only
orchestrates them and redistributes none of their code.
