"""技能对齐：把模型抽出的自由文本技能名，对齐到技能字典的 skill_id

三级漏斗：名称/别名精确命中 → 包含匹配（取最长）→ 编辑距离 ≤2 → 未识别
"""
import json
from typing import Optional, Tuple

from sqlmodel import Session, select

from models import Skill


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


class SkillAligner:
    def __init__(self, db: Session):
        self.skills = db.exec(select(Skill)).all()
        # 小写键 -> Skill（名称与别名都进表）
        self._by_key = {}
        for s in self.skills:
            self._by_key[s.name.lower()] = s
            for a in json.loads(s.aliases or "[]"):
                self._by_key.setdefault(a.lower(), s)

    def align(self, name: str) -> Tuple[Optional[Skill], str]:
        key = (name or "").strip().lower()
        if not key:
            return None, "unmatched"

        # 1 名称 / 别名精确命中
        if key in self._by_key:
            return self._by_key[key], "exact"

        # 2 包含匹配：取最长的键，避免 JavaScript 被 Java 抢先命中
        hits = [k for k in self._by_key if len(k) >= 3 and k in key]
        if hits:
            return self._by_key[max(hits, key=len)], "contains"

        # 3 编辑距离兜底（只对长度 ≥4 的做，避免误配）
        if len(key) >= 4:
            best = None
            for s in self.skills:
                d = levenshtein(key, s.name.lower())
                if best is None or d < best[0]:
                    best = (d, s)
            if best and best[0] <= 2:
                return best[1], "fuzzy"

        return None, "unmatched"
