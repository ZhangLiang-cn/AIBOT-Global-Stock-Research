#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AIBOT 全球股票研究 WorkBuddy Skill 的命令行桥接器。

标准库实现统一安装、注册表查询、真实取数、研究与 MCP 接口。
完整的研究数据端点和算法代码由固定版本的上游仓库提供；首次 setup 需联网。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
import zipfile

VERSION = "1.0.2"
REPOSITORIES = {
    "a-stock-data": {
        "owner": "simonlin1212",
        "sha": "cb57c7aba720380b48a11dd065c6db57a2c39db9",
        "license": "Apache-2.0",
    },
    "global-stock-data": {
        "owner": "simonlin1212",
        "sha": "b979239701964eb2f594564e75ed0e4f0fac9315",
        "license": "Apache-2.0",
    },
    "Vibe-Research": {
        "owner": "simonlin1212",
        "sha": "db3a7c60afcb643abdf36933294765d1cbfc2b9c",
        "license": "MIT",
    },
}
MAX_COMPRESSED = 90 * 1024 * 1024
MAX_UNPACKED = 380 * 1024 * 1024
MAX_FILES = 12000
DEFAULT_HOME = Path.home() / ".aibot-stock-research"


def emit(obj: object) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))


def workspace() -> Path:
    custom = os.getenv("AIBOT_STOCK_HOME", "").strip()
    return Path(custom).expanduser().resolve() if custom else DEFAULT_HOME.resolve()


def root_of(name: str) -> Path:
    return workspace() / "vendor" / name


def vibe_root() -> Path:
    result = root_of("Vibe-Research")
    if not (result / "datasources/registry.json").is_file():
        raise RuntimeError("尚未安装 Vibe-Research。先运行：python scripts/stock.py setup")
    return result


def python_in_venv() -> Path | None:
    root = root_of("Vibe-Research")
    exe = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    return exe if exe.is_file() else None


def safe_extract(zip_path: Path, output: Path, repo: str) -> int:
    """白名单化 ZIP 文件路径，并阻断符号链接与归档炸弹。"""
    total = 0
    count = 0
    with zipfile.ZipFile(zip_path) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_FILES:
            raise ValueError("归档文件数量超过上限")
        prefix = f"{repo}-{REPOSITORIES[repo]['sha']}/"
        for info in infos:
            name = info.filename
            if not name.startswith(prefix):
                raise ValueError("归档目录与固定提交不一致")
            rel = name[len(prefix):]
            if not rel:
                continue
            pp = PurePosixPath(rel)
            if pp.is_absolute() or ".." in pp.parts or "\\" in rel or ":" in rel or "\x00" in rel:
                raise ValueError("归档包含危险路径")
            # UNIX symlink type: 0120000
            if ((info.external_attr >> 16) & 0o170000) == 0o120000:
                raise ValueError("归档包含符号链接")
            total += info.file_size
            count += 1
            if total > MAX_UNPACKED:
                raise ValueError("归档解压大小超过安全上限")
            dest = output.joinpath(*pp.parts)
            if info.is_dir():
                dest.mkdir(parents=True, exist_ok=True)
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as src, dest.open("wb") as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
    return count


def fetch_archive(name: str, refresh: bool = False) -> dict:
    repo = REPOSITORIES[name]
    dest = root_of(name)
    marker = dest / ".aibot-source.json"
    if marker.exists() and not refresh:
        try:
            old = json.loads(marker.read_text(encoding="utf-8"))
            if old.get("sha") == repo["sha"]:
                return {"name": name, "result": "already_installed", "commit": repo["sha"]}
        except (ValueError, OSError):
            pass
    # 没有自动执行下载源内的脚本;只将固定提交的归档写入私有工作目录。
    url = f"https://codeload.github.com/{repo['owner']}/{name}/zip/{repo['sha']}"
    workspace().mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="aibot-stock-") as td:
        tmp = Path(td)
        package = tmp / "archive.zip"
        request = urllib.request.Request(url, headers={"User-Agent": "AIBOT-WorkBuddy-Stock-Skill/1.0 (+GitHub pinned source)"})
        h = hashlib.sha256()
        nbytes = 0
        with urllib.request.urlopen(request, timeout=60) as response, package.open("wb") as out:
            while True:
                block = response.read(1024 * 1024)
                if not block:
                    break
                nbytes += len(block)
                if nbytes > MAX_COMPRESSED:
                    raise ValueError("ZIP 超过下载安全上限")
                h.update(block)
                out.write(block)
        staging = tmp / name
        staging.mkdir()
        files = safe_extract(package, staging, name)
        if not (staging / "LICENSE").is_file():
            raise ValueError("上游归档缺少 LICENSE，拒绝安装")
        if name == "Vibe-Research" and not (staging / "datasources/registry.json").is_file():
            raise ValueError("Vibe-Research 缺少注册表")
        if name != "Vibe-Research" and not (staging / "SKILL.md").is_file():
            raise ValueError("上游 Skill 文档缺失")
        metadata = {"name": name, "sha": repo["sha"], "archive_sha256": h.hexdigest(),
                    "source": f"https://github.com/{repo['owner']}/{name}",
                    "license": repo["license"], "installed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        (staging / ".aibot-source.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            if refresh:
                # 不删除私有 .local 与 .venv;使用 refresh 时必须先人工备份；默认不覆盖已有内容。
                raise RuntimeError(f"{dest} 已存在。为保护配置和用户数据，拒绝覆盖。请自行备份、迁出后重试。")
            raise RuntimeError(f"{dest} 已存在但版本不匹配。请人工检查，不自动覆盖。")
        shutil.move(str(staging), str(dest))
    return {"name": name, "result": "downloaded", "commit": repo["sha"],
            "archive_sha256": metadata["archive_sha256"], "archive_bytes": nbytes, "files": files}


def run_command(cmd: list[str], cwd: Path, *, timeout: int = 900, report_log: bool = False) -> int:
    env = dict(os.environ)
    env.update({"PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
    if report_log:
        logs = workspace() / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        log_path = logs / (time.strftime("%Y%m%d_%H%M%S") + "_research.log")
        with log_path.open("w", encoding="utf-8") as out:
            try:
                result = subprocess.run(cmd, cwd=cwd, env=env, stdout=out, stderr=subprocess.STDOUT, timeout=timeout, check=False)
            except subprocess.TimeoutExpired:
                emit({"status": "timeout", "log": str(log_path), "explanation": "研究超时，无法认定研究完成；以真实运行状态和报告为准"})
                return 124
        tail = log_path.read_text(encoding="utf-8", errors="replace")[-3000:]
        emit({"exit_code": result.returncode, "log": str(log_path), "log_tail": tail,
              "message": "仅当研究产物通过 Vibe Research gate / validator 时才能视为完成"})
        return result.returncode
    result = subprocess.run(cmd, cwd=cwd, env=env, timeout=timeout, check=False)
    return result.returncode


def cmd_setup(args: argparse.Namespace) -> int:
    if (args.with_data_deps or args.with_workbench) and sys.version_info < (3, 11):
        emit({"status": "failed", "error": "requires_python_3_11_or_newer", "actual": sys.version.split()[0]})
        return 3
    if args.plan:
        emit({"skill_version": VERSION, "repositories": REPOSITORIES,
              "target": str(workspace() / "vendor"), "downloads_require_network": True,
              "python_dependencies": bool(args.with_data_deps or args.with_workbench),
              "node_dependencies": bool(args.with_workbench),
              "permissions": "首次联网下载固定上游代码及依赖；仅 --with-workbench 运行上游安装器"})
        return 0
    statuses = []
    try:
        for name in ("a-stock-data", "global-stock-data", "Vibe-Research"):
            statuses.append(fetch_archive(name))
    except (OSError, RuntimeError, ValueError, urllib.error.URLError, zipfile.BadZipFile) as exc:
        emit({"status": "failed", "repos": statuses, "error": str(exc), "next": "核对 Github 网络并重试 setup；不会假报完成"})
        return 3
    emit({"status": "downloaded", "repos": statuses, "home": str(workspace())})
    if args.with_workbench:
        root = vibe_root()
        if os.name == "nt":
            cmd = ["cmd.exe", "/c", str(root / "scripts/setup-windows.cmd")]
        else:
            cmd = ["bash", str(root / "scripts/setup")]
        emit({"action": "upstream_setup", "command": cmd, "note": "调用上游安装器将安装 Python 与 Node 依赖"})
        return run_command(cmd, root, timeout=1800)
    if args.with_data_deps:
        root = vibe_root()
        py = python_in_venv()
        if py is None:
            emit({"step": "creating_venv", "python": sys.executable})
            result = run_command([sys.executable, "-m", "venv", str(root / ".venv")], root, timeout=180)
            if result:
                return result
            py = python_in_venv()
            if py is None:
                emit({"error": "创建 venv 后未找到 python"})
                return 3
        dep = root / ".agents/skills/data-access/scripts/requirements.txt"
        emit({"step": "install_python_deps", "requirements": str(dep)})
        return run_command([str(py), "-m", "pip", "install", "-r", str(dep)], root, timeout=1500)
    return 0


def get_registry() -> list[dict]:
    path = vibe_root() / "datasources/registry.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["endpoints"]


def cmd_endpoints(args: argparse.Namespace) -> int:
    entries = get_registry()
    matches = []
    for entry in entries:
        if args.market and args.market.upper() not in [x.upper() for x in entry.get("market", [])]:
            continue
        if args.query and args.query.lower() not in json.dumps({k:entry.get(k) for k in ("id","title","layer","source")}, ensure_ascii=False).lower():
            continue
        if not args.include_disabled and not entry.get("enabled", True):
            continue
        matches.append({k:entry.get(k) for k in ("id", "title", "market", "layer", "source", "compliance", "enabled", "auth_env", "symbol_kind")})
    emit({"total": len(entries), "matched": len(matches), "endpoints": matches[:args.limit],
          "truncated": len(matches) > args.limit})
    return 0


def cmd_fetch(args: argparse.Namespace) -> int:
    registry = {x["id"]:x for x in get_registry()}
    ep = registry.get(args.endpoint)
    if not ep:
        emit({"error": "unknown_endpoint", "next": "先运行 endpoints 查找真实 endpoint id"})
        return 2
    if not ep.get("enabled", True):
        emit({"error": "disabled_endpoint", "reason": ep.get("disabled_reason"), "next": "选择合规可用的其他来源"})
        return 2
    if args.market and args.market.upper() not in [m.upper() for m in ep.get("market", [])]:
        emit({"error": "market_mismatch", "endpoint_markets": ep.get("market")})
        return 2
    try:
        extra = json.loads(args.args)
        if not isinstance(extra, dict):
            raise ValueError("参数须为 JSON 对象")
    except ValueError as exc:
        emit({"error": "invalid_json_args", "detail": str(exc)})
        return 2
    # 控制目标目录防止目录遍历；用户自定义的 --out 允许显式绝对路径但不删除/覆盖。
    dest = Path(args.out).expanduser().resolve() if args.out else (workspace() / "runs" / f"fetch_{int(time.time())}_{uuid.uuid4().hex[:8]}")
    if dest.exists() and any(dest.iterdir()):
        emit({"error": "output_exists", "path": str(dest), "next": "使用空目录，避免覆盖已有数据"})
        return 2
    dest.mkdir(parents=True, exist_ok=True)
    root = vibe_root()
    src = root / ".agents/skills/data-access/scripts"
    py = python_in_venv() or Path(sys.executable)
    # 委托上游注册表驱动执行器：保留原始抓取字节/证据/字段口径，不自造行情。
    cmd = [str(py), str(src / "fetch_endpoint.py"), "--endpoint", args.endpoint,
           "--symbol", args.symbol, "--args", json.dumps(extra, ensure_ascii=False),
           "--out-dir", str(dest), "--timeout", str(args.timeout)]
    env = dict(os.environ)
    env.update({"PYTHONUTF8":"1", "PYTHONIOENCODING":"utf-8"})
    try:
        result = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=args.timeout + 90, check=False)
    except subprocess.TimeoutExpired:
        emit({"status": "failed", "error": "timeout", "out_dir": str(dest)})
        return 3
    report = dest / "fetch" / f"{args.endpoint}.json"
    if not report.is_file():
        emit({"status": "failed", "error": "no_report", "exit_code": result.returncode,
              "stderr_tail": result.stderr[-1200:], "stdout_tail": result.stdout[-1000:], "out_dir": str(dest)})
        return 3
    try:
        data = json.loads(report.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        emit({"status": "failed", "error": "bad_report", "detail": str(exc), "out_dir": str(dest)})
        return 3
    status = data.get("status")
    evidence = data.get("evidence") or []
    payload = {"status": status, "endpoint": args.endpoint, "symbol": data.get("symbol"),
               "market": data.get("market"), "fetched_at": data.get("fetched_at"),
               "primary_source": data.get("primary_source"), "evidence_count": len(evidence),
               "evidence_preview": evidence[:min(args.preview, 10)], "missing": data.get("missing"),
               "errors": data.get("errors"), "report_file": str(report), "raw_dir": str(dest / "raw"),
               "upstream_exit_code": result.returncode}
    emit(data if args.full else payload)
    if status == "ok": return 0
    if status == "partial": return 2
    return 3


def cmd_research(args: argparse.Namespace) -> int:
    root = vibe_root()
    if shutil.which("node") is None:
        emit({"error":"node_missing", "next":"先安装 Node.js 22.18+ 并运行 setup --with-workbench"})
        return 3
    if not (root / "orchestrator/node_modules").is_dir():
        emit({"error":"workbench_not_prepared", "next":"先运行 setup --with-workbench"})
        return 3
    if args.market.upper() not in {"SH", "SZ", "BJ", "HK", "US"}:
        emit({"error": "invalid_market"})
        return 2
    if not re.fullmatch(r"[A-Za-z0-9.\-]{1,24}", args.symbol):
        emit({"error": "invalid_symbol"})
        return 2
    py = python_in_venv()
    if py is None:
        emit({"error": "python_venv_missing", "next": "先运行 setup --with-workbench"})
        return 3
    cmd = ["node", str(root / "orchestrator/src/run.ts"), "--symbol", args.symbol,
           "--market", args.market.upper(), "--provider", args.provider, "--python", str(py)]
    emit({"action": "research", "symbol": args.symbol, "market": args.market, "provider": args.provider,
          "note": "研究可能消耗订阅/API 额度，需由用户明确授权；拒绝伪造完成状态"})
    return run_command(cmd, root, timeout=args.timeout, report_log=True)


def cmd_workbench(args: argparse.Namespace) -> int:
    root = vibe_root()
    cmd = [str(root / "scripts/start.cmd")] if os.name == "nt" else ["bash", str(root / "scripts/start")]
    if not args.launch:
        emit({"command": cmd, "cwd": str(root), "note": "运行前请执行 setup --with-workbench；Windows 会启动浏览器工作台，默认端口 5930（占用时动态变更）"})
        return 0
    if not (root / "orchestrator/node_modules").is_dir():
        emit({"error":"workbench_not_prepared", "next":"运行 setup --with-workbench"})
        return 3
    logs = workspace() / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    logfile = logs / (time.strftime("%Y%m%d_%H%M%S")+"_workbench.log")
    with logfile.open("w", encoding="utf-8") as file:
        if os.name == "nt":
            proc = subprocess.Popen(cmd, cwd=root, stdin=subprocess.DEVNULL, stdout=file, stderr=subprocess.STDOUT,
                                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
        else:
            proc = subprocess.Popen(cmd, cwd=root, stdin=subprocess.DEVNULL, stdout=file, stderr=subprocess.STDOUT, start_new_session=True)
    emit({"status": "spawned_not_verified", "pid": proc.pid, "log": str(logfile),
          "next": "查看日志确认健康检查通过、获得实际页面地址；启动进程并不代表页面已经就绪"})
    return 0


def cmd_mcp(args: argparse.Namespace) -> int:
    root = vibe_root()
    server = root / "orchestrator/src/mcp.ts"
    emit({"mcpServers": {"vibe-research": {"command": "node", "args": [str(server)]}},
          "note": "需先 setup --with-workbench；这是连接器配置参考，不会替用户自动登记 MCP，也不会启动研究"})
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    repos = {}
    for name, r in REPOSITORIES.items():
        path = root_of(name)
        meta_file = path / ".aibot-source.json"
        try:
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
            is_valid = meta.get("sha") == r["sha"] and (path / "LICENSE").is_file()
        except (OSError, ValueError):
            meta, is_valid = {}, False
        repos[name] = {"installed": is_valid, "path": str(path), "commit": r["sha"],
                       "license": r["license"], "archive_sha256": meta.get("archive_sha256")}
    vibe = root_of("Vibe-Research")
    has_registry = (vibe / "datasources/registry.json").is_file()
    count = None
    if has_registry:
        try: count = len(json.loads((vibe / "datasources/registry.json").read_text(encoding="utf-8"))["endpoints"])
        except (OSError, ValueError, KeyError): pass
    emit({"version": VERSION, "home": str(workspace()), "python": sys.version.split()[0],
          "node": shutil.which("node"), "pip_venv": str(python_in_venv()) if python_in_venv() else None,
          "vibe_endpoint_count": count, "repositories": repos,
          "installed": all(x["installed"] for x in repos.values()),
          "next": "若未安装先运行 setup；若需全套研究工作台运行 setup --with-workbench"})
    return 0


def cmd_origins(args: argparse.Namespace) -> int:
    repos = {}
    for n in ("a-stock-data", "global-stock-data"):
        root = root_of(n)
        repos[n] = {"original_skill_file": str(root / "SKILL.md"),
                    "exists": (root / "SKILL.md").is_file(),
                    "license_file": str(root / "LICENSE")}
    repos["Vibe-Research"] = {"upstream_skills": str(root_of("Vibe-Research") / ".agents/skills"),
                                "methodology": str(root_of("Vibe-Research") / "methodology/constitution.md"),
                                "upstream_sources": str(root_of("Vibe-Research") / "datasources/registry.json")}
    emit({"upstreams": repos, "explanation":"仅在 Vibe 注册表已有端点时直接调用；上游两个 SKILL.md 未进入 Vibe 注册表的功能不得伪称已接入，应按原始文档和条款另行调用"})
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="AIBOT 全球股票研究 · WorkBuddy 单技能统一执行入口")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("setup", help="下载固定版本的三个完整上游源码；可选择安装依赖")
    a.add_argument("--plan", action="store_true", help="只展示安装计划，不联网")
    g = a.add_mutually_exclusive_group()
    g.add_argument("--with-data-deps", action="store_true", help="安装 Python 取数依赖")
    g.add_argument("--with-workbench", action="store_true", help="运行上游完整安装器，包含 Python 和 Node 依赖")
    a.set_defaults(func=cmd_setup)
    a = sub.add_parser("status", help="检查上游安装状态，不联网")
    a.set_defaults(func=cmd_status)
    a = sub.add_parser("endpoints", help="查看本机真实端点清单")
    a.add_argument("--market", default="", help="CN/US/HK")
    a.add_argument("--query", default="", help="端点名称、来源等关键词")
    a.add_argument("--include-disabled", action="store_true")
    a.add_argument("--limit", type=int, default=50)
    a.set_defaults(func=cmd_endpoints)
    a = sub.add_parser("fetch", help="真实请求指定端点并输出证据与原始抓取")
    a.add_argument("--endpoint", required=True)
    a.add_argument("--symbol", default="MARKET")
    a.add_argument("--market", default="", help="显式校验市场")
    a.add_argument("--args", default="{}", help='端点额外参数 JSON，如 {"days":90}')
    a.add_argument("--out", help="显式空输出目录；省略自动创建新运行目录")
    a.add_argument("--timeout", type=int, default=30)
    a.add_argument("--preview", type=int, default=5)
    a.add_argument("--full", action="store_true", help="打印完整信封，可能很大")
    a.set_defaults(func=cmd_fetch)
    a = sub.add_parser("research", help="运行 Vibe 六阶段研究（显式选择模型，产生真实运行日志）")
    a.add_argument("--symbol", required=True)
    a.add_argument("--market", required=True)
    a.add_argument("--provider", required=True, help="cli-codebuddy / cli-codex / cli-claude 或已配置的模板ID")
    a.add_argument("--timeout", type=int, default=3600)
    a.set_defaults(func=cmd_research)
    a = sub.add_parser("workbench", help="查看或者启动本机 Web 投研工作台")
    a.add_argument("--launch", action="store_true", help="实际启动工作台")
    a.set_defaults(func=cmd_workbench)
    a = sub.add_parser("mcp-config", help="给出 WorkBuddy 连接 Vibe MCP 服务器的配置参考")
    a.set_defaults(func=cmd_mcp)
    a = sub.add_parser("origins", help="三个上游的完整 Skill/源码所在位置")
    a.set_defaults(func=cmd_origins)
    return p


def main() -> int:
    p = build_parser()
    args = p.parse_args()
    try:
        if args.cmd == "endpoints" and not 1 <= args.limit <= 1000:
            raise ValueError("--limit 必须在 1 到 1000 之间")
        if args.cmd == "fetch" and not 0 <= args.preview <= 10:
            raise ValueError("fetch --preview 必须在 0 到 10 之间")
        if args.cmd == "fetch" and not 3 <= args.timeout <= 180:
            raise ValueError("fetch --timeout 必须在 3 到 180 之间")
        if args.cmd == "research" and not 60 <= args.timeout <= 14400:
            raise ValueError("research --timeout 必须在 60 到 14400 之间")
        return args.func(args)
    except (RuntimeError, OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        emit({"status":"failed", "error": str(exc), "suggestion":"先运行 status / setup；不要把错误当作无数据"})
        return 3


if __name__ == "__main__":
    sys.exit(main())
