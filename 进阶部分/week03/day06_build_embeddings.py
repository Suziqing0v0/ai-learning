# AI 基础 2.0 · 第 3 周 第 2 节（week03 / day06）：离线构建多语言语义向量库
# 目标：借鉴 intfloat/multilingual-e5-small 官方 Mean Pooling + L2 归一化实现，
#       将 chunks.json 全部段落编成 (N, 384) 单位向量矩阵，保存至 D 盘供秒级检索

import json
import os
import time
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

import numpy as np
import torch
import torch.nn.functional as F
from transformers import AutoModel, AutoTokenizer

MODEL_NAME = "intfloat/multilingual-e5-small"
CHUNKS_JSON = Path(r"D:\ai-learning\paper-evidence\data\chunks.json")
EMB_NPY = Path(r"D:\ai-learning\paper-evidence\data\embeddings.npy")
META_JSON = Path(r"D:\ai-learning\paper-evidence\data\embeddings_meta.json")


def average_pool(
    last_hidden_states: torch.Tensor,
    attention_mask: torch.Tensor,
) -> torch.Tensor:
    """官方 E5 Mean Pooling：按 attention_mask 屏蔽 [PAD] 位置后对有效词向量求平均。

    输入:
        last_hidden_states: (batch, seq_len, hidden_dim)
        attention_mask:     (batch, seq_len)，有效词为 1，填充位为 0
    返回:
        (batch, hidden_dim) 句向量
    """
    masked = last_hidden_states.masked_fill(~attention_mask[..., None].bool(), 0.0)
    denom = attention_mask.sum(dim=1)[..., None].clamp(min=1e-9)
    return masked.sum(dim=1) / denom


def load_encoder(model_name: str = MODEL_NAME):
    """加载多语言编码器（优先纯离线读取 D 盘缓存）并切换到推理模式。"""
    try:
        tokenizer = AutoTokenizer.from_pretrained(model_name, local_files_only=True)
        model = AutoModel.from_pretrained(model_name, local_files_only=True)
    except OSError:
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModel.from_pretrained(model_name)
    model.eval()
    return tokenizer, model


def encode_texts(
    texts: list[str],
    tokenizer,
    model,
    prefix: str = "passage: ",
    batch_size: int = 32,
    max_length: int = 256,
    show_progress: bool = False,
) -> np.ndarray:
    """批量将文本编码为 L2 单位向量矩阵，返回 shape=(len(texts), 384) 的 float32 数组。"""
    prefixed = [f"{prefix}{t}" for t in texts]
    all_vecs: list[np.ndarray] = []
    total = len(prefixed)

    for start in range(0, total, batch_size):
        batch_texts = prefixed[start : start + batch_size]
        batch_dict = tokenizer(
            batch_texts,
            padding=True,
            truncation=True,
            max_length=max_length,
            return_tensors="pt",
        )
        with torch.no_grad():
            outputs = model(**batch_dict)
            pooled = average_pool(
                outputs.last_hidden_state,
                batch_dict["attention_mask"],
            )
            normed = F.normalize(pooled, p=2, dim=1)
        all_vecs.append(normed.cpu().numpy().astype(np.float32))

        if show_progress:
            done = min(start + batch_size, total)
            if done == total or (start // batch_size) % 5 == 0:
                print(f"编码进度: {done}/{total}")

    result = np.vstack(all_vecs).astype(np.float32)
    if not np.isfinite(result).all():
        raise ValueError("编码输出包含 NaN/Inf，请检查模型权重或输入数据！")
    return result


def main() -> int:
    hf_home = os.environ.get("HF_HOME", "")
    hf_endpoint = os.environ.get("HF_ENDPOINT", "")
    print(f"HF_HOME={hf_home!r} | HF_ENDPOINT={hf_endpoint!r}")
    if not hf_home.lower().startswith("d:\\"):
        print("[安全中止] 检测到 HF_HOME 未指向 D 盘，请先确认环境变量后再下载模型。")
        return 1

    if not CHUNKS_JSON.exists():
        print(f"找不到段落索引文件：{CHUNKS_JSON}")
        return 1

    chunks = json.loads(CHUNKS_JSON.read_text(encoding="utf-8"))
    print(f"已读取段落: {len(chunks)} 条，正在加载模型 {MODEL_NAME}（首次将下载约 470 MB 至 D 盘缓存）...")

    t0 = time.perf_counter()
    tokenizer, model = load_encoder(MODEL_NAME)
    load_sec = time.perf_counter() - t0
    print(f"模型加载完成（耗时 {load_sec:.2f} s），开始离线编码...")

    t1 = time.perf_counter()
    embeddings = encode_texts(
        [c["text"] for c in chunks],
        tokenizer,
        model,
        prefix="passage: ",
        batch_size=32,
        max_length=256,
        show_progress=True,
    )
    build_sec = time.perf_counter() - t1

    norms = np.linalg.norm(embeddings, axis=1)
    EMB_NPY.parent.mkdir(parents=True, exist_ok=True)
    np.save(EMB_NPY, embeddings)

    meta = {
        "model_name": MODEL_NAME,
        "count": int(embeddings.shape[0]),
        "dim": int(embeddings.shape[1]),
        "build_seconds": round(build_sec, 2),
        "chunk_ids": [c["chunk_id"] for c in chunks],
    }
    META_JSON.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    size_mb = EMB_NPY.stat().st_size / (1024 * 1024)
    print("-" * 60)
    print(f"向量矩阵形状: {embeddings.shape} | 文件大小: {size_mb:.2f} MB | 编码耗时: {build_sec:.2f} s")
    print(f"单位向量模长自检: min={norms.min():.4f}, max={norms.max():.4f}（期望均约 1.0000）")
    print(f"已保存: {EMB_NPY} 与 {META_JSON}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
