# AI 基础 2.0 · 第 1 周 第 1 节（week01 / day01）：单篇文字型 PDF 逐页抽字与双页码核对
# 目标：读取 D:\ai-learning\paper-evidence\papers\ 下的一篇文字型 PDF，逐页抽取文字并核对「PDF 文件页序」与「论文印刷页码」
from pathlib import Path
import pymupdf

pdf_path = Path(r"D:\ai-learning\paper-evidence\papers\A类论文.pdf")
with pymupdf.open(pdf_path) as doc:
    print(f"文件: {pdf_path.name} | 总页数: {len(doc)}")
    for page in doc:
        print("文件页序:", page.number + 1, "逻辑页标:", repr(page.get_label()))
        
        text = page.get_text("text")
        print(f"总字符数: {len(text)}")
        char_count = len(text.strip())
        
        if char_count < 20:
            print(f"发现疑为空白或扫描页: [PDF第 {page.number + 1} 页] (字符数={char_count}) ")
        else:
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            print("首行:", repr(lines[0]))
            print("末行:", repr(lines[-1]))