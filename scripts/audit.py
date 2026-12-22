#!/usr/bin/env python3
"""三引擎融合技能审计：skillsaw 看门 + Darwin 体检 + SkillSpector 深扫。
重叠项按 (技能, 类别) 去重，保留最严结论；机器分不构成删除证据。"""
import argparse, json, subprocess, sys, pathlib

import os
HOME = pathlib.Path.home()
SKILLSAW_BIN = os.environ.get("SKILLSAW_BIN", "skillsaw")
SKILLSAW_CONFIG = os.environ.get("SKILLSAW_CONFIG", "")
DARWIN_PY = os.environ.get("DARWIN_PY", str(HOME/"darwin-skill/scripts/darwin.py"))
SPECTOR_BIN = os.environ.get("SKILLSPECTOR_BIN", "skillspector")
SKILLSAW = [SKILLSAW_BIN, "lint", "--format", "json"] + (["-c", SKILLSAW_CONFIG] if SKILLSAW_CONFIG else [])
DARWIN = ["python3", DARWIN_PY, "check", "--json"]
SPECTOR = [SPECTOR_BIN, "scan"]

# 类别归一：三引擎同类问题只报一次
CAT = [
    ("frontmatter", ["frontmatter", "agentskill-valid", "agentskill-description"]),
    ("routing", ["routing", "description", "触发", "路由"]),
    ("size", ["context-budget", "progressive-disclosure", "超", "行", "体积", "tokens"]),
    ("reference", ["broken-internal", "引用", "不存在", "unreferenced"]),
    ("security", ["injection", "unicode", "credential", "secret", "密钥", "hook", "mcp", "curl", "eval"]),
    ("placeholder", ["placeholder", "TODO"]),
]
def categorize(rule, msg):
    text = (rule + " " + msg).lower()
    for cat, keys in CAT:
        if any(k.lower() in text for k in keys):
            return cat
    return rule or "other"

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    return p.stdout

def main():
    ap = argparse.ArgumentParser(description="融合技能审计")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--deep", action="store_true", help="加跑 SkillSpector 深扫（慢）")
    a = ap.parse_args()
    findings = {}  # (skill, cat) -> dict
    def add(skill, cat, sev, engine, msg):
        k = (skill, cat)
        rank = {"error": 3, "warning": 2, "info": 1}
        if k not in findings or rank.get(sev, 0) > rank.get(findings[k]["severity"], 0):
            findings[k] = {"skill": skill, "category": cat, "severity": sev,
                           "engine": engine, "message": msg}
        elif engine not in findings[k]["engine"]:
            findings[k]["engine"] += "+" + engine
    # 1) skillsaw 看门
    for path in a.paths:
        try:
            d = json.loads(run(SKILLSAW + [path]))
            for v in d.get("violations", []):
                skill = pathlib.Path(v.get("file_path", path)).parent.name
                add(skill, categorize(v.get("rule_id", ""), v.get("message", "")),
                    v.get("severity", "warning"), "skillsaw",
                    f"{v.get('rule_id')}: {v.get('message','')[:160]}")
        except Exception as e:
            add(path, "engine-error", "warning", "skillsaw", str(e)[:160])
    # 2) Darwin 体检（主力：路由/体积/可移植）
    try:
        for item in json.loads(run(DARWIN + a.paths)):
            for sev in ("errors", "warnings", "info"):
                for msg in item.get(sev, []):
                    if "不符合规范" in msg and "连字符" in msg:
                        continue  # Muse 下划线惯例，不算病
                    add(item["skill"], categorize("", msg),
                        {"errors": "error", "warnings": "warning", "info": "info"}[sev],
                        "darwin", msg[:160])
    except Exception as e:
        add(a.paths[0], "engine-error", "warning", "darwin", str(e)[:160])
    # 3) SkillSpector 深扫（主力：安全；机器分仅线索）
    if a.deep:
        for path in a.paths:
            out = "/tmp/skillspector-audit.json"
            subprocess.run(SPECTOR + [path, "--no-llm", "--format", "json", "--output", out],
                           capture_output=True, text=True, timeout=900)
            try:
                d = json.load(open(out))
                score = d.get("risk_score") or d.get("score") or d.get("overall_score")
                sev = "error" if (score or 0) >= 70 else "warning" if (score or 0) >= 40 else "info"
                add(pathlib.Path(path).name, "security-score", sev, "skillspector",
                    f"机器风险分 {score}（仅线索，须人工复核，不凭分删除）")
            except Exception as e:
                add(pathlib.Path(path).name, "engine-error", "warning", "skillspector", str(e)[:160])
    rows = sorted(findings.values(), key=lambda r: (-{"error":3,"warning":2,"info":1}[r["severity"]], r["skill"]))
    errors = sum(1 for r in rows if r["severity"] == "error")
    print(json.dumps({"verdict": "BLOCK" if errors else "PASS", "errors": errors,
                      "findings": rows}, ensure_ascii=False, indent=1))
    sys.exit(1 if errors else 0)

if __name__ == "__main__":
    main()
