"""AI 功能函数：parse_jd（JD 技能解析）、write_resume（简历要点）、interview_reply（面试官）；AI_MODE=mock 时返回预置样例"""
import json
import re
from typing import Any, Dict, List

from ai.client import chat_json, chat_text
from ai.prompts import INTERVIEW_SYSTEM, JD_PARSE_SYSTEM, RESUME_SYSTEM
from core.config import settings

MOCK_PARSE_RESULT: Dict[str, Any] = {
    "hard_skills": [
        {"name": "Python", "weight": 0.95, "is_must": True, "evidence": "熟练掌握 Python"},
        {"name": "MySQL", "weight": 0.8, "is_must": True, "evidence": "熟悉 MySQL 数据库"},
        {"name": "Linux", "weight": 0.7, "is_must": False, "evidence": "熟悉 Linux 常用命令"},
        {"name": "Git", "weight": 0.6, "is_must": False, "evidence": "使用 Git 进行代码管理"},
        {"name": "FastAPI", "weight": 0.65, "is_must": False, "evidence": "有 FastAPI 开发经验优先"},
    ],
    "soft_skills": [
        {"name": "沟通表达", "weight": 0.5, "evidence": "良好的沟通表达能力"},
        {"name": "抗压能力", "weight": 0.4, "evidence": "抗压能力强"},
    ],
    "experience": {"years_min": None},
    "education": {"degree": "本科"},
    "timing": {"start_date": "2026-03", "duration": "3个月"},
}


def _clamp(v: Any, lo: float = 0.0, hi: float = 1.0) -> float:
    try:
        v = float(v)
    except (TypeError, ValueError):
        return 0.5
    return max(lo, min(hi, v))


def _norm_skill(item: Any, default_must: bool = False) -> Dict[str, Any] | None:
    if not isinstance(item, dict):
        return None
    name = str(item.get("name") or "").strip()[:40]
    if not name:
        return None
    evidence = str(item.get("evidence") or "").strip()[:60] or None
    return {
        "name": name,
        "weight": round(_clamp(item.get("weight", 0.5)), 2),
        "is_must": bool(item.get("is_must", default_must)),
        "evidence": evidence,
    }


def _clean_list(items: Any, default_must: bool) -> List[Dict[str, Any]]:
    if not isinstance(items, list):
        return []
    out = []
    for it in items:
        s = _norm_skill(it, default_must)
        if s:
            out.append(s)
    return out


def parse_jd(jd_text: str) -> Dict[str, Any]:
    """把 JD 原文解析成结构化技能要求"""
    if settings.AI_MODE == "mock":
        return MOCK_PARSE_RESULT

    data = chat_json(JD_PARSE_SYSTEM, jd_text[:6000])
    return {
        "hard_skills": _clean_list(data.get("hard_skills"), default_must=True),
        "soft_skills": _clean_list(data.get("soft_skills"), default_must=False),
        "experience": data.get("experience") if isinstance(data.get("experience"), dict) else None,
        "education": data.get("education") if isinstance(data.get("education"), dict) else None,
        "timing": data.get("timing") if isinstance(data.get("timing"), dict) else None,
    }


MOCK_RESUME_RESULT: Dict[str, Any] = {
    "summary": "人工智能专业本科生，熟悉 Python 与数据分析，目标后端开发实习。",
    "experiences": [],
}


def write_resume(profile: Dict[str, Any], job: Dict[str, Any], experiences: List[Dict[str, Any]]) -> Dict[str, Any]:
    """根据学生档案 + 目标岗位 + 经历，生成一句话简介与每段经历的要点"""
    if settings.AI_MODE == "mock":
        return MOCK_RESUME_RESULT

    payload = {"profile": profile, "job": job, "experiences": experiences}
    data = chat_json(RESUME_SYSTEM, json.dumps(payload, ensure_ascii=False)[:8000])

    summary = str(data.get("summary") or "").strip()[:80]
    exps: List[Dict[str, Any]] = []
    for it in data.get("experiences") or []:
        if not isinstance(it, dict):
            continue
        bullets = []
        for b in it.get("bullets") or []:
            b = str(b).strip()[:60]
            if b:
                bullets.append(b)
        exps.append({"ref_id": str(it.get("ref_id") or ""), "bullets": bullets[:2]})
    return {"summary": summary, "experiences": exps}


# ---------- 模拟面试 ----------
_MOCK_QA = [
    ("intro", "你好，我是本次面试的面试官。请先做一个简短的自我介绍吧。", "表达结构", 3.5, "自我介绍"),
    ("tech", "你提到熟悉 Python，能结合项目说说你是怎么用它解决实际问题的吗？", "专业深度", 3.5, "项目中使用 Python"),
    ("tech", "如果接口响应变慢，你会从哪些方面排查？", "专业深度", 3.0, "排查思路"),
    ("project", "挑一个你最有把握的项目，说说你负责的部分和遇到的难点。", "项目经验", 3.5, "项目难点"),
    ("behavior", "如果团队里有人不认同你的技术方案，你会怎么处理？", "沟通表达", 3.0, "沟通方式"),
    ("end", "今天的面试就到这里，感谢你的参与。你可以查看本次面试的评分报告。", None, None, None),
]


def _mock_interview(history: List[Dict[str, str]]) -> Dict[str, Any]:
    asked = sum(1 for t in history if t.get("role") == "interviewer")
    idx = min(asked, len(_MOCK_QA) - 1)
    stage, reply, dim, score, ev = _MOCK_QA[idx]
    meta: Dict[str, Any] = {"stage": stage, "q_no": asked + 1, "is_followup": False, "eval": {}}
    if dim:
        meta["eval"] = {"dimension": dim, "score": score, "evidence": ev}
    return {"reply": reply, "meta": meta}


def _extract_json(raw: str) -> Dict[str, Any]:
    """从可能带 ```json 围栏或前后缀的文字里抠出 JSON 对象"""
    s = raw.strip()
    s = re.sub(r"^```[a-zA-Z]*\s*", "", s)
    s = re.sub(r"\s*```$", "", s)
    try:
        data = json.loads(s)
        return data if isinstance(data, dict) else {}
    except Exception:
        m = re.search(r"\{.*\}", s, re.S)
        if m:
            try:
                data = json.loads(m.group(0))
                return data if isinstance(data, dict) else {}
            except Exception:
                return {}
        return {}


def _parse_interview(text: str) -> Dict[str, Any]:
    """从模型输出里拆出 <reply> 与 <meta>，正则 + JSON 容错"""
    reply = None
    meta: Dict[str, Any] = {}
    m = re.search(r"<reply>(.*?)</reply>", text, re.S)
    if m:
        reply = m.group(1).strip()
    m2 = re.search(r"<meta>(.*?)</meta>", text, re.S)
    if m2:
        meta = _extract_json(m2.group(1))
    if not reply:
        # 模型没按格式输出：去掉 meta 标签后把正文当回复
        reply = re.sub(r"<meta>.*?</meta>", "", text, flags=re.S)
        reply = reply.replace("<reply>", "").replace("</reply>", "").strip()
    ev = meta.get("eval")
    if not isinstance(ev, dict):
        ev = {}
    return {
        "reply": reply or "我们继续下一题。",
        "meta": {
            "stage": meta.get("stage"),
            "q_no": meta.get("q_no"),
            "is_followup": bool(meta.get("is_followup")),
            "eval": ev,
        },
    }


def interview_reply(profile: Dict[str, Any], job: Dict[str, Any], history: List[Dict[str, str]]) -> Dict[str, Any]:
    """根据候选人档案、岗位、历史问答，产出面试官下一句（问题或结束语）与评价"""
    if settings.AI_MODE == "mock":
        return _mock_interview(history)

    ctx = "候选人档案：" + json.dumps(profile, ensure_ascii=False) + "\n目标岗位：" + json.dumps(job, ensure_ascii=False)
    if not history:
        messages = [{"role": "user", "content": ctx + "\n\n现在请开始面试，先请候选人做自我介绍。"}]
    else:
        messages = [{"role": "user", "content": ctx}]
        for t in history:
            role = "assistant" if t.get("role") == "interviewer" else "user"
            messages.append({"role": role, "content": t.get("content") or ""})

    text = chat_text(INTERVIEW_SYSTEM, messages, temperature=0.6)
    return _parse_interview(text)
