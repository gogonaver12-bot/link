"""제목·썸네일 글자 검사. 규칙 출처: Jakeschincariol/youtube-agent-skill (MIT) yt-package/title.py를 한국어·쇼츠에 맞게 옮김.
사용: python3 title_lint.py --title "..." [--thumb "..."] [--lang ko|en]
점수 = 100 - 14×문제 + 4×좋은 점 (0~100). 70 미만이면 고치기."""
import re, sys, json, argparse
VAGUE_EN = {'amazing', 'incredible', 'insane', 'crazy', 'huge', 'massive', 'ultimate', 'best', 'powerful', 'secret', 'revolutionary', 'mindblowing', 'epic', 'perfect', 'complete', 'everything'}
VAGUE_KO = {'대박', '충격', '역대급', '미친', '레전드', '소름', '완벽', '최고', '모든', '비밀', '어마어마'}
STOP_EN = {'the', 'a', 'an', 'of', 'for', 'to', 'in', 'on', 'and', 'or', 'is', 'are', 'with', 'your', 'you', 'my', 'i', 'this', 'that', 'it', 'how', 'what', 'why'}
STOP_KO = {'이', '그', '저', '왜', '어떻게', '무엇', '진짜', '그냥', '이거', '그거'}

def lint(title, thumb=None, lang='ko'):
    issues, good = [], []
    mob = 40 if lang == 'en' else 28   # 한글은 글자 폭이 넓어 모바일에서 28자쯤 잘림
    if len(title) > 100: issues.append('100자 넘음(유튜브 최대)')
    if len(title) > 60: issues.append('60자 넘음(검색에서 잘림)')
    else: good.append('60자 이내')
    if len(title) > mob:
        cut = title[:mob].rsplit(' ', 1)[0]
        issues.append(f'폰에서 잘림: "{cut}…" — 주제가 앞에 남는지 확인')
    shout = [w for w in re.findall(r"[A-Za-z']+", title) if len(w) > 2 and w.isupper()]
    if len(shout) > 2: issues.append('대문자 단어 3개 이상')
    elif shout: good.append('대문자 강조 1~2개')
    toks = set(w.lower() for w in re.findall(r"[\w']+", title))
    vague = sorted((toks & VAGUE_EN) | {v for v in VAGUE_KO if v in title})
    if vague: issues.append('흐린 말: ' + ', '.join(vague))
    if re.search(r'\d[\d,.]*%?', title): good.append('숫자 있음')
    else: issues.append('숫자 없음(구체적인 숫자 하나 넣기)')
    if title.strip().endswith('?'): good.append('질문형')
    words = re.findall(r"[\w']+", title.lower())
    stop = STOP_EN | STOP_KO
    if len(words) >= 3 and all(w in stop for w in words[:3]): issues.append('앞 세 단어가 빈 말')
    if thumb:
        tw = [w.lower() for w in re.findall(r"[\w']+", thumb)]
        dup = (set(words) - stop) & (set(tw) - stop)
        if dup: issues.append('제목과 썸네일 글자가 겹침: ' + ', '.join(sorted(dup)))
        else: good.append('썸네일이 제목과 다른 말')
        if len(tw) > 4: issues.append('썸네일 글자 4단어 넘음')
    score = max(0, min(100, 100 - 14 * len(issues) + 4 * len(good)))
    return {'title': title, 'score': score, 'issues': issues, 'good': good}

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--title'); ap.add_argument('--thumb'); ap.add_argument('--lang', default='ko'); ap.add_argument('file', nargs='?')
    a = ap.parse_args()
    ts = [a.title] if a.title else [l.strip() for l in open(a.file, encoding='utf-8') if l.strip()]
    res = sorted((lint(t, a.thumb, a.lang) for t in ts), key=lambda r: -r['score'])
    print(json.dumps(res, ensure_ascii=False, indent=1))
