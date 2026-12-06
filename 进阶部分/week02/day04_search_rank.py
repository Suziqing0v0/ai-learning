# AI 基础 2.0 · 第 2 周 第 2 节（week02 / day04）：多篇论文关键词排序与噪声观察
# 目标：基于倒排索引召回候选段落，采用「思路 C（先看覆盖不同词数，再看总命中次数）」排序，并支持 --compare 一次对比 A/B/C 三种策略

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

CHUNKS_JSON = Path(r"D:\ai-learning\paper-evidence\data\chunks.json")


def tokenize(text: str) -> list[str]:
    """按英文单词（保留内部连字符如 gpt-4）或中文连续字符切词并转小写。"""
    return re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*|[\u4e00-\u9fff]+", text.lower())


def build_inverted_index(chunks: list[dict]) -> dict[str, list[int]]:
    """构建倒排索引：每个词映射到包含它的唯一段落下标列表。"""
    index: dict[str, list[int]] = defaultdict(list)
    for idx, chunk in enumerate(chunks):
        for word in set(tokenize(chunk["text"])):
            index[word].append(idx)
    return dict(index)


def score_chunk(
    query_terms: list[str],
    chunk_text: str,
    mode: str = "C",
) -> tuple[int, int]:
    """计算单个候选段落的排序得分（返回元组，用于降序比较）。

    - mode="C"（默认，两级排序）：(覆盖不同查询词个数, 所有查询词总命中次数)
    - mode="A"（仅看覆盖词数）：(覆盖不同查询词个数, 0)
    - mode="B"（仅看总词频）：(所有查询词总命中次数, 0)
    """
    unique_terms = list(dict.fromkeys(query_terms))
    counts = Counter(tokenize(chunk_text))
    covered = sum(1 for term in unique_terms if counts[term] > 0)
    total_hits = sum(counts[term] for term in unique_terms)

    if mode == "A":
        return (covered, 0)
    if mode == "B":
        return (total_hits, 0)
    return (covered, total_hits)


def search_chunks(
    chunks: list[dict],
    index: dict[str, list[int]],
    query: str,
    top_k: int = 5,
    mode: str = "C",
) -> list[dict]:
    """先通过倒排索引收集候选段落下标，再逐一打分并取 Top-K。"""
    query_terms = tokenize(query)
    if not query_terms:
        return []

    candidate_indices: set[int] = set()
    for term in set(query_terms):
        candidate_indices.update(index.get(term, []))

    scored: list[tuple[tuple[int, int], str, dict]] = []
    for idx in candidate_indices:
        chunk = chunks[idx]
        unique_terms = list(dict.fromkeys(query_terms))
        counts = Counter(tokenize(chunk["text"]))
        covered = sum(1 for t in unique_terms if counts[t] > 0)
        total_hits = sum(counts[t] for t in unique_terms)
        rank_score = score_chunk(query_terms, chunk["text"], mode=mode)
        if rank_score[0] > 0:
            scored.append((
                rank_score,
                chunk["chunk_id"],
                {
                    "score": rank_score,
                    "covered": covered,
                    "total_hits": total_hits,
                    "chunk_id": chunk["chunk_id"],
                    "paper": chunk["paper"],
                    "page_no": chunk["page_no"],
                    "text": chunk["text"],
                },
            ))

    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [item[2] for item in scored[:top_k]]


def print_results(query: str, results: list[dict], mode: str, top_k: int) -> None:
    """格式化打印检索结果。"""
    mode_names = {
        "A": "思路 A（仅覆盖词数）",
        "B": "思路 B（仅总词频）",
        "C": "思路 C（先覆盖、后词频）",
    }
    print(f"\n=== 查询: {query!r} | 策略: {mode_names[mode]} | Top-{top_k} ===")
    if not results:
        print("未找到包含相关词的段落。")
        return
    for rank, item in enumerate(results, start=1):
        snippet = item["text"][:160] + ("..." if len(item["text"]) > 160 else "")
        print(
            f"#{rank} 得分={item['score']} (覆盖={item['covered']}, 频次={item['total_hits']}) "
            f"[{item['paper']} | PDF第 {item['page_no']} 页 | {item['chunk_id']}]"
        )
        print(f"   {snippet}")


def main() -> int:
    parser = argparse.ArgumentParser(description="多篇论文关键词检索与排序对比")
    parser.add_argument("query", help="要搜索的英文或中文关键词/短语")
    parser.add_argument("--top-k", type=int, default=5, help="返回前几条结果（默认 5）")
    parser.add_argument("--mode", choices=["A", "B", "C"], default="C", help="排序策略（默认 C）")
    parser.add_argument("--compare", action="store_true", help="一次运行对比 A/B/C 三种策略")
    args = parser.parse_args()

    if not CHUNKS_JSON.exists():
        print(f"找不到索引文件：{CHUNKS_JSON}")
        return 1

    chunks = json.loads(CHUNKS_JSON.read_text(encoding="utf-8"))
    index = build_inverted_index(chunks)

    modes = ["A", "B", "C"] if args.compare else [args.mode]
    for mode in modes:
        results = search_chunks(chunks, index, args.query, top_k=args.top_k, mode=mode)
        print_results(args.query, results, mode=mode, top_k=args.top_k)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
