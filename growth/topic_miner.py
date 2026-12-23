"""소재 캐기 (2026-12-23 흡수: '조회수 터진 소재만 다시 만들기', '잊혀진 레전드(오래됐는데 크게 터진 것) 다시 꺼내기',
'형식은 가져오되 소재·인물은 바꾸기', '잘된 소재는 더 잘게 나눠 더 올리기').
무료: 유튜브 채널 RSS(키 필요 없음, 최근 15편 조회수 포함) + 채널 페이지에서 channelId 찾기. 유료 vidIQ·튜브랩 대신.
클라우드 셸은 youtube.com 이 막혀 있어 GitHub Actions(topic-miner.yml)에서 돌림.

사용: python3 topic_miner.py "@handle1,@handle2,UCxxxx" [--out out/topics.json]
결과: 채널별 중간값 대비 배수(ratio), 터짐(ratio≥2), 레전드(올린 지 120일↑ & ratio≥3), 그리고 role:script 에 줄 '소재 바꾸기' 지시문.
"""
import datetime as dt, json, os, re, statistics, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

UA = {'User-Agent': 'Mozilla/5.0 (compatible; topic-miner/1.0)', 'Accept-Language': 'en-US,en;q=0.8'}
NS = {'a': 'http://www.w3.org/2005/Atom', 'm': 'http://search.yahoo.com/mrss/', 'yt': 'http://www.youtube.com/xml/schemas/2015'}

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode('utf8', 'replace')

def channel_id(h):
    h = h.strip()
    if re.fullmatch(r'UC[\w-]{22}', h):
        return h
    url = 'https://www.youtube.com/' + urllib.parse.quote(h if h.startswith('@') else '@' + h)
    html = get(url)
    m = re.search(r'"externalId":"(UC[\w-]{22})"', html) or re.search(r'channel/(UC[\w-]{22})', html)
    if not m:
        raise ValueError('channelId not found for ' + h)
    return m.group(1)

def rss(cid):
    root = ET.fromstring(get('https://www.youtube.com/feeds/videos.xml?channel_id=' + cid))
    name = root.findtext('a:title', default='', namespaces=NS)
    vids = []
    for e in root.findall('a:entry', NS):
        st = e.find('m:group/m:community/m:statistics', NS)
        vids.append({
            'id': e.findtext('yt:videoId', namespaces=NS),
            'title': e.findtext('a:title', namespaces=NS),
            'published': e.findtext('a:published', namespaces=NS),
            'views': int(st.get('views')) if st is not None and st.get('views') else 0,
            'short': '/shorts/' in (e.find('a:link', NS).get('href') if e.find('a:link', NS) is not None else ''),
        })
    return name, vids

def score(vids, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    vs = [v['views'] for v in vids if v['views'] > 0]
    med = statistics.median(vs) if vs else 0
    for v in vids:
        age = (now - dt.datetime.fromisoformat(v['published'].replace('Z', '+00:00'))).days
        v['age_days'] = age
        v['ratio'] = round(v['views'] / med, 2) if med else 0
        v['outlier'] = v['ratio'] >= 2 and age >= 1
        v['legend'] = v['ratio'] >= 3 and age >= 120
    return med, sorted(vids, key=lambda v: -v['ratio'])

def swap_prompt(hits, niche, lang='ko'):
    lines = '\n'.join(f"- \"{h['title']}\" ({h['views']:,} views, {h['ratio']}x channel median)" for h in hits[:8])
    return (f"These videos beat their channel's median views by 2x or more:\n{lines}\n\n"
            f"For each, name the FORMAT that made it work (question type, comparison, ranking, countdown, 'what if', twist...) in 6 words, "
            f"then propose 2 NEW episode topics for our channel ({niche}) that keep that format but change the subject completely. "
            f"Never reuse their title words, characters or footage. Also, for the single strongest one, give 3 narrower sub-topics "
            f"(the 'double down' series). Reply JSON only: {{\"items\":[{{\"source_title\":\"...\",\"format\":\"...\",\"new_topics\":[\"...\",\"...\"]}}],\"double_down\":[\"...\"]}}"
            + (" Write topics in Korean." if lang == 'ko' else " Write topics in English."))

def run(handles, niche='science/body shorts', lang='ko'):
    report = {'run_at': dt.datetime.now(dt.timezone.utc).isoformat(), 'channels': [], 'errors': []}
    hits = []
    for h in [x for x in handles.split(',') if x.strip()]:
        try:
            cid = channel_id(h); name, vids = rss(cid); med, ranked = score(vids)
            report['channels'].append({'handle': h, 'id': cid, 'name': name, 'median_views': med, 'videos': ranked})
            hits += [dict(v, channel=name) for v in ranked if v['outlier'] or v['legend']]
        except Exception as e:
            report['errors'].append(f'{h}: {e}')
    hits.sort(key=lambda v: -v['ratio'])
    report['hits'] = hits
    report['swap_prompt'] = swap_prompt(hits, niche, lang) if hits else None
    return report

if __name__ == '__main__':
    handles = sys.argv[1]
    niche = sys.argv[sys.argv.index('--niche') + 1] if '--niche' in sys.argv else 'science/body shorts'
    lang = sys.argv[sys.argv.index('--lang') + 1] if '--lang' in sys.argv else 'ko'
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else 'topics.json'
    r = run(handles, niche, lang)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    json.dump(r, open(out, 'w'), ensure_ascii=False, indent=1)
    for c in r['channels']:
        print(f"## {c['name']} (median {c['median_views']:,})")
        for v in c['videos'][:6]:
            tag = 'LEGEND' if v['legend'] else ('HIT' if v['outlier'] else '')
            print(f"  {v['ratio']:>6}x {v['views']:>12,}  {v['age_days']:>4}d  {tag:6} {v['title']}")
    for e in r['errors']:
        print('ERR', e)
