# myskill — AI Agent Skill 管理工具开发方案

## 1. 项目定位

一个 **skill-centric**（以 skill 为中心）的轻量 CLI 工具，与 `npx skills` 的 **agent-centric** 模式形成互补。

```
npx skills:  检测 agent → 装到各自目录  → 每个 agent 一份
myskill:     统一存 ~/.myskills/      → agent 引用同一份
```

## 2. 项目结构

```
~/workspace/myskill/
├── pyproject.toml          # uv 项目配置（依赖：pyyaml）
├── myskill.py              # 单文件入口（~250 行）
├── README.md               # 使用文档
└── .gitignore
```

安装后通过 `uv tool install` 或 symlink 到 `~/.local/bin/myskill`。

## 3. 命令设计

```
myskill install <source>    # 安装 skill
myskill list                # 列出已安装
myskill search <query>      # 搜索（GitHub code search）
myskill remove <name>       # 删除
myskill update [name]       # 更新（比对 digest 或内容）
myskill info <name>         # 查看详情
```

### install 支持三种来源

| 格式 | 示例 | 实现 |
|------|------|------|
| 直接 URL | `https://apifox.com/.../SKILL.md` | `urllib` 下载 |
| GitHub 仓库 | `apifox/apifox-cli-skills` | GitHub API 搜索 SKILL.md，再 raw 下载 |
| Well-known | `apifox.com` | 请求 `/.well-known/agent-skills/index.json` |

### install 批安装策略

- 仓库包含多个 SKILL.md → 默认全装，`--pick` 可选
- 已存在 → 提示覆盖（`--force` 跳过确认）
- 每个 skill 独立子目录：`~/.myskills/<name>/SKILL.md`

## 4. 数据模型

### 本地索引：`~/.myskills/.index.yaml`

```yaml
skills:
  apifox-cli:
    name: apifox-cli
    description: "Apifox CLI 总入口..."
    version: "1.0.0"
    source: https://apifox.com/.well-known/agent-skills/apifox-cli/SKILL.md
    installed_at: "2026-07-20T10:00:00"
    digest: sha256:abc123...
  database-schema-reader:
    name: database-schema-reader
    ...
```

### SKILL.md 解析

提取 YAML frontmatter（`---` 块）中的：
- `name`：skill 标识
- `description`：简述
- `version`：版本号

## 5. API 交互

### 5.1 GitHub API（搜索 SKILL.md）

```
GET https://api.github.com/search/code?q=SKILL.md+in:path+repo:<owner>/<repo>
```

获取文件列表后，通过 raw.githubusercontent.com 下载。

### 5.2 Well-known 发现

```
GET https://<domain>/.well-known/agent-skills/index.json
```

返回 skill 列表 JSON，含 name + url + description + digest。

### 5.3 直接下载

```
GET <url>  →  保存到 ~/.myskills/<name>/SKILL.md
```

## 6. 实现计划

### Phase 1 — 核心功能（MVP）

| 任务 | 说明 | 预估 |
|------|------|------|
| 1.1 项目骨架 | pyproject.toml + 基础 CLI（argparse） | 20 行 |
| 1.2 `install` URL 模式 | 从 URL 下载 SKILL.md，解析 frontmatter，写入目录 | 40 行 |
| 1.3 `install` GitHub 模式 | 用 GitHub API 搜索 SKILL.md 文件，批量下载 | 50 行 |
| 1.4 本地索引 | 读写 `.index.yaml` | 30 行 |
| 1.5 `list` + `remove` + `info` | 基础 CRUD | 30 行 |
| 1.6 安装脚本 | `uv tool install` 或 symlink | 1 条命令 |

**MVP 总代码量**：~200 行 Python

### Phase 2 — 搜索与更新

| 任务 | 说明 |
|------|------|
| 2.1 `search` | GitHub code search 查 SKILL.md |
| 2.2 `update` | 比对 digest，有变化则覆盖 |

### Phase 3 — 增强

| 任务 | 说明 |
|------|------|
| 3.1 Well-known 支持 | `myskill install apifox.com` 自动发现 |
| 3.2 `--pick` 选择 | 仓库有多个 skill 时交互选择 |
| 3.3 验证 | 校验 SKILL.md 格式完整性 |

## 7. 与 npx skills 对比

| 维度 | npx skills | myskill |
|------|-----------|---------|
| 设计哲学 | agent-centric | skill-centric |
| 存储 | 每个 agent 装一份 | 统一 `~/.myskills/` |
| 运行时依赖 | Node.js + npm | Python 3 |
| Agent 覆盖 | ~20 个自动检测 | 不管 agent（用户配引用） |
| 安装体积 | npm 包（大） | 单文件 ~250 行 |
| 搜索 | skills.sh 内建 | GitHub code search |
| 自定义目录 | 不支持 | `--dir` 可选 |
| 新建 agent | 需重新 `skills add` | 加一行引用即可 |

## 8. 测试验证

安装 Apifox 8 个 skills 作为验收标准：

```bash
# 方式1：直接 URL（一个一个装）
myskill install https://apifox.com/.well-known/agent-skills/apifox-cli/SKILL.md
# ... ×8

# 方式2：well-known 发现（一次装全部）
myskill install apifox.com

# 验证
myskill list
ls ~/.myskills/apifox-*/
ls ~/.hermes/skills/_myskills/apifox-*/   # Hermes 能读到
```
