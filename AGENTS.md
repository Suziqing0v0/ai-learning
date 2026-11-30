# AI Learning 项目记忆与多智能体交接

## 1. 文件定位、优先级与当前状态

- **用途**：面向多智能体（OpenCode、Claude Code、Codex、Antigravity 等）的课程总控记忆与跨会话交接入口。新会话启动时，先读本文件恢复学习背景、协作铁律、仓库关系与环境边界。
- **信息优先级**：`用户当前明确要求 > 本文件（AGENTS.md） > 仓库现状文档（progress.md / README.md / AI领域全景.md） > 历史存档（weekNN.md / .claude/handoffs/*）`。
- **历史 handoff 说明**：`.claude\handoffs\2026-11-15-context-memory.md`（已被 `.gitignore` 忽略）是早期单工具内部存档，部分旧章节已过时；跨工具交接统一以本文件为准。
- **最后更新**：`2026-11-30`
- **当前阶段**：第 1–20 周压缩版基础线已**全部通过**；首个贯穿作品 **Super PPT** 已完成公网部署与端到端验证；当前进入拓展线与下一阶段 T 型工程/研究方向规划期。
- **Git 基线**：`main` 分支，记忆提交前 HEAD `dc49d99`（远程 `https://github.com/Suziqing0v0/ai-learning.git`）。

### 新会话启动顺序

1. 先读本文件，不要先依赖旧 handoff 或任务卡恢复状态。
2. 若任务涉及 Super PPT，再读 `D:\ai-learning\super-ppt\AGENTS.md`。
3. 执行两个仓库的 `git status -sb`，区分已完成提交与用户未整理的旧作业改动。
4. 查 `progress.md`、`学习日志.md` 和项目 `README.md`，确认当前状态没有跨文档冲突。
5. 需要运行或部署前先确认 API Key 只存在于环境变量或平台 Secret。
6. 完成重要里程碑后，同步课程记录、作品记忆和 Git；不提交 Key、生成产物或用户无关改动。

---

## 2. 仓库定位与双仓库关系（`ai-learning` ↔ `super-ppt`）

### 主从关系

- **`ai-learning`（本仓库，`C:\Users\15503\Desktop\opencode\ai-learning`）**：**主课程与长期学习总控仓库**，记录学习规划、每周任务卡、作业代码、学习日志、领域全景与个人研究构想。
- **`super-ppt`（作品仓库，`D:\ai-learning\super-ppt`）**：**`ai-learning` 课程第 8–20 周持续迭代产出的首个完整贯穿作品（独立产品仓库）**，而非与之割裂的平行项目。
  - 远程：`https://github.com/Suziqing0v0/super-ppt.git`（`main` 分支，公网源码基线 `fbae5b2`，文档同步 HEAD `22b1bd1`）
  - 公网应用：https://super-ppt-kpcvhtoahtitynwunugtvw.streamlit.app/

### 课程演进映射

| 课程阶段 | `ai-learning` 对应练习资产 | `super-ppt` 对应产品能力 |
|---|---|---|
| 第 8 周 | 随机与采样、`week08.md` | 第一版 CLI：主题 → JSON 大纲 → `.pptx` |
| 第 12 周 | 版式分类实验、`week12.md` | `layout_clf.py`：文字 + 页码 + 是否末页分类（5/5 一致） |
| 第 18 周 | `homework\week18\`（`source.md`、切块与检索脚本） | `rag.py`：本地 `.md`/`.txt` 切块 + 字符 TF-IDF 检索 + 来源追溯 |
| 第 19 周 | `homework\week19\`（`cases.json`、`fixtures\`、`day98_evaluate.py`） | `evaluate.py`：固定规则评测 + 错误/警告分级 + `.eval.json` 报告 |
| 第 20 周 | `homework\week20\day100_streamlit_basics.py` | `generator.py` + `app.py` + `DEPLOYMENT.md` + `PORTFOLIO.md` + 公网部署 |

### 两份 `AGENTS.md` 的职责边界与联动规则

- **`ai-learning\AGENTS.md`（本文件）**：总控记忆——学习者画像、长期路线、最高优先级教学与协作规范、环境与磁盘铁律、文档地图、旗下作品索引。
- **`super-ppt\AGENTS.md`**：作品级记忆——`super-ppt` 代码架构、模块接口契约（`app.py` / `ppt.py` / `generator.py` / `rag.py` / `evaluate.py` / `layout_clf.py`）、部署配置与已知小问题。
- **跨仓库联动**：
  1. 修改或排查 `super-ppt` 代码时，必须同时读取 `D:\ai-learning\super-ppt\AGENTS.md`。
  2. 在作品仓库完成重要功能、里程碑或部署变更后，须同步回写 `ai-learning` 的 `progress.md`、`学习日志.md`、`README.md` 及本文件作品索引。
  3. 后续若启动新的垂直领域/研究作品（如物理教学 Agent、物理实验分析 Agent 等），同样采用“独立代码仓库 + 本文件作品索引”的双层组织方式。

---

## 3. 学习者画像与下一阶段路线

### 学习者画像

- **背景**：江苏大学物理学（师范）大三学生，非计算机专业；线代、概率统计、数理方法基础已过关。
- **核心目标**：实用 AI 工程能力——“能做出别人能用、而且知道它好不好的 AI 工具”，同时在必要时能结合物理专业形成差异化壁垒。
- **学习偏好**：“干中学”，实用导向优先；压缩纯学术证明或 AI 可代劳的重复手写细节，但绝不跳过前后连贯性与对“结果是否可信”的判断训练。

### 下一阶段规划（源自 `AI领域全景.md`）

1. **T 型工程主线（推荐优先顺序）**：
   - `L3 检索深化`（Embedding、向量库、混合检索、Reranker、RAG 评估指标）
   - → `L4 单 Agent`（Function calling、状态机、工具权限、人工确认点、沙箱）
   - → `L1 工程化`（FastAPI、数据库、Docker、日志、测试）
   - → `L5 垂直应用做深`（高适配候选：**物理概念诊断与教学 Agent**、**物理实验数据分析与报告 Agent**）
2. **拓展线（按需选修，不强制）**：
   - A 物理数值方法（势阱能级迷你版、求根与微分、ODE 二体、PDE、蒙特卡洛与 Ising 模型）
   - B AI for Physics（PINN、神经网络势函数、等变网络）
   - C 数学进阶（最优化、概率与信息论）
   - D 工程进阶（Docker、云服务器与 GPU）
3. **个人长期研究构想（注：尚属个人构想，非成熟定论）**：
   - **具身 NLU**：研究交互式物理经验与多模态感知能否形成可迁移的语言 grounding，提升空间、程序、因果与隐含指代理解及组合泛化能力。
   - 五个候选方向：物理仿真动作 grounding；文本/视频/可交互模型的程序性语言理解对照；具身交互与反事实/因果世界模型；多模态世界模型与记忆迁移；类脑感知与预测编码。
   - 建议推进顺序：`NLU 与多模态基础 → 仿真与动作空间 → 受控对照实验 → 因果与世界模型 → 记忆机制 → 类脑感知`。

---

## 4. 最高优先级协作与教学规范（多智能体必守）

1. **对话直达，不扔文档当教材**：所有需要用户看、读或动手做的内容必须完整写在对话中；用户明确表示不看任务卡（`weekNN.md`、`代码模板.md` 等仅作助手侧存档）。
2. **新代码逐行 + 逐词解释，不跳步**：凡第一次出现的库、函数、参数或张量形状，代码块下方必须紧跟逐行解释（做什么、为什么、输入输出形状）及关键英文拆词（如 `return`=返回、`append`=追加），禁止只给“几条要点”代替讲解。
3. **严守代写边界**：
   - 外部库 boilerplate 可直接给出；核心逻辑（循环、数据拼接、接口设计、业务流程）由用户亲手编写。
   - 引导顺序：`先提问 → 指位置 → 指错误类型 → 给换场景的类似例子 → 最后才考虑答案`。
   - 同一处卡两次以上先问：“你是概念上不确定，还是操作上不知道怎么做？”；用户问“多讲解”是要更细拆解和分步，不等于“直接给完整代码”。
   - 口令生效：「**给答案**」→ 直接给完整实现；「**别给答案**」→ 只给提示不抢答。
4. **不擅自代跑代码**：讲解期间只贴代码让用户自己运行观察；仅当用户明确说“看一下”或要求验证时，才读取最新保存文件并实际运行报告真实结果（优先排查 VS Code 是否未保存）。
5. **助手托管文档与收尾**：
   - 助手负责：提前创建 `weekNN.md` 与当天 `.py` 骨架（先真建文件再告知已建好）、编写周总结、维护 `progress.md` / `学习日志.md` / `README.md` 及 Git 收尾。
   - 状态变更须同步三处：`progress.md`、`README.md`「四、课程总表」、`README.md`「七、当前进度」及贯穿项目里程碑。
   - 对比实验、指标数字核对与错例分析仍须用户亲自完成，不代劳。
6. **部署与安全分工（源自 `AI协作提示词模板.md`）**：
   - 坚持“先做只读审计、用户确认后再实施”；不重写已工作的核心业务，不在未通知下扩范围。
   - AI 负责代码、依赖、配置、测试和文档；云平台登录、真实 Secret 填写、费用授权及公开/私有权限由用户本人操作。

---

## 5. 课程仓库文档地图与已完成成果基线

### 核心文件速查（`C:\Users\15503\Desktop\opencode\ai-learning`）

| 路径 | 角色与维护者 | 说明 |
|---|---|---|
| `AGENTS.md` | 跨智能体主记忆（助手维护） | 本文件；跨会话交接第一入口 |
| `README.md` | 课程总规与总表（助手维护） | 教学规范、课程总表与最新进度摘要 |
| `progress.md` | 周打卡与里程碑（助手维护） | 第 1–20 周勾选状态、贯穿项目与每周主要问题表 |
| `学习日志.md` | 实验记录（助手维护） | 每周关键实验数字、踩坑与概念验收 |
| `AI领域全景.md` | 能力地图与后续规划 | L0–L5 分层、个人适配评估、T 型路线与具身 NLU 构想 |
| `AI协作提示词模板.md` | 跨项目工程提示词 | 公网部署前审计与实施协作模板（真实 Key 禁入） |
| `计划变迁记录.md` | 历史决策存档 | 28 周→双线→16/20 周压缩及选题改定全记录 |
| `代码模板.md` / `环境说明.md` / `环境变量改名说明.md` | 助手存档与装机踩坑录 | Python/OpenBLAS/环境变量排障与历史语法速查 |
| `week01.md` – `week20.md` | 助手侧周任务卡 | 仅作存档，不替代对话讲解 |
| `homework\week01` – `week20` | 学生练习代码 | 含第 18–20 周与 Super PPT 直接衔接的 RAG/评估/UI 练习 |

### 已完成关键基线数字（第 1–20 周）

- **第 1–8 周**：Python 地基、NumPy/Matplotlib/数值积分/Pandas、随机与采样；Super PPT 第一版跑通。
- **第 9–12 周**：手写线性回归 GD、逻辑回归与指标、过拟合/正则化/交叉验证；Super PPT 版式分类器加入页码与末页特征后 **5/5 一致**（仅用文字时准确率约 0.80、标题页召回 0.00）。
- **第 13–15 周**：两层网络手推反向传播与 PyTorch `backward()` 误差约 `1e-18`；digits MLP 测试集 `0.967`；MNIST CNN 参数量 `5,258`、测试准确率 `97.77%`。
- **第 16 周**：SDPA 手写版与 `F.scaled_dot_product_attention` 最大绝对误差 `2.3842e-07`。
- **第 17 周**：`bert-tiny` 微调后在近分布测试集 `1.0`，12 条困难表达 `5/12`（`0.4167`）；明确**不接入 Super PPT**，版式分类继续使用轻量分类器。
- **第 18–20 周**：Super PPT 依次完成 RAG 检索与来源追溯、固定评估集 + `evaluate.py`（热力学 RAG `score=100`）、`generator.py` + `app.py` + 公网 Streamlit Cloud 部署验收。

### 历史高频易错点（观察提醒，不嘲讽）

- 括号配对、全角标点、缩进；属性与方法混用（如漏写/多写 `()`）；变量覆盖；累加器忘在每轮/每批重置；改参数未真正传入函数；VS Code 改了未保存；新代码“追加”而非“替换”；NumPy 与 Tensor 混算；不在同一时刻或同一数据集上比较指标。
- 自检口令：「改了参数结果完全一样 → 参数没生效」「loss 与准确率打架 → 至少一边算错」「比较两个数前，先确认是否在同一时刻、同一状态下计算」。

---

## 6. 本地环境、磁盘铁律与 Git 操作注意

- **磁盘铁律（C 盘偏满，严格分层）**：
  - 软件、环境、缓存、模型与独立作品项目一律放 **D 盘**：Python `D:\Python312\python.exe`（`3.12.10`）、VS Code `D:\VSCode`、pip 缓存 `D:\pip-cache`（中科大镜像 `https://pypi.mirrors.ustc.edu.cn/simple/`）、Python MSI 备份 `D:\pymsi\`、MNIST 数据 `D:\ai-learning\data\MNIST`、HF 缓存 `D:\ai-learning\hf-cache`（镜像 `https://hf-mirror.com`）、作品仓库 `D:\ai-learning\super-ppt`。
  - **课程文档与作业保留在 C 盘**（`C:\Users\15503\Desktop\opencode\ai-learning`），**不要主动迁移 C 盘课程目录**。
- **环境变量与 API 约束**：
  - 必备用户级变量：`PYTHONUTF8=1`（解决控制台 GBK 乱码）、`OPENBLAS_NUM_THREADS=1`、`OMP_NUM_THREADS=1`（防止 Windows 下 OpenBLAS 内存分配失败）、`DEEPSEEK_API_KEY`（严禁写入代码、文档或日志）。
  - 禁止使用公共名 `OPENAI_API_KEY`，防止覆盖本机 CC Switch 的 `~/.codex/config.toml` / `~/.claude/settings.json` 配置；修改用户级环境变量后须重开 VS Code 或在当前终端显式重读。
  - 本机 `api.openai.com` 直连超时不可达，LLM 调用统一走 OpenAI 兼容协议（DeepSeek `base_url="https://api.deepseek.com"`、`model="deepseek-chat"`）。
- **Git 规范与当前工作区保护**：
  - 沙箱中执行 Git 需带 `-c safe.directory=<仓库绝对路径>`；GitHub 偶发 `Connection was reset`，重试即可；二进制临时文件不可用受限删除命令硬删时提示用户手动处理。
  - **严禁 `git add -A`**：每次提交只精确 `git add` 本轮负责的文件，避免误提交用户未整理作业；提交前核对无 Key、无 `.pptx` / `.eval.json` / `.outline.json` / `.streamlit/secrets.toml` / 临时诊断产物。
  - **当前已知用户未提交改动（切勿擅自还原、覆盖或卷入提交）**：
    `homework/week03/week02_main.py`、`homework/week09/day57_lr.py`、`homework/week09/day58_matrix.py`、`homework/week10/day65_threshold.py`、`homework/week11/day67_overfit.py`、`homework/week15/day86_train_cnn.py`、`homework/week15/day87_filters.py`、`homework/week15/filters.png`、`homework/week16/day89_qkv.py`，以及未跟踪的 `homework/week10/figure.png`、`homework/week11/figure.png`。

---

## 7. 维护约定与已失效旧信息提醒

- **已失效的旧交接结论（请勿沿用）**：
  - “第 16 / 17 / 18 / 19 / 20 周仍在进行中”、“Super PPT 尚未上线”：均已过期，20 周基础线与 Super PPT 公网部署已全部完成。
  - “下一课继续基础线”：错误，后续应按拓展线或 `AI领域全景.md` 的 T 型路线推进。
- “课程主修与 Super PPT 部署仍未完成”：错误，截止 2026-11-30 已完成并通过公网使用验证。
- **更新约定**：每当启动新拓展方向、新增独立作品仓库、完成重要阶段里程碑或调整协作/环境规则时，交接或结束会话前须同步更新本文件的状态、基线与作品索引。
