# AI 基础 2.0 · 第 3 周 第 3 节（week03 / day08）：DeepSeek 查询改写 + 停用词过滤 + BM25 稀有词加权对照
# 目标：只向 DeepSeek 发送用户单句问题（论文不出本地）改写成英文实词关键词，本地去停用词并跑 BM25，
#       同台对比「第 2 周基线 vs 方案 1(E5向量) vs 方案 2(改写+BM25)」

import argparse
import json
import math
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from openai import OpenAI

from day07_compare_retrieval import eval_ranked

WEEK02_DIR = Path(__file__).resolve().parent.parent / "week02"
sys.path.insert(0, str(WEEK02_DIR))
from day04_search_rank import build_inverted_index, search_chunks, tokenize  # noqa: E402

CHUNKS_JSON = Path(r"D:\ai-learning\paper-evidence\data\chunks.json")
BENCHMARK_JSON = Path(r"D:\ai-learning\paper-evidence\data\benchmark.json")
E5_COMPARE_JSON = Path(r"D:\ai-learning\paper-evidence\data\week3_compare_dev.json")
OUT_JSON = Path(r"D:\ai-learning\paper-evidence\data\week3_rewrite_compare_dev.json")

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "of", "in", "on", "at",
    "to", "for", "with", "by", "from", "what", "which", "who", "how", "did",
    "do", "does", "this", "that", "these", "those", "it", "its", "and", "or",
    "but", "about", "as", "into", "be", "been", "well", "many", "much",
    "can", "could", "would", "should",
}

REWRITE_SYSTEM_PROMPT = (
    "你是学术文献检索关键词提取助手。只根据用户的问题本身，提取或翻译出 4 到 8 个最核心的"
    "英文实词检索词（可附带 1–2 个常见学术同义词，如 assignments->homework solutions，"
    "聊天机器人->chatbot，多少行代码->lines code）。\n"
    "严格去掉所有英文虚词/停用词（如 the, of, is, how, what, did, on 等），"
    "只返回合法 JSON：{\"keywords\": [\"word1\", \"word2\", ...]}"
)


def rewrite_to_english_keywords(client: OpenAI, question: str) -> list[str]:
    """调用 DeepSeek 将中/英文问题改写为去停用词后的英文核心检索词列表。"""
    try:
        resp = client.chat.completions.create(
            model="deepseek-chat",
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": REWRITE_SYSTEM_PROMPT},
                {"role": "user", "content": question},
            ],
            timeout=20,
        )
        raw = json.loads(resp.choices[0].message.content or "{}")
        kw_items = raw.get("keywords", [])
        tokens: list[str] = []
        for item in kw_items:
            tokens.extend(tokenize(str(item)))
        cleaned = [t for t in dict.fromkeys(tokens) if t not in STOPWORDS]
        if cleaned:
            return cleaned
    except Exception as exc:
        print(f"[改写回退] 问题 {question[:24]!r} 改写失败({type(exc).__name__})，回退本地分词。")

    fallback = [t for t in dict.fromkeys(tokenize(question)) if t not in STOPWORDS]
    return fallback


def build_bm25_stats(
    chunks: list[dict],
) -> tuple[list[Counter], list[int], float, dict[str, list[int]]]:
    """预计算每段的词频 Counter、段长、全库平均段长和倒排索引。"""
    token_counters: list[Counter] = []
    doc_lens: list[int] = []
    inv_index: dict[str, list[int]] = defaultdict(list)

    for idx, c in enumerate(chunks):
        toks = tokenize(c["text"])
        counts = Counter(toks)
        token_counters.append(counts)
        doc_lens.append(len(toks))
        for word in counts:
            inv_index[word].append(idx)

    avg_len = (sum(doc_lens) / len(doc_lens)) if doc_lens else 1.0
    return token_counters, doc_lens, avg_len, dict(inv_index)


def search_bm25(
    chunks: list[dict],
    token_counters: list[Counter],
    doc_lens: list[int],
    avg_len: float,
    inv_index: dict[str, list[int]],
    keywords: list[str],
    top_k: int = 5,
    k1: float = 1.5,
    b: float = 0.75,
) -> list[dict]:
    """利用倒排索引召回候选段落，并用 BM25（稀有词 IDF + 词频饱和 + 段长惩罚）排序。"""
    unique_terms = [t for t in dict.fromkeys(keywords) if t not in STOPWORDS]
    if not unique_terms:
        return []

    candidate_indices: set[int] = set()
    for term in unique_terms:
        candidate_indices.update(inv_index.get(term, []))

    total_docs = len(chunks)
    scored: list[tuple[float, str, dict]] = []
    for idx in candidate_indices:
        counts = token_counters[idx]
        doc_len = doc_lens[idx]
        score = 0.0
        for term in unique_terms:
            tf = counts.get(term, 0)
            if tf == 0:
                continue
            df = len(inv_index.get(term, []))
            idf = math.log((total_docs - df + 0.5) / (df + 0.5) + 1.0)
            tf_part = (tf * (k1 + 1.0)) / (tf + k1 * (1.0 - b + b * (doc_len / avg_len)))
            score += idf * tf_part

        if score > 0:
            c = chunks[idx]
            scored.append((
                score,
                c["chunk_id"],
                {
                    "score": round(score, 4),
                    "chunk_id": c["chunk_id"],
                    "paper": c["paper"],
                    "page_no": c["page_no"],
                    "text": c["text"],
                },
            ))

    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [item[2] for item in scored[:top_k]]


def main() -> int:
    parser = argparse.ArgumentParser(description="三方同台对照：基线 vs E5向量 vs DeepSeek改写+BM25")
    parser.add_argument("--split", choices=["dev", "holdout", "all"], default="dev")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not api_key:
        print("未检测到环境变量 DEEPSEEK_API_KEY，请先配置后再运行。")
        return 1

    chunks = json.loads(CHUNKS_JSON.read_text(encoding="utf-8"))
    benchmark = json.loads(BENCHMARK_JSON.read_text(encoding="utf-8"))
    selected = benchmark if args.split == "all" else [q for q in benchmark if q["split"] == args.split]

    e5_map: dict[str, dict] = {}
    if E5_COMPARE_JSON.exists():
        for row in json.loads(E5_COMPARE_JSON.read_text(encoding="utf-8")):
            e5_map[row["id"]] = row["semantic"]

    inv_index_kw = build_inverted_index(chunks)
    token_counters, doc_lens, avg_len, inv_index_bm25 = build_bm25_stats(chunks)
    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

    t_kw0 = time.perf_counter()
    kw_rows = [
        eval_ranked(q, search_chunks(chunks, inv_index_kw, q["question"], top_k=len(chunks), mode="C"), args.top_k)
        for q in selected
    ]
    kw_ms = (time.perf_counter() - t_kw0) * 1000

    rewritten_list: list[list[str]] = []
    t_rw0 = time.perf_counter()
    for q in selected:
        rewritten_list.append(rewrite_to_english_keywords(client, q["question"]))
    rw_ms = (time.perf_counter() - t_rw0) * 1000

    t_bm0 = time.perf_counter()
    bm_rows = [
        eval_ranked(
            q,
            search_bm25(chunks, token_counters, doc_lens, avg_len, inv_index_bm25, kws, top_k=len(chunks)),
            args.top_k,
        )
        for q, kws in zip(selected, rewritten_list)
    ]
    bm_ms = (time.perf_counter() - t_bm0) * 1000

    print(f"=== 第 3 周三方对照 | split={args.split} | 基线(关键词C) vs 方案1(E5向量) vs 方案2(改写+BM25) ===")
    report_rows = []
    for q, kw, kws, bm in zip(selected, kw_rows, rewritten_list, bm_rows):
        e5 = e5_map.get(q["id"])
        kw_str = f"{kw['status']}(r={kw['first_hit_rank'] or '-'})"
        e5_str = f"{e5['status']}(r={e5['first_hit_rank'] or '-'})" if e5 else "-"
        bm_str = f"{bm['status']}(r={bm['first_hit_rank'] or '-'})"
        print(
            f"{q['id']} | 基线:{kw_str:16s} | E5:{e5_str:16s} | 改写+BM25:{bm_str:16s} "
            f"| 关键词={kws}"
        )
        report_rows.append({
            "id": q["id"],
            "category": q["category"],
            "question": q["question"],
            "rewritten_keywords": kws,
            "baseline": kw,
            "e5": e5,
            "rewrite_bm25": bm,
        })

    def hit_summary(rows_list: list[dict]) -> tuple[int, int, int, int]:
        pool = [r for q, r in zip(selected, rows_list) if q["category"] != "unanswerable"]
        hit = sum(1 for r in pool if r["status"].startswith("HIT@"))
        low = sum(1 for r in pool if r["status"] == "RANK_LOW")
        no_rec = sum(1 for r in pool if r["status"] == "NO_RECALL")
        return hit, len(pool), low, no_rec

    kw_h, total_p, kw_l, kw_n = hit_summary(kw_rows)
    bm_h, _, bm_l, bm_n = hit_summary(bm_rows)
    e5_avail = [e5_map[q["id"]] for q in selected if q["id"] in e5_map]
    e5_summary = ""
    if len(e5_avail) == len(selected):
        e5_h, _, e5_l, e5_n = hit_summary(e5_avail)
        e5_summary = f" -> 方案1(E5) {e5_h}/{total_p} ({e5_h/total_p:.1%})"

    print("-" * 92)
    print(f"Hit@{args.top_k}: 基线 {kw_h}/{total_p} ({kw_h/total_p:.1%}){e5_summary} -> 方案2(改写+BM25) {bm_h}/{total_p} ({bm_h/total_p:.1%})")
    print(f"方案2错题分布: RANK_LOW={bm_l}, NO_RECALL={bm_n}")
    print(f"耗时对比({len(selected)}题): 基线 {kw_ms:.1f} ms | 方案2改写API {rw_ms:.0f} ms (均 {rw_ms/len(selected):.0f} ms/题) + 本地BM25 {bm_ms:.1f} ms")

    print("\n=== 方案2(改写+BM25) 重点题 Top-1 证据核对 ===")
    for row in report_rows:
        bm = row["rewrite_bm25"]
        if row["id"] in {"Q01", "Q06", "Q10", "Q11", "Q12"} or bm["status"] != f"HIT@{args.top_k}":
            print(f"[{row['id']}] {row['question']} -> {bm['status']} (r={bm['first_hit_rank'] or '-'}) Top1={bm['top1_score']} @ {bm['top1_loc']}")
            print(f"   原文: {bm['top1_text'][:220]}")

    OUT_JSON.write_text(json.dumps(report_rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n三方对照结果已保存至: {OUT_JSON}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
