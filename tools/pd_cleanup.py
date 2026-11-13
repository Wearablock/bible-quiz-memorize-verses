#!/usr/bin/env python3
"""1.0.3 ③ 마무리 (2026-11-13) — pd_replace.py 뒤에 한 번 돌린다. 몇 번 돌려도 같은 결과.

    python3 tools/pd_cleanup.py

  · vi   옛 VNI 글꼴 찌꺼기(Aáy → Ấy …) · 절 번호 표시 «(05-1)»
  · es   RV1909 의 첫 낱말 대문자(BIENAVENTURADO → Bienaventurado) · « ;» 띄어쓰기
  · 시편 표제 남은 4문항(es 62:1 · it 51:1 · it 19:1 · pt 51:1)
  · 원문 오타 몇 개(pt · it) — 에이전트 검수에서 나온 것만
  · fr 두 문항(Marc 11:23 · Matthieu 17:20) — 질문에 따옴표가 없어 도구가 못 바꾼 것 → LSG 본문으로
"""
import glob, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Q = os.path.join(ROOT, "assets/data/questions")
FIELDS = ("question", "full_verse", "correct", "hint")

VI = [("Aáy", "Ấy"), ("Aùp", "Áp"), ("Aùnh", "Ánh"), ("Aân", "Ân"), ("Oâng", "Ông"), ("Oâi", "Ôi"), ("Eùp", "Ép"), ("bất k”", "bất kỳ")]
TYPO = {"pt": [(r"\bsava\b", "salva"), (r"\btonaram-se\b", "tornaram-se")],
        "it": [(r"L’Eterno e vicino", "L’Eterno è vicino"), (r"benevolenza e per tutta", "benevolenza è per tutta"),
               (r"non se e dipartirà", "non se ne dipartirà"), (r"\bda intelligenza\b", "dà intelligenza")]}
TITLE = {("es", "q_psalms_035"): "á Jeduthún: Salmo de David. ",
         ("it", "q_psalms_016"): "Al Capo dei musici. Salmo di Davide. ",
         ("it", "q_forgiveness_024"): "Salmo di Davide, quando il profeta Natan venne a lui, dopo che Davide era stato da Batseba. ",
         ("pt", "q_forgiveness_024"): None}  # pt 은 첫 마침표까지(표제가 길다)
FR = {"faith_014": ("MAR 11:23", "montagne", None), "faith_019": ("MAT 17:20", "sénevé", None)}  # 본문은 LSG 원문 파일에서


def cap(m):
    w = m.group(0)
    return w[0] + w[1:].lower()


def each(lang):
    for f in sorted(glob.glob(os.path.join(Q, lang, "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        yield f, d
        json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        open(f, "a").write("\n")


def sub_all(q, fn):
    for k in FIELDS:
        if isinstance(q.get(k), str):
            q[k] = fn(q[k])
    q["wrong"] = [fn(w) for w in q["wrong"]]


n = {}
for lang in ("vi", "es", "pt", "it", "fr"):
    for f, d in each(lang):
        for k, q in d.items():
            before = json.dumps(q, ensure_ascii=False)
            if lang == "vi":
                def fv(s):
                    for a, b in VI:
                        s = s.replace(a, b)
                    return re.sub(r"\(\d\d-\d+\)\s*", "", s)
                sub_all(q, fv)
            if lang == "es" and q.get("text_source"):
                sub_all(q, lambda s: re.sub(r"\b[A-ZÁÉÍÓÚÑ]{2,}\b(?=[^\"]*$)|\b[A-ZÁÉÍÓÚÑ]{2,}\b", cap, s).replace(" ;", ";").replace(" ,", ","))
            for a, b in TYPO.get(lang, []):
                sub_all(q, lambda s, a=a, b=b: re.sub(a, b, s))
            if (lang, k) in TITLE:
                t = TITLE[(lang, k)] or (q["full_verse"].split(". ", 1)[0] + ". " if q["full_verse"].startswith("Salmo de Davi") else "")
                if t and q["full_verse"].startswith(t):
                    q["full_verse"] = q["full_verse"][len(t):]
                    q["question"] = q["question"].replace(t, "", 1)
            if lang == "fr" and k in FR:  # 원문에서 늘 다시 만든다(같은 결과)
                ref, ans, verse = FR[k]
                for line in open(os.path.join(ROOT, "tools/pd-texts/fraLSG/fraLSG_vpl.txt"), encoding="utf-8"):
                    if line.startswith(ref + " "):
                        verse = line[len(ref) + 1:].strip()
                q["full_verse"] = verse
                q["question"] = "Complétez le verset : « " + verse.replace(ans, "_____", 1) + " »"
                q["correct"] = ans
                q["text_source"] = "Louis Segond 1910 · domaine public"
            if lang == "fr" and q.get("text_source"):  # «Selon Hébreux 11:1, la foi est «Or la foi est…»» → 머리말이 본문과 겹친다 → 한 틀로
                qs = q["question"]; b = qs.find("_____")
                o = min([i for i in (qs.find(ch) for ch in "«\"“'") if 0 <= i < b] or [-1])
                if o >= 0:
                    closer = {"«": "»", '"': '"', "“": "”", "'": "'"}[qs[o]]
                    e = qs.rfind(closer)
                    inner = qs[o + 1:e if e > b else len(qs)].strip()
                    q["question"] = "Complétez le verset : « " + inner + " »"
            if lang == "es" and k in ("q_comfort_014", "q_comfort_030") and q["correct"] == "siempre" and "siempre" in q["wrong"]:  # 원래 데이터 · 정답이 오답에도
                q["wrong"] = ["eternamente", "diariamente", "nunca"]
            if json.dumps(q, ensure_ascii=False) != before:
                n[lang] = n.get(lang, 0) + 1
print("고친 문항", n)
