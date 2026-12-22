"""업로드 글(제목·설명·태그·고정 댓글·관련 동영상) 만들기. 규칙은 rules.json.
사용: python3 meta.py spec.json > upload_growth.txt
spec 예: {"channel":"beatmachine","title":"...","hook":"첫 줄","body":["...","..."],"series":"원리","ep":12,
          "next":"다음 편 제목","bonus":"덤 사실","question":"질문","extra_tags":["선풍기"],"sources":["..."]}"""
import json, sys, os
R = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rules.json')))

def build(s):
    ch = R['channels'][s['channel']]; com = R['common']
    title = s['title']
    if s.get('series') and s.get('ep') and f"#{s['ep']}" not in title and '화' not in title:
        title = f"{title} | {s['series']} #{s['ep']}"
    if len(title) > com['title']['max_chars']:
        title = s['title'][:com['title']['max_chars']]
    tags = list(dict.fromkeys(s.get('extra_tags', []) + ch.get('tags', [])))[:15]
    hashtags = list(dict.fromkeys([('#' + t.replace(' ', '')) for t in s.get('extra_tags', [])[:2]] + ch.get('hashtags', [])))[:5]
    desc = [s['hook'], '']
    desc += s.get('body', [])
    if s.get('next'):
        desc += ['', f"▶ 다음 편: {s['next']} (관련 동영상에 연결)"]
    desc += ['', '구독하면 다음 편 알림이 가요.']
    if s.get('sources'):
        desc += ['', '출처'] + [f'• {x}' for x in s['sources']]
    desc += ['', ' '.join(hashtags)]
    pin = f"덤: {s.get('bonus','')} {s.get('question','')} 👇".strip()
    if s.get('next'): pin += f" 다음 편: {s['next']}"
    out = {'title': title, 'description': '\n'.join(desc), 'tags': tags, 'pinned_comment': pin,
           'related_video': s.get('next', '같은 시리즈 이전 편'), 'post_time_kst': ch.get('post_time_kst')}
    return out

if __name__ == '__main__':
    o = build(json.load(open(sys.argv[1])))
    print(o['title']); print(); print(o['description']); print(); print('태그: ' + ', '.join(o['tags']))
    print('고정 댓글: ' + o['pinned_comment']); print('관련 동영상: ' + o['related_video']); print('올릴 시간(KST): ' + ' 또는 '.join(o['post_time_kst']))
