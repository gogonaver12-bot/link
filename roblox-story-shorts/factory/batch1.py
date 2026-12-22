"""세이브본 24편 (8~31화). 목소리 현수·인준 번갈아(8화 현수부터)."""
from dsl import *

E = []
V = [HYUN, INJ]
def ep(n, *a): E.append(episode(n, f"story{n + 4}_{a[0]}", *a[1:4], V[n % 2 == 1], *a[4:]))
# ep(n, tagname, title, bar, thumb, music, cta, tags, desc, hl, beats)  — 목소리: 짝수 현수, 홀수 인준

N = NIGHT; D = DUSK; F = NIGHTF; RED = dict(NIGHT, red_sky=0.01)
_CTA = "{0} 좋아요, {1} 댓글! 구독도 꾹!"
def _if(w):   # 진짜다→진짜라면, 감동이다→감동이라면, 웃는다→웃는다면
    for n in ("진짜다", "가짜다", "사기다"):
        if w.endswith(n): return w[:-1] + "라면"
    if w.endswith("이다"): return w[:-2] + "이라면"
    return w + "면"
class _C:
    def format(self, a, b): return _CTA.format(_if(a), _if(b))
CTA_END = _C()

ep(8, "no_laugh", "웃으면 절대 안 되는 마을", ["웃으면 사라지는", "이상한 마을"], "웃음 금지", "dark", ["웃는다", "안 웃는다"],
   ["이 마을은", "공포", "반전"], "이 마을에선 절대 웃으면 안 된다", ["웃으면", "웃었다", "사라졌다"], [
   ("narr", "이 마을에선 절대 웃으면 안 된다.", walk(D, "hero2", "neutral", with_="friend"), {"sfx": ["steps"]}),
   ("narr", "주민들은 하루 종일 무표정이다.", wide(D, [{"who": f"s{i}", "at": [x, z], "face_to": 0, "face": "neutral"} for i, (x, z) in enumerate([(-4, 2), (3, 0), (-1, -3), (5, 4)])])),
   ("rank", "에이, 웃기면 웃는 거지. 이거 봐라!", talk(D, "friend", "hero2", "laugh", "shock", "dance"), {"speaker": "친구"}),
   ("narr", "친구가 춤을 추며 크게 웃었다.", med(D, "friend", "laugh", "dance"), {"sfx": ["laugh"]}),
   ("narr", "그 순간, 주민들이 일제히 고개를 돌렸다.", group(D, "friend", "shock", "laugh"), {"sfx": ["sting"]}),
   ("narr", "그리고 친구는 사라졌다.", vanish(D, "friend", "hero2"), {"sfx": ["boom@0.55"], "no_cut": True}),
   ("narr", "나는 입술을 깨물고 버텼다.", close(D, "hero2", "sad", side=-0.4)),
   ("narr", "그날 밤, 사라진 친구한테서 메시지가 왔다.", hand(N, "hero2", "shock"), {"sfx": ["chime@0.5"]}),
   ("rank", "여기 진짜 재밌다. 너도 웃어 봐.", close(N, "hero2", "shock", dark=0.15), {"speaker": "사라진 친구", "sfx": ["sting"]}),
   ("narr", "창밖에서, 친구가 활짝 웃고 있었다.", reveal(N, "friend", "laugh", glow=0.9, col=(255, 40, 40)), {"sfx": ["boom@0.25"]}),
   ("narr", "당신이라면, 웃는다? 안 웃는다?", close(N, "hero2", "shock")),
   ("narr", CTA_END.format("웃는다", "끝까지 참는다"), close(N, "hero2", "neutral", side=0.3)),
])

ep(9, "invisible", "매일 한 명씩 투명해지는 서버", ["매일 한 명씩", "투명해지는 서버"], "투명 서버", "dark", ["찾는다", "도망친다"],
   ["미스터리", "공포", "반전"], "이 서버에선 매일 밤 한 명씩 투명해진다", ["투명해진다", "보이지"], [
   ("narr", "이 서버에선 매일 밤 한 명씩 투명해진다.", walk(N, "hero", "neutral"), {"sfx": ["steps"]}),
   ("narr", "어제는 반장이, 오늘은 짝꿍이 사라졌다.", wide(N, [{"who": "s2", "at": [-2, 3], "face_to": 0, "face": "sad", "vanish_at": 0.5}, {"who": "s4", "at": [2, 2], "face_to": 0, "face": "shock"}]), {"sfx": ["glitch@0.5"]}),
   ("narr", "그런데 이상했다.", close(N, "hero", "neutral")),
   ("narr", "사라진 애들 자리에서, 발자국 소리가 났다.", med(N, "hero", "shock", pose="tremble"), {"sfx": ["steps@0.4"]}),
   ("res", "여기야. 나 여기 있어!", close(N, "hero", "shock", dark=0.1), {"speaker": "짝꿍 목소리"}),
   ("narr", "목소리를 따라 광장으로 뛰었다.", run(N, "hero", "determined"), {"sfx": ["steps", "whoosh"]}),
   ("narr", "광장에는 투명한 발자국이 수십 개 찍혀 있었다.", float_sky(dict(N, red_sky=0.01), "hero", 0) | {"cam": {"shot": "free", "eye": [0, 14, 12], "tgt": [0, 0, 0], "eye2": [0, 12, 9], "fov": 55}}, {"sfx": ["sting"]}),
   ("narr", "그리고 그 발자국들이, 전부 나를 향해 걸어왔다.", behind(RED, "hero", "monster"), {"sfx": ["boom@0.45"], "no_cut": True}),
   ("sys", "다음 투명 대상, 확정.", reveal(RED, "hero", "shock", col=(255, 40, 40)), {"sfx": ["glitch", "boom@0.25"]}),
   ("narr", "당신이라면, 찾으러 간다? 도망친다?", close(RED, "hero", "shock")),
   ("narr", CTA_END.format("찾으러 간다", "도망친다"), close(RED, "hero", "determined", side=0.3)),
])

ep(10, "lie_shrink", "거짓말하면 키가 줄어드는 마을", ["거짓말하면", "키가 줄어드는 마을"], "거짓말 금지", "upbeat", ["솔직하게", "거짓말"],
   ["이 마을은", "웃긴", "반전"], "이 마을에선 거짓말하면 키가 줄어든다", ["거짓말", "줄어든다"], [
   ("narr", "이 마을에선 거짓말하면 키가 줄어든다.", walk(D, "newbie", "neutral"), {"sfx": ["steps"]}),
   ("narr", "그래서 다들 지나치게 솔직하다.", talk(D, "s3", "newbie", "neutral", "shock", "point"), {"sfx": ["laugh@0.5"]}),
   ("res", "너 오늘 옷 진짜 별로다.", close(D, "s3", "neutral"), {"speaker": "주민"}),
   ("narr", "그런데 마을 대장은 키가 제일 컸다.", low(D, "leader", "smirk", "cross"), {"sfx": ["sting"]}),
   ("rank", "나는 평생 거짓말을 한 번도 안 했지.", talk(D, "leader", "newbie", "laugh", "neutral", "raise"), {"speaker": "대장"}),
   ("narr", "다들 박수를 쳤다.", group(D, "leader", "laugh", "laugh"), {"sfx": ["laugh"]}),
   ("narr", "그런데 내가 물었다. 대장님, 거짓말 한 번도 안 했어요?", talk(D, "newbie", "leader", "neutral", "smirk", "point")),
   ("rank", "그럼, 당연하지.", close(D, "leader", "smirk"), {"speaker": "대장"}),
   ("narr", "그 순간, 대장의 키가 쑥 줄어들었다.", reveal(D, "leader", "shock", col=(255, 230, 120)), {"sfx": ["whoosh", "boom@0.25"]}),
   ("narr", "대장 키는 원래 내 무릎만 했던 거다.", group(D, "leader", "laugh", "shock"), {"sfx": ["laugh"]}),
   ("narr", "당신이라면, 솔직하게 산다? 거짓말한다?", close(D, "newbie", "smirk")),
   ("narr", CTA_END.format("솔직하게 산다", "거짓말한다"), close(D, "newbie", "laugh", side=0.3)),
])

ep(11, "wall", "부자 동네와 가난한 동네 사이의 벽", ["부자와 가난한 사람 사이", "거대한 벽의 비밀"], "벽의 비밀", "dark", ["넘는다", "안 넘는다"],
   ["빈부", "반전", "감동"], "이 서버는 거대한 벽 하나로 나뉘어 있다", ["벽", "부자", "가난한"], [
   ("narr", "이 서버는 거대한 벽 하나로 나뉘어 있다.", wide(dict(D, props=[{"pos": [0, 7, -6], "size": [40, 14, 1.2], "color": [150, 150, 158], "mat": 1}]), [{"who": "survivor", "at": [0.5, 3], "face_to": 180, "face": "neutral"}]), {"sfx": ["whoosh"]}),
   ("narr", "벽 너머엔 부자들, 이쪽엔 가난한 우리.", talk(D, "rich1", "survivor", "laugh", "sad", "point"), {"sfx": ["laugh@0.5"]}),
   ("rank", "거지들은 벽 근처에도 오지 마라.", close(D, "rich1", "laugh"), {"speaker": "부자"}),
   ("narr", "나는 매일 밤 벽 아래를 팠다.", med(N, "survivor", "determined", pose="crawl"), {"sfx": ["shove", "shove@0.6"]}),
   ("narr", "백 일째 되던 날, 드디어 구멍이 뚫렸다.", reveal(N, "survivor", "shock", col=(255, 240, 200)), {"sfx": ["boom@0.25"]}),
   ("narr", "그런데 벽 너머는 텅 비어 있었다.", wide(dict(N, red_sky=0.01), [{"who": "survivor", "at": [0, 3], "face_to": 180, "face": "shock"}]), {"sfx": ["sting"]}),
   ("narr", "부자들은 처음부터 없었다.", close(N, "survivor", "shock", side=-0.4)),
   ("sys", "부자 역할 NPC, 작동 중지.", reveal(RED, "rich1", "neutral", glow=0.6, col=(255, 40, 40)), {"sfx": ["glitch"]}),
   ("narr", "우리를 가둔 건 벽이 아니라, 믿음이었다.", med(D, "survivor", "determined", side=-0.3)),
   ("narr", "당신이라면, 벽을 넘는다? 안 넘는다?", close(D, "survivor", "neutral")),
   ("narr", CTA_END.format("넘는다", "안 넘는다"), close(D, "survivor", "smirk", side=0.3)),
])

ep(12, "copy_skill", "능력 '복사'를 뽑은 아이", ["능력 복사를 뽑은 아이", "결국 최강이 됨"], "복사 능력", "upbeat", ["멋있다", "사기다"],
   ["능력", "각성", "반전"], "능력 뽑기에서 복사를 뽑은 아이의 결말", ["복사", "에스"], [
   ("narr", "능력 뽑기 날, 내 차례가 왔다.", h_close(HALL, "hero", face="neutral")),
   ("narr", "구슬에 뜬 글자는, 복사였다.", h_orb(HALL, "white", "clear"), {"sfx": ["chime"]}),
   ("rank", "복사? 남의 거 따라 하는 능력이네!", talk(HALL | {"set": "hall", "orb": {"color": "clear"}}, "leader", "hero", "laugh", "sad", "point"), {"speaker": "에스급"}),
   ("narr", "다들 나를 짝퉁이라고 불렀다.", group(D, "hero", "laugh", "sad"), {"sfx": ["laugh"]}),
   ("narr", "그런데 나는 매일 다른 애들 능력을 지켜봤다.", talk(D, "seori", "hero", "determined", "neutral", "raise")),
   ("narr", "불꽃, 얼음, 번개, 바람.", power(D, "seori", "ice_burst", (150, 210, 255)), {"sfx": ["fire@0.2"]}),
   ("narr", "그리고 서버 대회 날.", wide(D, [{"who": "hero", "at": [-2, 3], "face_to": 0, "face": "determined"}, {"who": "leader", "at": [2, 3], "face_to": 0, "pose": "cross", "face": "smirk"}], crowd={"layout": "ring", "mood": "murmur", "look_at": "hero"}), {"sfx": ["chime"]}),
   ("narr", "나는 본 능력을 전부 한 번에 썼다.", power(D, "hero", "fire_hand", (255, 140, 60)), {"sfx": ["fire", "boom@0.3"]}),
   ("sys", "능력 복사, 진화. 등급 측정 불가.", reveal(D, "hero", "smirk", col=(255, 220, 120)), {"sfx": ["chime", "boom@0.25"]}),
   ("narr", "짝퉁이라 부르던 애들, 조용해졌다.", group(D, "hero", "shock", "smirk")),
   ("narr", "복사 능력, 멋있다? 사기다?", close(D, "hero", "smirk")),
   ("narr", CTA_END.format("멋있다", "사기다"), close(D, "hero", "laugh", side=0.3)),
])

ep(13, "rewind", "10초를 되돌리는 능력을 얻은 날", ["10초를 되돌리는", "능력의 대가"], "10초 되감기", "dark", ["쓴다", "안 쓴다"],
   ["능력", "반전", "미스터리"], "10초를 되돌리는 능력, 그런데 대가가 있었다", ["되돌리는", "10초", "대가"], [
   ("narr", "어느 날, 시간을 십 초 되돌리는 능력이 생겼다.", reveal(D, "hero2", "shock", col=(150, 210, 255)), {"sfx": ["whoosh", "chime@0.3"]}),
   ("narr", "넘어져도, 틀려도, 다시 하면 됐다.", run(D, "hero2", "laugh"), {"sfx": ["whoosh@0.5"]}),
   ("narr", "시험도 만점, 게임도 일등.", group(D, "hero2", "shock", "laugh"), {"sfx": ["laugh"]}),
   ("narr", "그런데 쓸 때마다 이상한 일이 생겼다.", close(N, "hero2", "neutral")),
   ("narr", "주변 사람이 한 명씩, 나를 기억하지 못했다.", talk(N, "friend", "hero2", "neutral", "shock", "point")),
   ("rank", "누구세요? 우리 아는 사이예요?", close(N, "friend", "neutral"), {"speaker": "친구"}),
   ("narr", "되돌린 십 초만큼, 내 흔적이 지워지고 있었다.", hand(N, "hero2", "shock", (255, 90, 80)), {"sfx": ["glitch"]}),
   ("narr", "마지막으로 엄마에게 전화를 걸었다.", hand(N, "hero2", "sad"), {"sfx": ["chime"]}),
   ("res", "죄송한데, 번호 잘못 거셨어요.", close(N, "hero2", "sad", dark=0.12), {"speaker": "엄마"}),
   ("narr", "당신이라면, 그래도 쓴다? 안 쓴다?", close(N, "hero2", "sad")),
   ("narr", CTA_END.format("그래도 쓴다", "절대 안 쓴다"), close(N, "hero2", "neutral", side=0.3)),
])

ep(14, "guard_npc", "매일 밤 혼자 남는 경비원 NPC의 비밀", ["매일 밤 혼자 남는", "경비원 NPC의 비밀"], "경비원의 비밀", "calm", ["감동", "소름"],
   ["감동", "반전", "NPC"], "모두가 무시한 경비원 NPC의 진짜 정체", ["경비원", "지키고"], [
   ("narr", "우리 서버엔 밤마다 혼자 남는 경비원이 있다.", walk(N, "teacher", "neutral"), {"sfx": ["steps"]}),
   ("narr", "다들 그냥 말 없는 NPC라고 생각했다.", talk(N, "rich2", "teacher", "laugh", "neutral", "point"), {"sfx": ["laugh@0.4"]}),
   ("rank", "아저씨는 왜 맨날 여기 서 있어요? 버그예요?", close(N, "rich2", "laugh"), {"speaker": "플레이어"}),
   ("narr", "경비원은 대답 대신 하늘을 봤다.", close(N, "teacher", "neutral", side=-0.4)),
   ("narr", "그날 밤, 서버에 괴물이 쳐들어왔다.", behind(RED, "rich2", "monster"), {"sfx": ["boom@0.45"], "no_cut": True}),
   ("narr", "모두가 도망칠 때, 경비원만 앞으로 걸어갔다.", run(RED, "teacher", "determined"), {"sfx": ["steps"]}),
   ("narr", "그리고 혼자서 괴물을 막아 냈다.", power(RED, "teacher", "fire_hand", (255, 200, 120)), {"sfx": ["fire", "boom@0.3"]}),
   ("sys", "서버 첫 번째 플레이어, 아직 접속 중.", reveal(N, "teacher", "neutral", col=(255, 230, 160)), {"sfx": ["chime"]}),
   ("narr", "그는 십 년 동안 매일 밤, 이 서버를 지키고 있었다.", med(N, "teacher", "neutral", side=0.3)),
   ("narr", "이 이야기, 감동이다? 소름이다?", close(N, "teacher", "smirk")),
   ("narr", CTA_END.format("감동이다", "소름이다"), close(N, "teacher", "neutral", side=0.3)),
])

ep(15, "doppel", "나랑 똑같은 얼굴이 하나 더 있는 마을", ["나랑 똑같이 생긴", "누군가가 산다"], "또 다른 나", "dark", ["진짜", "가짜"],
   ["공포", "도플갱어", "반전"], "이 마을엔 나랑 똑같이 생긴 사람이 산다", ["똑같이", "진짜"], [
   ("narr", "이 마을엔 나랑 똑같이 생긴 사람이 산다.", walk(D, "hero2", "neutral"), {"sfx": ["steps"]}),
   ("narr", "처음엔 그냥 닮은 사람인 줄 알았다.", wide(D, [{"who": "hero2", "at": [-2, 3], "face_to": 30, "face": "neutral"}, {"who": "hero2", "id": "twin", "at": [3, 6], "face_to": 210, "face": "smirk"}])),
   ("narr", "그런데 그 애가 내 이름을 불렀다.", close(D, "hero2", "shock", side=-0.4)),
   ("rank", "안녕, 나야. 오늘부터 내가 너 할게.", talk(D | {}, "hero2", "hero2", "smirk", "shock") | {"cast": [{"who": "hero2", "id": "twin", "at": [-1.6, 5], "face_to": "me", "pose": "point", "face": "smirk", "talk": [0.05, 0.9]}, {"who": "hero2", "id": "me", "at": [1.6, 3], "face_to": "twin", "face": "shock"}], "cam": {"shot": "ots", "on": "me", "to": "twin", "side": 1}}, {"speaker": "또 다른 나"}),
   ("narr", "다음 날, 엄마는 그 애를 나라고 불렀다.", group(D, "hero2", "murmur", "sad")),
   ("narr", "친구들도, 선생님도 전부.", wide(N, [{"who": "teacher", "at": [-3, 4], "face_to": 60, "pose": "point", "face": "neutral"}, {"who": "friend", "at": [-1, 6], "face_to": 60, "pose": "wave", "face": "laugh"}, {"who": "hero2", "id": "twin", "at": [2, 3], "face_to": 240, "face": "smirk"}, {"who": "hero2", "id": "me", "at": [4.5, 7], "face_to": 240, "pose": "tremble", "face": "sad"}]), {"sfx": ["murmur"]}),
   ("narr", "나는 거울을 보고 깨달았다.", med(dict(N, mirror=[0, -3, 0]), "hero2", "shock", side=0.5)),
   ("narr", "거울 속의 나는, 웃고 있었다.", reveal(dict(N, mirror_glow=True, mirror=[0, -3, 0]), "hero2", "smirk", glow=0.6, col=(255, 40, 40)), {"sfx": ["boom@0.25"]}),
   ("narr", "어쩌면 가짜는, 처음부터 나였다.", low(N, "hero2", "shock", "tremble"), {"sfx": ["sting"]}),
   ("narr", "당신이 본 나는, 진짜다? 가짜다?", wide(N, [{"who": "hero2", "id": "a", "at": [-1.4, 3], "face_to": 12, "face": "neutral"}, {"who": "hero2", "id": "b", "at": [1.4, 3], "face_to": -12, "face": "smirk", "glow_eyes": 0.5}], cam={"shot": "free", "eye": [0, 4.6, 13], "tgt": [0, 3.9, 3], "eye2": [0, 4.4, 11.2], "fov": 40}), {"sfx": ["heart"]}),
   ("narr", CTA_END.format("진짜다", "가짜다"), close(N, "hero2", "smirk", side=0.3)),
])

ep(16, "number4", "숫자 4를 말하면 안 되는 서버", ["숫자 4를 말하면", "벌어지는 일"], "4 금지", "dark", ["말한다", "안 말한다"],
   ["이 서버는", "공포", "괴담"], "이 서버에선 숫자 4를 말하면 안 된다", ["사", "4", "넷"], [
   ("narr", "이 서버에선 숫자 사를 말하면 안 된다.", walk(F, "hero", "neutral", with_="friend"), {"sfx": ["steps"]}),
   ("narr", "엘리베이터에도, 시계에도, 사는 없다.", wide(F | {"clock": [0, -26]}, [{"who": "hero", "at": [1, 3], "face_to": 180, "face": "neutral"}]), {"sfx": ["sting"]}),
   ("rank", "에이, 하나, 둘, 셋, 넷! 봐, 아무 일도 없잖아.", talk(F, "friend", "hero", "laugh", "shock", "raise"), {"speaker": "친구"}),
   ("narr", "그 순간, 모든 가로등이 꺼졌다.", close(F | {"dark": 0.5}, "hero", "shock"), {"sfx": ["boom"]}),
   ("narr", "다시 불이 켜졌을 때, 친구가 네 명이 되어 있었다.", wide(RED, [{"who": "friend", "id": f"fr{i}", "at": [x, z], "face_to": 0, "face": "smirk", "glow_eyes": 0.5} for i, (x, z) in enumerate([(-4, 3), (-1.3, 4), (1.3, 4), (4, 3)])]), {"sfx": ["glitch", "sting"]}),
   ("res", "누가 진짜인지 맞혀 봐.", close(RED, "friend", "smirk", glow=0.5), {"speaker": "친구들"}),
   ("narr", "넷이 동시에 웃으며 다가왔다.", behind(RED, "hero", "friend", 0.8), {"sfx": ["boom@0.45"], "no_cut": True}),
   ("narr", "나는 눈을 감고, 하나를 골랐다.", close(RED, "hero", "determined", side=-0.4)),
   ("sys", "정답. 남은 셋, 너의 친구가 된다.", reveal(RED, "hero", "shock", col=(255, 40, 40)), {"sfx": ["glitch", "boom@0.25"]}),
   ("narr", "당신이라면, 숫자 사를 말한다? 안 한다?", close(RED, "hero", "shock")),
   ("narr", CTA_END.format("말한다", "절대 안 한다"), close(RED, "hero", "neutral", side=0.3)),
])

ep(17, "unknown_friend", "친구 목록에 모르는 이름이 생긴 날", ["친구 목록에", "모르는 이름이 생겼다"], "모르는 친구", "dark", ["수락", "차단"],
   ["공포", "미스터리", "괴담"], "자고 일어나니 친구 목록에 모르는 이름이 있었다", ["모르는", "친구"], [
   ("narr", "자고 일어나니 친구 목록에 모르는 이름이 있었다.", hand(N, "hero", "neutral"), {"sfx": ["chime"]}),
   ("narr", "접속 중, 위치는 우리 동네.", close(N, "hero", "shock")),
   ("narr", "그 친구가 귓속말을 보냈다.", hand(N, "hero", "shock", (255, 220, 120)), {"sfx": ["chime@0.4"]}),
   ("creep", "창밖 좀 봐 줄래?", close(N, "hero", "shock", dark=0.1), {"speaker": "모르는 친구"}),
   ("narr", "창밖엔 아무도 없었다.", wide(F, [{"who": "hero", "at": [1, 3], "face_to": 180, "face": "shock"}])),
   ("narr", "안심하는 순간, 또 귓속말이 왔다.", hand(F, "hero", "shock", (255, 90, 80)), {"sfx": ["chime"]}),
   ("creep", "아니, 반대쪽 창문.", close(F, "hero", "shock", pose="tremble"), {"speaker": "모르는 친구"}),
   ("narr", "천천히 뒤를 돌았다.", behind(RED, "hero", "monster"), {"sfx": ["boom@0.45"], "no_cut": True}),
   ("narr", "그 이름은, 십 년 전 이 서버에서 사라진 첫 번째 플레이어였다.", reveal(RED, "monster", "smirk", glow=0.9, col=(255, 40, 40)), {"sfx": ["sting"]}),
   ("narr", "당신이라면, 친구 수락? 차단?", close(RED, "hero", "shock")),
   ("narr", CTA_END.format("수락", "차단"), close(RED, "hero", "neutral", side=0.3)),
])

ep(18, "lv1_boss", "레벨 1인데 최강 보스를 이긴 이유", ["레벨 1이", "최강 보스를 이긴 방법"], "레벨 1의 반란", "upbeat", ["인정", "운빨"],
   ["노력", "역전", "반전"], "레벨 1이 최강 보스를 이긴 진짜 이유", ["레벨", "보스"], [
   ("narr", "나는 이 서버에서 유일한 레벨 일이다.", walk(D, "newbie", "neutral"), {"sfx": ["steps"]}),
   ("rank", "레벨 일이 보스방엔 왜 왔냐? 구경하러?", talk(D, "ranker", "newbie", "laugh", "neutral", "point"), {"speaker": "랭커"}),
   ("narr", "다들 비웃었지만, 나는 매일 보스방 앞에 갔다.", group(D, "newbie", "laugh", "determined"), {"sfx": ["laugh"]}),
   ("narr", "보스의 공격 패턴을, 하나도 빠짐없이 외웠다.", med(N, "newbie", "determined", side=-0.4)),
   ("narr", "그리고 보스 레이드 날.", wide(RED, [{"who": "monster", "at": [0, -4], "face_to": 0, "glow_eyes": 0.9}, {"who": "ranker", "at": [-3, 4], "face_to": 180, "face": "shock"}, {"who": "newbie", "at": [2.5, 5], "face_to": 180, "face": "determined"}]), {"sfx": ["boom"]}),
   ("narr", "랭커들이 한 방에 쓰러졌다.", vanish(RED, "ranker", "newbie", (255, 200, 120)), {"sfx": ["boom@0.55"], "no_cut": True}),
   ("narr", "나는 한 대도 맞지 않고, 계속 피했다.", run(RED, "newbie", "determined", chaser="monster"), {"sfx": ["whoosh", "whoosh@0.6"]}),
   ("narr", "그리고 보스가 지친 순간, 딱 한 번 때렸다.", power(RED, "newbie", "fire_hand", (255, 220, 120)), {"sfx": ["boom@0.3"]}),
   ("sys", "보스 처치. 최초 클리어, 레벨 일.", reveal(D, "newbie", "laugh", col=(255, 220, 120)), {"sfx": ["chime", "boom@0.25"]}),
   ("narr", "레벨 일의 승리, 인정? 운빨?", close(D, "newbie", "smirk")),
   ("narr", CTA_END.format("인정", "운빨"), close(D, "newbie", "laugh", side=0.3)),
])

ep(19, "old_npc", "모두가 무시한 NPC 할아버지의 정체", ["모두가 무시한", "NPC 할아버지의 정체"], "할아버지의 정체", "upbeat", ["예상함", "몰랐음"],
   ["반전", "참교육", "NPC"], "광장의 말 없는 할아버지, 알고 보니?", ["할아버지", "전설"], [
   ("narr", "광장 벤치엔 늘 같은 할아버지가 앉아 있었다.", med(D, "teacher", "neutral", pose="sit", side=0.4)),
   ("narr", "다들 그냥 장식용 NPC라고 생각했다.", talk(D, "rich1", "teacher", "laugh", "neutral", "point"), {"sfx": ["laugh@0.4"]}),
   ("rank", "할배, 자리 좀 비켜. 여기 내 자리야.", close(D, "rich1", "laugh"), {"speaker": "부자"}),
   ("narr", "할아버지는 조용히 일어나 자리를 비켰다.", close(D, "teacher", "neutral", side=-0.4)),
   ("narr", "나만 매일 할아버지께 인사를 했다.", talk(D, "hero2", "teacher", "laugh", "neutral", "wave")),
   ("narr", "그러던 어느 날, 할아버지가 처음으로 입을 열었다.", close(D, "teacher", "smirk")),
   ("res", "자네, 이 서버를 가져 보겠나?", close(D, "teacher", "smirk"), {"speaker": "할아버지"}),
   ("sys", "서버 소유권 이전, 전설의 개발자로부터.", reveal(D, "hero2", "shock", col=(255, 220, 120)), {"sfx": ["chime", "boom@0.25"]}),
   ("narr", "자리를 뺏던 부자는, 그날 서버에서 추방됐다.", vanish(D, "rich1", "hero2", (255, 220, 120)), {"sfx": ["boom@0.55"], "no_cut": True}),
   ("narr", "할아버지 정체, 예상했다? 몰랐다?", close(D, "hero2", "smirk")),
   ("narr", CTA_END.format("예상했다", "몰랐다"), close(D, "hero2", "laugh", side=0.3)),
])

ep(20, "coin_life", "착한 일 하면 코인을 주는 마을", ["착한 일 하면", "코인을 주는 마을"], "코인의 비밀", "dark", ["모은다", "안 모은다"],
   ["이 마을은", "반전", "공포"], "착한 일 하면 코인을 주는 마을, 그런데", ["코인", "수명"], [
   ("narr", "이 마을에선 착한 일을 하면 코인을 준다.", walk(D, "hero", "laugh"), {"sfx": ["steps", "coins@0.6"]}),
   ("narr", "길을 알려 주면 한 개, 짐을 들어 주면 세 개.", talk(D, "s5", "hero", "laugh", "laugh", "wave"), {"sfx": ["coins"]}),
   ("narr", "나는 하루 만에 천 개를 모았다.", reveal(D, "hero", "laugh", col=(255, 220, 120)), {"sfx": ["coins", "chime"]}),
   ("narr", "그런데 코인이 쌓일수록 주민들이 늙어 갔다.", group(D, "hero", "murmur", "shock")),
   ("narr", "할머니 한 분이 내 손을 잡았다.", close(N, "hero", "sad")),
   ("res", "얘야, 그 코인은 우리 시간이란다.", close(N, "medic", "sad"), {"speaker": "할머니"}),
   ("narr", "내가 받은 코인은, 주민들 수명이었다.", hand(N, "hero", "shock", (255, 220, 120)), {"sfx": ["sting"]}),
   ("narr", "나는 코인을 전부 광장 분수에 던졌다.", power(N, "hero", "fire_hand", (255, 220, 120), face="determined"), {"sfx": ["coins", "chime@0.4"]}),
   ("narr", "다음 날, 마을에 다시 웃음소리가 들렸다.", group(D, "hero", "laugh", "laugh"), {"sfx": ["laugh"]}),
   ("narr", "당신이라면, 코인을 모은다? 안 모은다?", close(D, "hero", "smirk")),
   ("narr", CTA_END.format("모은다", "안 모은다"), close(D, "hero", "laugh", side=0.3)),
])

ep(21, "freeze_skill", "능력 '정지'를 숨긴 전학생", ["능력을 숨긴 전학생", "정체는 시간 정지"], "시간 정지", "upbeat", ["멋있다", "무섭다"],
   ["능력", "참교육", "반전"], "아무 능력도 없다던 전학생, 사실은?", ["정지", "전학생"], [
   ("narr", "전학생은 능력이 없다고 했다.", walk(D, "hero2", "neutral"), {"sfx": ["steps"]}),
   ("rank", "능력도 없는 게 우리 반에 왜 왔냐?", talk(D, "leader", "hero2", "laugh", "neutral", "shove"), {"speaker": "불꽃 능력자"}),
   ("narr", "괴롭힘은 매일 이어졌다.", group(D, "hero2", "laugh", "sad"), {"sfx": ["laugh"]}),
   ("narr", "그러던 어느 날, 불꽃이 아이들 쪽으로 튀었다.", power(D, "leader", "fire_hand", (255, 140, 60), face="shock"), {"sfx": ["fire", "boom@0.3"]}),
   ("narr", "그 순간, 세상이 멈췄다.", wide(dict(D, red_sky=None), [{"who": "leader", "at": [-2, 4], "face_to": 0, "pose": "raise", "face": "shock"}, {"who": "s2", "at": [2, 3], "face_to": 0, "pose": "tremble", "face": "shock"}, {"who": "hero2", "at": [0, 6], "face_to": 180, "face": "determined"}], flash=0.1, flash_amt=0.4, flash_col=[150, 200, 255]), {"sfx": ["whoosh", "sting"]}),
   ("narr", "전학생만 혼자 걸어가 아이들을 옮겼다.", run(D, "hero2", "determined"), {"sfx": ["steps"]}),
   ("sys", "능력, 시간 정지. 등급 측정 불가.", reveal(D, "hero2", "smirk", col=(150, 200, 255)), {"sfx": ["chime", "boom@0.25"]}),
   ("narr", "시간이 다시 흐르자, 아무도 다치지 않았다.", group(D, "hero2", "shock", "smirk")),
   ("rank", "너, 너였어?", close(D, "leader", "shock"), {"speaker": "불꽃 능력자"}),
   ("narr", "시간 정지, 멋있다? 무섭다?", close(D, "hero2", "smirk")),
   ("narr", CTA_END.format("멋있다", "무섭다"), close(D, "hero2", "laugh", side=0.3)),
])

ep(22, "lamp_person", "가로등 아래 서 있는 사람에게 말 걸지 마", ["가로등 아래 그 사람", "절대 말 걸지 마"], "가로등 아래", "dark", ["말 건다", "지나친다"],
   ["공포", "괴담", "이 마을은"], "가로등 아래 서 있는 사람에게 절대 말 걸면 안 된다", ["가로등", "말"], [
   ("narr", "이 마을엔 밤마다 가로등 아래 서 있는 사람이 있다.", wide(F, [{"who": "monster", "at": [-3, -2], "face_to": 0, "face": "neutral"}, {"who": "hero", "at": [2, 6], "face_to": 180, "face": "neutral"}]), {"sfx": ["steps"]}),
   ("narr", "절대 말을 걸면 안 된다고 했다.", close(F, "hero", "neutral")),
   ("narr", "그런데 그 사람이 울고 있었다.", close(F, "monster", "sad"), {"sfx": ["sting"]}),
   ("narr", "나도 모르게 다가갔다.", walk(F, "hero", "sad")),
   ("narr", "괜찮으세요?", close(F, "hero", "sad", side=-0.4)),
   ("creep", "드디어, 말 걸어 줬네.", reveal(RED, "monster", "smirk", glow=0.9, col=(255, 40, 40)), {"speaker": "가로등 아래", "sfx": ["boom@0.25"]}),
   ("narr", "그 순간, 그 사람과 내 자리가 바뀌었다.", vanish(RED, "monster", "hero"), {"sfx": ["glitch", "boom@0.55"], "no_cut": True}),
   ("narr", "이제 가로등 아래 서 있는 건, 나다.", close(F, "hero", "sad", dark=0.1)),
   ("narr", "누군가 말 걸어 주기 전까지.", med(F, "hero", "sad", side=0.4)),
   ("narr", "당신이라면, 말 건다? 지나친다?", close(F, "hero", "sad")),
   ("narr", CTA_END.format("말 건다", "지나친다"), close(F, "hero", "neutral", side=0.3)),
])

ep(23, "clock_333", "새벽 3시 33분, 광장 시계가 멈추면", ["새벽 3시 33분", "시계가 멈추면"], "3시 33분", "dark", ["확인한다", "잔다"],
   ["공포", "괴담", "미스터리"], "새벽 3시 33분, 광장 시계가 멈추면 생기는 일", ["시계", "멈췄다"], [
   ("narr", "새벽 세 시 삼십삼 분, 광장 시계가 멈췄다.", wide(F | {"clock": [0, -26], "clock_strike": True}, [{"who": "hero2", "at": [1, 4], "face_to": 180, "face": "shock"}]), {"sfx": ["chime", "sting"]}),
   ("narr", "그리고 서버 안 모든 사람이 굳어 버렸다.", wide(F, [{"who": f"s{i}", "at": [x, z], "face_to": 0, "pose": "raise" if i % 2 else "walk", "face": "neutral"} for i, (x, z) in enumerate([(-4, 2), (3, 0), (-1, -3), (5, 4)])])),
   ("narr", "움직일 수 있는 건, 나 혼자였다.", close(F, "hero2", "shock")),
   ("narr", "그때 시계탑에서 누군가 내려왔다.", low(F | {"clock": [0, -26]}, "monster", "neutral", "walk"), {"sfx": ["steps", "sting"]}),
   ("creep", "또 한 명 깨어 있네.", close(RED, "monster", "smirk", glow=0.9), {"speaker": "시계탑"}),
   ("narr", "나는 굳은 사람들 사이로 숨었다.", med(RED, "hero2", "shock", pose="crawl", side=-0.4)),
   ("narr", "발소리가 점점 가까워졌다.", behind(RED, "hero2", "monster"), {"sfx": ["steps", "boom@0.45"], "no_cut": True}),
   ("narr", "그 순간 시계가 다시 움직였다.", wide(F | {"clock": [0, -26]}, [{"who": "hero2", "at": [1, 4], "face_to": 180, "face": "shock"}]), {"sfx": ["chime"]}),
   ("narr", "그런데 내 손목에 시계 자국이 남아 있었다.", hand(N, "hero2", "shock", (255, 90, 80)), {"sfx": ["sting"]}),
   ("narr", "당신이라면, 내일도 확인한다? 그냥 잔다?", close(N, "hero2", "shock")),
   ("narr", CTA_END.format("확인한다", "그냥 잔다"), close(N, "hero2", "neutral", side=0.3)),
])

ep(24, "locked_door", "괴물에게 쫓기는데 친구가 문을 잠갔다", ["괴물에게 쫓기는데", "친구가 문을 잠갔다"], "배신의 이유", "dark", ["용서", "절교"],
   ["반전", "감동", "공포"], "친구가 문을 잠근 진짜 이유", ["잠갔다", "친구"], [
   ("narr", "괴물이 쫓아왔다.", run(dict(RED, props=HOUSE_P), "hero", "shock", chaser="monster"), {"sfx": ["steps", "boom@0.6"]}),
   ("narr", "친구 집 문 앞에서 소리쳤다. 열어 줘!", close(dict(RED, props=HOUSE_P), "hero", "shock", pose="tremble")),
   ("narr", "그런데 친구는 문을 잠갔다.", close(dict(RED, props=HOUSE_P), "hero", "shock", side=-0.4), {"sfx": ["shove"]}),
   ("narr", "괴물이 바로 뒤까지 왔다.", behind(dict(RED, props=HOUSE_P), "hero", "monster"), {"sfx": ["boom@0.45"], "no_cut": True}),
   ("narr", "나는 눈을 꼭 감았다.", close(dict(RED, props=HOUSE_P, dark=0.4), "hero", "sad")),
   ("narr", "그런데, 괴물이 그냥 지나갔다.", wide(dict(N, props=HOUSE_P), [{"who": "monster", "at": [-4, 6], "walk_to": [-4, 20], "pose": "walk", "walk_span": [0, 1], "face_to": 0}, {"who": "hero", "at": [0.6, -4], "face_to": 0, "face": "shock"}])),
   ("narr", "괴물은 집 안에 있는 사람만 노렸던 거다.", close(N, "hero", "shock")),
   ("res", "미안. 밖이 더 안전하다는 거, 말할 시간이 없었어.", talk(dict(N, props=HOUSE_P), "friend", "hero", "sad", "shock", "touch"), {"speaker": "친구"}),
   ("narr", "친구는 나를 살리려고 문을 잠근 거였다.", med(N, "friend", "sad", side=0.3)),
   ("narr", "당신이라면, 용서한다? 절교한다?", close(N, "hero", "neutral")),
   ("narr", CTA_END.format("용서한다", "절교한다"), close(N, "hero", "smirk", side=0.3)),
])

ep(25, "last_two", "매일 줄어드는 서버, 마지막 남은 두 명", ["매일 줄어드는 서버", "마지막 남은 두 명"], "마지막 두 명", "dark", ["믿는다", "의심한다"],
   ["미스터리", "공포", "반전"], "매일 한 명씩 사라지는 서버, 마지막 두 명", ["두 명", "사라진"], [
   ("narr", "이 서버는 매일 한 명씩 사라졌다.", group(N, "hero2", "murmur", "neutral")),
   ("narr", "백 명이던 서버가, 오늘은 두 명.", wide(N, [{"who": "hero2", "at": [-2, 3], "face_to": 30, "face": "neutral"}, {"who": "friend", "at": [2.5, 4], "face_to": 210, "face": "neutral"}])),
   ("rank", "오늘 밤엔 둘 중 하나가 사라지겠네.", talk(N, "friend", "hero2", "neutral", "shock", "cross"), {"speaker": "남은 한 명"}),
   ("narr", "우리는 밤새 서로를 지켜보기로 했다.", close(N, "hero2", "determined")),
   ("narr", "새벽 세 시, 친구가 조용히 일어났다.", med(F, "friend", "smirk", side=0.4), {"sfx": ["steps"]}),
   ("narr", "그리고 서버 관리자 창을 열었다.", hand(F, "friend", "smirk", (255, 90, 80)), {"sfx": ["glitch"]}),
   ("sys", "플레이어 삭제 대기. 대상, 마지막 한 명.", reveal(RED, "friend", "smirk", glow=0.8, col=(255, 40, 40)), {"sfx": ["boom@0.25"]}),
   ("narr", "범인은 처음부터, 같이 남은 그 친구였다.", close(RED, "hero2", "shock")),
   ("narr", "나는 마지막 남은 힘으로 로그아웃을 눌렀다.", hand(RED, "hero2", "determined", (150, 220, 255)), {"sfx": ["whoosh"]}),
   ("narr", "당신이라면, 끝까지 믿는다? 의심한다?", close(N, "hero2", "shock")),
   ("narr", CTA_END.format("끝까지 믿는다", "의심한다"), close(N, "hero2", "neutral", side=0.3)),
])

ep(26, "money_skill", "1초마다 1원 버는 능력을 뽑은 아이", ["1초마다 1원 버는", "능력의 결말"], "1초에 1원", "upbeat", ["갖고 싶다", "필요 없다"],
   ["능력", "웃긴", "반전"], "1초마다 1원 버는 능력, 그 결말은?", ["1원", "부자"], [
   ("narr", "능력 뽑기에서 나온 건, 일 초마다 일 원 버는 능력.", h_orb(HALL, "white", "light"), {"sfx": ["coins"]}),
   ("rank", "일 원? 그걸로 뭐 하냐! 과자도 못 사겠다.", talk(D, "rich2", "newbie", "laugh", "sad", "point"), {"speaker": "부자"}),
   ("narr", "다들 웃었다. 나도 그냥 웃었다.", group(D, "newbie", "laugh", "laugh"), {"sfx": ["laugh"]}),
   ("narr", "하루 지나니 팔만 육천 원.", hand(D, "newbie", "neutral", (255, 220, 120)), {"sfx": ["coins"]}),
   ("narr", "한 달 지나니 이백오십만 원.", hand(D, "newbie", "shock", (255, 220, 120)), {"sfx": ["coins", "chime"]}),
   ("narr", "일 년 뒤, 나는 서버에서 제일 큰 집을 샀다.", low(D, "newbie", "smirk", "cross"), {"sfx": ["chime"]}),
   ("narr", "그 부자가 우리 집 앞에 찾아왔다.", talk(D, "rich2", "newbie", "sad", "smirk", "touch")),
   ("rank", "저기, 일 원만 빌려줄 수 있어?", close(D, "rich2", "sad"), {"speaker": "부자"}),
   ("narr", "능력은 작아도, 시간이 쌓이면 최강이 된다.", med(D, "newbie", "smirk", side=-0.3)),
   ("narr", "이 능력, 갖고 싶다? 필요 없다?", close(D, "newbie", "smirk")),
   ("narr", CTA_END.format("갖고 싶다", "필요 없다"), close(D, "newbie", "laugh", side=0.3)),
])

ep(27, "birthday", "생일에 아무도 안 온 아이의 반전", ["생일에 아무도", "안 온 줄 알았는데"], "생일의 반전", "calm", ["울었다", "안 울었다"],
   ["감동", "반전", "우정"], "생일에 아무도 안 온 아이에게 생긴 일", ["생일", "아무도"], [
   ("narr", "오늘은 내 생일이다.", walk(D, "hero", "laugh"), {"sfx": ["steps"]}),
   ("narr", "친구들한테 초대장을 전부 보냈다.", hand(D, "hero", "laugh"), {"sfx": ["chime"]}),
   ("narr", "그런데 약속 시간이 지나도, 아무도 오지 않았다.", close(N, "hero", "sad")),
   ("narr", "한 시간, 두 시간.", med(N, "hero", "sad", pose="sit", side=0.4)),
   ("narr", "나는 혼자 집으로 걸어갔다.", walk(N, "hero", "sad")),
   ("narr", "그런데 집 앞 가로등이 하나씩 켜졌다.", wide(N, [{"who": "hero", "at": [0.6, 3], "face_to": 180, "face": "shock"}]), {"sfx": ["chime", "chime@0.5"]}),
   ("narr", "그리고 친구들이 전부 뛰어나왔다.", group(N, "hero", "laugh", "shock"), {"sfx": ["laugh", "boom@0.2"]}),
   ("res", "생일 축하해! 몰래 준비하느라 늦었어!", talk(N, "friend", "hero", "laugh", "shock", "wave"), {"speaker": "친구들"}),
   ("narr", "그날 처음으로, 기뻐서 울었다.", close(N, "hero", "laugh", side=-0.3), {"sfx": ["chime"]}),
   ("narr", "당신이라면, 울었다? 안 울었다?", close(N, "hero", "laugh")),
   ("narr", CTA_END.format("울었다", "안 울었다"), close(N, "hero", "laugh", side=0.3)),
])

ep(28, "teacher_rule", "선생님만 모르는 우리 반 규칙", ["선생님만 모르는", "우리 반 규칙"], "우리 반 규칙", "dark", ["지킨다", "말한다"],
   ["학교", "공포", "반전"], "우리 반엔 선생님만 모르는 규칙이 있다", ["규칙", "선생님"], [
   ("narr", "우리 반엔 선생님만 모르는 규칙이 있다.", h_close(HALL, "hajun", face="neutral")),
   ("narr", "칠판 맨 뒤 자리는, 절대 앉으면 안 된다.", wide(dict(HALL, set="hall", orb={"color": "dim"}), [{"who": "hajun", "at": [-2, 6], "face_to": 0, "face": "neutral"}, {"who": "s3", "at": [2, 6], "face_to": 0, "face": "neutral"}])),
   ("narr", "그런데 전학생이 그 자리에 앉았다.", med(dict(HALL, set="hall", orb={"color": "dim"}), "newbie", "neutral", pose="sit", side=0.3)),
   ("rank", "왜? 여기 자리 좋은데.", close(dict(HALL, set="hall", orb={"color": "dim"}), "newbie", "laugh"), {"speaker": "전학생"}),
   ("narr", "다음 날, 전학생은 학교에 오지 않았다.", close(dict(HALL, set="hall", orb={"color": "off"}), "hajun", "shock")),
   ("narr", "출석부에서도 이름이 지워져 있었다.", hand(dict(HALL, set="hall", orb={"color": "off"}), "hajun", "shock", (255, 90, 80)), {"sfx": ["glitch"]}),
   ("narr", "그런데 선생님이 그 빈자리를 보고 웃었다.", close(dict(HALL, set="hall", orb={"color": "off"}), "teacher", "smirk"), {"sfx": ["sting"]}),
   ("res", "오늘도 한 명 출석했네.", reveal(dict(HALL, set="hall", orb={"color": "off"}), "teacher", "smirk", glow=0.8, col=(255, 40, 40)), {"speaker": "선생님", "sfx": ["boom@0.25"]}),
   ("narr", "규칙을 모르는 척한 건, 선생님이었다.", close(dict(HALL, set="hall", orb={"color": "off"}), "hajun", "shock", side=-0.4)),
   ("narr", "당신이라면, 규칙을 지킨다? 선생님께 말한다?", close(dict(HALL, set="hall", orb={"color": "off"}), "hajun", "shock")),
   ("narr", CTA_END.format("지킨다", "말한다"), close(dict(HALL, set="hall", orb={"color": "off"}), "hajun", "neutral", side=0.3)),
])

ep(29, "free_avatar_auction", "무료 아바타라 무시당한 아이, 경매장에서 생긴 일", ["무료 아바타라 무시당한 아이", "경매장의 반전"], "경매장 반전", "upbeat", ["통쾌", "불쌍"],
   ["참교육", "반전", "빈부"], "무료 아바타라 쫓겨날 뻔한 아이, 경매장에서", ["무료", "경매"], [
   ("narr", "서버 경매장에 무료 아바타 아이가 들어왔다.", walk(D, "newbie", "neutral"), {"sfx": ["steps"]}),
   ("rank", "무료 아바타는 구경도 못 해. 나가!", talk(D, "rich1", "newbie", "laugh", "sad", "shove"), {"speaker": "부자"}),
   ("narr", "다들 비웃었다.", group(D, "newbie", "laugh", "sad"), {"sfx": ["laugh"]}),
   ("narr", "오늘의 마지막 물건은, 서버 하나였다.", wide(D, [{"who": "rich1", "at": [-2, 3], "face_to": 0, "pose": "raise", "face": "laugh"}, {"who": "rich2", "at": [2, 4], "face_to": 0, "pose": "raise", "face": "laugh"}]), {"sfx": ["chime"]}),
   ("narr", "부자들은 백만 코인, 이백만 코인을 외쳤다.", talk(D, "rich2", "rich1", "laugh", "determined", "raise"), {"sfx": ["coins"]}),
   ("narr", "그때 무료 아바타 아이가 손을 들었다.", med(D, "newbie", "determined", pose="raise", side=0.3)),
   ("res", "천만 코인.", close(D, "newbie", "smirk"), {"speaker": "무료 아바타"}),
   ("sys", "낙찰. 결제 계정, 서버 창립자.", reveal(D, "newbie", "smirk", col=(255, 220, 120)), {"sfx": ["chime", "boom@0.25"]}),
   ("narr", "비웃던 부자들, 입을 다물었다.", group(D, "newbie", "shock", "smirk")),
   ("narr", "이 반전, 통쾌하다? 부자들 불쌍하다?", close(D, "newbie", "smirk")),
   ("narr", CTA_END.format("통쾌하다", "불쌍하다"), close(D, "newbie", "laugh", side=0.3)),
])

ep(30, "no_back", "이 마을 사람들은 절대 뒤를 돌아보지 않는다", ["절대 뒤를", "돌아보지 않는 마을"], "뒤돌지 마", "dark", ["돌아본다", "안 돌아본다"],
   ["이 마을은", "공포", "괴담"], "이 마을 사람들은 절대 뒤를 돌아보지 않는다", ["뒤를", "돌아보면"], [
   ("narr", "이 마을 사람들은 절대 뒤를 돌아보지 않는다.", wide(D, [{"who": f"s{i}", "at": [x, z], "walk_to": [x, z - 8], "pose": "walk", "walk_span": [0, 1], "face_to": 180, "face": "neutral"} for i, (x, z) in enumerate([(-4, 8), (3, 10), (-1, 12)])]), {"sfx": ["steps"]}),
   ("narr", "누가 불러도, 무슨 소리가 나도.", close(D, "hero2", "neutral")),
   ("narr", "나는 그게 그냥 이상한 전통인 줄 알았다.", walk(D, "hero2", "neutral")),
   ("narr", "그날 밤, 뒤에서 엄마 목소리가 들렸다.", close(N, "hero2", "shock")),
   ("res", "얘야, 엄마 여기 있어. 뒤 좀 봐.", close(N, "hero2", "shock", pose="tremble", dark=0.1), {"speaker": "엄마 목소리"}),
   ("narr", "엄마는 분명 집에 있다.", hand(N, "hero2", "shock")),
   ("narr", "목소리가 점점 가까워졌다.", behind(RED, "hero2", "monster"), {"sfx": ["steps", "boom@0.45"], "no_cut": True}),
   ("narr", "나는 끝까지 앞만 보고 집까지 걸었다.", walk(RED, "hero2", "determined"), {"sfx": ["heart"]}),
   ("narr", "현관문을 여니, 진짜 엄마가 물었다.", close(N, "hero2", "sad", side=-0.3)),
   ("res", "너 혹시, 오는 길에 뒤돌아봤니?", close(N, "medic", "neutral"), {"speaker": "엄마"}),
   ("narr", "당신이라면, 뒤를 돌아본다? 안 돌아본다?", close(N, "hero2", "shock")),
   ("narr", CTA_END.format("돌아본다", "절대 안 돌아본다"), close(N, "hero2", "neutral", side=0.3)),
])

ep(31, "gravity_skill", "중력을 뒤집는 능력을 숨긴 아이", ["중력을 뒤집는 능력", "숨긴 아이의 정체"], "중력 반전", "upbeat", ["멋있다", "무섭다"],
   ["능력", "각성", "반전"], "중력을 뒤집는 능력을 숨겨 온 아이", ["중력", "뒤집"], [
   ("narr", "나는 능력 뽑기에서 꼴찌를 했다.", h_close(HALL, "hero", face="sad")),
   ("narr", "구슬은 아무 색도 띠지 않았다.", h_orb(HALL, "clear", "off"), {"sfx": ["shove"]}),
   ("rank", "무능력자! 무능력자!", talk(dict(HALL, set="hall", orb={"color": "off"}), "leader", "hero", "laugh", "sad", "point"), {"speaker": "아이들"}),
   ("narr", "그날 밤, 혼자 광장에서 넘어졌다.", med(N, "hero", "sad", pose="lie", side=0.4), {"sfx": ["shove"]}),
   ("narr", "그런데 몸이 하늘로 떠올랐다.", dict(close(N, "hero", "shock"), cast=[{"who": "hero", "at": [0, 2], "face_to": 0, "face": "shock", "jump": [0.1, 3.5]}]), {"sfx": ["whoosh", "sting"]}),
   ("narr", "내 능력은 없는 게 아니라, 중력 반전이었다.", float_sky(N, "hero"), {"sfx": ["chime"]}),
   ("narr", "그리고 서버에 괴물이 나타난 날.", behind(RED, "leader", "monster"), {"sfx": ["boom@0.45"], "no_cut": True}),
   ("narr", "나는 괴물을 하늘 위로 던져 버렸다.", power(RED, "hero", "ice_burst", (150, 200, 255)), {"sfx": ["whoosh", "boom@0.3"]}),
   ("sys", "능력, 중력 반전. 등급 에스 플러스.", reveal(D, "hero", "smirk", col=(150, 200, 255)), {"sfx": ["chime", "boom@0.25"]}),
   ("narr", "중력 반전, 멋있다? 무섭다?", close(D, "hero", "smirk")),
   ("narr", CTA_END.format("멋있다", "무섭다"), close(D, "hero", "laugh", side=0.3)),
])

print(len(E), "편:", ", ".join(e["clip_tag"] for e in E))
