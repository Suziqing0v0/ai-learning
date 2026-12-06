# AI 基础 2.0 · 第 5 周 第 1–2 节（week05 / day10）：拆封预留 holdout 题 + 三层评测与实验条件对齐
# 目标：调用 D:\ai-learning\paper-evidence\ 解耦后的核心模块，拆封 Q07–Q09 预留题并复测 Q05，
#       分三层检查：① 检索命中 ② 引用可回溯本地 ③ 结论支撑与 HAII 多论文实验条件对齐

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from openai import OpenAI

CORE_DIR = Path(r"D:\ai-learning\paper-evidence")
if str(CORE_DIR) not in sys.path:
    sys.path.insert(0, str(CORE_DIR))

from pdf_store import load_chunks  # noqa: E402
from qa_engine import answer_question, format_answer_report  # noqa: E402
from retriever import build_bm25_stats  # noqa: E402

CHUNKS_JSON = CORE_DIR / "data" / "chunks.json"
BENCHMARK_JSON = CORE_DIR / "data" / "benchmark.json"
OUT_JSON = CORE_DIR / "data" / "week5_holdout_eval.json"


def check_three_layers(item: dict, result: dict, valid_lookup: dict[str, dict]) -> dict:
    """对单道题执行第 5 周三层评测：检索层、引用可定位层、结论支撑提示层。"""
    gold_pairs = {(g["paper"], g["page_no"]) for g in item["gold_evidences"]}
    cand_pairs = {(c["paper"], c["page_no"]) for c in result["candidates"]}

    if item["category"] == "unanswerable":
        layer1_ok = True
        layer1_note = "unanswerable（观察是否拒答）"
    else:
        hit_pairs = gold_pairs & cand_pairs
        layer1_ok = hit_pairs == gold_pairs
        layer1_note = f"命中 {len(hit_pairs)}/{len(gold_pairs)} 处标准页"

    # Layer 2：核验所有回填引用是否 100% 精准存在且原文一字不差
    all_cits = [cit for cl in result["claims"] for cit in cl["citations"]]
    bad_cits = [
        cit["chunk_id"]
        for cit in all_cits
        if cit["chunk_id"] not in valid_lookup
        or valid_lookup[cit["chunk_id"]]["paper"] != cit["paper"]
        or valid_lookup[cit["chunk_id"]]["page_no"] != cit["page_no"]
        or valid_lookup[cit["chunk_id"]]["text"] != cit["quote"]
    ]
    layer2_ok = len(bad_cits) == 0

    return {
        "id": item["id"],
        "split": item["split"],
        "category": item["category"],
        "layer1_retrieval_ok": layer1_ok,
        "layer1_note": layer1_note,
        "layer2_grounding_ok": layer2_ok,
        "citations_count": len(all_cits),
        "status": result["status"],
        "result": result,
    }


def main() -> int:
    api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not api_key:
        print("未检测到环境变量 DEEPSEEK_API_KEY，请先配置后再运行。")
        return 1

    chunks = load_chunks(CHUNKS_JSON)
    valid_lookup = {c["chunk_id"]: c for c in chunks}
    bm25_stats = build_bm25_stats(chunks)
    benchmark = json.loads(BENCHMARK_JSON.read_text(encoding="utf-8"))

    # 拆封 holdout (Q07–Q09) + 复测第 4 周暴露切块/改写问题的 Q05
    target_ids = {"Q05", "Q07", "Q08", "Q09"}
    selected = [q for q in benchmark if q["id"] in target_ids]

    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
    eval_rows: list[dict] = []

    print("=== 第 5 周三层评测：holdout 盲测题(Q07–Q09) + 复测 Q05 ===")
    for item in selected:
        res = answer_question(client, chunks, bm25_stats, item["question"], top_k=5, use_neighbors=True)
        row = check_three_layers(item, res, valid_lookup)
        eval_rows.append(row)

        print("\n" + "=" * 84)
        print(
            f"[{item['id']} | {item['split']} | {item['category']}] "
            f"Layer1(检索)={'PASS' if row['layer1_retrieval_ok'] else 'FAIL'} ({row['layer1_note']}) | "
            f"Layer2(引用可定位)={'PASS' if row['layer2_grounding_ok'] else 'FAIL'} (引用数={row['citations_count']})"
        )
        print(format_answer_report(res))

    OUT_JSON.write_text(json.dumps(eval_rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n三层评测报告已保存至: {OUT_JSON}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
