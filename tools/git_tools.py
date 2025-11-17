from pathlib import Path
from tools.common import REPO_ROOT, SUBPROCESS, SHUTIL, DATETIME
from tools import maven_tools


def _run(cmd: list[str], cwd: Path | None = None) -> SUBPROCESS.CompletedProcess:
    return SUBPROCESS.run(
        cmd,
        cwd=str(cwd or REPO_ROOT),
        stdout=SUBPROCESS.PIPE,
        stderr=SUBPROCESS.STDOUT,
        text=True,
    )


def _git_ok() -> bool:
    return _run(["git", "--version"]).returncode == 0


def _gh_ok() -> bool:
    return SHUTIL.which("gh") is not None


def _git_root() -> Path:
    p = _run(["git", "rev-parse", "--show-toplevel"], cwd=REPO_ROOT)
    return Path(p.stdout.strip()) if p.returncode == 0 else REPO_ROOT


def _current_branch() -> str:
    p = _run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=_git_root())
    return p.stdout.strip() if p.returncode == 0 else ""


def git_status() -> dict:
    if not _git_ok():
        return {"error": "git not found on PATH"}

    root = _git_root()
    porcelain = _run(["git", "status", "--porcelain=v1"], cwd=root).stdout.splitlines()
    conflicts = _run(["git", "diff", "--name-only", "--diff-filter=U"], cwd=root).stdout.splitlines()

    staged, unstaged = [], []
    for line in porcelain:
        if not line.strip():
            continue
        x = line[:2]
        path = line[3:].strip()
        if x[0] != " ":
            staged.append(path)
        if x[1] != " ":
            unstaged.append(path)

    clean = (len(staged) == 0 and len(unstaged) == 0 and len(conflicts) == 0)
    return {
        "root": str(root),
        "branch": _current_branch(),
        "clean": clean,
        "staged": staged,
        "unstaged": unstaged,
        "conflicts": conflicts,
    }


def git_add_all() -> dict:
    if not _git_ok():
        return {"error": "git not found on PATH"}
    root = _git_root()

    add = _run(["git", "add", "-A"], cwd=root)
    if add.returncode != 0:
        return {"error": "git add failed", "output": add.stdout}

    exclude_globs = [
        "target/", ".idea/", ".vscode/", ".venv/", "node_modules/",
        "*.iml", "*.class", "*.log", ".DS_Store", "videos/", "site-content/",
    ]
    to_reset = []
    for pat in exclude_globs:
        matched = list(root.glob(pat))
        to_reset.extend(matched)
    if to_reset:
        _run(["git", "reset", "-q", "HEAD", "--", *[str(p.relative_to(root)) for p in to_reset]], cwd=root)

    return git_status()


def _coverage_summary_for_message() -> str:
    xml_path = (REPO_ROOT / "codebase" / "target" / "site" / "jacoco" / "jacoco.xml")
    if not xml_path.exists():
        return "no-coverage"
    res = maven_tools.read_jacoco(str(xml_path))
    if "totals" not in res:
        return "no-coverage"
    t = res["totals"]
    ip = t.get("INSTRUCTION", {}).get("pct", 0.0)
    bp = t.get("BRANCH", {}).get("pct", 0.0)
    return f"{ip:.1f}% instr / {bp:.1f}% branch"


def git_commit(message: str) -> dict:
    if not _git_ok():
        return {"error": "git not found on PATH"}
    root = _git_root()

    cov = _coverage_summary_for_message()
    stamp = DATETIME.datetime.now().strftime("%Y-%m-%d %H:%M")
    final = f"test(coverage): {message} — coverage {cov} ({stamp})"

    proc = _run(["git", "commit", "-m", final], cwd=root)
    out = proc.stdout
    if proc.returncode != 0:
        return {"error": "git commit failed", "output": out}
    return {"message": final, "output": out}


def git_push(remote: str = "origin") -> dict:
    if not _git_ok():
        return {"error": "git not found on PATH"}
    root = _git_root()
    branch = _current_branch() or "HEAD"
    proc = _run(["git", "push", "-u", remote, branch], cwd=root)
    return {"output": proc.stdout, "returncode": proc.returncode, "branch": branch, "remote": remote}


def git_pull_request(base: str, title: str, body: str) -> dict:
    if not _git_ok():
        return {"error": "git not found on PATH"}
    if not _gh_ok():
        return {
            "error": "GitHub CLI (gh) not found",
            "hint": "Install from https://cli.github.com/ and authenticate via 'gh auth login'."
        }
    root = _git_root()
    branch = _current_branch()
    if not branch:
        return {"error": "Cannot detect current branch"}

    args = ["gh", "pr", "create", "--base", base, "--head", branch, "--title", title, "--body", body, "--fill"]
    proc = _run(args, cwd=root)
    out = proc.stdout.strip()
    if proc.returncode != 0:
        return {"error": "gh pr create failed", "output": out}
    return {"url": out, "branch": branch, "base": base}


def git_auto_commit_if_threshold(min_instr_pct: float = 90.0, branch_prefix: str = "coverage") -> dict:
    xml_path = REPO_ROOT / "codebase" / "target" / "site" / "jacoco" / "jacoco.xml"
    if not xml_path.exists():
        return {"error": "No JaCoCo report; run tests first."}
    res = maven_tools.read_jacoco(str(xml_path))
    if "totals" not in res:
        return {"error": "Cannot parse JaCoCo totals."}

    ip = res["totals"].get("INSTRUCTION", {}).get("pct", 0.0)
    if ip < min_instr_pct:
        return {"ok": False, "reason": f"coverage {ip:.2f}% < threshold {min_instr_pct:.2f}%"}

    if not _git_ok():
        return {"error": "git not found on PATH"}

    root = _git_root()
    stamp = DATETIME.datetime.now().strftime("%Y%m%d-%H%M%S")
    branch = f"{branch_prefix}/{stamp}"
    _run(["git", "checkout", "-b", branch], cwd=root)

    git_add_all()
    msg = f"auto: tests / coverage >= {min_instr_pct:.1f}% (now {ip:.1f}%)"
    commit_res = git_commit(msg)
    commit_res["branch"] = branch
    return commit_res


def register(mcp):
    globals()["git_status"] = mcp.tool(git_status)
    globals()["git_add_all"] = mcp.tool(git_add_all)
    globals()["git_commit"] = mcp.tool(git_commit)
    globals()["git_push"] = mcp.tool(git_push)
    globals()["git_pull_request"] = mcp.tool(git_pull_request)
    globals()["git_auto_commit_if_threshold"] = mcp.tool(git_auto_commit_if_threshold)
