"""第 5-3 节演示：单页真实 PDF 跳页 + 原句三级高亮与降级验证（0 API 调用）。"""

from __future__ import annotations

import sys
from pathlib import Path

PAPER_EVIDENCE_DIR = Path(r"D:\ai-learning\paper-evidence")
if str(PAPER_EVIDENCE_DIR) not in sys.path:
    sys.path.insert(0, str(PAPER_EVIDENCE_DIR))

from pdf_highlight import render_highlighted_page  # noqa: E402


def main() -> None:
    pdf_path = PAPER_EVIDENCE_DIR / "papers" / "01_west2023_gpt4_fci_2303.17012.pdf"
    out_dir = PAPER_EVIDENCE_DIR / "data"

    cases = [
        (
            "Case 1 · 整句直搜命中（含 ﬁ 连字）",
            2,
            "GPT-4, by contrast, achieved a staggering 28/30 on its ﬁrst attempt, missing items 19 and 26.",
            out_dir / "highlight_case1_sentence.png",
        ),
        (
            "Case 2 · 局部扰动触发短词组滑窗回退",
            2,
            "GPT-4, by contrast, achieved a staggering 28/30 on its first_typo_word, missing items 19 and 26.",
            out_dir / "highlight_case2_phrases.png",
        ),
        (
            "Case 3 · 无法匹配原文时温柔降级（仅跳页不崩溃）",
            2,
            "∑Ψ(x,t) = ∫φ_quantum_nonexistent dx",
            out_dir / "highlight_case3_fallback.png",
        ),
    ]

    print("=== 第 5-3 节：真实 PDF 单页跳页与原句高亮三类对照 ===\n")
    for title, page_no, quote, out_png in cases:
        res = render_highlighted_page(pdf_path, page_no=page_no, quote=quote, out_png=out_png)
        print(f"[{title}]")
        print(f"  论文/页码 : {res['paper']} | 第 {res['page_no']} / {res['total_pages']} 页")
        print(f"  匹配模式  : {res['match_mode']} | 高亮矩形数: {res['highlight_count']}")
        print(f"  提示信息  : {res['message']}")
        print(f"  渲染图片  : {res['out_png']}\n")


if __name__ == "__main__":
    main()
