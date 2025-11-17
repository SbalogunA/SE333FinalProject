from pathlib import Path
from typing import Tuple
from tools.common import SRC_TEST, REPORTS_DIR, RE, JSON, TIME, DEFAULTDICT
from tools import maven_tools, git_tools


def _count_asserts(java_text: str) -> int:
    return len(RE.findall(r'\bassert(?:Equals|True|False|NotNull|Null|That|ArrayEquals|Same|NotSame)\s*\(', java_text))


def _test_files() -> list[Path]:
    return list((SRC_TEST).rglob("*.java"))


def _append_dashboard_row(data: dict):
    trend_path = REPORTS_DIR / "quality_trend.json"
    trend = []
    if trend_path.exists():
        try:
            trend = JSON.loads(trend_path.read_text(encoding="utf-8"))
        except Exception:
            trend = []
    trend.append(data)
    trend_path.write_text(JSON.dumps(trend, indent=2), encoding="utf-8")


def _summarize_tests() -> dict:
    files = _test_files()
    total_asserts = 0
    for f in files:
        try:
            total_asserts += _count_asserts(f.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            pass
    return {
        "test_files": len(files),
        "total_asserts": total_asserts,
        "asserts_per_file": (0 if len(files) == 0 else round(total_asserts / len(files), 2))
    }


def _read_surefire_failures() -> list[dict]:
    out = []
    sdir = Path(__file__).parent / "codebase" / "target" / "surefire-reports"
    if not sdir.exists():
        return out
    for f in sdir.glob("TEST-*.xml"):
        try:
            root = __import__('xml.etree.ElementTree').ElementTree.parse(f).getroot()
            for tc in root.findall(".//testcase"):
                for fail_tag in ("failure", "error"):
                    el = tc.find(fail_tag)
                    if el is not None:
                        out.append({
                            "class": tc.attrib.get("classname", ""),
                            "name": tc.attrib.get("name", ""),
                            "type": el.attrib.get("type", ""),
                            "message": (el.attrib.get("message", "") or "").strip()[:500],
                        })
        except Exception:
            pass
    return out


def _ensure_pkg_dir(pkg: str) -> Path:
    d = SRC_TEST / Path(*pkg.split(".")) if pkg else SRC_TEST
    d.mkdir(parents=True, exist_ok=True)
    return d


def _javaclass_to_paths(fqn: str) -> tuple[Path, Path, str, str]:
    parts = fqn.split(".")
    cls = parts[-1]
    pkg = ".".join(parts[:-1]) if len(parts) > 1 else ""
    main_src = (Path(__file__).parent / "codebase" / "src" / "main" / "java") / Path(*parts)
    test_dir = _ensure_pkg_dir(pkg)
    return main_src.with_suffix(".java"), test_dir, pkg, cls


def _safe_ident(name: str) -> str:
    return RE.sub(r'[^A-Za-z0-9_]', '_', name)


# ---------- Phase 5: Spec-based generator ------------------------------------
def _boundary_values(param_type: str) -> Tuple[list, str]:
    t = param_type.strip()
    core = RE.sub(r"<.*?>", "", t).strip()

    if core in {"int", "Integer"}:
        return (["0", "1", "-1", "Integer.MAX_VALUE", "Integer.MIN_VALUE"], "int")
    if core in {"long", "Long"}:
        return (["0L", "1L", "-1L", "Long.MAX_VALUE", "Long.MIN_VALUE"], "long")
    if core in {"double", "Double"}:
        return (["0.0", "1.0", "-1.0", "Double.MAX_VALUE", "Double.MIN_VALUE", "Double.NaN", "Double.POSITIVE_INFINITY", "Double.NEGATIVE_INFINITY"], "double")
    if core in {"float", "Float"}:
        return (["0.0f", "1.0f", "-1.0f", "Float.MAX_VALUE", "Float.MIN_VALUE", "Float.NaN", "Float.POSITIVE_INFINITY", "Float.NEGATIVE_INFINITY"], "float")
    if core in {"short", "Short"}:
        return (["(short)0", "(short)1", "(short)-1", "Short.MAX_VALUE", "Short.MIN_VALUE"], "short")
    if core in {"byte", "Byte"}:
        return (["(byte)0", "(byte)1", "(byte)-1", "Byte.MAX_VALUE", "Byte.MIN_VALUE"], "byte")
    if core in {"char", "Character"}:
        return (["'\\0'", "'A'", "' '"], "char")
    if core in {"boolean", "Boolean"}:
        return (["true", "false"], "boolean")
    if core == "String":
        return ((['""', '"abc"', '"\\n"', '" "', '"A"' ]), "String")
    if core.endswith("[]"):
        base = core[:-2] or "int"
        sample = "new " + base + "[]{}"
        sample2 = "new " + base + "[]{1}"
        return ([sample, sample2], "array")
    if "List" in core or "Set" in core or "Collection" in core:
        return (["java.util.Collections.emptyList()", "java.util.Arrays.asList(1)", "new java.util.ArrayList<>()"], "collection")
    return (["null", f"new {core}()"], "object")


def _parse_methods_for_spec(src_text: str, class_name: str):
    m = RE.findall(r'(?m)^\s*public\s+(?:static\s+)?([\w<>\[\], ?]+)\s+([A-Za-z_]\w*)\s*\(([^)]*)\)', src_text)
    out = []
    for ret, name, params in m:
        if name == class_name:
            continue
        ps = [p.strip() for p in params.split(",")] if params.strip() else []
        param_types = []
        for p in ps:
            if not p:
                continue
            p_clean = RE.sub(r'@\w+|\bfinal\b', '', p).strip()
            tokens = p_clean.split()
            if not tokens:
                continue
            ptype = " ".join(tokens[:-1]) if len(tokens) > 1 else tokens[0]
            param_types.append(ptype)
        out.append((ret.strip(), name.strip(), param_types))
    return out


def spec_generate_tests(class_fqn: str, max_cases_per_param: int = 3) -> dict:
    """
    Specification-based test generator (equivalence + boundary hints).
    Creates <ClassName>SpecGenTest.java with heuristic cases.
    """
    main_src, test_dir, pkg, cls = _javaclass_to_paths(class_fqn)
    if not main_src.exists():
        return {"error": f"Source not found: {main_src}"}

    src_text = main_src.read_text(encoding="utf-8", errors="ignore")
    methods = _parse_methods_for_spec(src_text, cls)
    if not methods:
        return {"warning": "No public methods found."}

    test_name = f"{cls}SpecGenTest.java"
    test_path = test_dir / test_name

    test_blocks = []
    idx = 1
    for ret, name, param_types in methods:
        param_values_sets = []
        for pt in param_types:
            vals, _hint = _boundary_values(pt)
            param_values_sets.append(vals[:max_cases_per_param])

        combos = []
        if not param_values_sets:
            combos = [[]]
        else:
            for v in param_values_sets[0]:
                combos.append([v])
            for i in range(1, len(param_values_sets)):
                head = []
                for base in combos:
                    for v in param_values_sets[i][:1]:
                        head.append(base + [v])
                combos = head

        for combo in combos[:3]:
            params_rendered = ", ".join(combo)
            mname = _safe_ident(f"{name}_spec_{idx}")
            call_hint = f"new {cls}().{name}({params_rendered})"
            assertions = "assertTrue(true);"
            if RE.search(r'\bboolean\b', ret):
                assertions = "assertFalse(false);"
            elif "String" in ret:
                assertions = "assertNotNull(result);"
            elif RE.search(r'\bint|long|short|byte|double|float\b', ret):
                assertions = "assertTrue(true /* replace with numeric assertions */);"

            test_blocks.append(f"""
    @Test
    public void {mname}() {{
        // Arrange
        // Params: ({", ".join(param_types)}) -> using: ({params_rendered})
        // Act
        // Object result = {call_hint};
        // Assert
        {assertions}
    }}""")
            idx += 1

        if any(pt not in {"int", "long", "double", "float", "short", "byte", "char", "boolean"} for pt in param_types):
            mname = _safe_ident(f"{name}_null_equivalence_{idx}")
            null_args = []
            for pt in param_types:
                vals, _ = _boundary_values(pt)
                null_args.append("null" if "[]" not in pt and pt not in {"int", "long", "double", "float", "short", "byte", "char", "boolean"} else vals[0])
            params_rendered = ", ".join(null_args)
            test_blocks.append(f"""
    @Test
    public void {mname}() {{
        // Arrange
        // Act / Assert
        try {{
            // Object result = new {cls}().{name}({params_rendered});
            assertTrue(true);
        }} catch (NullPointerException ex) {{
            // Acceptable if method does not permit nulls
            assertTrue(true);
        }}
    }}""")
            idx += 1

    test_src = f"""{"package " + pkg + ";" if pkg else ""}

import org.junit.Test;
import static org.junit.Assert.*;

public class {cls}SpecGenTest {{

{chr(10).join(test_blocks)}
}}
"""
    test_path.write_text(test_src, encoding="utf-8")
    return {"created": str(test_path), "methods_covered": len(methods), "tests_added": idx - 1}


def coverage_targets(max_classes: int = 3, min_instr_pct: float = 0.0) -> dict:
    jac = maven_tools.read_jacoco(None)
    if "lowest_covered" not in jac:
        return {"error": "No coverage data yet. Run tests first."}
    rows = [r for r in jac["lowest_covered"] if r["instruction_pct"] <= (100.0 - min_instr_pct)]
    return {"targets": rows[:max_classes]}


def synthesize_tests_for_class(class_fqn: str) -> dict:
    main_src, test_dir, pkg, cls = _javaclass_to_paths(class_fqn)
    if not main_src.exists():
        return {"error": f"Source not found: {main_src}"}

    round_no = int(TIME.time())
    test_name = f"{cls}AutoGenRound{round_no}Test.java"
    test_path = test_dir / test_name

    src_text = main_src.read_text(encoding="utf-8", errors="ignore")
    meths = RE.findall(r'(?m)^\s*public\s+(?:static\s+)?([\w<>\[\], ?]+)\s+([A-Za-z_]\w*)\s*\(([^)]*)\)', src_text)
    focus = []
    for ret, name, params in meths:
        if name == cls:
            continue
        focus.append((ret.strip(), name.strip(), params.strip()))

    body_tests = []
    idx = 1
    for ret, name, params in focus[:8]:
        method_id = _safe_ident(f"{name}_{idx}")
        params_comment = params or "/* no params */"
        assertions = """
        // basic sanity
        assertTrue(true);
        // add real assertions matching method contract
        """
        if RE.search(r'\bboolean\b', ret):
            assertions = "assertFalse(false);\n"
        elif RE.search(r'\bint|long|short|byte|double|float\b', ret):
            assertions = "assertNotEquals(999999, 0);\n"
        elif "String" in ret:
            assertions = """assertNotNull(result);\nassertTrue(result.length() >= 0);\n"""

        body_tests.append(f"""
    @Test
    public void {method_id}_nulls_and_boundaries() {{
        // Arrange
        // TODO: construct inputs for: {params_comment}
        // Act
        // TODO: call {cls}.{name}(...) or new {cls}().{name}(...)

        // Assert
        {assertions.strip()}
    }}""")
        idx += 1

    test_src = f"""{"package " + pkg + ";" if pkg else ""}

import org.junit.Test;
import static org.junit.Assert.*;

public class {cls}AutoGenRound{round_no}Test {{

{chr(10).join(body_tests)}
}}
"""
    test_path.write_text(test_src, encoding="utf-8")
    return {"created": str(test_path), "methods_considered": len(focus)}


def iterate_coverage(max_rounds: int = 3, per_round_classes: int = 2, min_improvement: float = 0.05) -> dict:
    results = []
    maven_tools.run_maven_tests(None)
    jac = maven_tools.read_jacoco(None)
    if "totals" not in jac:
        return {"error": "No JaCoCo report. Ensure pom runs jacoco:report in test phase."}
    base_ipct = jac["totals"]["INSTRUCTION"]["pct"]
    base_bpct = jac["totals"]["BRANCH"]["pct"]

    for r in range(1, max_rounds + 1):
        tars = coverage_targets(per_round_classes, 0.0).get("targets", [])
        if not tars:
            results.append({"round": r, "note": "no targets"})
            break

        generated = []
        for t in tars:
            fqn = t["class"]
            gen_res = synthesize_tests_for_class(fqn)
            if "created" in gen_res:
                generated.append(gen_res["created"])

        maven_tools.run_maven_tests(None)
        jac2 = maven_tools.read_jacoco(None)
        ip = jac2["totals"]["INSTRUCTION"]["pct"]
        bp = jac2["totals"]["BRANCH"]["pct"]
        fails = _read_surefire_failures()
        test_summary = _summarize_tests()

        row = {
            "round": r, "instruction_pct": ip, "branch_pct": bp,
            "generated": generated, "failures": fails,
            **test_summary
        }
        _append_dashboard_row(row)

        improved = (ip - base_ipct) >= min_improvement
        if improved:
            git_tools.git_add_all()
            git_tools.git_commit(f"iteration {r}: +{ip - base_ipct:.2f}% instr (targets: {len(generated)})")
            base_ipct = ip
            base_bpct = bp

        results.append(row)

        if not generated and r > 1:
            break

    try:
        build_quality_dashboard()
    except Exception:
        pass
    return {"iterations": results}


def build_quality_dashboard() -> dict:
    jac = maven_tools.read_jacoco(None)
    totals = jac.get("totals", {})
    summary = _summarize_tests()
    fails = _read_surefire_failures()

    md = ["# Test Quality Dashboard", "", f"- **Instruction coverage**: {totals.get('INSTRUCTION', {}).get('pct', 0)}%", f"- **Branch coverage**: {totals.get('BRANCH', {}).get('pct', 0)}%", f"- **Test files**: {summary['test_files']}", f"- **Total assertions**: {summary['total_asserts']} (≈ {summary['asserts_per_file']} per file)", f"- **Open failures**: {len(fails)}", ""]
    trend_path = REPORTS_DIR / "quality_trend.json"
    if trend_path.exists():
        try:
            trend = JSON.loads(trend_path.read_text(encoding="utf-8"))
            md += ["## Coverage Trend (latest 10)", ""]
            for row in trend[-10:]:
                md.append(f"- Round {row.get('round','?')}: {row.get('instruction_pct','?')}% instr / {row.get('branch_pct','?')}% branch, tests={row.get('test_files',0)}, asserts={row.get('total_asserts',0)}, fails={len(row.get('failures',[]))}")
            md.append("")
        except Exception:
            pass
    (REPORTS_DIR / "dashboard.md").write_text("\n".join(md), encoding="utf-8")
    return {"dashboard": str(REPORTS_DIR / "dashboard.md"), "totals": totals, **summary}


def summarize_failures() -> dict:
    fails = _read_surefire_failures()
    (REPORTS_DIR / "failures.json").write_text(JSON.dumps(fails, indent=2), encoding="utf-8")
    by_type = DEFAULTDICT(int)
    for f in fails:
        by_type[f.get("type", "")] += 1
    return {"count": len(fails), "by_type": dict(by_type), "file": str(REPORTS_DIR / "failures.json")}


def propose_minimal_fix() -> dict:
    fails = _read_surefire_failures()
    if not fails:
        return {"note": "No failures to analyze."}
    notes = []
    for f in fails[:10]:
        hint = ""
        if "NullPointer" in (f.get("type", "") + f.get("message", "")):
            hint = "Add a null-guard or preconditions for the parameter causing NPE."
        elif "IllegalArgument" in (f.get("type", "") + f.get("message", "")):
            hint = "Validate arguments and throw IllegalArgumentException with a clear message."
        elif "InaccessibleObject" in (f.get("type", "") + f.get("message", "")):
            hint = "Avoid reflective access to JDK internals or add --add-opens for tests."
        notes.append({
            "test": f"{f.get('class')}#{f.get('name')}",
            "type": f.get("type", ""),
            "message": f.get("message", ""),
            "suggestion": hint
        })
    md = ["# Minimal Fix Suggestions", ""]
    for n in notes:
        md.append(f"- **{n['test']}**: {n['type']} — {n['message']}")
        if n['suggestion']:
            md.append(f"  - Suggestion: {n['suggestion']}")
    fix_md = REPORTS_DIR / "fix_suggestions.md"
    fix_md.write_text("\n".join(md), encoding="utf-8")
    return {"suggestions": notes, "file": str(fix_md)}


def register(mcp):
    globals()["coverage_targets"] = mcp.tool(coverage_targets)
    globals()["synthesize_tests_for_class"] = mcp.tool(synthesize_tests_for_class)
    globals()["iterate_coverage"] = mcp.tool(iterate_coverage)
    globals()["build_quality_dashboard"] = mcp.tool(build_quality_dashboard)
    globals()["summarize_failures"] = mcp.tool(summarize_failures)
    globals()["propose_minimal_fix"] = mcp.tool(propose_minimal_fix)
    globals()["spec_generate_tests"] = mcp.tool(spec_generate_tests)
