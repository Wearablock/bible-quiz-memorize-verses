#!/usr/bin/env python3
"""성경 본문을 공유 저작물(PD)로 바꾼다 — 1.0.3 이슈 #1 (2026-11-12).

    python3 tools/pd_replace.py check  en de zh zh-Hant   → 언어마다 «그대로 됨 / 다시 볼 문항» 수만 센다
    python3 tools/pd_replace.py apply  en                 → assets/data/questions/<lang>/*.json 을 고쳐 쓰고
                                                            tools/review/<lang>.json 에 다시 볼 문항을 남긴다

문항의 장절 위치(verse_ref · 그 언어 책 이름)로 PD 본문의 절을 찾아 full_verse 를 바꾼다.
정답 낱말이 새 본문에 그대로 있으면 그 자리를 빈칸으로 다시 만든다 · 없으면 «다시 볼 문항».
원문은 tools/pd-texts/(git 제외) — ebible.org VPL(«GEN 1:1 본문»).
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Q = os.path.join(ROOT, "assets/data/questions")
SRC = {"en": "engwebp", "de": "deu1912", "zh": "cmn-cu89s", "zh-Hant": "cmn-cu89t", "ja": "jpnm", "ko": "krv",
       "es": "spaRV1909", "fr": "fraLSG", "it": "ita1927", "pt": "porbr2018", "ru": "russyn", "ar": "arb-vd", "vi": "vie1934"}
LABEL = {"en": "World English Bible (WEB) · public domain", "de": "Lutherbibel 1912 · gemeinfrei",
         "zh": "和合本 (1919) · 公有领域", "zh-Hant": "和合本 (1919) · 公有領域",
         "ja": "Japanese Freedom Bible · パブリックドメイン", "ko": "개역한글판 (1961) · 저작권 만료(공유 저작물)",
         "es": "Reina-Valera 1909 · dominio público", "fr": "Louis Segond 1910 · domaine public",
         "it": "Riveduta 1927 · pubblico dominio", "ru": "Синодальный перевод · общественное достояние",
         "ar": "ترجمة فان دايك · ملك عام", "vi": "Kinh Thánh 1923 (Cadman) · phạm vi công cộng",
         "pt": "Bíblia Livre (BLIVRE) © Diego Santos, Mario Sérgio e Marco Teles · CC BY 4.0 BR"}
# 11-13 ③ — 이 언어들은 책 이름표를 손으로 안 만든다: 같은 문항 id 의 영어 verse_ref 책 이름 → 코드(다수결)
AUTO = ("es", "fr", "it", "pt", "ru", "ar", "vi")
# 다수결이 틀린 것도 여기서 덮어쓴다(11-13 확인: es 2 Pedro → 야고보 · ar 다섯 권 → 시편 · 사도행전 · 로마서 · 고전)
AUTO_EXTRA = {"es": {"Oseas": "HOS", "2 Pedro": "2PE"}, "ru": {"Михей": "MIC"},
              "ar": {"يشوع": "JOS", "حزقيال": "EZE", "لاويين": "LEV", "تثنية": "DEU", "2 أخبار": "2CH",
                     "صفنيا": "ZEP", "نشيد الأنشاد": "SOL", "هوشع": "HOS"}}
PSA_TITLE = {
    "es": r"Salmo|Al Músico principal|Masquil|Michtam|Mictam|Oración|Cántico|Canción|Para recordar|De David|de los hijos",
    "fr": r"De David|Cantique|Psaume|Au chef des chantres|Prière|Hymne|Maskil|Hymne de David|Pour",
    "it": r"Di Davide|Salmo|Per il Capo de’ musici|Al Capo de’ musici|Cantico|Canto|Preghiera|Maschil|Inno|Per |Dei figliuoli",
    "pt": r"Salmo|Para o regente|Ao regente|Ao mestre|Masquil|Mictã|Oração|Cântico|Canção|De Davi|dos filhos",
    "ru": r"Псалом|Начальнику хора|Песнь|Молитва|Учение|Хвалебная песнь|Соломона|Давида",
}

# 책 코드 → 언어별 이름(앱 문항에 쓰인 것)
BOOKS = {
 "GEN": ["Genesis", "1. Mose", "创世记", "創世記"], "EXO": ["Exodus", "2. Mose", "出埃及记", "出埃及記"],
 "LEV": ["Leviticus", "3. Mose", "利未记", "利未記"], "NUM": ["Numbers", "4. Mose", "民数记", "民數記"],
 "DEU": ["Deuteronomy", "5. Mose", "申命记", "申命記"], "JOS": ["Joshua", "Josua", "约书亚记", "約書亞記"],
 "1SA": ["1 Samuel", "1. Samuel", "撒母耳记上", "撒母耳記上"], "2SA": ["2 Samuel", "2. Samuel", "撒母耳记下", "撒母耳記下"],
 "1CH": ["1 Chronicles", "1. Chronik", "历代志上", "歷代志上"], "2CH": ["2 Chronicles", "2. Chronik", "历代志下", "歷代志下"],
 "NEH": ["Nehemiah", "Nehemia", "尼希米记", "尼希米記"], "JOB": ["Job", "Hiob", "约伯记", "約伯記"],
 "PSA": ["Psalm", "Psalm", "诗篇", "詩篇"], "PRO": ["Proverbs", "Sprüche", "箴言", "箴言"],
 "ECC": ["Ecclesiastes", "Prediger", "传道书", "傳道書"], "SOL": ["Song of Solomon", "Hohelied", "雅歌", "雅歌"],
 "ISA": ["Isaiah", "Jesaja", "以赛亚书", "以賽亞書"], "JER": ["Jeremiah", "Jeremia", "耶利米书", "耶利米書"],
 "LAM": ["Lamentations", "Klagelieder", "耶利米哀歌", "耶利米哀歌"], "EZE": ["Ezekiel", "Hesekiel", "以西结书", "以西結書"],
 "DAN": ["Daniel", "Daniel", "但以理书", "但以理書"], "HOS": ["Hosea", "Hosea", "何西阿书", "何西阿書"],
 "MIC": ["Micah", "Micha", "弥迦书", "彌迦書"], "NAH": ["Nahum", "Nahum", "那鸿书", "那鴻書"],
 "HAB": ["Habakkuk", "Habakuk", "哈巴谷书", "哈巴谷書"], "ZEP": ["Zephaniah", "Zefanja", "西番雅书", "西番雅書"],
 "ZEC": ["Zechariah", "Sacharja", "撒迦利亚书", "撒迦利亞書"], "MAT": ["Matthew", "Matthäus", "马太福音", "馬太福音"],
 "MAR": ["Mark", "Markus", "马可福音", "馬可福音"], "LUK": ["Luke", "Lukas", "路加福音", "路加福音"],
 "JOH": ["John", "Johannes", "约翰福音", "約翰福音"], "ACT": ["Acts", "Apostelgeschichte", "使徒行传", "使徒行傳"],
 "ROM": ["Romans", "Römer", "罗马书", "羅馬書"], "1CO": ["1 Corinthians", "1. Korinther", "哥林多前书", "哥林多前書"],
 "2CO": ["2 Corinthians", "2. Korinther", "哥林多后书", "哥林多後書"], "GAL": ["Galatians", "Galater", "加拉太书", "加拉太書"],
 "EPH": ["Ephesians", "Epheser", "以弗所书", "以弗所書"], "PHI": ["Philippians", "Philipper", "腓立比书", "腓立比書"],
 "COL": ["Colossians", "Kolosser", "歌罗西书", "歌羅西書"], "1TH": ["1 Thessalonians", "1. Thessalonicher", "帖撒罗尼迦前书", "帖撒羅尼迦前書"],
 "2TH": ["2 Thessalonians", "2. Thessalonicher", "帖撒罗尼迦后书", "帖撒羅尼迦後書"], "1TI": ["1 Timothy", "1. Timotheus", "提摩太前书", "提摩太前書"],
 "2TI": ["2 Timothy", "2. Timotheus", "提摩太后书", "提摩太後書"], "TIT": ["Titus", "Titus", "提多书", "提多書"],
 "HEB": ["Hebrews", "Hebräer", "希伯来书", "希伯來書"], "JAM": ["James", "Jakobus", "雅各书", "雅各書"],
 "1PE": ["1 Peter", "1. Petrus", "彼得前书", "彼得前書"], "2PE": ["2 Peter", "2. Petrus", "彼得后书", "彼得後書"],
 "1JO": ["1 John", "1. Johannes", "约翰一书", "約翰一書"], "2JO": ["2 John", "2. Johannes", "约翰二书", "約翰二書"],
 "JUD": ["Jude", "Judas", "犹大书", "猶大書"], "REV": ["Revelation", "Offenbarung", "启示录", "啟示錄"],
}
COL = {"en": 0, "de": 1, "zh": 2, "zh-Hant": 3}
# 한국어 · 일본어 책 이름(앱 문항에 쓰인 것) → 코드
KO = {"갈라디아서": "GAL", "고린도전서": "1CO", "고린도후서": "2CO", "골로새서": "COL", "누가복음": "LUK", "느헤미야": "NEH", "다니엘": "DAN",
      "데살로니가전서": "1TH", "데살로니가후서": "2TH", "디도서": "TIT", "디모데전서": "1TI", "디모데후서": "2TI", "로마서": "ROM", "마가복음": "MAR",
      "마태복음": "MAT", "미가": "MIC", "베드로전서": "1PE", "베드로후서": "2PE", "빌립보서": "PHI", "사도행전": "ACT", "사무엘하": "2SA", "스가랴": "ZEC",
      "시편": "PSA", "신명기": "DEU", "아가": "SOL", "야고보서": "JAM", "에베소서": "EPH", "에스겔": "EZE", "여호수아": "JOS", "역대상": "1CH", "역대하": "2CH",
      "예레미야": "JER", "예레미야애가": "LAM", "요한계시록": "REV", "요한복음": "JOH", "요한이서": "2JO", "요한일서": "1JO", "욥기": "JOB", "유다서": "JUD",
      "이사야": "ISA", "잠언": "PRO", "전도서": "ECC", "출애굽기": "EXO", "하박국": "HAB", "히브리서": "HEB"}
JA = {"イザヤ書": "ISA", "エペソ人への手紙": "EPH", "エレミヤ書": "JER", "ガラテヤ人への手紙": "GAL", "コリント人への手紙第一": "1CO", "コリント人への手紙第二": "2CO",
      "コロサイ人への手紙": "COL", "サムエル記第二": "2SA", "ゼカリヤ書": "ZEC", "ゼパニヤ書": "ZEP", "ダニエル書": "DAN", "テサロニケ人への手紙第一": "1TH",
      "テサロニケ人への手紙第二": "2TH", "テトスへの手紙": "TIT", "テモテへの手紙第一": "1TI", "テモテへの手紙第二": "2TI", "ナホム書": "NAH", "ネヘミヤ記": "NEH",
      "ハバクク書": "HAB", "ピリピ人への手紙": "PHI", "ヘブル人への手紙": "HEB", "ペテロの手紙第一": "1PE", "ペテロの手紙第二": "2PE", "ホセア書": "HOS",
      "マタイの福音書": "MAT", "マルコの福音書": "MAR", "ミカ書": "MIC", "ヤコブの手紙": "JAM", "ヨシュア記": "JOS", "ヨハネの手紙第一": "1JO", "ヨハネの福音書": "JOH",
      "ヨハネの黙示録": "REV", "ヨブ記": "JOB", "ルカの福音書": "LUK", "レビ記": "LEV", "ローマ人への手紙": "ROM", "伝道者の書": "ECC", "使徒の働き": "ACT",
      "出エジプト記": "EXO", "哀歌": "LAM", "歴代誌第一": "1CH", "歴代誌第二": "2CH", "民数記": "NUM", "申命記": "DEU", "箴言": "PRO", "詩篇": "PSA", "雅歌": "SOL"}
JA_VAR = [("望み", "希望"), ("御霊", "聖霊"), ("みことば", "御言葉"), ("とりで", "要塞"), ("若いころ", "若い頃"), ("まこと", "真実"), ("寛容", "忍耐"), ("咎", "罪"), ("門", "戸口"), ("ささげ物", "供え物"), ("心配", "思い煩い"), ("保証", "確信"),
          ("ともに", "共に"), ("いのち", "命"), ("ことば", "言葉"), ("癒やし", "癒し"), ("癒やさ", "癒さ"), ("いつくしみ", "慈しみ"), ("恵み", "慈しみ"), ("みなしご", "孤児"),
          ("見放さ", "見捨て"), ("とりで", "やぐら"), ("わたし", "私"), ("私", "わたし"), ("すべて", "全て"), ("たち", "達"), ("さばき", "裁き"), ("みこころ", "御心"), ("あわれみ", "憐れみ"),
          ("きよ", "清"), ("ゆるし", "赦し"), ("ゆるさ", "赦さ"), ("いつも", "常に"), ("よみがえ", "復活"), ("こころ", "心"), ("ちから", "力"), ("もの", "者"), ("者", "もの")]
REF = re.compile(r"^(.+?)\s*(\d+)[:：](\d+)(?:[-–~](\d+))?$")


def load_krv():
    """위키문헌 «개역한글판/<책>» 위키 글 → (코드, 장, 절) · {{절|장|}} = 그 장 1절 · {{절||절}}"""
    out = {}
    for name, code in KO.items():
        t = json.load(open(os.path.join(ROOT, "tools/pd-texts/krv", name + ".json"), encoding="utf-8"))
        ch, v = 1, None
        for tok in re.split(r"(==\s*\d+장\s*==|\{\{절\|\d*\|\d*\}\})", t):
            m = re.match(r"==\s*(\d+)장\s*==", tok)
            if m:
                ch, v = int(m.group(1)), None; continue
            m = re.match(r"\{\{절\|(\d*)\|(\d*)\}\}", tok)
            if m:
                if m.group(1): ch, v = int(m.group(1)), 1
                else: v = int(m.group(2))
                continue
            if v:
                x = re.sub(r"\{\{[^}]*\}\}|\[\[(?:[^|\]]*\|)?([^\]]*)\]\]|'''?|<[^>]+>", lambda mm: mm.group(1) or "", tok)
                x = re.sub(r"\s+", " ", x).strip()
                if x:
                    out[(code, ch, v)] = (out.get((code, ch, v), "") + " " + x).strip()
    return out


def load_text(lang):
    if lang == "ko":
        return load_krv()
    f = glob.glob(os.path.join(ROOT, "tools/pd-texts", SRC[lang], "*_vpl.txt"))[0]
    out = {}
    for line in open(f, encoding="utf-8"):
        m = re.match(r"^(\w{3}) (\d+):(\d+) (.*)$", line.rstrip("\n"))
        if m:
            out[(m.group(1), int(m.group(2)), int(m.group(3)))] = m.group(4).strip()
    return out


def clean(s, lang):
    s = re.sub(r"\s+", " ", s).strip()
    if lang.startswith("zh") or lang == "ja":
        s = s.replace(" ", "").replace("\u3000", "")  # 和合本 · 일본어 VPL 은 행갈이 자리에 띄어 씀이 섞여 있다
        s = re.sub(r"\[([^\]]*)\]", r"\1", s)  # [聖]靈 같은 보충 표시 괄호
    if lang == "ko":
        s = re.sub(r"^\[[^\]]*\]\s*", "", s)  # 시편 표제 [다윗의 시 …]
        s = s.replace("어호와", "여호와")  # 위키문헌 입력 오타(시편 100:1)
    if lang == "zh-Hant":
        s = s.replace("上帝", "神")  # cu89t 는 上帝판 · 앱은 神판(같은 1919 和合本의 두 판)
        for a, b in (("着", "著"), ("裏", "裡"), ("甚麼", "什麼")):  # 앱이 쓰는 대만식 글자꼴
            s = s.replace(a, b)
    if lang.startswith("zh"):
        s = re.sub(r"^(?:[^。！，；]{0,20}?(?:之诗|的诗|之詩|的詩|交与伶长|交與伶長)[^。，；]*。)+", "", s)  # 시편 표제
    return s


def norm(s):
    return re.sub(r"[\W_]+", " ", s.lower()).strip()


_AUTO = {}


def auto_names(lang):
    """언어 책 이름 → 코드 · 영어 문항(같은 파일 · 같은 id)의 책 이름에서 다수결로 뽑는다"""
    if lang in _AUTO:
        return _AUTO[lang]
    import collections
    votes = collections.defaultdict(collections.Counter)
    for f in glob.glob(os.path.join(Q, lang, "*.json")):
        en = json.load(open(os.path.join(Q, "en", os.path.basename(f)), encoding="utf-8"))
        for k, q in json.load(open(f, encoding="utf-8")).items():
            a, b = REF.match(q["verse_ref"].strip()), REF.match(en.get(k, {}).get("verse_ref", "").strip())
            if a and b:
                code = next((c for c, n in BOOKS.items() if n[0] == b.group(1).strip()), None)
                if code:
                    votes[a.group(1).strip()][code] += 1
    _AUTO[lang] = {name: c.most_common(1)[0][0] for name, c in votes.items()}
    _AUTO[lang].update(AUTO_EXTRA.get(lang, {}))  # 영어 id 와 짝이 안 맞아 못 뽑은 책
    return _AUTO[lang]


def verse(text, lang, ref, old=None, word=None):
    m = REF.match(ref.strip())
    if not m:
        return None
    name, ch, v1, v2 = m.group(1).strip(), int(m.group(2)), int(m.group(3)), int(m.group(4) or m.group(3))
    if lang == "ko":
        code = KO.get(name)
    elif lang == "ja":
        code = JA.get(name)
    elif lang in AUTO:
        code = auto_names(lang).get(name)
    else:
        code = next((c for c, n in BOOKS.items() if n[COL[lang]] == name), None)
    if not code:
        return None
    def get(off):
        parts = [text.get((code, ch, v + off)) for v in range(v1, v2 + 1)]
        return clean(" ".join(parts), lang) if all(parts) else None
    if lang in AUTO:
        t = get(0)
        if t:
            t = re.sub(r"\[([^\]]*)\]\s?", r"\1 ", t).replace(" ,", ",").replace(" :", ":").strip()  # [sea] 같은 보충 표시
        if t and code == "PSA" and v1 == 1 and PSA_TITLE.get(lang):  # 언어별 표제 낱말로 먼저 뗀다
            t = re.sub(r"^(?:(?:" + PSA_TITLE[lang] + r")[^.:;!?]{0,80}[.:;]\s*)+", "", t, flags=re.I)
        if t and code == "PSA" and v1 == 1 and lang == "ar":  # 반 다이크 표제는 끝 부호가 없다 → 낱말로 뗀다
            t = re.sub(r"^(?:لِدَاوُدَ|مَزْمُورٌ لِدَاوُدَ|مَزْمُورُ حَمْدٍ|تَرْنِيمَةٌ|تَسْبِيحَةٌ لِدَاوُدَ)\s+", "", t)
        if t and code == "PSA" and v1 == 1 and lang == "ar" and old:  # 그래도 남은 표제 — 옛 본문과 가장 닮게 자르는 자리(«Salmo de David.» …) — 옛 본문과 가장 닮게 자르는 자리
            import difflib
            sim = lambda c: difflib.SequenceMatcher(None, norm(old), norm(c)).ratio()
            cuts = sorted(set([m.end() for m in re.finditer(r"[.:;»]\s+", t)][:4] + [m.end() for m in re.finditer(r"\s+", t)][:16]))
            best = max(((sim(t[c:]), c) for c in cuts), default=(0, 0))
            if best[0] > sim(t) + 0.08:
                t = t[best[1]:]
        return t
    if code == "PSA" and lang == "ja":  # 시편 표제(指揮者のために。…の詩。)
        t = get(0)
        return re.sub(r"^(?:[^。、]{0,25}(?:のために|の詩|の歌|詩|歌)。)+", "", t) if t else t
    if code == "PSA" and lang == "en":  # WEB 은 시편 1절 앞에 표제를 붙여 둔다 → 뗀다
        t = get(0)
        return re.sub(r"^(?:(?:For the (?:Chief Musician|music director)|A (?:Psalm|Song|Maskil|Prayer)|By David|To Jeduthun|(?:A )?Psalm (?:of|by))[^.]*\.\s*)+", "", t) if t else t
    if old is None or lang != "de":
        return get(0)
    # 독일어 성경은 구약 일부(시편 표제 · 이사야 9 · 미가 5 …) 절 번호가 영어식과 1~2 다르다
    # 규칙: 그 자리 그대로 · 단 구약에서 그 자리에 정답 낱말이 없고 옆 절(±1 · ±2)에 있으면 그 절 · 시편은 옛 본문과 확실히 더 닮은 절
    import difflib
    def detitle(t):
        t = re.sub(r"^\[\d+:\d+\]\s*", "", t)
        return re.sub(r"^(?:(?:Ein (?:Psalm|Lied|Gebet|Gülden Kleinod)|Eine Unterweisung|Ein Psalmlied|Vorzusingen)[^.]*\.\s*)+", "", t)
    base = detitle(get(0)) if get(0) else None
    nt = list(BOOKS).index(code) >= list(BOOKS).index("MAT")
    if nt:
        return base
    offs = [o for o in (-1, 1, -2, 2) if get(o)]
    if word and (not base or not find(word, base, lang)):
        hit = next((detitle(get(o)) for o in offs if find(word, detitle(get(o)), lang)), None)
        if hit:
            return hit
    if code == "PSA" and base:
        sim = lambda c: difflib.SequenceMatcher(None, norm(old), norm(c)).ratio()
        alt = max(((sim(detitle(get(o))), detitle(get(o))) for o in offs), default=(0, None))
        if alt[0] > sim(base) + 0.12:
            return alt[1]
    return base


AR_MARKS = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")


def fold(s, lang):
    """비교용으로 접은 글자열 + 원래 자리표 — ё/е · 아랍어 모음 부호 · ٱ/أ/إ/آ → ا 를 같게 본다"""
    out, idx = [], []
    for i, ch in enumerate(s):
        if lang == "ar" and AR_MARKS.match(ch):
            continue
        if lang == "ru":
            ch = {"ё": "е", "Ё": "Е"}.get(ch, ch)
        if lang == "ar":
            ch = {"ٱ": "ا", "أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه"}.get(ch, ch)
        ch = {"’": "'", "‘": "'"}.get(ch, ch)
        out.append(ch); idx.append(i)
    idx.append(len(s))
    return "".join(out), idx


def find(word, txt, lang, oldq=""):
    if lang in AUTO:  # 11-13 ③ 언어들 — 접은 글자열에서 찾고 원래 자리로 되돌린다
        ft, idx = fold(txt, lang)
        fw, _ = fold(word, lang)
        def tail(e):  # 마지막 글자 뒤 모음 부호까지 정답에 넣는다(아랍어 · 11-13 버그)
            while e < len(txt) and AR_MARKS.match(txt[e]):
                e += 1
            return e
        spans = [(idx[m.start()], tail(idx[m.end() - 1] + 1)) for m in re.finditer(r"(?<!\w)" + re.escape(fw.strip()) + r"(?!\w)", ft, flags=re.I)] if fw.strip() else []
        if len(spans) <= 1 or "_____" not in oldq:
            return spans[0] if spans else None
        import difflib
        b = oldq.find("_____"); n = 25
        pre, post = norm(oldq[max(0, b - n):b]), norm(oldq[b + 5:b + 5 + n])
        sc = lambda sp: difflib.SequenceMatcher(None, pre, norm(txt[max(0, sp[0] - n):sp[0]])).ratio() + difflib.SequenceMatcher(None, post, norm(txt[sp[1]:sp[1] + n])).ratio()
        return max(spans, key=sc)
    return find_old(word, txt, lang, oldq)


def find_old(word, txt, lang, oldq=""):
    """정답 낱말이 새 본문 어디에 있나 → (시작, 끝) · 없으면 None
    여러 번 나오면 옛 질문의 빈칸 앞뒤 글자와 가장 닮은 자리를 고른다"""
    import difflib
    if lang.startswith("zh") or lang in ("ja", "ko"):  # 한국어는 조사가 붙어 낱말 경계로 못 찾는다
        spans = [(m.start(), m.end()) for m in re.finditer(re.escape(word), txt)]
        if not spans and lang == "ja":  # 같은 말의 다른 표기(ともに ↔ 共に …)
            for a, b in JA_VAR:
                if a in word:
                    w2 = word.replace(a, b)
                    spans = [(m.start(), m.end()) for m in re.finditer(re.escape(w2), txt)]
                    if spans:
                        break
        if not spans and lang == "ko" and " " in word.strip():  # 띄어쓰기만 다른 것(세신 바 ↔ 세신바)
            pat = r"\s?".join(re.escape(c) for c in word.replace(" ", ""))
            spans = [(m.start(), m.end()) for m in re.finditer(pat, txt)]
    else:
        spans = [m.span() for m in re.finditer(r"(?<![\w’'])" + re.escape(word) + r"(?![\w’'])", txt, flags=re.I)]
    if len(spans) <= 1 or "_____" not in oldq:
        return spans[0] if spans else None
    b = oldq.find("_____"); n = 8 if lang.startswith("zh") or lang in ("ja", "ko") else 25
    pre, post = norm(oldq[max(0, b - n):b]), norm(oldq[b + 5:b + 5 + n])
    sc = lambda sp: difflib.SequenceMatcher(None, pre, norm(txt[max(0, sp[0] - n):sp[0]])).ratio() + difflib.SequenceMatcher(None, post, norm(txt[sp[1]:sp[1] + n])).ratio()
    return max(spans, key=sc)


def rebuild(q, new, span):
    """질문 = 머리말 + 따옴표 + (새 본문, 정답 자리 빈칸) + 닫는 따옴표"""
    old = q["question"]
    b = old.find("_____")
    if b < 0:
        b = len(old)  # 옛 질문에 빈칸이 없던 것(원래 데이터 버그 · en q_strength_023)
    pairs = {"'": "'", '"': '"', "“": "”", "‘": "’", "「": "」", "『": "』", "«": "»"}
    opens = [i for i in (old.find(c) for c in pairs) if 0 <= i < b]
    if not opens:
        return None
    o = min(opens)  # 머리말 바로 뒤 첫 따옴표 = 인용 시작(본문 속 따옴표와 헷갈리지 않게)
    closer = pairs[old[o]]
    head = old[:o + 1]
    end = old.rfind(closer)
    quoted = old[o + 1:end if end > b else len(old)]
    blank = new[:span[0]] + "_____" + new[span[1]:]
    # 옛 질문이 절의 일부만 따왔으면 새 질문도 빈칸이 든 문장만(길이를 비슷하게)
    if len(quoted) < 0.85 * len(q["full_verse"]):
        seg = re.split(r"(?<=[.;:!?。；：！？])\s*", blank)
        i = next(n for n, x in enumerate(seg) if "_____" in x)
        sep = "" if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", blank) else " "
        out, j = seg[i], i
        while len(out) < 0.7 * len(quoted) and j + 1 < len(seg) and seg[j + 1]:
            j += 1; out += sep + seg[j]
        k = i
        while len(out) < 0.7 * len(quoted) and k > 0:
            k -= 1; out = seg[k] + sep + out
        blank = out.strip()
    return head + blank + closer


def run(lang, apply):
    text = load_text(lang)
    stats = {"same": 0, "moved": 0, "review": 0, "noref": 0}
    review = []
    for f in sorted(glob.glob(os.path.join(Q, lang, "*.json"))):
        data = json.load(open(f, encoding="utf-8"))
        changed = False
        for k, q in data.items():
            new = verse(text, lang, q["verse_ref"], q["full_verse"], q["correct"])
            if not new:
                stats["noref"] += 1
                review.append({"id": k, "file": os.path.basename(f), "why": "본문을 못 찾음", "ref": q["verse_ref"], "old": q["full_verse"]})
                continue
            span = find(q["correct"], new, lang, q["question"])
            if not span:
                stats["review"] += 1
                review.append({"id": k, "file": os.path.basename(f), "why": "정답 낱말이 새 본문에 없음", "ref": q["verse_ref"],
                               "correct": q["correct"], "wrong": q["wrong"], "hint": q.get("hint", ""), "old": q["full_verse"], "new": new})
                continue
            nq = rebuild(q, new, span)
            if not nq:
                stats["review"] += 1
                review.append({"id": k, "file": os.path.basename(f), "why": "질문 틀을 못 읽음", "ref": q["verse_ref"], "q": q["question"], "new": new})
                continue
            stats["same" if norm(new) == norm(q["full_verse"]) else "moved"] += 1
            if apply:
                q["correct"] = new[span[0]:span[1]]
                q["question"], q["full_verse"] = nq, new
                q["text_source"] = LABEL[lang]
                changed = True
        if apply and changed:
            json.dump(data, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            open(f, "a").write("\n")
    if apply:
        os.makedirs(os.path.join(ROOT, "tools/review"), exist_ok=True)
        json.dump(review, open(os.path.join(ROOT, "tools/review", lang + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return stats, review


if __name__ == "__main__" and sys.argv[1] in ("check", "apply"):
    mode, langs = sys.argv[1], sys.argv[2:]
    for lang in langs:
        s, r = run(lang, mode == "apply")
        print(lang, s, "· 다시 볼 문항", len(r))


def fix(lang):
    """tools/review/<lang>-fix.json = {id: [정답, 오답1, 오답2, 오답3, (힌트)]} — 세션이 고른 새 빈칸을 넣는다"""
    rv = {x["id"]: x for x in json.load(open(os.path.join(ROOT, "tools/review", lang + ".json"), encoding="utf-8"))}
    fx = json.load(open(os.path.join(ROOT, "tools/review", lang + "-fix.json"), encoding="utf-8"))
    done, bad = 0, []
    for f in sorted(glob.glob(os.path.join(Q, lang, "*.json"))):
        data = json.load(open(f, encoding="utf-8"))
        changed = False
        for k, q in data.items():
            if k not in fx or k not in rv:
                continue
            c, w = fx[k][0], fx[k][1:4]
            new = rv[k]["new"]
            span = find(c, new, lang)
            nq = rebuild(q, new, span) if span else None
            if not nq or c in w or len(set(w)) < 3:
                bad.append(k); continue
            q["question"], q["full_verse"], q["correct"], q["wrong"] = nq, new, new[span[0]:span[1]], w
            if len(fx[k]) > 4:
                q["hint"] = fx[k][4]
            q["text_source"] = LABEL[lang]
            changed = True; done += 1
        if changed:
            json.dump(data, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            open(f, "a").write("\n")
    left = [k for k in rv if k not in fx]
    print(lang, "고침", done, "· 실패", bad, "· 남음", len(left))


if __name__ == "__main__" and sys.argv[1] == "fix":
    for lang in sys.argv[2:]:
        fix(lang)
