"""只读本地环境自检脚本（不输出任何 API Key 明文）。"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def check_item(label: str, ok: bool, detail: str) -> bool:
    """Print one check result line and return whether it passed."""
    status = "OK  " if ok else "WARN"
    print(f"[{status}] {label}: {detail}")
    return ok


def main() -> int:
    """Run read-only environment checks for ai-learning."""
    print("=== AI Learning 本地环境自检 ===")
    all_ok = True

    py_exe = Path(sys.executable)
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    all_ok &= check_item(
        "Python 路径与版本",
        str(py_exe).lower().startswith("d:\\python312"),
        f"{py_exe} (Python {py_ver}; 期望 D:\\Python312\\python.exe)",
    )

    for var in ("PYTHONUTF8", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
        val = os.environ.get(var)
        all_ok &= check_item(
            f"环境变量 {var}",
            val == "1",
            f"当前={val!r} (期望 '1')",
        )

    hf_home = os.environ.get("HF_HOME")
    hf_on_d = bool(hf_home) and hf_home.lower().startswith("d:\\")
    all_ok &= check_item(
        "环境变量 HF_HOME",
        hf_on_d,
        f"当前={hf_home!r} (期望 D 盘路径，如 D:\\ai-learning\\hf-cache)",
    )

    hf_endpoint = os.environ.get("HF_ENDPOINT")
    all_ok &= check_item(
        "环境变量 HF_ENDPOINT",
        bool(hf_endpoint) and "hf-mirror.com" in hf_endpoint,
        f"当前={hf_endpoint!r} (推荐 https://hf-mirror.com)",
    )

    has_deepseek = bool(os.environ.get("DEEPSEEK_API_KEY"))
    all_ok &= check_item(
        "环境变量 DEEPSEEK_API_KEY",
        has_deepseek,
        "已设置" if has_deepseek else "未设置（调用 DeepSeek 前须在用户级环境变量配置）",
    )

    has_openai = bool(os.environ.get("OPENAI_API_KEY"))
    all_ok &= check_item(
        "环境变量 OPENAI_API_KEY（禁止设置）",
        not has_openai,
        "未设置（安全）" if not has_openai else "已设置！可能覆盖本机 CC Switch 配置，请排查",
    )

    repo_root = Path(__file__).resolve().parent.parent
    for label, path in (
        ("主控规则 AGENTS.md", repo_root / "AGENTS.md"),
        ("实时断点 HANDOFF.md", repo_root / "HANDOFF.md"),
        ("作品仓库 super-ppt/AGENTS.md", Path(r"D:\ai-learning\super-ppt\AGENTS.md")),
    ):
        all_ok &= check_item(label, path.exists(), str(path))

    print("================================")
    if all_ok:
        print("结论：全部检查通过。")
    else:
        print("结论：存在 WARN 项（提示：若当前 Shell 未加载用户级环境变量，可重开终端或按需补配）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
