#!/usr/bin/env python3
"""문항 데이터 전수 검사 (1.0.3 · 2026-11-13) — 언어마다 600문항

    python3 tools/pd_check.py            → 언어별 오류 수 · 앞의 몇 개
검사: JSON 읽힘 · 빈칸이 정확히 하나 · 정답이 본문에 있음 · 빈칸에 정답을 넣으면 본문 조각이 됨
     · 오답 셋이 서로 다르고 정답과 다름 · 힌트에 정답이 안 들어감 · 출처 표시(PD 교체 끝난 언어만)
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Q = os.path.join(ROOT, "assets/data/questions")
PD = {"en", "de", "zh", "zh-Hant", "ja", "ko", "es", "fr", "it", "pt", "ru", "ar", "vi"}  # id · th 는 ④
sq = lambda s: re.sub(r"\s+", "", s)
total = 0
for d in sorted(x for x in os.listdir(Q) if os.path.isdir(os.path.join(Q, x)) and x != "meta"):
    errs, n = [], 0
    for f in sorted(glob.glob(os.path.join(Q, d, "*.json"))):
        try:
            data = json.load(open(f, encoding="utf-8"))
        except Exception as e:
            errs.append(f"{os.path.basename(f)}: JSON {e}"); continue
        for k, q in data.items():
            n += 1
            c, qs, fv = q["correct"], q["question"], q["full_verse"]
            if qs.count("_____") != 1 or "______" in qs:
                errs.append(f"{k}: 빈칸 {qs.count('_____')}개"); continue
            if not c.strip() or c not in fv:
                errs.append(f"{k}: 정답이 본문에 없음 «{c}»"); continue
            b = qs.find("_____")
            pairs = {"«": "»", "'": "'", '"': '"', "“": "”", "‘": "’", "「": "」", "『": "』"}
            opens = [i for i in (qs.find(ch) for ch in pairs) if 0 <= i < b]
            o = min(opens) if opens else -1
            e = qs.rfind(pairs[qs[o]]) if o >= 0 else -1
            body = qs[o + 1:e if e > b else len(qs)].strip()
            if d in PD and sq(body.replace("_____", c)) not in sq(fv):
                errs.append(f"{k}: 빈칸 채운 질문이 본문과 다름")
            w = q["wrong"]
            if len(w) != 3 or len(set(w)) != 3 or c in w:
                errs.append(f"{k}: 오답 {w}")
            h = q.get("hint", "")
            if d in PD and len(c) > 1 and c.lower() in h.lower():
                errs.append(f"{k}: 힌트에 정답")
            if d in PD and not q.get("text_source"):
                errs.append(f"{k}: 출처 없음")
    total += len(errs)
    print(f"{d:8} {n:4}문항  오류 {len(errs)}" + ("" if not errs else "  " + " | ".join(errs[:4])))
sys.exit(1 if total else 0)
