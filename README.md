# Novel Architect Skill

一个**独立、可迁移、不绑定特定 IDE/模型**的中文网文创作技能仓库，目前已内置两套配合 **InkBone** 使用的专精 Skill：

1. **`novel-architect`**（长篇架构流）：长篇网文拆书、反套路立项与整本 JSON 架构技能（前端对应「长篇写作」）；
2. **`short-story-writer`**（短篇精修流）：通用番茄短篇（6,000～15,000 字）直接写作与标准 `.txt` 导出技能（写完直接拖进 InkBone「短篇精修」做朱雀检测与 12B 去 AI 味）。

---

## 目录结构

```text
novel-architect-skill/
├── .gitignore
├── README.md
└── skills/
    ├── novel-architect/                    # 长篇架构流 Skill
    │   ├── SKILL.md
    │   ├── references/
    │   └── scripts/
    └── short-story-writer/                 # 番茄短篇创作流 Skill
        ├── SKILL.md                        # 4 步短篇写作工作流与确认门禁
        └── references/
            ├── craft_rules.md              # 番茄短篇技法、手机节奏与反 AI 套话清单
            └── inkbone_format.md           # InkBone「短篇精修」标准 TXT 导出规范
```

---

## 如何挂载 / 迁移到不同 Agent

只需把 `skills/` 下的对应目录复制（或创建目录联接/软链接）到工具的 Skills 目录：

- **Antigravity（全局可用，推荐）**：
  - `skills/novel-architect` → `~/.gemini/config/skills/novel-architect`
  - `skills/short-story-writer` → `~/.gemini/config/skills/short-story-writer`
- **Antigravity（单工作区）**：放到 `<workspace>/.agents/skills/`
- **Claude Code**：放到 `~/.claude/skills/`（或项目 `.claude/skills/`）
- **Codex / Cursor**：将 `.agents/skills/` 指向对应技能目录

---

## 短篇创作 3 句话开跑（`short-story-writer`）

1. **对齐脑洞与分节纲**：
   > 用 `short-story-writer` 帮我构思一个番茄短篇：【你的核心梗 / 人设 / 第一人称或第三人称】，先出梗概、终局底牌和逐节大纲，我确认后再开写。
2. **分节出正文**：
   > 确认这个纲，按每批 2～3 节开始写正文，写完发我把把节奏。
3. **自检并导出 InkBone 标准 TXT**：
   > 全篇写完了，跑一遍去水与 AI 套话自检，按 InkBone 标准格式导出为 `E:\xxx\书名.txt`。

---

## 长篇架构 4 句话开跑（`novel-architect`）

1. **先拆参考火书**：
   > 用 `novel-architect` 帮我拆一下 `C:\Users\yaohong\Documents\小说\《我当阴阳先生的那几年》.txt` 的前 10 章，先跑量化体检和核心引擎拆解，拆完再按我喜欢的《盗墓笔记/阴阳先生》风格给我出 3 套完全不走套路的新书立项。
2. **拍板立项，出圣经与全书 1 行总表**：
   > 我选第 X 个方案，按 60 章（分 3 卷）写入 `projects/<书名>/` 的 `00_meta.json`、`01_bible_and_arcs.md`、`state_ledger.md`，写完总表停下来让我删水章。
3. **5 章一批滚出全部 JSON**：
   > 扩写第 1～5 章到 `batches/ch_001_005.json`，同步更新 `state_ledger.md` 并跑 `book_kit.py check`，0 报错后再回我。
   - 每满 1 卷（约 20 章），新开空白对话跑一次红队质检。
4. **拼装并直接推入 InkBone**：
   > 运行 `book_kit.py build projects/<书名> --import`，把写作台链接发给我。
