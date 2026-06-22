"""AI integration: OpenAI / OpenAI-compatible analysis of learning materials.

The service is deliberately defensive: it raises typed ``AIServiceError`` for
every failure mode so the GUI can show a clear message instead of crashing.
It works without the ``openai`` package being importable and is a no-op (raises
a friendly error) when no API key is configured.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
from pathlib import Path

from .schemas import AIResult
from .utils.json_utils import extract_json

# --- Prompts ---------------------------------------------------------------

SYSTEM_BASE = (
    "你是一个专业的雅思词汇整理助手。你必须只返回合法的 JSON，不要输出任何 Markdown、"
    "解释或代码块标记。JSON 必须符合以下结构：\n"
    '{"source_type": "...", "source_sentence": {"sentence","translation_cn","topic",'
    '"ielts_context"} 或 null, "items": [{"text","entry_type","phonetic","part_of_speech",'
    '"meaning_cn","meaning_en","difficulty","ielts_module":[],"topics":[],"is_highlighted",'
    '"confidence","synonyms":[{"word","difference_note","example"}],"collocations":'
    '[{"phrase","meaning_cn","example","usage_note"}],"examples":[{"sentence",'
    '"translation_cn","ielts_context"}],"memory_tip"}]}\n'
    "difficulty 取值为 basic/intermediate/advanced/high_score。"
    "entry_type 取值为 word/phrase/sentence。"
)

PROMPT_IMAGE = (
    "你是一个专业雅思词汇图片解析助手。用户会上传包含英文单词、中文释义、音标、例句和短语"
    "搭配的图片。图片可能有两栏、多栏、黄色高亮、模糊文字和中英文混排。你的任务是尽可能准确"
    "地提取其中适合雅思学习的词条。黄色高亮词通常是核心词条，应优先提取，并把它们的 "
    "is_highlighted 设为 true。不要凭空生成图片中不存在的核心词条，但可以在 synonyms、"
    "collocations、examples、memory_tip 字段中适度补充雅思学习所需信息。"
    "source_type 设为 vocabulary_list_image。必须返回合法 JSON，不要输出 Markdown。"
)

PROMPT_SENTENCE = (
    "你是一个专业雅思句子拆解和词汇整理助手。用户会输入一个英文原句、中文翻译，以及若干编号"
    "词条。你的任务是识别母句并填入 source_sentence，并将编号词条整理为结构化词汇卡片放入 "
    "items。必须保留用户已有的音标、词性、中文释义、替换表达、短语搭配。你可以补充英文释义、"
    "雅思场景、主题、例句和记忆提示。source_type 设为 sentence_breakdown_text。"
    "必须返回合法 JSON，不要输出 Markdown。"
)

PROMPT_ARTICLE = (
    "你是一个雅思高分表达提取助手。请从用户输入的英文文章中提取适合雅思写作和口语积累的单词、"
    "短语、搭配和句型。不要提取过于简单的词。优先提取抽象名词、学术动词、高分形容词、连接表达、"
    "主题表达和同义替换表达。source_type 设为 raw_article_text。"
    "必须返回合法 JSON，不要输出 Markdown。"
)

PROMPT_AUTO = (
    "请先判断用户输入属于哪种类型（句子拆解文本、普通文章或混合笔记），再据此整理为统一 JSON。"
    "如果存在明显的英文原句+中文翻译，请填入 source_sentence。"
    "必须返回合法 JSON，不要输出 Markdown。"
)

# input_type -> prompt
INPUT_PROMPTS = {
    "auto": PROMPT_AUTO,
    "image": PROMPT_IMAGE,
    "sentence": PROMPT_SENTENCE,
    "article": PROMPT_ARTICLE,
}


@dataclass
class AIConfig:
    api_key: str = ""
    base_url: str = ""
    model: str = "gpt-4.1-mini"
    enable_vision: bool = True
    enable_ocr_fallback: bool = False


class AIServiceError(Exception):
    """Raised for any AI failure, with a user-readable message."""


class AIService:
    """Thin wrapper around the OpenAI-compatible chat completions API."""

    def __init__(self, config: AIConfig):
        self.config = config

    # -- availability -------------------------------------------------------

    def is_configured(self) -> bool:
        return bool(self.config.api_key)

    def _client(self):
        if not self.config.api_key:
            raise AIServiceError(
                "尚未配置 API Key。请前往 Settings 页面填写 API Key，"
                "或继续使用手动添加、词库、复习与导出等离线功能。"
            )
        try:
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover - depends on install
            raise AIServiceError(
                "未安装 openai 库。请运行 pip install openai 后重试。"
            ) from exc
        kwargs = {"api_key": self.config.api_key}
        if self.config.base_url:
            kwargs["base_url"] = self.config.base_url
        try:
            return OpenAI(**kwargs)
        except Exception as exc:  # pragma: no cover
            raise AIServiceError(f"初始化 AI 客户端失败：{exc}") from exc

    # -- public API ---------------------------------------------------------

    def test_connection(self) -> str:
        """Send a tiny request to verify credentials. Returns a status string."""
        client = self._client()
        try:
            resp = client.chat.completions.create(
                model=self.config.model,
                messages=[{"role": "user", "content": "ping, reply with the single word: pong"}],
                max_tokens=5,
                temperature=0,
            )
            text = (resp.choices[0].message.content or "").strip()
            return f"连接成功，模型回复：{text or '(空)'}"
        except Exception as exc:
            raise self._translate_error(exc)

    def analyze_text(self, text: str, input_type: str = "auto") -> AIResult:
        if not text or not text.strip():
            raise AIServiceError("输入文本为空，请粘贴需要整理的内容。")
        system = SYSTEM_BASE + "\n" + INPUT_PROMPTS.get(input_type, PROMPT_AUTO)
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": text.strip()},
        ]
        raw = self._chat(messages)
        return self._parse(raw)

    def analyze_image(self, image_path: str | Path, extra_text: str = "") -> AIResult:
        if not self.config.enable_vision:
            raise AIServiceError(
                "已在设置中关闭 AI 图片识别。请在 Settings 中开启，或改用文本导入。"
            )
        path = Path(image_path)
        if not path.exists():
            raise AIServiceError(f"图片不存在：{path}")
        b64 = base64.b64encode(path.read_bytes()).decode("ascii")
        ext = path.suffix.lower().lstrip(".") or "png"
        if ext == "jpg":
            ext = "jpeg"
        data_url = f"data:image/{ext};base64,{b64}"
        system = SYSTEM_BASE + "\n" + PROMPT_IMAGE
        user_content = [
            {"type": "text", "text": extra_text or "请解析这张雅思词汇图片。"},
            {"type": "image_url", "image_url": {"url": data_url}},
        ]
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user_content},
        ]
        raw = self._chat(messages)
        return self._parse(raw)

    # -- internals ----------------------------------------------------------

    def _chat(self, messages: list[dict]) -> str:
        client = self._client()
        try:
            resp = client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                temperature=0.2,
            )
        except Exception as exc:
            raise self._translate_error(exc)
        if not resp.choices:
            raise AIServiceError("AI 未返回任何内容。")
        return resp.choices[0].message.content or ""

    @staticmethod
    def _parse(raw: str) -> AIResult:
        try:
            data = extract_json(raw)
        except ValueError as exc:
            raise AIServiceError(
                "AI 返回的内容不是合法 JSON，无法解析。请重试或更换模型。\n"
                f"原始返回片段：{raw[:200]}"
            ) from exc
        try:
            return AIResult.parse_loose(data)
        except Exception as exc:
            raise AIServiceError(f"AI 返回的 JSON 结构不符合预期：{exc}") from exc

    @staticmethod
    def _translate_error(exc: Exception) -> AIServiceError:
        name = exc.__class__.__name__
        msg = str(exc)
        if "Authentication" in name or "401" in msg or "invalid_api_key" in msg:
            return AIServiceError("API Key 无效或未授权（401）。请检查 Settings 中的 Key。")
        if "RateLimit" in name or "429" in msg:
            return AIServiceError("触发频率限制（429），请稍后再试。")
        if "Connection" in name or "Timeout" in name or "timed out" in msg.lower():
            return AIServiceError("网络连接失败或超时。请检查网络或 Base URL 设置。")
        if "NotFound" in name or "model" in msg.lower() and "not" in msg.lower():
            return AIServiceError(f"模型不可用：{msg}")
        return AIServiceError(f"调用 AI 失败：{msg}")


def build_service_from_settings(session=None) -> AIService:
    """Construct an AIService, preferring DB-stored settings over .env."""
    from . import config as cfg

    settings = cfg.load_settings()
    api_key = settings.openai_api_key
    base_url = settings.openai_base_url
    model = settings.openai_model
    enable_vision = True
    enable_ocr = False

    if session is not None:
        from . import crud

        api_key = crud.get_setting(session, "openai_api_key", api_key) or api_key
        base_url = crud.get_setting(session, "openai_base_url", base_url)
        model = crud.get_setting(session, "openai_model", model) or model
        enable_vision = crud.get_setting(session, "enable_vision", "1") != "0"
        enable_ocr = crud.get_setting(session, "enable_ocr_fallback", "0") == "1"

    return AIService(
        AIConfig(
            api_key=api_key,
            base_url=base_url,
            model=model,
            enable_vision=enable_vision,
            enable_ocr_fallback=enable_ocr,
        )
    )
