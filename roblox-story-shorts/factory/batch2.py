"""세이브본 10편 더 (32~41화). 목소리 짝수 현수, 홀수 인준. 편마다 시간·하늘·소품을 바꿔 앞 편과 다르게."""
from dsl import *

E = []
V = [HYUN, INJ]
def ep(n, *a): E.append(episode(n, f"story{n + 4}_{a[0]}", *a[1:4], V[n % 2 == 1], *a[4:]))

N = NIGHT; D = DUSK; F = NIGHTF; RED = dict(NIGHT, red_sky=0.01); EMPTY = dict(NIGHT, life=False, walkers=0)
HOUSE_D = dict(D, props=HOUSE_P); HOUSE_N = dict(N, props=HOUSE_P)
_CTA = "{0} 좋아요, {1} 댓글! 구독도 꾹!"
def _if(w):
    for n in ("진짜다", "가짜다", "사기다"):
        if w.endswith(n): return w[:-1] + "라면"
    if w.endswith("이다"): return w[:-2] + "이라면"
    return w + "면"
def CTA(a, b): return _CTA.format(_if(a), _if(b))

ep(32, "shadow", "그림자가 주인보다 먼저 움직이는 마을", ["그림자가 먼저", "움직이는 마을"], "그림자 주의", "dark", ["따라간다", "도망간다"],
   ["공포", "그림자", "반전"], "이 마을에선 그림자가 주인보다 먼저 움직인다", ["그림자", "텅"], [
   ("narr", "이 마을에선 그림자가 주인보다 먼저 움직인다.", walk(N, "hero", "neutral"), {"sfx": ["steps"]}),
   ("narr", "처음엔 가로등 탓인 줄 알았다.", med(N, "hero", "neutral", side=0.4)),
   ("narr", "그런데 내 그림자가 혼자 손을 흔들었다.", behind(N, "hero", "monster", glow=0.6), {"sfx": ["sting@0.45"]}),
   ("rank", "따라와. 보여 줄 게 있어.", close(N, "monster", "smirk", glow=0.8), {"speaker": "그림자"}),
   ("narr", "그림자를 따라 골목 끝까지 갔다.", run(N, "hero", "determined"), {"sfx": ["steps", "whoosh"]}),
   ("narr", "거기엔 그림자를 잃은 사람들이 서 있었다.", group(N, "hero", "murmur", "shock"), {"sfx": ["murmur"]}),
   ("rank", "우리 그림자는 아직 안 돌아왔어.", talk(N, "friend", "hero", "sad", "shock", "point"), {"speaker": "주민"}),
   ("narr", "그 순간, 내 발밑이 텅 비었다.", reveal(N, "hero", "shock", col=(120, 120, 255)), {"sfx": ["boom@0.25"]}),
   ("narr", "내 그림자는 이미 다른 사람한테 붙어 있었다.", low(N, "monster", "smirk", "cross"), {"sfx": ["heart"]}),
   ("narr", "그림자가 부르면, 따라간다? 도망간다?", close(N, "hero", "neutral")),
   ("narr", CTA("따라간다", "도망간다"), close(N, "hero", "smirk", side=0.3)),
])

ep(33, "lie_ear", "거짓말이 빨갛게 들리는 능력을 뽑았다", ["거짓말이 빨갛게", "들리는 능력"], "거짓말 탐지", "calm", ["갖고 싶다", "무섭다"],
   ["능력", "우정", "반전"], "모든 거짓말이 빨갛게 들린다면?", ["빨간색", "하얀색"], [
   ("narr", "능력 뽑기에서 나온 건, 거짓말이 들리는 귀.", h_orb(HALL, "white", "fire"), {"sfx": ["chime"]}),
   ("narr", "그날부터 모든 거짓말이 빨갛게 들렸다.", h_close(HALL, "newbie", "fire", "shock")),
   ("rank", "너 진짜 착하다! 진심이야!", talk(D, "rich1", "newbie", "laugh", "neutral", "point"), {"speaker": "친구"}),
   ("narr", "빨간색이었다.", reveal(D, "newbie", "sad", col=(255, 50, 50)), {"sfx": ["sting@0.25"]}),
   ("narr", "칭찬도, 약속도, 거의 다 빨간색이었다.", group(D, "newbie", "laugh", "sad"), {"sfx": ["laugh"]}),
   ("narr", "그런데 딱 한 명, 말이 전부 하얀 애가 있었다.", walk(D, "hajun", "neutral"), {"sfx": ["steps"]}),
   ("rank", "넌 오늘 표정이 좀 안 좋아 보여.", talk(D, "hajun", "newbie", "neutral", "sad", "touch"), {"speaker": "하준"}),
   ("narr", "하얀색이었다.", close(D, "newbie", "laugh", side=-0.4), {"sfx": ["chime"]}),
   ("narr", "그 애가 내 진짜 친구가 됐다.", med(D, "hajun", "laugh", side=-0.4)),
   ("narr", "이 능력, 갖고 싶다? 무섭다?", close(D, "newbie", "smirk")),
   ("narr", CTA("갖고 싶다", "무섭다"), close(D, "newbie", "laugh", side=0.3)),
])

ep(34, "race_wish", "1등 하면 소원을 들어주는 달리기 대회", ["1등 하면", "소원 하나"], "소원 달리기", "upbeat", ["양보한다", "1등 한다"],
   ["감동", "우정", "반전"], "결승선 앞에서 친구가 넘어졌다", ["1등", "소원"], [
   ("narr", "이 서버에선 달리기 1등이 소원을 하나 빈다.", run(D, "hero", "determined"), {"sfx": ["steps", "whoosh"]}),
   ("narr", "결승선 바로 앞, 나는 1등이었다.", med(D, "hero", "laugh", pose="run", side=0.5)),
   ("narr", "그때 뒤에서 친구가 넘어졌다.", close(D, "friend", "shock", pose="stagger"), {"sfx": ["shove"]}),
   ("rank", "괜찮아... 너 먼저 가.", close(D, "friend", "sad", side=0.4), {"speaker": "친구"}),
   ("narr", "나는 결승선 앞에서 멈췄다.", low(D, "hero", "neutral", "hold"), {"sfx": ["heart"]}),
   ("narr", "그리고 돌아가서 친구를 일으켰다.", talk(D, "hero", "friend", "laugh", "sad", "touch")),
   ("narr", "결국 우리는 꼴찌로 같이 들어왔다.", wide(D, [{"who": "hero", "at": [-1, 8], "walk_to": [-1, 2], "pose": "walk", "walk_span": [0, 1], "face": "laugh"},
                                                   {"who": "friend", "at": [1, 8], "walk_to": [1, 2], "pose": "walk", "walk_span": [0, 1], "face": "laugh"}]), {"sfx": ["laugh"]}),
   ("sys", "특별 소원권, 두 명에게 지급.", reveal(D, "hero", "shock", col=(255, 220, 120)), {"sfx": ["fanfare@0.25"], "speaker": "시스템"}),
   ("narr", "관리자는 처음부터 이걸 보고 있었다.", close(D, "leader", "smirk", side=-0.3)),
   ("narr", "당신이라면, 양보한다? 1등 한다?", close(D, "hero", "neutral")),
   ("narr", CTA("양보한다", "1등 한다"), close(D, "hero", "laugh", side=0.3)),
])

ep(35, "empty_server", "접속자 0명인 서버에 들어갔다", ["접속자 0명인", "서버의 비밀"], "접속자 0명", "dark", ["데리고 나간다", "혼자 나간다"],
   ["공포", "감동", "반전"], "아무도 없는 서버에 혼자 들어갔다", ["0명", "십 년"], [
   ("narr", "접속자 0명인 서버에 들어갔다.", walk(EMPTY, "hero2", "neutral"), {"sfx": ["steps"]}),
   ("narr", "가게도, 집도, 불은 전부 켜져 있었다.", wide(EMPTY, [{"who": "hero2", "at": [0, 3], "face_to": 200, "face": "neutral"}])),
   ("narr", "그런데 채팅창에 글자가 떴다.", hand(EMPTY, "hero2", "shock", (120, 255, 160)), {"sfx": ["chime"]}),
   ("sys", "드디어 누가 왔네.", close(EMPTY, "hero2", "shock", side=0.4), {"sfx": ["glitch"], "speaker": "채팅"}),
   ("narr", "뒤를 돌아봤지만, 아무도 없었다.", med(EMPTY, "hero2", "shock", side=-0.5, dark=0.1), {"sfx": ["sting"]}),
   ("sys", "나는 여기서 십 년째 혼자 있어.", close(EMPTY, "survivor", "sad", side=0.3), {"speaker": "채팅"}),
   ("narr", "서버가 닫히던 날, 나가지 못한 플레이어였다.", med(EMPTY, "survivor", "sad", pose="sit", side=-0.4)),
   ("rank", "같이 나가자.", talk(EMPTY, "hero2", "survivor", "neutral", "sad", "touch"), {"speaker": "나"}),
   ("narr", "손을 잡는 순간, 서버의 불이 하나씩 꺼졌다.", reveal(EMPTY, "survivor", "laugh", col=(255, 255, 255)), {"sfx": ["powerdown@0.25"]}),
   ("narr", "당신이라면, 데리고 나간다? 혼자 나간다?", close(N, "hero2", "neutral")),
   ("narr", CTA("데리고 나간다", "혼자 나간다"), close(N, "hero2", "smirk", side=0.3)),
])

ep(36, "rank_vanish", "랭킹 1위가 하룻밤 사이에 사라졌다", ["랭킹 1위가", "사라진 이유"], "1위의 비밀", "dark", ["받는다", "버린다"],
   ["공포", "랭킹", "반전"], "랭킹 1위가 사라지고 내 이름이 떴다", ["1위", "사라"], [
   ("narr", "랭킹 1위가 하룻밤 사이에 사라졌다.", group(D, "newbie", "murmur", "shock"), {"sfx": ["murmur"]}),
   ("narr", "아이디도, 집도, 기록도 전부.", vanish(D, "ranker", "newbie", color=(160, 160, 255)), {"sfx": ["glitch@0.5"]}),
   ("narr", "다음 날, 랭킹 1위에 내 이름이 떠 있었다.", hand(D, "newbie", "shock", (255, 220, 120)), {"sfx": ["fanfare"]}),
   ("narr", "사라진 1위한테서 쪽지가 하나 왔다.", hand(N, "newbie", "neutral", (255, 255, 255)), {"sfx": ["chime"]}),
   ("rank", "축하해. 이제 네 차례야.", close(N, "ranker", "smirk", glow=0.4), {"speaker": "전 1위"}),
   ("narr", "1위는 사라지는 자리였다.", reveal(RED, "newbie", "shock", col=(255, 40, 40)), {"sfx": ["boom@0.25"]}),
   ("narr", "나는 일부러 게임을 계속 졌다.", low(N, "newbie", "smirk", "cross")),
   ("narr", "그런데 아무리 져도, 1위는 그대로였다.", close(N, "newbie", "shock", side=-0.4), {"sfx": ["sting"]}),
   ("narr", "그때 뒤에서 누군가 웃었다.", behind(N, "newbie", "ranker", glow=0.8), {"sfx": ["laugh@0.45"]}),
   ("narr", "이 1위 자리, 받는다? 버린다?", close(N, "newbie", "neutral")),
   ("narr", CTA("받는다", "버린다"), close(N, "newbie", "smirk", side=0.3)),
])

ep(37, "old_shop", "아무도 안 사는 상점의 마지막 물건", ["아무도 안 사는", "낡은 나무 칼"], "50년 된 칼", "calm", ["산다", "안 산다"],
   ["감동", "전설", "반전"], "아무도 안 사던 낡은 칼의 정체", ["나무 칼", "전설"], [
   ("narr", "이 상점엔 아무도 오지 않는다.", med(D, "fisher", "sad", side=0.4)),
   ("narr", "주인 할아버지는 매일 같은 물건 하나만 닦는다.", hand(D, "fisher", "neutral", (200, 160, 90))),
   ("rank", "그거 쓰레기 아니에요? 누가 사요?", talk(D, "rich1", "fisher", "laugh", "sad", "point"), {"speaker": "부자"}),
   ("narr", "아무도 사지 않던, 낡은 나무 칼.", close(D, "fisher", "sad", side=-0.3)),
   ("narr", "나는 마지막 코인으로 그걸 샀다.", talk(D, "hero", "fisher", "laugh", "shock", "raise"), {"sfx": ["coins"]}),
   ("rank", "고맙다. 오십 년을 기다렸단다.", close(D, "fisher", "laugh", side=0.3), {"speaker": "할아버지"}),
   ("narr", "칼을 잡는 순간, 빛이 터졌다.", power(D, "hero", "fire_hand", (255, 210, 120)), {"sfx": ["boom@0.3"]}),
   ("sys", "전설 무기, 첫 번째 주인 등록 완료.", reveal(D, "hero", "shock", col=(255, 220, 120)), {"sfx": ["fanfare@0.25"], "speaker": "시스템"}),
   ("narr", "다음 날, 상점 앞엔 줄이 끝도 없었다.", group(D, "fisher", "laugh", "laugh"), {"sfx": ["murmur"]}),
   ("narr", "당신이라면, 산다? 안 산다?", close(D, "hero", "smirk")),
   ("narr", CTA("산다", "안 산다"), close(D, "hero", "laugh", side=0.3)),
])

ep(38, "midnight_text", "매일 밤 12시에 오는 같은 문자", ["매일 밤 12시", "같은 문자"], "창밖 보지 마", "dark", ["답장한다", "차단한다"],
   ["공포", "문자", "반전"], "매일 밤 12시, 똑같은 문자가 온다", ["문자", "내일"], [
   ("narr", "매일 밤 열두 시, 똑같은 문자가 온다.", hand(F, "hero2", "shock", (140, 220, 255)), {"sfx": ["chime"]}),
   ("sys", "지금 창밖 보지 마.", close(F, "hero2", "shock", side=0.4), {"sfx": ["glitch"], "speaker": "문자"}),
   ("narr", "장난인 줄 알고 답장을 안 했다.", med(F, "hero2", "neutral", side=0.4)),
   ("narr", "다음 날, 문자가 바뀌었다.", hand(F, "hero2", "shock", (255, 80, 80)), {"sfx": ["chime"]}),
   ("sys", "봤구나.", reveal(F, "hero2", "shock", col=(255, 40, 40)), {"sfx": ["boom@0.25"], "speaker": "문자"}),
   ("narr", "그날부터 창밖 가로등이 하나씩 꺼졌다.", wide(F, [{"who": "hero2", "at": [0, 3], "face_to": 160, "face": "shock"}]), {"sfx": ["powerdown"]}),
   ("narr", "마지막 가로등 아래에, 내가 서 있었다.", low(dict(F, red_sky=0.01), "hero2", "smirk", "cross"), {"sfx": ["sting"]}),
   ("narr", "문자를 보낸 건, 내일의 나였다.", close(F, "hero2", "neutral", glow=0.6, side=-0.3), {"sfx": ["heart"]}),
   ("sys", "도망쳐. 지금.", close(F, "hero2", "shock", side=-0.4), {"sfx": ["sting"], "speaker": "문자"}),
   ("narr", "당신이라면, 답장한다? 차단한다?", close(F, "hero2", "neutral")),
   ("narr", CTA("답장한다", "차단한다"), close(F, "hero2", "smirk", side=0.3)),
])

ep(39, "animal_talk", "동물 말을 알아듣는 꼴찌 능력", ["꼴찌 능력", "동물 말 듣기"], "동물 말 듣기", "upbeat", ["귀엽다", "쓸모없다"],
   ["능력", "웃긴", "반전"], "모두가 비웃은 꼴찌 능력의 반전", ["동물", "동쪽"], [
   ("narr", "능력 뽑기에서 나온 건, 동물 말 알아듣기.", h_orb(HALL, "white", "wind"), {"sfx": ["chime"]}),
   ("rank", "동물 말? 푸하하, 꼴찌 능력이네!", talk(D, "ranker", "newbie", "laugh", "sad", "point"), {"speaker": "랭커"}),
   ("narr", "다들 웃었다.", group(D, "newbie", "laugh", "sad"), {"sfx": ["laugh"]}),
   ("narr", "그날 밤, 길고양이가 말을 걸었다.", med(N, "newbie", "shock", side=0.5), {"sfx": ["chime"]}),
   ("res", "내일 괴물이 동쪽 문으로 온대냥.", close(N, "newbie", "shock", side=-0.3), {"speaker": "고양이"}),
   ("narr", "아무도 내 말을 믿지 않았다.", talk(N, "ranker", "newbie", "laugh", "sad", "cross")),
   ("narr", "다음 날, 괴물이 정말 동쪽 문으로 왔다.", behind(N, "ranker", "monster", glow=0.9), {"sfx": ["scream@0.45"]}),
   ("narr", "나는 동물들과 함께 괴물을 몰아냈다.", run(N, "newbie", "determined", chaser="monster"), {"sfx": ["steps", "boom"]}),
   ("rank", "너... 진짜 최강이었구나.", close(D, "ranker", "shock", side=0.3), {"speaker": "랭커"}),
   ("narr", "이 능력, 귀엽다? 쓸모없다?", close(D, "newbie", "smirk")),
   ("narr", CTA("귀엽다", "쓸모없다"), close(D, "newbie", "laugh", side=0.3)),
])

ep(40, "friend_house", "1년째 접속 안 한 친구의 집", ["1년째 안 오는", "친구의 집"], "1년의 약속", "calm", ["기다린다", "잊는다"],
   ["감동", "우정", "반전"], "1년째 접속 안 한 친구를 기다렸다", ["1년", "불이 켜졌다"], [
   ("narr", "1년째 접속 안 한 친구가 있다.", walk(D, "hero", "sad"), {"sfx": ["steps"]}),
   ("narr", "나는 매일 그 애 집 앞에 들렀다.", med(HOUSE_D, "hero", "neutral", side=0.4)),
   ("rank", "걔 이제 안 와. 그만 기다려.", talk(D, "rich2", "hero", "neutral", "sad", "point"), {"speaker": "친구"}),
   ("narr", "그래도 나는 그 집을 계속 고쳤다.", hand(HOUSE_D, "hero", "determined", (180, 140, 90)), {"sfx": ["knock"]}),
   ("narr", "비가 와도, 밤이 돼도.", close(N, "hero", "sad", side=0.4)),
   ("narr", "그리고 오늘, 그 집 창문에 불이 켜졌다.", wide(HOUSE_N, [{"who": "hero", "at": [2, 3], "face_to": 180, "face": "shock"}]), {"sfx": ["chime"]}),
   ("res", "너... 매일 왔었구나.", close(N, "seori", "shock", side=-0.3), {"speaker": "서리"}),
   ("narr", "그 애는 병원에서 1년을 버티고 돌아왔다.", talk(N, "seori", "hero", "laugh", "shock", "wave")),
   ("narr", "집은 떠나던 날 그대로였다.", med(HOUSE_N, "seori", "laugh", side=-0.4), {"sfx": ["chime"]}),
   ("narr", "당신이라면, 기다린다? 잊는다?", close(N, "hero", "laugh")),
   ("narr", CTA("기다린다", "잊는다"), close(N, "hero", "laugh", side=0.3)),
])

ep(41, "vote_out", "매일 밤 투표로 한 명을 내보내는 서버", ["매일 밤 투표로", "한 명이 사라진다"], "마지막 한 표", "dark", ["나를 뽑는다", "친구를 뽑는다"],
   ["공포", "우정", "반전"], "마지막 한 표가 나한테 있었다", ["투표", "마지막 한 표"], [
   ("narr", "이 서버는 매일 밤, 투표로 한 명을 내보낸다.", group(RED, "hero", "murmur", "shock"), {"sfx": ["murmur"]}),
   ("sys", "오늘의 투표를 시작합니다.", reveal(RED, "leader", "neutral", col=(255, 40, 40)), {"sfx": ["siren@0.25"], "speaker": "시스템"}),
   ("narr", "표가 나랑 친구, 딱 반반으로 갈렸다.", talk(RED, "friend", "hero", "shock", "shock", "point")),
   ("narr", "마지막 한 표는, 나한테 있었다.", hand(RED, "hero", "shock", (255, 80, 80)), {"sfx": ["heart"]}),
   ("rank", "괜찮아. 나 뽑아.", close(RED, "friend", "sad", side=0.3), {"speaker": "친구"}),
   ("narr", "나는 내 이름을 눌렀다.", close(RED, "hero", "determined", side=-0.4), {"sfx": ["sting"]}),
   ("narr", "그런데 사라진 건 내가 아니었다.", vanish(RED, "leader", "hero"), {"sfx": ["boom@0.5"]}),
   ("sys", "자기를 뽑은 플레이어는 처음입니다. 투표 종료.", close(RED, "hero", "shock", side=0.4), {"speaker": "시스템", "sfx": ["glitch"]}),
   ("narr", "그날 이후, 이 서버에 투표는 없다.", wide(D, [{"who": "hero", "at": [-1, 3], "face_to": 20, "face": "laugh"}, {"who": "friend", "at": [1.2, 3.5], "face_to": -20, "face": "laugh", "pose": "wave"}]), {"sfx": ["chime"]}),
   ("narr", "당신이라면, 나를 뽑는다? 친구를 뽑는다?", close(D, "hero", "neutral")),
   ("narr", CTA("나를 뽑는다", "친구를 뽑는다"), close(D, "hero", "smirk", side=0.3)),
])

print(len(E), "편:", ", ".join(e["clip_tag"] for e in E))
