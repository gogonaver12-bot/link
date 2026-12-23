"""편마다 upload.txt(제목·설명·태그·고정 댓글) + upload_settings.json. 채널 미정, 업로드는 민님 확인 후."""
import json, os
S = json.load(open('scripts.json'))
META = {
 'bs01_goosebumps': dict(title='소름이 돋는 진짜 이유 #쇼츠', lead='소름은 털마다 붙은 작은 근육이 털을 세우는 반응이에요. 2020년 하버드 쥐 연구에선 이 근육의 신경이 털 줄기세포를 깨웠어요.',
   tags=['소름', '소름 이유', '인체 상식', '몸 상식', '과학 상식', '털', '줄기세포', '생물'], hash='#소름 #인체상식 #과학', pin='덤: 사람의 소름은 털이 적어 보온 효과가 거의 없어요. 여러분은 언제 소름이 제일 잘 돋나요? 👇'),
 'bs02_pruney_fingers': dict(title='물에 불은 손가락이 쭈글쭈글한 진짜 이유 #쇼츠', lead='손가락 주름은 피부가 물을 먹어서가 아니라, 신경 신호로 혈관이 좁아지며 생겨요. 그래서 신경이 끊긴 손가락엔 주름이 안 생겨요.',
   tags=['손가락 주름', '목욕', '인체 상식', '몸 상식', '과학 상식', '신경', '혈관', '생물'], hash='#손가락주름 #인체상식 #과학', pin='덤: 발가락도 똑같이 쭈글쭈글해져요. 목욕은 보통 몇 분 하세요? 👇'),
 'bs03_stomach_growl': dict(title='배에서 꼬르륵 소리가 나는 진짜 이유 #쇼츠', lead='배가 비면 약 90분~2시간마다 강한 수축 파도가 위와 장을 쓸어내려요. 속이 비어 공기와 가스가 울리니 소리가 커져요.',
   tags=['꼬르륵', '배고픔', '인체 상식', '몸 상식', '과학 상식', '소화', '장', '위'], hash='#꼬르륵 #인체상식 #과학', pin='덤: 의학 용어로 꼬르륵 소리는 "복명"이라고 해요. 제일 민망했던 꼬르륵 순간은? 👇'),
 'bs04_stomach_acid': dict(title='위산에 위가 녹지 않는 진짜 이유 #쇼츠', lead='위산은 pH 1~2로 강하지만, 위벽은 두꺼운 점액과 중탄산염이 막아 줘요. 표면 세포는 약 3~6일마다 새로 바뀌어요.',
   tags=['위산', '위', '인체 상식', '몸 상식', '과학 상식', '소화', '점막', '세포'], hash='#위산 #인체상식 #과학', pin='덤: 위산은 음식 속 세균도 많이 없애 줘요. 다음엔 어떤 몸 이야기가 궁금하세요? 👇'),
 'bs05_hiccups': dict(title='딸꾹질이 나는 진짜 이유 #쇼츠', lead='딸꾹질은 횡격막이 갑자기 경련해 숨이 확 들어오고, 약 0.035초 뒤 성대가 닫히며 나는 소리예요.',
   tags=['딸꾹질', '횡격막', '인체 상식', '몸 상식', '과학 상식', '기네스', '태아', '호흡'], hash='#딸꾹질 #인체상식 #과학', pin='덤: 딸꾹질은 대부분 몇 분 안에 저절로 멈춰요. 여러분만의 딸꾹질 멈추는 방법은? 👇'),
}
for e in S['episodes']:
    m = META[e['id']]; d = os.path.join('out', e['id']); os.makedirs(d, exist_ok=True)
    src = '\n'.join(f"• {f['claim']}: {f['src']}" for f in e['facts'])
    desc = (m['lead'] + '\n\n' + ' '.join(l['say'] for l in e['lines']) + '\n\n출처\n' + src +
            '\n\n그림과 음악은 모두 코드로 만든 설명용 그림이에요. 의학적 진단·치료 정보가 아니에요.\n\n' + m['hash'])
    txt = m['title'] + '\n\n' + desc + '\n\n태그: ' + ', '.join(m['tags']) + '\n고정 댓글: ' + m['pin'] + '\n올릴 시간(KST): 19:00 또는 07:30 · 아동용 아님\n'
    open(os.path.join(d, 'upload.txt'), 'w').write(txt)
    json.dump({'made_for_kids': False, 'category_id': '28', 'default_language': 'ko', 'altered_or_synthetic': False, 'license': 'youtube', 'privacy': 'private_until_approved'},
              open(os.path.join(d, 'upload_settings.json'), 'w'), ensure_ascii=False, indent=1)
    print(e['id'], len(m['title']), len(desc))
