"""第 2 周第 1 节独立工具零件：目录扫描、断词清洗、UTF-8 JSON 保存与文件夹导入调度。"""

from collections.abc import Callable
import json
import re
from pathlib import Path
import pymupdf


def list_target_pdfs(
    papers_dir: Path,
    exclude: set[str] | None = None,
) -> list[Path]:
    """返回目录下按文件名排序的目标 PDF 列表（排除指定文件名）。

    输入:
        papers_dir (Path): 论文 PDF 所在目录路径。
        exclude (set[str] | None): 需要排除的文件名集合，默认 None（不排除）。
    返回:
        list[Path]: 排序后的 PDF 文件路径列表。
    异常:
        FileNotFoundError: 当 papers_dir 不存在时抛出。
    """
    if not papers_dir.exists():
        raise FileNotFoundError(f"找不到论文目录：{papers_dir}")
    skip = exclude or set()
    return [
        path
        for path in sorted(papers_dir.glob("*.pdf"))
        if path.name not in skip
    ]


def clean_block_text(raw_text: str) -> str:
    """修复英文行尾连字符断词，并将换行与多余空白压成单空格。

    输入:
        raw_text (str): PyMuPDF 文本块原始字符串。
    返回:
        str: 清洗后的单段文本。
    """
    step1 = re.sub(r"([a-zA-Z])-\n([a-z])", r"\1\2", raw_text)
    return re.sub(r"\s+", " ", step1).strip()


def save_json(data: list[dict] | dict, out_path: Path) -> None:
    """将数据保存为 UTF-8 编码、可读缩进的 JSON 文件。

    输入:
        data (list[dict] | dict): 待保存的字典或字典列表。
        out_path (Path): 输出 JSON 文件路径（若父目录不存在会自动创建）。
    返回:
        None
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def run_folder_import(
    papers_dir: Path,
    out_json: Path,
    page_extractor: Callable[[Path, int, list[tuple]], list[dict]],
    exclude: set[str] | None = None,
) -> list[dict]:
    """外层工程调度：扫描目录、逐篇打开 PDF、统计空短页、打印汇总并保存 JSON。

    输入:
        papers_dir (Path): 论文 PDF 所在目录。
        out_json (Path): 输出 JSON 文件路径。
        page_extractor (Callable): 处理单页文本块的核心函数，签名为
            (pdf_path: Path, page_no: int, blocks: list[tuple]) -> list[dict]。
        exclude (set[str] | None): 排除的文件名集合。
    返回:
        list[dict]: 所有论文提取并汇总后的段落列表。
    """
    try:
        pdf_paths = list_target_pdfs(papers_dir, exclude=exclude)
    except FileNotFoundError as exc:
        print(exc)
        return []

    if not pdf_paths:
        print(f"目录中没有可导入的 PDF：{papers_dir}")
        return []

    print(f"导入目录: {papers_dir}（共发现 {len(pdf_paths)} 篇目标论文）")
    all_chunks: list[dict] = []
    imported_papers = 0

    for pdf_path in pdf_paths:
        try:
            with pymupdf.open(pdf_path) as doc:
                total_pages = len(doc)
                paper_chunks: list[dict] = []
                skipped_pages = 0

                for page in doc:
                    page_chunks = page_extractor(
                        pdf_path,
                        page.number + 1,
                        page.get_text("blocks"),
                    )
                    if not page_chunks:
                        skipped_pages += 1
                    else:
                        paper_chunks.extend(page_chunks)
        except Exception as exc:
            print(f"[跳过] {pdf_path.name} 读取失败: {exc}")
            continue

        imported_papers += 1
        all_chunks.extend(paper_chunks)
        print(
            f"- {pdf_path.name}: {total_pages} 页 | "
            f"生成 {len(paper_chunks)} 段 | 跳过空/短页 {skipped_pages} 页"
        )

    save_json(all_chunks, out_json)
    print(
        f"总计: 导入 {imported_papers} 篇论文 | 共 {len(all_chunks)} 个段落 | "
        f"已保存至 {out_json}"
    )
    return all_chunks
