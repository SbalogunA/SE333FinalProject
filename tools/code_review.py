from pathlib import Path
from tools.common import PROJECT_ROOT, REPORTS_DIR, ETREE, RE, SUBPROCESS, DEFAULTDICT


def _read_file_if_exists(p: Path) -> str | None:
    return p.read_text(encoding="utf-8", errors="ignore") if p.exists() else None


def _parse_spotbugs(xml_path: Path) -> list[dict]:
    out = []
    if not xml_path.exists():
        return out
    root = ETREE.parse(xml_path).getroot()
    for bug in root.findall('.//BugInstance'):
        typ = bug.attrib.get('type', '')
        prio = bug.attrib.get('priority', '')
        cat = bug.attrib.get('category', '')
        msg = (bug.findtext('LongMessage') or bug.findtext('ShortMessage') or '').strip()
        src = bug.find('.//SourceLine')
        file_path = src.attrib.get('sourcepath', '') if src is not None else ''
        line = src.attrib.get('start', '') if src is not None else ''
        out.append({"tool": "spotbugs", "type": typ, "priority": prio, "category": cat, "file": file_path, "line": line, "message": msg})
    return out


def _parse_pmd(xml_path: Path) -> list[dict]:
    out = []
    if not xml_path.exists():
        return out
    root = ETREE.parse(xml_path).getroot()
    for file_el in root.findall('.//file'):
        fname = file_el.attrib.get('name', '')
        for v in file_el.findall('violation'):
            rule = v.attrib.get('rule', '')
            prio = v.attrib.get('priority', '')
            begin = v.attrib.get('begincolumn', '')
            line = v.attrib.get('beginline', '')
            msg = (v.text or '').strip()
            out.append({"tool": "pmd", "rule": rule, "priority": prio, "file": fname, "line": line, "message": msg})
    return out


def code_review_analyze(run_verify: bool = True, max_items: int = 50) -> dict:
    """
    Run (optional) mvn verify to produce SpotBugs/PMD reports, parse them,
    and write reports/code_review.md with actionable suggestions.
    """
    if run_verify:
        SUBPROCESS.run(["mvn", "-q", "-U", "verify"], cwd=PROJECT_ROOT, stdout=SUBPROCESS.PIPE, stderr=SUBPROCESS.STDOUT, text=True)

    spotbugs_xml = PROJECT_ROOT / "target" / "spotbugsXml.xml"
    pmd_xml = PROJECT_ROOT / "target" / "pmd.xml"

    sb = _parse_spotbugs(spotbugs_xml)
    pmd = _parse_pmd(pmd_xml)

    sb_by_type = DEFAULTDICT(int)
    pmd_by_rule = DEFAULTDICT(int)
    for i in sb:
        sb_by_type[i["type"]] += 1
    for i in pmd:
        pmd_by_rule[i["rule"]] += 1

    suggestions = []
    for item in (sb + pmd)[:max_items]:
        sugg = ""
        if item.get("tool") == "spotbugs":
            if item.get("category") == "MT_CORRECTNESS":
                sugg = "Review synchronization/immutability; avoid shared mutable state."
            elif "NP_" in item.get("type", ""):
                sugg = "Add null checks or use `Objects.requireNonNull`."
            elif "URF_" in item.get("type", ""):
                sugg = "Remove unused fields/variables or use them meaningfully."
        else:
            rule = item.get("rule", "")
            if "Unused" in rule or "Unused" in item.get("message", ""):
                sugg = "Remove unused private fields/locals/imports."
            elif "CyclomaticComplexity" in rule:
                sugg = "Refactor to reduce branching (extract methods, early returns)."
            elif "LawOfDemeter" in rule:
                sugg = "Reduce chaining; introduce helper methods."
            elif "GodClass" in rule or "LargeClass" in rule:
                sugg = "Split responsibilities across smaller classes."

        suggestions.append({**item, "suggestion": sugg})

    md = ["# AI Code Review", "", f"- SpotBugs findings: {len(sb)}", f"- PMD findings: {len(pmd)}", "", "## Top SpotBugs Types"]
    md += [f"- {k}: {v}" for k, v in sorted(sb_by_type.items(), key=lambda x: -x[1])[:10]]
    md += ["", "## Top PMD Rules"]
    md += [f"- {k}: {v}" for k, v in sorted(pmd_by_rule.items(), key=lambda x: -x[1])[:10]]
    md += ["", f"## Notable Findings (first {max_items})"]

    for it in suggestions:
        loc = f"{it.get('file','')}:{it.get('line','')}"
        msg = it.get('message','').replace('\n', ' ')
        md.append(f"- **{it['tool']}** {loc} — {msg}")
        if it.get('suggestion'):
            md.append(f"  - Suggestion: {it['suggestion']}")

    (REPORTS_DIR / "code_review.md").write_text("\n".join(md), encoding="utf-8")

    return {
        "spotbugs": len(sb),
        "pmd": len(pmd),
        "report": str(REPORTS_DIR / "code_review.md"),
        "spotbugs_top": dict(sorted(sb_by_type.items(), key=lambda x: -x[1])[:5]),
        "pmd_top": dict(sorted(pmd_by_rule.items(), key=lambda x: -x[1])[:5]),
    }


def register(mcp):
    globals()["code_review_analyze"] = mcp.tool(code_review_analyze)
