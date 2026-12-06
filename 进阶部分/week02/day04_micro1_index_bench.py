# AI 基础 2.0 · 第 2 周 · 微专题 1：数据结构与复杂度直觉（列表扫描 O(N) vs 哈希/倒排索引 O(1)）
# 目标：将 chunks.json 放大 100 倍（约 6.94 万段）模拟大论文库，一次运行对比 100 次查询的真实耗时

import json
import re
import time
from collections import defaultdict
from pathlib import Path

CHUNKS_JSON = Path(r"D:\ai-learning\paper-evidence\data\chunks.json")
SCALE_FACTOR = 100
BASE_WORDS = [
    "gpt-4", "fci", "force", "physics", "chatgpt",
    "newton", "rag", "ethel", "kinematics", "score",
]


def tokenize(text: str) -> list[str]:
    """按英文单词（保留内部连字符如 gpt-4）或中文连续字符切词并转小写。"""
    return re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*|[\u4e00-\u9fff]+", text.lower())


def load_chunks(path: Path) -> list[dict]:
    """读取本地段落索引 JSON。"""
    return json.loads(path.read_text(encoding="utf-8"))


def build_inverted_index(chunk_tokens: list[set[str]]) -> dict[str, list[int]]:
    """构建倒排索引：词 -> 包含该词的段落下标列表。"""
    index: dict[str, list[int]] = defaultdict(list)
    for idx, tokens in enumerate(chunk_tokens):
        for word in tokens:
            index[word].append(idx)
    return dict(index)


def search_linear(chunk_tokens: list[set[str]], word: str) -> list[int]:
    """做法甲（列表扫描 O(N)）：每次查询从头到尾扫描全部段落。"""
    return [idx for idx, tokens in enumerate(chunk_tokens) if word in tokens]


def search_inverted(index: dict[str, list[int]], word: str) -> list[int]:
    """做法乙（倒排索引 O(1)）：直接按词查哈希字典。"""
    return index.get(word, [])


def main() -> int:
    if not CHUNKS_JSON.exists():
        print(f"找不到索引文件：{CHUNKS_JSON}")
        return 1

    chunks = load_chunks(CHUNKS_JSON)
    base_tokens = [set(tokenize(c["text"])) for c in chunks]
    big_tokens = base_tokens * SCALE_FACTOR
    queries = BASE_WORDS * 10  # 共 100 次查询

    t0 = time.perf_counter()
    linear_results = [search_linear(big_tokens, w) for w in queries]
    linear_sec = time.perf_counter() - t0

    t1 = time.perf_counter()
    inverted_index = build_inverted_index(big_tokens)
    build_sec = time.perf_counter() - t1

    t2 = time.perf_counter()
    inverted_results = [search_inverted(inverted_index, w) for w in queries]
    inverted_sec = time.perf_counter() - t2

    consistent = all(
        linear_results[i] == inverted_results[i]
        for i in range(len(BASE_WORDS))
    )
    speedup = linear_sec / inverted_sec if inverted_sec > 0 else float("inf")

    print("=== 微专题 1：列表扫描 vs 倒排索引耗时对照 ===")
    print(f"段落总数: {len(big_tokens)} 段（原 {len(chunks)} 段 × {SCALE_FACTOR}）")
    print(f"查询次数: {len(queries)} 次 | 词表大小: {len(inverted_index)} 个不同词")
    print(f"结果一致性校验: {'PASS（两者命中完全相同）' if consistent else 'FAIL'}")
    print("-" * 55)
    print(f"做法甲（列表扫描 O(N)）总耗时: {linear_sec * 1000:.2f} ms（单次 {linear_sec * 10:.3f} ms）")
    print(f"做法乙（倒排索引 建表一次性耗时）: {build_sec * 1000:.2f} ms")
    print(f"做法乙（倒排索引 O(1)）100次查询: {inverted_sec * 1000:.4f} ms（单次 {inverted_sec * 10:.5f} ms）")
    print(f"纯查询阶段加速比（甲 / 乙）: 约 {speedup:.1f} 倍")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
