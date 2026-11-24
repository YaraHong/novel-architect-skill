# Novel Architect Skill

一个**独立、可迁移、不绑定特定 IDE/模型**的长篇网文拆书、立项与整本 JSON 架构技能包，专为「**借爆款节奏、零抄袭重构、先定全书再批量出正文**」的工作流设计。

吸收了开源社区长篇创作 Skill 的工程化长处，同时专为 **NovelCore** 正文引擎去掉了冗余正文生成步骤：
- **吸收 `oh-story-claudecode`**：机械分章索引 + 黄金三章量化体检（段长/对话率/标点/冲突字位）+ 按时刻渐进加载 + 「后面才揭开或用上的东西」按卷锁闸。
- **吸收 `novel-creator-skill`**：铁律阻塞确认 + A/B/C 推进配额（反剧情加速/反向刹车）+ 独立红队审查。
- **吸收 `chinese-novelist-skill`**：角色“矛盾+致命缺陷+镜像反派”建档原则。
- **纯标准库零依赖脚本**：`index_novel.py`（自动识别 UTF-8 / GB18030 分章与量化体检）+ `book_kit.py`（硬体检 + 反短剧套壳拦截 + 拼装导出 + 一键导进 NovelCore）。

---

## 目录结构

```text
F:\novel-architect-skill\
├── .gitignore
├── README.md
└── skills\
    └── novel-architect\
        ├── SKILL.md                        # 主入口规范（Antigravity / Claude Code / Codex 通用）
        ├── references\
        │   ├── 01-analyze-benchmark.md     # 拆对标火书：量化体检 + 奇观/因果/搭档拆解
        │   ├── 02-concept-and-bible.md     # 反流水线套壳黑名单 + 三路差异立项 + 全书圣经
        │   ├── 03-volume-and-arcs.md       # 排纲四问 + 反向刹车 A/B/C 配额 + 1 行总表
        │   ├── 04-batch-json.md            # 5 章一批扩写 JSON（四件套硬门禁 + 账本同步）
        │   ├── 05-redteam-audit.md         # 干净窗口毒舌红队质检
        │   └── genres\
        │       ├── folk-adventure.md       # 民间秘闻 / 盗墓探险 / 阴阳先生流
        │       ├── urban-horror.md         # 都市灵异 / 规则怪谈 / 荒诞悬疑流
        │       └── universal-webnovel.md   # 通用商业网文框架
        └── scripts\
            ├── index_novel.py              # 参考小说分章索引 & 黄金三章量化体检
            └── book_kit.py                 # 整本 JSON 项目的 init / check / build / --import
```

---

## 如何挂载 / 迁移到不同 Agent

只需把 `skills/novel-architect` 整个文件夹复制（或软链接）到对应工具的 Skills 目录：

- **Antigravity（单工作区或全局）**：放到 `<workspace>/.agents/skills/novel-architect` 或 `~/.gemini/config/skills/novel-architect`
- **Claude Code**：放到 `~/.claude/skills/novel-architect`（或项目 `.claude/skills/novel-architect`）
- **Codex / Cursor**：将工作区指向本目录或把 `.agents/skills/novel-architect` 放进目标仓库

---

## 全流程 4 句话开跑（自己不用敲命令）

1. **先拆参考火书**：
   > 用 `novel-architect` 帮我拆一下 `C:\Users\yaohong\Documents\小说\《我当阴阳先生的那几年》.txt` 的前 10 章，先跑量化体检和核心引擎拆解，拆完再按我喜欢的《盗墓笔记/阴阳先生》风格给我出 3 套完全不走套路的新书立项。
2. **拍板立项，出圣经与全书 1 行总表**：
   > 我选第 X 个方案，按 60 章（分 3 卷）写入 `projects/<书名>/` 的 `00_meta.json`、`01_bible_and_arcs.md`、`state_ledger.md`，写完总表停下来让我删水章。
3. **5 章一批滚出全部 JSON**：
   > 扩写第 1～5 章到 `batches/ch_001_005.json`，同步更新 `state_ledger.md` 并跑 `book_kit.py check`，0 报错后再回我。
   - 每满 1 卷（约 20 章），新开空白对话跑一次红队质检。
4. **拼装并直接推入 NovelCore**：
   > 运行 `book_kit.py build projects/<书名> --import`，把 NovelCore 写作台链接发给我。
