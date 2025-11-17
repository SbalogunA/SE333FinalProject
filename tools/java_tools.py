from pathlib import Path
from tools.common import SRC_MAIN, SRC_TEST, RE, ETREE

# --- Scan a class file and extract public method signatures (simple regex parser) ---
def list_public_methods(class_fqn: str) -> dict:
    parts = class_fqn.split(".")
    java_path = SRC_MAIN / Path(*parts)
    java_file = java_path.with_suffix(".java")
    if not java_file.exists():
        return {"error": f"Source not found: {java_file}"}

    src = java_file.read_text(encoding="utf-8", errors="ignore")

    sig_re = RE.compile(
        r"(?m)^\s*public\s+(?:static\s+)?(?:[\w<>\[\], ?]+)\s+([A-Za-z_]\w*)\s*\(([^)]*)\)\s*(?:throws\s+[^{;]+)?\{?"
    )
    methods = []
    for m_ in sig_re.finditer(src):
        name, params = m_.group(1), m_.group(2).strip()
        if name == parts[-1]:
            continue
        methods.append({"name": name, "params": params})
    return {"class": class_fqn, "methods": methods}


# --- Generate a JUnit 4 file with @Test stubs for every discovered public method ---
def generate_tests_for_class(class_fqn: str, package_override: str | None = None) -> dict:
    res = list_public_methods(class_fqn)
    if "error" in res:
        return res
    methods = res["methods"]
    if not methods:
        return {"warning": f"No public methods found for {class_fqn}"}

    parts = class_fqn.split(".")
    cls = parts[-1]
    pkg = ".".join(parts[:-1])
    test_pkg = package_override or pkg
    test_dir = SRC_TEST / Path(*test_pkg.split("."))
    test_dir.mkdir(parents=True, exist_ok=True)
    test_name = f"{cls}AutoTest.java"
    test_path = test_dir / test_name

    test_methods = []
    for i, m_ in enumerate(methods, start=1):
        params_comment = m_["params"] or "/* no params */"
        test_methods.append(f"""\
    @Test
    public void {m_['name']}_auto_{i}() {{
        // Arrange
        // TODO: construct {cls} and inputs ({params_comment})
        // Act
        // TODO: call {m_['name']}(...)
        // Assert
        assertTrue(true);
    }}""")

    body = f"""\
package {test_pkg};

import org.junit.Test;
import static org.junit.Assert.*;

public class {cls}AutoTest {{

{chr(10).join(test_methods)}
}}
"""
    test_path.write_text(body, encoding="utf-8")
    return {"created": str(test_path), "count": len(methods)}


def generate_junit_test(class_fqn: str, method: str | None = None, package: str | None = None) -> dict:
    parts = class_fqn.split(".")
    cls = parts[-1]
    pkg = ".".join(parts[:-1]) if len(parts) > 1 else (package or "")
    test_pkg_dir = SRC_TEST / Path(*pkg.split(".")) if pkg else SRC_TEST
    test_pkg_dir.mkdir(parents=True, exist_ok=True)
    test_name = f"{cls}Test.java"
    test_path = test_pkg_dir / test_name

    pkg_decl = f"package {pkg};\n\n" if pkg else ""
    body = f"""{pkg_decl}import org.junit.Test;
import static org.junit.Assert.*;

public class {cls}Test {{

    @Test
    public void {(method or 'example')}() {{
        // TODO: arrange/act/assert
        // {cls} obj = new {cls}();
        // assertNotNull(obj);
    }}
}}
"""
    test_path.write_text(body, encoding="utf-8")
    return {"created": str(test_path)}


def register(mcp):
    globals()["list_public_methods"] = mcp.tool(list_public_methods)
    globals()["generate_tests_for_class"] = mcp.tool(generate_tests_for_class)
    globals()["generate_junit_test"] = mcp.tool(generate_junit_test)
