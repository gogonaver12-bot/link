"""영상은 그대로 두고 업로드 글·설정만 다시 만들기. 사용: python3 remeta.py epNN_이름 [...]"""
import sys, os, json, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'episodes'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), 'growth'))
import meta
for mod in sys.argv[1:]:
    EP = importlib.import_module(mod); n = mod[2:4]; out = os.path.join(HERE, 'out', 'whatif' + n)
    for lang, txt, js in (('en', 'upload_en.txt', 'upload_settings_en.json'), ('ko', 'upload.txt', 'upload_settings.json')):
        o = meta.build(EP.META[lang])
        open(os.path.join(out, txt), 'w', encoding='utf-8').write(o['title'] + '\n\n' + o['description'] + '\n\n태그: ' + ', '.join(o['tags']) + '\n고정 댓글: ' + o['pinned_comment']
            + '\n관련 동영상: ' + o['related_video'] + '\n올릴 시간(KST): ' + ' 또는 '.join(o['post_time_kst']) + ' · 아동용 아님\n')
        json.dump(o['settings'], open(os.path.join(out, js), 'w'), ensure_ascii=False, indent=1)
    print('ok', mod)
