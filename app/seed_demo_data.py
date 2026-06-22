"""Seed the database with demo data.

Inserts a 'mother sentence' with six analysed entries, plus an image-list style
batch of crime/deception themed words. Every entry gets full relations and a
ReviewState. Safe to call repeatedly: existing entries (by text) are skipped.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from . import crud
from .database import session_scope
from .schemas import ItemSchema, SourceSentenceSchema

MOTHER_SENTENCE = SourceSentenceSchema(
    sentence="Optimism does not ignore difficulties, but equips us with courage to conquer them.",
    translation_cn="乐观并非无视困境，而是赋予我们战胜困境的勇气。",
    topic="attitude, resilience, personal growth",
    ielts_context="Writing Task 2 / Speaking Part 3",
)

SENTENCE_ITEMS = [
    ItemSchema(
        text="optimism", entry_type="word", phonetic="/ˈɒptɪmɪzəm/", part_of_speech="noun",
        meaning_cn="乐观；乐观主义",
        meaning_en="a tendency to be hopeful and confident about the future",
        difficulty="intermediate", ielts_module=["writing", "speaking"],
        topics=["attitude", "personal growth"], confidence=0.95,
        synonyms=[{"word": "positive outlook", "difference_note": "more natural in speaking and writing"},
                  {"word": "hopefulness"}],
        collocations=[{"phrase": "optimism about sth", "meaning_cn": "对某事持乐观态度",
                       "example": "There is growing optimism about renewable energy.",
                       "usage_note": "Useful for IELTS Writing Task 2."},
                      {"phrase": "be optimistic about sth", "meaning_cn": "对某事持乐观态度"}],
        examples=[{"sentence": "Optimism does not ignore difficulties, but equips us with courage to conquer them.",
                   "translation_cn": "乐观并非无视困境，而是赋予我们战胜困境的勇气。",
                   "ielts_context": "Writing Task 2"}],
        memory_tip="optimism 是名词，形容词是 optimistic，常用搭配是 be optimistic about sth。",
    ),
    ItemSchema(
        text="ignore", entry_type="word", phonetic="/ɪɡˈnɔː(r)/", part_of_speech="verb",
        meaning_cn="忽视；无视", meaning_en="to pay no attention to something",
        difficulty="basic", ielts_module=["writing", "speaking"], topics=["attitude"],
        synonyms=[{"word": "neglect"}, {"word": "overlook"}],
        collocations=[{"phrase": "ignore the problem", "meaning_cn": "忽视问题"},
                      {"phrase": "blindly ignore", "meaning_cn": "一味无视"}],
        examples=[{"sentence": "We must not ignore the long-term effects of pollution.",
                   "translation_cn": "我们不能忽视污染的长期影响。", "ielts_context": "Writing Task 2"}],
        memory_tip="ignore = i(不)+gnore，记成“不去理会”。",
    ),
    ItemSchema(
        text="difficulty", entry_type="word", phonetic="/ˈdɪfɪkəlti/", part_of_speech="noun",
        meaning_cn="困难；困境", meaning_en="a problem or an obstacle that is hard to deal with",
        difficulty="basic", ielts_module=["writing", "speaking"], topics=["personal growth"],
        synonyms=[{"word": "hardship"}, {"word": "dilemma"}, {"word": "obstacle"}],
        collocations=[{"phrase": "financial difficulty", "meaning_cn": "经济困难"},
                      {"phrase": "overcome difficulties", "meaning_cn": "克服困难"}],
        examples=[{"sentence": "Many students face financial difficulties during their studies.",
                   "translation_cn": "许多学生在学习期间面临经济困难。", "ielts_context": "Writing Task 2"}],
    ),
    ItemSchema(
        text="equip", entry_type="word", phonetic="/ɪˈkwɪp/", part_of_speech="verb",
        meaning_cn="配备；使具备", meaning_en="to provide somebody with what is needed for a purpose",
        difficulty="intermediate", ielts_module=["writing"], topics=["education", "personal growth"],
        synonyms=[{"word": "endow"}, {"word": "furnish"}, {"word": "provide"}],
        collocations=[{"phrase": "equip sb with sth", "meaning_cn": "使某人具备某物",
                       "example": "Education equips students with practical skills."}],
        examples=[{"sentence": "Schools should equip students with the skills they need for the workplace.",
                   "translation_cn": "学校应使学生具备职场所需的技能。", "ielts_context": "Writing Task 2"}],
        memory_tip="equip sb with sth 是高分写作搭配。",
    ),
    ItemSchema(
        text="courage", entry_type="word", phonetic="/ˈkʌrɪdʒ/", part_of_speech="noun",
        meaning_cn="勇气；胆量", meaning_en="the ability to do something difficult or dangerous",
        difficulty="basic", ielts_module=["speaking", "writing"], topics=["personal growth", "attitude"],
        synonyms=[{"word": "bravery"}, {"word": "nerve"}],
        collocations=[{"phrase": "have the courage to do sth", "meaning_cn": "有勇气做某事"}],
        examples=[{"sentence": "It takes courage to admit your own mistakes.",
                   "translation_cn": "承认自己的错误需要勇气。", "ielts_context": "Speaking Part 3"}],
    ),
    ItemSchema(
        text="conquer", entry_type="word", phonetic="/ˈkɒŋkə(r)/", part_of_speech="verb",
        meaning_cn="战胜；攻克", meaning_en="to successfully overcome a problem or weakness",
        difficulty="advanced", ielts_module=["writing"], topics=["personal growth"],
        synonyms=[{"word": "overcome"}, {"word": "defeat"}, {"word": "surmount"}],
        collocations=[{"phrase": "conquer obstacles", "meaning_cn": "克服障碍"},
                      {"phrase": "conquer hardships", "meaning_cn": "战胜艰难"}],
        examples=[{"sentence": "With determination, people can conquer almost any obstacle.",
                   "translation_cn": "凭借决心，人们几乎可以克服任何障碍。", "ielts_context": "Writing Task 2"}],
    ),
]

# Image-vocabulary-list style entries (crime / deception / society theme).
# Compact tuples: (text, pos, phonetic, meaning_cn, meaning_en, topic, difficulty,
#                  [synonyms], [(collocation, meaning_cn)], (example, translation_cn))
_IMAGE_RAW = [
    ("steal", "verb", "/stiːl/", "偷窃", "to take something without permission", "Crime", "basic",
     ["pilfer", "rob"], [("steal money", "偷钱")],
     ("He was caught trying to steal a car.", "他偷车时被抓。")),
    ("thief", "noun", "/θiːf/", "小偷；贼", "a person who steals", "Crime", "basic",
     ["robber", "burglar"], [("catch a thief", "抓小偷")],
     ("The thief was sentenced to two years in prison.", "小偷被判两年监禁。")),
    ("murder", "noun", "/ˈmɜːdə(r)/", "谋杀", "the crime of killing someone deliberately", "Crime", "intermediate",
     ["homicide", "killing"], [("commit murder", "犯下谋杀罪")],
     ("He was convicted of murder.", "他被判犯有谋杀罪。")),
    ("suicide", "noun", "/ˈsuːɪsaɪd/", "自杀", "the act of killing oneself", "Health", "advanced",
     ["self-harm"], [("commit suicide", "自杀")],
     ("Mental health support can help prevent suicide.", "心理健康支持有助于预防自杀。")),
    ("deceive", "verb", "/dɪˈsiːv/", "欺骗", "to make someone believe something untrue", "Deception", "advanced",
     ["mislead", "delude"], [("deceive sb into doing sth", "欺骗某人做某事")],
     ("Advertisements sometimes deceive consumers.", "广告有时会欺骗消费者。")),
    ("cheat", "verb", "/tʃiːt/", "作弊；欺骗", "to act dishonestly to gain an advantage", "Deception", "basic",
     ["defraud", "swindle"], [("cheat in an exam", "考试作弊")],
     ("Students who cheat in exams may be expelled.", "考试作弊的学生可能被开除。")),
    ("fraud", "noun", "/frɔːd/", "欺诈", "the crime of deceiving people for money", "Crime", "advanced",
     ["scam", "deception"], [("commit fraud", "进行欺诈")],
     ("The company was accused of financial fraud.", "该公司被指控金融欺诈。")),
    ("liar", "noun", "/ˈlaɪə(r)/", "说谎者", "a person who tells lies", "Deception", "basic",
     ["deceiver"], [("a compulsive liar", "惯于说谎的人")],
     ("No one trusts a habitual liar.", "没人信任一个惯于说谎的人。")),
    ("trap", "noun", "/træp/", "陷阱；圈套", "a trick to catch or deceive someone", "Deception", "intermediate",
     ["snare", "pitfall"], [("fall into a trap", "落入陷阱")],
     ("Consumers can easily fall into a debt trap.", "消费者很容易陷入债务陷阱。")),
    ("trick", "noun", "/trɪk/", "诡计；把戏", "a clever act intended to deceive", "Deception", "basic",
     ["ruse", "ploy"], [("play a trick on sb", "捉弄某人")],
     ("Scammers use clever tricks to fool victims.", "骗子用巧妙的诡计欺骗受害者。")),
    ("pretend", "verb", "/prɪˈtend/", "假装", "to behave as if something is true when it is not", "Deception", "intermediate",
     ["feign", "fake"], [("pretend to do sth", "假装做某事")],
     ("She pretended not to notice the mistake.", "她假装没有注意到这个错误。")),
    ("fool", "verb", "/fuːl/", "愚弄；欺骗", "to trick someone", "Deception", "basic",
     ["dupe", "trick"], [("fool sb into sth", "欺骗某人做某事")],
     ("You cannot fool all the people all the time.", "你无法永远愚弄所有人。")),
    ("stigma", "noun", "/ˈstɪɡmə/", "污名；耻辱", "strong social disapproval", "Society", "high_score",
     ["disgrace", "shame"], [("the stigma attached to sth", "与……相关的污名")],
     ("There is still a stigma attached to mental illness.", "精神疾病仍带有污名。")),
    ("confess", "verb", "/kənˈfes/", "坦白；承认", "to admit you have done something wrong", "Crime", "intermediate",
     ["admit", "own up"], [("confess to sth", "坦白某事")],
     ("The suspect finally confessed to the crime.", "嫌疑人最终对罪行供认不讳。")),
    ("conform", "verb", "/kənˈfɔːm/", "遵从；顺应", "to behave in the way most people do", "Society", "advanced",
     ["comply", "adapt"], [("conform to sth", "遵从某事")],
     ("People often conform to social norms.", "人们常常遵从社会规范。")),
    ("reconcile", "verb", "/ˈrekənsaɪl/", "调和；使和解", "to make two ideas or people compatible again", "Society", "high_score",
     ["harmonise", "settle"], [("reconcile A with B", "调和 A 与 B")],
     ("It is hard to reconcile economic growth with environmental protection.",
      "经济增长与环境保护很难调和。")),
    ("obey", "verb", "/əˈbeɪ/", "服从；遵守", "to do what you are told to do", "Law", "basic",
     ["comply", "follow"], [("obey the law", "遵守法律")],
     ("Citizens are expected to obey the law.", "公民应当遵守法律。")),
    ("obedient", "adjective", "/əˈbiːdiənt/", "顺从的；听话的", "willing to obey", "Society", "intermediate",
     ["compliant", "dutiful"], [("an obedient child", "听话的孩子")],
     ("Obedient employees are not always the most creative.", "顺从的员工未必最有创造力。")),
    ("succumb", "verb", "/səˈkʌm/", "屈服；屈从", "to fail to resist something", "Attitude", "high_score",
     ["yield", "give in"], [("succumb to temptation", "屈从于诱惑")],
     ("Many people succumb to peer pressure.", "许多人屈从于同辈压力。")),
    ("penalty", "noun", "/ˈpenəlti/", "处罚；惩罚", "a punishment for breaking a rule or law", "Law", "intermediate",
     ["punishment", "fine"], [("impose a penalty", "处以惩罚")],
     ("Heavy penalties may deter dangerous driving.", "重罚可能会遏制危险驾驶。")),
    ("fine", "noun", "/faɪn/", "罚款", "money paid as a punishment", "Law", "basic",
     ["penalty"], [("pay a fine", "缴纳罚款")],
     ("Drivers who speed must pay a fine.", "超速的司机必须缴纳罚款。")),
    ("mortgage", "noun", "/ˈmɔːɡɪdʒ/", "抵押贷款", "a loan to buy property", "Finance", "advanced",
     ["home loan"], [("take out a mortgage", "办理抵押贷款")],
     ("Many young couples take out a mortgage to buy a home.", "许多年轻夫妇办理抵押贷款买房。")),
]


def _build_image_items() -> list[ItemSchema]:
    items: list[ItemSchema] = []
    for (text, pos, phon, mcn, men, topic, diff, syns, cols, ex) in _IMAGE_RAW:
        items.append(ItemSchema(
            text=text, entry_type="word", phonetic=phon, part_of_speech=pos,
            meaning_cn=mcn, meaning_en=men, difficulty=diff,
            ielts_module=["writing", "speaking"], topics=[topic], is_highlighted=True,
            confidence=0.9,
            synonyms=[{"word": s} for s in syns],
            collocations=[{"phrase": p, "meaning_cn": m} for (p, m) in cols],
            examples=[{"sentence": ex[0], "translation_cn": ex[1], "ielts_context": "Writing Task 2"}],
        ))
    return items


def seed(session: Session | None = None) -> int:
    """Insert demo data. Returns the number of entries created."""
    if session is not None:
        return _seed_with_session(session)
    with session_scope() as s:
        return _seed_with_session(s)


def _seed_with_session(session: Session) -> int:
    created = 0
    ss = crud.get_or_create_source_sentence(session, MOTHER_SENTENCE)

    for item in SENTENCE_ITEMS:
        if crud.find_entry_by_text(session, item.text):
            continue
        entry = crud.create_entry_from_item(
            session, item, source_type="demo", raw_context=MOTHER_SENTENCE.sentence
        )
        crud.link_entry_to_source_sentence(session, entry.id, ss.id)
        created += 1

    for item in _build_image_items():
        if crud.find_entry_by_text(session, item.text):
            continue
        crud.create_entry_from_item(session, item, source_type="demo")
        created += 1

    session.commit()
    return created


def clear_demo_data(session: Session | None = None) -> int:
    """Delete entries that were created from demo data. Returns count removed."""
    if session is not None:
        return _clear_with_session(session)
    with session_scope() as s:
        return _clear_with_session(s)


def _clear_with_session(session: Session) -> int:
    entries = crud.list_entries(session, source_type="demo")
    ids = [e.id for e in entries]
    removed = crud.delete_entries(session, ids)
    session.commit()
    return removed


if __name__ == "__main__":  # pragma: no cover
    from .database import init_engine

    init_engine()
    n = seed()
    print(f"Seeded {n} demo entries.")
