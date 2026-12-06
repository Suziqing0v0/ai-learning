# AI 基础 2.0 · 第 2 周 第 1 节（week02 / day03，方案 2：只写核心 5–8 行）
# 目标：外层遍历、容错、统计和落盘由 pdf_tools.run_folder_import 承担；你只需在 extract_page_chunks 中完成单页切段与字段组装

from pathlib import Path
from pdf_tools import clean_block_text, run_folder_import

PAPERS_DIR = Path(r"D:\ai-learning\paper-evidence\papers")
OUT_JSON = Path(r"D:\ai-learning\paper-evidence\data\chunks.json")
EXCLUDE_FILES = {"A类论文.pdf"}


def extract_page_chunks(
    pdf_path: Path,
    page_no: int,
    blocks: list[tuple],
) -> list[dict]:
    """核心学习区：从单页排版块中筛选有效文字块、清洗文本并组装为段落字典列表。"""
    chunks = []
    # TODO: 在下面写你的核心 5–8 行
    for block in blocks:
        x0,y0,x1,y1,raw_text,block_no,block_type = block
        if block_type == 0:
            text = clean_block_text(raw_text)
            if len(text) >= 20:
                chunk = {
                    "chunk_id": f"{pdf_path.stem}_p{page_no}_b{block_no}",
                    "paper": pdf_path.name,
                    "page_no": page_no,
                    "text": text
                }
                chunks.append(chunk)

    return chunks


if __name__ == "__main__":
    run_folder_import(
        papers_dir=PAPERS_DIR,
        out_json=OUT_JSON,
        page_extractor=extract_page_chunks,
        exclude=EXCLUDE_FILES,
    )
