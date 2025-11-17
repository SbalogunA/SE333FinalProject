from pathlib import Path
from tools.common import PROJECT_ROOT, SUBPROCESS, ETREE


def run_maven_tests(args: dict | None = None) -> dict:
    goals = (args or {}).get("goals") or ["-U", "clean", "test", "site"]
    cwd = PROJECT_ROOT if (PROJECT_ROOT / "pom.xml").exists() else Path(__file__).parent
    proc = SUBPROCESS.run(
        ["mvn", *goals],
        cwd=cwd,
        stdout=SUBPROCESS.PIPE,
        stderr=SUBPROCESS.STDOUT,
        text=True
    )
    out = proc.stdout

    surefire_dir = cwd / "target" / "surefire-reports"
    summaries = []
    if surefire_dir.exists():
        for f in surefire_dir.glob("TEST-*.xml"):
            try:
                root = ETREE.parse(f).getroot()
                summaries.append({
                    "file": str(f),
                    "tests": int(root.attrib.get("tests", 0)),
                    "failures": int(root.attrib.get("failures", 0)),
                    "errors": int(root.attrib.get("errors", 0)),
                    "skipped": int(root.attrib.get("skipped", 0))
                })
            except Exception:
                pass

    jacoco_xml = cwd / "target" / "site" / "jacoco" / "jacoco.xml"
    return {
        "exit_code": proc.returncode,
        "jacoco_xml": str(jacoco_xml) if jacoco_xml.exists() else None,
        "surefire_summaries": summaries,
        "stdout_tail": out[-2000:],
    }


def read_jacoco(path: str | None = None) -> dict:
    xml_path = Path(path) if path else (PROJECT_ROOT / "target/site/jacoco/jacoco.xml")
    if not xml_path.exists():
        return {"error": f"jacoco xml not found at {xml_path}"}

    root = ETREE.parse(xml_path).getroot()

    def counters(elem):
        c = {c.attrib["type"]: (int(c.attrib["missed"]), int(c.attrib["covered"])) for c in elem.findall("counter")}
        def pct(missed, covered):
            total = missed + covered
            return 0.0 if total == 0 else round(100.0 * covered / total, 2)
        return {k: {"missed": m, "covered": c_, "pct": pct(m, c_)} for k, (m, c_) in c.items()}

    totals = counters(root)
    classes = []
    for pkg in root.findall(".//package"):
        pkg_name = pkg.attrib.get("name", "").replace("/", ".")
        for cls in pkg.findall("class"):
            cls_name = cls.attrib.get("name", "").replace("/", ".")
            cls_counters = counters(cls)
            classes.append({
                "class": f"{pkg_name}.{cls_name}" if pkg_name else cls_name,
                "instruction_pct": cls_counters.get("INSTRUCTION", {}).get("pct", 0.0),
                "branch_pct": cls_counters.get("BRANCH", {}).get("pct", 0.0)
            })
    classes.sort(key=lambda x: x["instruction_pct"])
    return {"totals": totals, "lowest_covered": classes[:10]}


def coverage_gaps(path: str | None = None, min_instr_pct: float = 80.0) -> dict:
    xml_path = Path(path) if path else (PROJECT_ROOT / "target/site/jacoco/jacoco.xml")
    if not xml_path.exists():
        return {"error": f"jacoco xml not found at {xml_path}"}

    root = ETREE.parse(xml_path).getroot()

    def pct(m, c):
        total = m + c
        return 0.0 if total == 0 else round(100.0 * c / total, 2)

    worst = []
    for pkg in root.findall(".//package"):
        pkg_name = pkg.attrib["name"].replace("/", ".")
        for cls in pkg.findall("class"):
            name = f"{pkg_name}.{cls.attrib['name'].replace('/', '.')}"
            counters = {c.attrib["type"]: (int(c.attrib["missed"]), int(c.attrib["covered"])) for c in cls.findall("counter")}
            ipct = pct(*counters.get("INSTRUCTION", (0, 0)))
            bpct = pct(*counters.get("BRANCH", (0, 0)))
            if ipct < min_instr_pct:
                suggestion = "Target nulls, edge cases, and generic shapes (raw, parameterized, array, wildcard bounds)."
                worst.append({"class": name, "instruction_pct": ipct, "branch_pct": bpct, "suggestion": suggestion})

    worst.sort(key=lambda x: x["instruction_pct"])
    return {"threshold": min_instr_pct, "worst": worst[:10]}


def register(mcp):
    globals()["run_maven_tests"] = mcp.tool(run_maven_tests)
    globals()["read_jacoco"] = mcp.tool(read_jacoco)
    globals()["coverage_gaps"] = mcp.tool(coverage_gaps)
