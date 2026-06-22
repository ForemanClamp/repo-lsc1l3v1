# IELTS Vocabulary Studio

一个本地运行、可打包成双击启动桌面软件的雅思词汇与短语学习工具。用于管理、整理和复习你积累的雅思单词、短语、例句和高分表达。

支持三类学习资料，并通过 AI（OpenAI 或兼容 OpenAI 格式的 API）自动整理为结构化词库：

1. **图片词表**：截图、扫描、拍照的单词表（支持两栏/多栏、黄色高亮词优先识别）。
2. **句子拆解型文本**：英文原句 + 中文翻译 + 编号词条。
3. **普通英文文章**：从文章中提取适合雅思写作/口语的高分词汇与表达。

> 桌面应用，**不是** Web 前后端分离架构，无需打开浏览器，无需分别启动前端/后端/数据库。

---

## 一、功能说明

- **Dashboard 首页**：总词条数、今日待复习、已掌握、各来源导入数量、最近添加、按主题/难度统计。
- **Import 导入整理**：手动添加 / 粘贴句子拆解文本 / 粘贴文章 / 上传图片，AI 自动整理。
- **ImportReview 确认页**：AI 结果不直接入库，先进入确认页，支持逐条编辑、勾选、删除、全选、重复处理（跳过/合并/新建）后再入库。
- **Library 我的词库**：搜索、按主题/难度/类型/来源筛选、查看/编辑/删除、批量删除、批量设置主题。
- **EntryDetail 词条详情**：基本信息、中英文释义、同义词及区别、搭配、例句、母句、记忆提示、复习状态、编辑/删除。
- **Daily Review 今日复习**：简化版 SM-2 间隔复习，5 种模式（英→中、中→英、母句填空、同义替换、搭配填空）、0/1/2/3 评分、进度显示。
- **Topics 雅思主题库**：16 个内置主题，按主题浏览高频词、高分短语、同义替换、搭配、例句。
- **Export 导出**：CSV / JSON / Anki CSV（Front, Back, Example, Synonyms, Collocations, Topic）/ Anki `.apkg`。
- **Settings 设置**：配置 API Key / Base URL / Model、测试连接、AI 图片识别与 OCR 开关、数据目录、备份/恢复数据库、清空示例数据（二次确认）。

**没有 API Key 也能用**：手动添加、查看词库、复习、导出、备份等全部离线功能均可正常使用，仅 AI 自动整理需要 API Key。

---

## 二、技术栈

Python 3.11+、PySide6（GUI）、SQLite + SQLAlchemy（数据库/ORM）、Pydantic（校验）、OpenAI Python SDK、Pillow（图片）、python-dotenv（配置）、PyInstaller（打包）。可选：pandas、genanki（Anki 牌组）、pytesseract（本地 OCR fallback）。

---

## 三、开发环境安装

```bash
# 1. 克隆并进入项目
cd ielts-vocabulary-studio

# 2. 创建虚拟环境
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 3. 安装依赖
pip install -r requirements.txt
```

> Linux 上运行 GUI 可能还需要系统库（如 `libegl1`、`libxkbcommon0`、`libdbus-1-3` 等）；
> 不同发行版包名略有差异。

---

## 四、如何运行开发版

```bash
python run_dev.py
```

- 自动创建 `data/ uploads/ exports/ logs/` 目录；
- 初始化数据库；
- **首次运行数据库为空时自动插入示例数据**；
- 启动 PySide6 主窗口。

不想插入示例数据：

```bash
python run_dev.py --no-seed
```

---

## 五、如何配置 API Key

两种方式（任选其一，数据库设置优先级高于 `.env`）：

**方式 A：Settings 页面（推荐）**
1. 打开软件 → 左侧 `Settings 设置`；
2. 填写 **API Key**、**Base URL**（官方留空；兼容服务如 `https://api.your-provider.com/v1`）、**Model Name**（如 `gpt-4.1-mini`）；
3. 点击 **保存设置**，再点 **测试 API 连接** 验证。
4. API Key 保存在本地 SQLite 的 `AppSetting` 表中，仅存于本机，不会上传。

**方式 B：`.env` 文件**
```bash
cp .env.example .env
# 编辑 .env
OPENAI_API_KEY=sk-...
OPENAI_BASE_URL=
OPENAI_MODEL=gpt-4.1-mini
```

> 代码中不会硬编码任何 API Key。

---

## 六、如何测试文本导入（句子拆解）

1. `Import 导入整理` → 资料类型选择 **句子拆解**；
2. 粘贴例如：
   ```
   Optimism does not ignore difficulties, but equips us with courage to conquer them.
   乐观并非无视困境，而是赋予我们战胜困境的勇气。

   1. optimism /ˈɒptɪmɪzəm/ n. 乐观；乐观主义
   替换：positive outlook, hopefulness
   optimism about sth 对某事持乐观态度

   2. ignore /ɪɡˈnɔː(r)/ v. 忽视；无视
   替换：neglect, overlook
   ```
3. 点 **AI 整理** → 进入确认页 → 检查/编辑/勾选 → **确认入库**。

普通文章导入同理，资料类型选择 **普通文章**。

---

## 七、如何测试图片导入

1. `Import 导入整理` → 点 **选择图片…**（可用项目自带的 `assets/demo_sample.jpg` 体验）；
2. 资料类型会自动切换为 **图片词表**；
3. 点 **AI 整理**（需已配置 API Key 且模型支持视觉，且 Settings 中开启“AI 图片识别”）；
4. 黄色高亮词会被优先识别为核心词条；
5. 进入确认页 → 编辑/勾选 → **确认入库**。

未配置视觉模型时，可在 Settings 中开启 **本地 OCR fallback**（需安装 Tesseract）。

---

## 八、如何测试复习功能

1. `Daily Review 今日复习` → 点 **开始 / 重新加载**；
2. 按提示回忆，点 **显示答案**；
3. 选择 **0 完全不会 / 1 模糊 / 2 基本记得 / 3 熟练掌握**；
4. 系统按简化版 SM-2 更新复习间隔、掌握度并写入复习日志；
5. 复习列表为空时会提示“今日复习已全部完成”。

---

## 九、如何导出 Anki CSV

1. `Export 导出` → 点 **导出 Anki CSV**；
2. 完成后弹窗显示文件路径，文件位于 `exports/` 目录；
3. Anki 字段：`Front, Back, Example, Synonyms, Collocations, Topic`；
4. 在 Anki 中“导入文件”，分隔符选择逗号、允许 HTML。
5. 也可点 **导出 Anki 牌组(.apkg)** 直接生成可双击导入的牌组（需安装 `genanki`）。

---

## 十、如何打包 Windows 版本

```bat
build_windows.bat
```

或：

```bash
python build.py
```

生成：`dist\IELTS Vocabulary Studio\IELTS Vocabulary Studio.exe`（双击启动）。

---

## 十一、如何打包 Linux 版本

```bash
bash build_linux.sh
```

或：

```bash
python build.py
```

生成：`dist/IELTS Vocabulary Studio/IELTS Vocabulary Studio`（双击/运行启动）。

---

## 打包后的数据保存位置

打包后的程序本体是**只读**的，所有可写数据（数据库、上传图片、导出文件、日志）会保存到**每个用户的可写目录**：

| 平台    | 数据目录 |
|---------|----------|
| Windows | `%APPDATA%\IELTSVocabularyStudio\` |
| macOS   | `~/Library/Application Support/IELTSVocabularyStudio/` |
| Linux   | `${XDG_DATA_HOME:-~/.local/share}/IELTSVocabularyStudio/` |

其下包含 `data/`（含 `ielts_vocab.db`）、`uploads/`、`exports/`、`logs/`。首次启动会自动创建。
开发版（`python run_dev.py`）则把这些目录放在项目根目录下，便于开发调试。

可在 `Settings 设置` 页面查看具体路径，并一键打开数据目录 / 导出目录。

---

## 十二、常见问题（FAQ）

- **没有 API Key 能用吗？** 能。手动添加、词库、复习、导出、备份等离线功能全部可用，只有 AI 自动整理需要 Key。
- **AI 调用失败/报错？** 软件会弹出清晰提示而不会崩溃，常见原因：Key 无效（401）、频率限制（429）、网络/Base URL 错误、模型不支持视觉、返回非合法 JSON。
- **图片识别没反应？** 确认 Settings 已开启“AI 图片识别”，且所选模型支持视觉输入。
- **图片格式不支持？** 支持 png/jpg/jpeg/bmp/webp/gif/tiff，其它格式会提示错误。
- **词条重复怎么办？** 导入时可选择 **跳过 / 合并（推荐）/ 创建新词条**。
- **Linux 启动报缺少 Qt 库？** 安装对应系统依赖（如 `libegl1`、`libxkbcommon0` 等）。
- **数据存在哪里？** 见上方“打包后的数据保存位置”，或在 Settings 中查看。

---

## 十三、运行测试

```bash
pip install -r requirements.txt
pytest -q
```

包含数据库 CRUD、SM-2 复习算法、AI JSON 解析与 schema 校验的基础测试。

---

## 十四、后续扩展计划

1. 语音发音（TTS）
2. 听写模式
3. AI 自动生成雅思写作段落
4. AI 批改用户例句
5. 多设备同步
6. 本地大模型替代云端 API
7. 移动端 App
8. 更完整的 SM-2 或 FSRS 复习算法
9. OCR 精度优化
10. 图片批量导入

---

## 项目结构

```
ielts-vocabulary-studio/
├── app/
│   ├── main.py            # 入口：日志、初始化、启动 GUI
│   ├── config.py          # 配置与可写目录管理（兼容 PyInstaller）
│   ├── database.py        # 引擎/会话/初始化/备份恢复
│   ├── models.py          # SQLAlchemy ORM 模型
│   ├── schemas.py         # Pydantic 校验（统一 AI 输出结构）
│   ├── crud.py            # 数据访问层
│   ├── ai_service.py      # AI 服务（三类 prompt、统一 JSON）
│   ├── image_service.py   # 图片校验/压缩/RGB/保存/OCR
│   ├── review_service.py  # 简化版 SM-2 复习调度
│   ├── export_service.py  # CSV/JSON/Anki 导出
│   ├── import_service.py  # 入库与重复处理
│   ├── seed_demo_data.py  # 示例数据
│   ├── constants.py       # 主题/难度等常量
│   ├── utils/             # time/file/json 工具
│   └── ui/                # 各页面、组件、样式
├── data/  uploads/  exports/  logs/   # 运行时可写目录（开发版）
├── assets/                # icon.png, demo_sample.jpg
├── tests/                 # pytest 测试
├── requirements.txt
├── .env.example
├── run_dev.py             # 开发启动
├── run_app.py             # 打包入口
├── build.py / build_windows.bat / build_linux.sh
└── IELTS_Vocabulary_Studio.spec
```
