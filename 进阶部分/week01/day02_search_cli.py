# AI 基础 2.0 · 第 1 周 第 2–3 节合并（week01 / day02）：原文关键词定位、最小 CLI 与三类用例核对
# 目标：补全 search_pages() 核心检索逻辑，并通过命令行验证明确命中 / 多处命中 / 查不到三种情况

import argparse
from pathlib import Path
import pymupdf

DEFAULT_PDF = Path(r"D:\ai-learning\paper-evidence\papers\A类论文.pdf")


def load_pdf_pages(pdf_path: Path) -> list[dict]:
    """逐页读取 PDF 文字，返回 [{"page_no": int, "text": str}, ...]。"""
    pages = []
    with pymupdf.open(pdf_path) as doc:
        for page in doc:
            pages.append({
                "page_no": page.number + 1,
                "text": page.get_text("text"),
            })
    return pages


def search_pages(pages: list[dict], keyword: str, window: int = 80) -> list[dict]:
    """
    核心学习区（请由你手写实现）：
    在 pages 中按关键词做忽略大小写定位，返回命中列表。

    输入：
        pages: [{"page_no": int, "text": str}, ...]
        keyword: 要搜索的关键词（str）
        window: 关键词前后各截取的上下文字符数（int，默认 80）
    返回：
        [{"page_no": int, "snippet": str}, ...]
    步骤提示：
        1. 空关键词保护：去掉首尾空白后若为空，直接返回 []
        2. 遍历每页，做忽略大小写查找（自行决定：每页只取第 1 处命中，还是找出同页全部命中）
        3. 用 max(0, ...) 和 min(len(text), ...) 安全截取关键词前后 window 字符，并把换行符整理成空格
        4. 将每条命中按 {"page_no": ..., "snippet": ...} 收集并返回
    """
    # TODO: 在这里写你的实现，写完后删掉下面这行 NotImplementedError
    kw = keyword.strip()
    if not kw:
        return []

    hits = []
    for page in pages:
        page_no = page["page_no"]
        text = page["text"]
        kw_lower = kw.lower()
        text_lower = text.lower()

        search_from = 0
        while True:
            pos = text_lower.find(kw_lower, search_from)

            if pos == -1:
                break

            start = max(0, pos - window)
            end = min(len(text), pos + len(kw) + window)
            snippet = text[start:end].replace("\n", " ").strip()
            hits.append({"page_no": page_no, "snippet": snippet})
            search_from = pos + len(kw)

    return hits
    

def print_hits(keyword: str, hits: list[dict], max_hits: int) -> None:
    """打印命中总数与前 max_hits 条结果。"""
    if not hits:
        print(f"未在文档中找到关键词: {keyword!r}")
        return

    print(f"关键词 {keyword!r} 共命中 {len(hits)} 处（最多显示前 {max_hits} 条）：")
    for idx, hit in enumerate(hits[:max_hits], start=1):
        print(f"  {idx}. [PDF第 {hit['page_no']} 页] {hit['snippet']}")


def build_parser() -> argparse.ArgumentParser:
    """构建命令行参数解析器。"""
    parser = argparse.ArgumentParser(description="单篇 PDF 原文关键词定位工具")
    parser.add_argument("keyword", help="要搜索的原文关键词（含空格时请加引号）")
    parser.add_argument("--pdf", type=Path, default=DEFAULT_PDF, help="目标 PDF 文件路径")
    parser.add_argument("--window", type=int, default=80, help="命中前后各截取的字符数")
    parser.add_argument("--max-hits", type=int, default=5, help="最多显示几条命中结果")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if not args.pdf.exists():
        print(f"找不到 PDF 文件：{args.pdf}")
        return 1

    pages = load_pdf_pages(args.pdf)
    hits = search_pages(pages, args.keyword, window=args.window)
    print_hits(args.keyword, hits, max_hits=args.max_hits)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
