"""세이브본 15편 더 (42~56화). 정보 카드형 화면(style2=infocard): 위 고정 제목 + 'N화', 2~4어절 상자 자막,
화면 전환 느리게(4.2초 넘는 장면만 자름), 끝 주황 '구독 + 댓글'. 목소리 짝수 현수, 홀수 인준."""
import json
from dsl import *

E = []
V = [HYUN, INJ]
def ep(n, *a):
    e = episode(n, f"story{n + 4}_{a[0]}", *a[1:4], V[n % 2 == 1], *a[4:])
    e["style2"] = "infocard"
    (EP / f"{e['clip_tag']}.json").write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")
    E.append(e)

N = NIGHT; D = DUSK; F = NIGHTF; RED = dict(NIGHT, red_sky=0.01); EMPTY = dict(NIGHT, life=False, walkers=0)
CLOCK = dict(NIGHT, clock=[0, -10], clock_strike=0.3)
HOUSE_D = dict(D, props=HOUSE_P); HOUSE_N = dict(N, props=HOUSE_P)
RDOOR = dict(RED, props=[{"pos": [0, 2.4, -6], "size": [2.6, 4.8, 0.3], "color": [200, 30, 30], "glow": True, "light": 0.8},
                         {"pos": [0, 4, -6.4], "size": [8, 8, 0.6], "color": [70, 60, 60], "mat": 1}])
_CTA = "{0} 좋아요, {1} 댓글! 구독도 꾹!"
def _if(w):
    for n in ("진짜다", "가짜다", "사기다"):
        if w.endswith(n): return w[:-1] + "라면"
    if w.endswith("이다"): return w[:-2] + "이라면"
    return w + "면"
def CTA(a, b): return _CTA.format(_if(a), _if(b))

ep(42, "bell13", "종이 13번 울리면 숨어야 하는 마을", ["종이 13번 울리면", "숨어야 하는 마을"], "13번째 종", "dark", ["숨는다", "구경한다"],
   ["공포", "규칙", "반전"], "이 마을에선 종이 13번 울리면 무조건 숨어야 한다", ["13번", "종"], [
   ("narr", "이 마을에선 종이 열세 번 울리면, 무조건 숨어야 한다.", walk(CLOCK, "hero2", "neutral"), {"sfx": ["steps", "chime"]}),
   ("narr", "열두 번까지는 평범한 밤이다.", wide(CLOCK, [{"who": "hero2", "at": [0, 3], "face_to": 180, "face": "neutral"}]), {"sfx": ["chime"]}),
   ("narr", "그런데 오늘, 열세 번째 종이 울렸다.", reveal(RED, "hero2", "shock", col=(255, 60, 60)), {"sfx": ["chime", "boom@0.25"]}),
   ("narr", "사람들이 한꺼번에 집으로 뛰어 들어갔다.", run(N, "hero2", "shock"), {"sfx": ["steps", "scream"]}),
   ("res", "빨리 들어와! 문 닫는다!", talk(HOUSE_N, "seori", "hero2", "shock", "shock", "wave"), {"speaker": "서리"}),
   ("narr", "나는 궁금해서 창문 틈으로 밖을 봤다.", med(HOUSE_N, "hero2", "shock", side=-0.4), {"sfx": ["heart"]}),
   ("narr", "텅 빈 광장 한가운데, 누군가 서 있었다.", behind(N, "hero2", "monster", glow=0.8), {"sfx": ["sting@0.45"]}),
   ("narr", "그건 종을 치는 사람이었다.", low(RED, "monster", "smirk", "cross"), {"sfx": ["chime"]}),
   ("rank", "다음 종은, 네 차례야.", close(RED, "monster", "smirk", glow=0.9), {"speaker": "종지기"}),
   ("narr", "당신이라면, 숨는다? 구경한다?", close(N, "hero2", "neutral")),
   ("narr", CTA("숨는다", "구경한다"), close(N, "hero2", "smirk", side=0.3)),
])

ep(43, "teleport5cm", "순간이동 능력인데 딱 5cm만 간다", ["순간이동 능력인데", "딱 5cm"], "5cm 순간이동", "upbeat", ["쓸모 있다", "쓸모없다"],
   ["능력", "웃긴", "반전"], "순간이동 능력을 뽑았는데 5cm만 움직인다", ["5cm", "순간이동"], [
   ("narr", "능력 뽑기에서 순간이동이 나왔다.", h_draw(HALL, "newbie", "light", face="laugh"), {"sfx": ["chime", "whoosh"]}),
   ("narr", "그런데 한 번에 딱 5센티미터만 간다.", med(D, "newbie", "shock", side=0.4), {"sfx": ["whoosh"]}),
   ("rank", "푸하하, 그게 무슨 순간이동이야!", talk(D, "ranker", "newbie", "laugh", "sad", "point"), {"speaker": "랭커"}),
   ("narr", "다들 배를 잡고 웃었다.", group(D, "newbie", "laugh", "sad"), {"sfx": ["laugh"]}),
   ("narr", "그날 보스전, 레이저가 나를 향해 날아왔다.", behind(N, "newbie", "monster", glow=0.9), {"sfx": ["fire@0.45"]}),
   ("narr", "나는 딱 5센티미터 옆으로 움직였다.", reveal(N, "newbie", "smirk", col=(120, 200, 255)), {"sfx": ["whoosh@0.25"]}),
   ("narr", "레이저는 내 볼을 스치고 지나갔다.", close(N, "newbie", "shock", side=-0.4), {"sfx": ["fire"]}),
   ("narr", "나는 그렇게 천 번을 피했다.", run(N, "newbie", "determined", chaser="monster"), {"sfx": ["whoosh", "steps"]}),
   ("rank", "너... 회피 랭킹 1위야.", close(D, "ranker", "shock", side=0.3), {"speaker": "랭커"}),
   ("narr", "이 능력, 쓸모 있다? 쓸모없다?", close(D, "newbie", "smirk")),
   ("narr", CTA("쓸모 있다", "쓸모없다"), close(D, "newbie", "laugh", side=0.3)),
])

ep(44, "body_swap", "친구랑 몸이 바뀐 하루", ["친구랑 몸이", "바뀐 하루"], "몸이 바뀌었다", "upbeat", ["바꿔 본다", "싫다"],
   ["웃긴", "우정", "반전"], "아침에 일어나 보니 친구 몸이었다", ["몸", "바뀌"], [
   ("narr", "아침에 눈을 떴는데, 친구 몸이었다.", reveal(D, "friend", "shock", col=(255, 255, 255)), {"sfx": ["boom@0.25"]}),
   ("rank", "야! 내 몸 돌려 놔!", talk(D, "hero", "friend", "shock", "shock", "point"), {"speaker": "내 몸에 들어간 친구"}),
   ("narr", "우리는 하루 동안 서로인 척하기로 했다.", wide(D, [{"who": "hero", "at": [-1.2, 3], "face_to": 30, "face": "neutral"}, {"who": "friend", "at": [1.2, 3], "face_to": -30, "face": "neutral"}])),
   ("narr", "친구 집에 가 보니, 아무도 없었다.", med(HOUSE_D, "friend", "sad", side=0.4)),
   ("narr", "식탁 위엔 식은 밥과 쪽지 하나.", hand(HOUSE_D, "friend", "sad", (255, 255, 230)), {"sfx": ["chime"]}),
   ("narr", "늦게 와. 혼자 먹어.", close(N, "friend", "sad", side=-0.3), {"sfx": ["heart"]}),
   ("narr", "친구는 매일 혼자였던 거다.", low(N, "friend", "sad", "sit")),
   ("narr", "다음 날, 몸은 원래대로 돌아왔다.", walk(D, "hero", "neutral", with_="friend"), {"sfx": ["steps"]}),
   ("narr", "그날부터 나는 매일 친구네서 같이 밥을 먹는다.", group(HOUSE_D, "friend", "laugh", "laugh"), {"sfx": ["laugh"]}),
   ("narr", "친구랑 몸, 바꿔 본다? 싫다?", close(D, "hero", "smirk")),
   ("narr", CTA("바꿔 본다", "싫다"), close(D, "hero", "laugh", side=0.3)),
])

ep(45, "red_door", "소원을 들어주는 빨간 문의 대가", ["소원을 들어주는", "빨간 문"], "빨간 문", "dark", ["연다", "안 연다"],
   ["공포", "소원", "반전"], "골목 끝 빨간 문을 열면 소원이 이뤄진다", ["빨간 문", "소원"], [
   ("narr", "골목 끝 빨간 문을 열면, 소원이 이뤄진다.", walk(RDOOR, "hero2", "neutral"), {"sfx": ["steps"]}),
   ("narr", "나는 코인 백만 개를 빌었다.", med(RDOOR, "hero2", "smirk", side=0.4), {"sfx": ["creak"]}),
   ("narr", "다음 날, 정말 통장에 백만 코인이 있었다.", hand(D, "hero2", "shock", (255, 220, 120)), {"sfx": ["coins", "chime"]}),
   ("narr", "대신 친구 한 명이 사라졌다.", vanish(D, "friend", "hero2"), {"sfx": ["glitch@0.5"]}),
   ("narr", "아무도 그 친구를 기억하지 못했다.", group(D, "hero2", "murmur", "shock"), {"sfx": ["murmur"]}),
   ("narr", "나는 다시 빨간 문 앞에 섰다.", low(RDOOR, "hero2", "determined", "hold"), {"sfx": ["heart"]}),
   ("rank", "또 무슨 소원이 있지?", close(RDOOR, "monster", "smirk", glow=0.9), {"speaker": "문 속 목소리"}),
   ("narr", "코인 백만 개, 다 돌려줄게. 친구 돌려줘.", close(RDOOR, "hero2", "determined", side=-0.4), {"sfx": ["sting"]}),
   ("narr", "문이 닫히고, 친구가 골목에서 걸어 나왔다.", walk(D, "friend", "laugh"), {"sfx": ["chime", "steps"]}),
   ("narr", "빨간 문, 연다? 안 연다?", close(D, "hero2", "neutral")),
   ("narr", CTA("연다", "안 연다"), close(D, "hero2", "smirk", side=0.3)),
])

ep(46, "zero_vote", "반장 선거에서 0표 받은 아이", ["반장 선거에서", "0표 받은 아이"], "0표의 반전", "calm", ["감동이다", "소름이다"],
   ["감동", "학교", "반전"], "반장 선거에서 0표가 나왔다", ["0표", "반장"], [
   ("narr", "반장 선거 결과, 나는 0표였다.", reveal(D, "hajun", "shock", col=(255, 255, 255)), {"sfx": ["boom@0.25"]}),
   ("narr", "내 표조차, 다른 애한테 줬으니까.", close(D, "hajun", "sad", side=0.4)),
   ("rank", "0표래! 자기도 안 찍었대!", talk(D, "rich1", "hajun", "laugh", "sad", "point"), {"speaker": "반 친구"}),
   ("narr", "그날 이후로도 나는 매일 일찍 와서 교실을 치웠다.", med(D, "hajun", "neutral", side=-0.4), {"sfx": ["steps"]}),
   ("narr", "아무도 보지 않아도.", close(D, "hajun", "neutral", side=0.3)),
   ("narr", "학기 말, 선생님이 상자 하나를 열었다.", talk(D, "teacher", "hajun", "smirk", "shock", "raise"), {"sfx": ["creak"]}),
   ("narr", "그 안엔 반 친구들이 몰래 쓴 쪽지가 가득했다.", hand(D, "hajun", "shock", (255, 240, 200)), {"sfx": ["chime"]}),
   ("res", "매일 고마웠어. 다음엔 꼭 너 찍을게.", close(D, "seori", "laugh", side=-0.3), {"speaker": "쪽지"}),
   ("narr", "다음 학기, 나는 만장일치 반장이 됐다.", group(D, "hajun", "laugh", "laugh"), {"sfx": ["fanfare"]}),
   ("narr", "이 결말, 감동이다? 소름이다?", close(D, "hajun", "laugh")),
   ("narr", CTA("감동이다", "소름이다"), close(D, "hajun", "laugh", side=0.3)),
])

ep(47, "only_i_see", "나한테만 보이는 친구", ["나한테만 보이는", "친구 한 명"], "나만 보이는 친구", "dark", ["믿는다", "안 믿는다"],
   ["공포", "우정", "반전"], "아무도 못 보는 친구가 나한테만 보인다", ["나한테만", "보이"], [
   ("narr", "나한테만 보이는 친구가 있다.", walk(N, "hero", "neutral", with_="s4"), {"sfx": ["steps"]}),
   ("narr", "다른 사람들은 내가 혼자 떠든다고 했다.", group(N, "hero", "laugh", "sad"), {"sfx": ["laugh"]}),
   ("rank", "괜찮아. 나만 믿어.", close(N, "s4", "smirk", side=0.3), {"speaker": "그 친구"}),
   ("narr", "그 애는 매일 같은 말만 했다.", med(N, "s4", "neutral", side=-0.4)),
   ("rank", "내일 밤 아홉 시엔, 절대 집 밖에 나가지 마.", close(N, "s4", "neutral", glow=0.4), {"speaker": "그 친구"}),
   ("narr", "그날 밤, 친구들이 나를 불러냈다.", talk(N, "friend", "hero", "laugh", "neutral", "wave")),
   ("narr", "나는 그 애 말을 믿고 나가지 않았다.", med(HOUSE_N, "hero", "neutral", side=0.4), {"sfx": ["knock"]}),
   ("narr", "그 밤, 광장에 괴물이 나타났다.", behind(N, "friend", "monster", glow=0.9), {"sfx": ["scream@0.45"]}),
   ("narr", "다음 날부터 그 친구는 보이지 않았다.", wide(D, [{"who": "hero", "at": [0, 3], "face_to": 200, "face": "sad"}]), {"sfx": ["chime"]}),
   ("narr", "그 친구 말, 믿는다? 안 믿는다?", close(N, "hero", "neutral")),
   ("narr", CTA("믿는다", "안 믿는다"), close(N, "hero", "smirk", side=0.3)),
])

ep(48, "free_robux", "무료 로벅스 준다는 사람을 따라갔다", ["무료 로벅스 준다는", "사람의 정체"], "무료 로벅스?", "dark", ["따라간다", "신고한다"],
   ["사기", "교훈", "반전"], "무료 로벅스 준다는 말, 따라가면 생기는 일", ["무료", "비밀번호"], [
   ("narr", "광장에서 누가 무료 로벅스를 준다고 했다.", talk(D, "rich2", "newbie", "laugh", "shock", "wave"), {"sfx": ["coins"]}),
   ("rank", "따라와. 딱 만 로벅스 줄게.", close(D, "rich2", "smirk", side=0.3), {"speaker": "낯선 사람"}),
   ("narr", "따라간 곳은, 아무도 없는 골목이었다.", walk(EMPTY, "newbie", "neutral"), {"sfx": ["steps"]}),
   ("rank", "로벅스 넣어 주게, 비밀번호만 알려 줘.", close(EMPTY, "rich2", "smirk", glow=0.4), {"speaker": "낯선 사람"}),
   ("narr", "순간 엄마 말이 떠올랐다.", close(EMPTY, "newbie", "shock", side=-0.4), {"sfx": ["heart"]}),
   ("res", "비밀번호는 절대, 누구한테도 말하지 마.", med(HOUSE_D, "seori", "neutral", side=0.4), {"speaker": "엄마"}),
   ("narr", "나는 그 자리에서 신고 버튼을 눌렀다.", hand(EMPTY, "newbie", "determined", (255, 80, 80)), {"sfx": ["chime"]}),
   ("sys", "사기 계정이 정지되었습니다.", vanish(EMPTY, "rich2", "newbie", color=(255, 80, 80)), {"sfx": ["glitch@0.5"], "speaker": "시스템"}),
   ("narr", "그 사람은 같은 수법으로 백 명을 속였었다.", low(D, "newbie", "smirk", "cross")),
   ("narr", "당신이라면, 따라간다? 신고한다?", close(D, "newbie", "neutral")),
   ("narr", CTA("따라간다", "신고한다"), close(D, "newbie", "smirk", side=0.3)),
])

ep(49, "blackout", "정전된 서버, 손전등은 하나뿐", ["정전된 서버", "손전등은 하나"], "정전", "dark", ["같이 간다", "혼자 간다"],
   ["공포", "우정", "선택"], "서버 전체가 정전됐다. 손전등은 하나뿐", ["정전", "손전등"], [
   ("narr", "서버 전체에 갑자기 불이 꺼졌다.", wide(dict(EMPTY, dark=0.25), [{"who": "hero2", "at": [0, 3], "face_to": 200, "face": "shock"}]), {"sfx": ["powerdown"]}),
   ("narr", "내 손엔 손전등 하나뿐이었다.", hand(dict(EMPTY, dark=0.2), "hero2", "shock", (255, 250, 220)), {"sfx": ["chime"]}),
   ("res", "거기 누구 있어? 나 아무것도 안 보여!", close(dict(EMPTY, dark=0.25), "seori", "shock", side=0.3), {"speaker": "서리"}),
   ("narr", "손전등을 쓰면, 나 혼자는 빨리 나갈 수 있었다.", med(dict(EMPTY, dark=0.2), "hero2", "neutral", side=-0.4), {"sfx": ["heart"]}),
   ("narr", "나는 서리 손을 잡았다.", talk(dict(EMPTY, dark=0.2), "hero2", "seori", "determined", "shock", "touch")),
   ("narr", "우리는 천천히, 같이 걸었다.", walk(dict(EMPTY, dark=0.2), "hero2", "determined", with_="seori"), {"sfx": ["steps"]}),
   ("narr", "그때 어둠 속에서 뭔가 다가왔다.", behind(dict(EMPTY, dark=0.2), "hero2", "monster", glow=0.9), {"sfx": ["sting@0.45"]}),
   ("narr", "괴물은 빛을 든 사람만 쫓는다.", close(dict(EMPTY, dark=0.2), "monster", "smirk", glow=0.9), {"sfx": ["heart"]}),
   ("narr", "나는 손전등을 끄고, 서리 목소리만 따라 나갔다.", reveal(D, "hero2", "laugh", col=(255, 255, 255)), {"sfx": ["powerdown@0.1", "chime"]}),
   ("narr", "당신이라면, 같이 간다? 혼자 간다?", close(D, "hero2", "neutral")),
   ("narr", CTA("같이 간다", "혼자 간다"), close(D, "hero2", "smirk", side=0.3)),
])

ep(50, "time_shop", "시간을 사고파는 가게", ["시간을 사고파는", "이상한 가게"], "시간 가게", "calm", ["산다", "판다"],
   ["판타지", "교훈", "반전"], "1시간에 100코인, 시간을 파는 가게", ["시간", "1시간"], [
   ("narr", "이 마을엔 시간을 사고파는 가게가 있다.", med(D, "fisher", "smirk", side=0.4), {"sfx": ["chime"]}),
   ("rank", "한 시간에 백 코인. 팔겠니?", close(D, "fisher", "smirk", side=0.3), {"speaker": "가게 주인"}),
   ("narr", "나는 지루한 수업 시간을 전부 팔았다.", talk(D, "newbie", "fisher", "laugh", "smirk", "raise"), {"sfx": ["coins"]}),
   ("narr", "순식간에 부자가 됐다.", hand(D, "newbie", "laugh", (255, 220, 120)), {"sfx": ["coins", "fanfare"]}),
   ("narr", "그런데 친구들 얼굴이 하나도 기억나지 않았다.", group(D, "newbie", "murmur", "shock"), {"sfx": ["murmur"]}),
   ("narr", "같이 웃던 시간까지, 전부 팔아 버린 거다.", close(N, "newbie", "sad", side=-0.4), {"sfx": ["heart"]}),
   ("narr", "나는 번 코인을 전부 들고 가게로 달려갔다.", run(N, "newbie", "determined"), {"sfx": ["steps"]}),
   ("rank", "시간은 되살 수 있어. 대신 두 배 값이지.", close(N, "fisher", "neutral", side=0.3), {"speaker": "가게 주인"}),
   ("narr", "그날 이후, 나는 지루한 시간도 아껴 쓴다.", walk(D, "newbie", "laugh", with_="friend"), {"sfx": ["steps", "laugh"]}),
   ("narr", "당신이라면, 시간을 산다? 판다?", close(D, "newbie", "neutral")),
   ("narr", CTA("산다", "판다"), close(D, "newbie", "smirk", side=0.3)),
])

ep(51, "lv999_grandma", "레벨 999 할머니의 정체", ["레벨 999", "할머니의 정체"], "레벨 999", "upbeat", ["존경한다", "무섭다"],
   ["웃긴", "고수", "반전"], "초보 아바타 할머니가 레벨 999였다", ["999", "할머니"], [
   ("narr", "광장에 기본 아바타 할머니가 나타났다.", walk(D, "teacher", "neutral"), {"sfx": ["steps"]}),
   ("rank", "할머니, 여기 초보 오는 데 아니에요!", talk(D, "ranker", "teacher", "laugh", "neutral", "point"), {"speaker": "랭커"}),
   ("narr", "다들 킥킥 웃었다.", group(D, "teacher", "laugh", "neutral"), {"sfx": ["laugh"]}),
   ("narr", "그때 보스가 마을에 쳐들어왔다.", behind(N, "ranker", "monster", glow=0.9), {"sfx": ["scream@0.45"]}),
   ("narr", "랭커들이 하나씩 쓰러졌다.", vanish(N, "ranker", "newbie"), {"sfx": ["boom@0.5"]}),
   ("narr", "할머니가 지팡이를 한 번 들었다.", power(N, "teacher", "fire_hand", (255, 200, 120), face="smirk"), {"sfx": ["boom@0.3"]}),
   ("sys", "보스 처치. 처치자, 레벨 999.", reveal(N, "teacher", "smirk", col=(255, 220, 120)), {"sfx": ["fanfare@0.25"], "speaker": "시스템"}),
   ("rank", "이 게임, 내가 처음 만들 때부터 했단다.", close(D, "teacher", "laugh", side=0.3), {"speaker": "할머니"}),
   ("narr", "그날 랭커들은 할머니 제자가 됐다.", low(D, "teacher", "smirk", "cross"), {"sfx": ["chime"]}),
   ("narr", "이 할머니, 존경한다? 무섭다?", close(D, "newbie", "laugh")),
   ("narr", CTA("존경한다", "무섭다"), close(D, "newbie", "smirk", side=0.3)),
])

ep(52, "hide_seek", "3년째 술래가 안 찾으러 오는 숨바꼭질", ["3년째 끝나지 않는", "숨바꼭질"], "숨바꼭질 3년", "dark", ["나간다", "기다린다"],
   ["공포", "기다림", "반전"], "숨바꼭질 술래가 3년째 안 찾으러 온다", ["3년", "술래"], [
   ("narr", "3년 전, 친구들이랑 숨바꼭질을 했다.", group(D, "hero2", "laugh", "laugh"), {"sfx": ["laugh"]}),
   ("narr", "나는 아무도 못 찾을 곳에 숨었다.", med(dict(N, dark=0.12), "hero2", "smirk", side=0.4), {"sfx": ["steps"]}),
   ("narr", "그런데 술래가 끝내 찾으러 오지 않았다.", close(dict(N, dark=0.15), "hero2", "neutral", side=-0.3), {"sfx": ["heart"]}),
   ("narr", "그게 벌써 3년째다.", reveal(dict(N, dark=0.15), "hero2", "sad", col=(140, 140, 255)), {"sfx": ["sting@0.25"]}),
   ("narr", "오늘 밖에서 누가 내 이름을 불렀다.", wide(N, [{"who": "hero2", "at": [0, 3], "face_to": 180, "face": "shock"}]), {"sfx": ["chime"]}),
   ("rank", "찾았다. 진짜 오래 숨었네.", close(N, "friend", "laugh", side=0.3), {"speaker": "술래"}),
   ("narr", "술래는 3년 동안 서버를 떠나 있었다.", talk(N, "friend", "hero2", "sad", "shock", "touch")),
   ("rank", "이사 가서 못 들어왔어. 미안해.", close(N, "friend", "sad", side=-0.3), {"speaker": "술래"}),
   ("narr", "우리는 3년 만에 다시 숨바꼭질을 시작했다.", run(D, "hero2", "laugh", chaser="friend"), {"sfx": ["laugh", "steps"]}),
   ("narr", "당신이라면, 나간다? 기다린다?", close(D, "hero2", "neutral")),
   ("narr", CTA("나간다", "기다린다"), close(D, "hero2", "smirk", side=0.3)),
])

ep(53, "fake_admin", "관리자를 사칭한 아이의 최후", ["관리자를 사칭한", "아이의 최후"], "가짜 관리자", "dark", ["통쾌하다", "불쌍하다"],
   ["사칭", "교훈", "반전"], "관리자인 척 아이템을 뺏던 아이의 결말", ["관리자", "가짜"], [
   ("narr", "자기가 관리자라고 소리치는 애가 나타났다.", h_close(HALL, "rich1", "fire", "smirk"), {"sfx": ["sting"]}),
   ("rank", "아이템 다 내놔. 안 그러면 밴이야!", talk(D, "rich1", "newbie", "smirk", "shock", "point"), {"speaker": "가짜 관리자"}),
   ("narr", "겁먹은 애들이 아이템을 하나씩 바쳤다.", group(D, "rich1", "murmur", "smirk"), {"sfx": ["coins", "murmur"]}),
   ("narr", "나는 그 애 이름표를 자세히 봤다.", close(D, "newbie", "neutral", side=-0.4), {"sfx": ["heart"]}),
   ("narr", "관리자 표시가 아니라, 그냥 빨간 글씨였다.", hand(D, "newbie", "shock", (255, 60, 60)), {"sfx": ["chime"]}),
   ("narr", "그때 진짜 관리자가 나타났다.", reveal(D, "leader", "neutral", col=(255, 220, 120)), {"sfx": ["fanfare@0.25"]}),
   ("sys", "관리자 사칭, 계정 영구 정지.", vanish(D, "rich1", "newbie", color=(255, 60, 60)), {"sfx": ["glitch@0.5"], "speaker": "시스템"}),
   ("narr", "뺏긴 아이템은 전부 주인에게 돌아갔다.", group(D, "newbie", "laugh", "laugh"), {"sfx": ["coins", "laugh"]}),
   ("narr", "진짜 관리자는 절대 아이템을 달라고 안 한다.", close(D, "leader", "smirk", side=0.3)),
   ("narr", "이 결말, 통쾌하다? 불쌍하다?", close(D, "newbie", "smirk")),
   ("narr", CTA("통쾌하다", "불쌍하다"), close(D, "newbie", "laugh", side=0.3)),
])

ep(54, "one_hp", "체력 1로 시작하는 서버", ["체력 1로", "시작하는 서버"], "체력 1", "upbeat", ["도전한다", "포기한다"],
   ["도전", "성장", "반전"], "한 대만 맞아도 끝나는 서버에 들어갔다", ["체력 1", "한 대"], [
   ("narr", "이 서버는 모두 체력 1로 시작한다.", h_orb(HALL, "white", "dim"), {"sfx": ["chime"]}),
   ("narr", "한 대만 맞아도, 처음부터 다시.", reveal(D, "newbie", "shock", col=(255, 60, 60)), {"sfx": ["boom@0.25"]}),
   ("narr", "나는 첫날만 백 번 죽었다.", close(D, "newbie", "sad", side=0.4), {"sfx": ["glitch"]}),
   ("rank", "포기해. 여긴 아무도 못 깨.", talk(D, "survivor", "newbie", "neutral", "sad", "cross"), {"speaker": "고인물"}),
   ("narr", "그래도 나는 매일 조금씩 더 갔다.", run(D, "newbie", "determined"), {"sfx": ["steps"]}),
   ("narr", "괴물 발소리, 바닥 무늬, 전부 외웠다.", close(N, "newbie", "determined", side=-0.4), {"sfx": ["heart"]}),
   ("narr", "그리고 천 번째 날, 마지막 문 앞에 섰다.", low(N, "newbie", "determined", "hold"), {"sfx": ["sting"]}),
   ("sys", "최초 클리어. 체력 1로 끝까지.", reveal(N, "newbie", "laugh", col=(255, 220, 120)), {"sfx": ["fanfare@0.25"], "speaker": "시스템"}),
   ("rank", "너... 진짜 해냈구나.", close(D, "survivor", "shock", side=0.3), {"speaker": "고인물"}),
   ("narr", "체력 1 서버, 도전한다? 포기한다?", close(D, "newbie", "smirk")),
   ("narr", CTA("도전한다", "포기한다"), close(D, "newbie", "laugh", side=0.3)),
])

ep(55, "secret_gift", "매일 아침 집 앞에 놓이는 선물", ["매일 아침 놓이는", "선물의 주인"], "의문의 선물", "calm", ["찾는다", "모른 척한다"],
   ["감동", "우정", "반전"], "매일 아침 집 앞에 선물이 놓여 있다", ["선물", "매일"], [
   ("narr", "매일 아침, 우리 집 앞에 선물이 놓여 있다.", hand(HOUSE_D, "hero", "shock", (255, 120, 160)), {"sfx": ["chime"]}),
   ("narr", "사탕, 꽃, 작은 쪽지까지.", close(HOUSE_D, "hero", "laugh", side=0.4)),
   ("narr", "누가 두고 가는지, 아무리 봐도 모르겠다.", med(HOUSE_D, "hero", "neutral", side=-0.4)),
   ("narr", "그래서 오늘은 새벽부터 숨어서 기다렸다.", med(dict(HOUSE_N, dark=0.1), "hero", "smirk", side=0.4), {"sfx": ["heart"]}),
   ("narr", "발소리가 들렸다.", close(dict(HOUSE_N, dark=0.1), "hero", "shock", side=-0.3), {"sfx": ["steps"]}),
   ("narr", "선물을 두고 간 건, 매일 혼자 앉아 있던 전학생이었다.", walk(HOUSE_N, "hajun", "sad"), {"sfx": ["steps"]}),
   ("rank", "그냥... 친구가 되고 싶었어.", close(N, "hajun", "sad", side=0.3), {"speaker": "전학생"}),
   ("narr", "나는 처음으로 그 애 옆에 앉았다.", talk(D, "hero", "hajun", "laugh", "shock", "wave")),
   ("narr", "이제 선물은, 우리가 같이 다른 애들 집에 둔다.", walk(D, "hajun", "laugh", with_="hero"), {"sfx": ["laugh", "chime"]}),
   ("narr", "당신이라면, 찾는다? 모른 척한다?", close(D, "hero", "neutral")),
   ("narr", CTA("찾는다", "모른 척한다"), close(D, "hero", "smirk", side=0.3)),
])

ep(56, "last_day", "서버가 닫히는 마지막 날", ["서버가 닫히는", "마지막 날"], "마지막 날", "calm", ["운다", "안 운다"],
   ["감동", "마지막", "반전"], "내일이면 서버가 영원히 닫힌다", ["마지막", "내일"], [
   ("sys", "이 서버는 내일 영원히 닫힙니다.", h_orb(HALL, "white", "dim"), {"sfx": ["powerdown"], "speaker": "공지"}),
   ("narr", "다들 아무 말도 하지 않았다.", group(D, "hero", "murmur", "sad"), {"sfx": ["murmur"]}),
   ("narr", "처음 이 서버에 들어온 날이 떠올랐다.", walk(D, "hero", "laugh"), {"sfx": ["steps"]}),
   ("narr", "길도 모르던 나를, 누군가 데려가 줬었다.", talk(D, "friend", "hero", "laugh", "shock", "wave")),
   ("narr", "그래서 오늘은, 내가 신입을 기다렸다.", med(D, "hero", "smirk", side=0.4)),
   ("narr", "마지막 날 처음 들어온 아이가 있었다.", walk(D, "newbie", "shock"), {"sfx": ["steps"]}),
   ("narr", "우리는 그 애에게 서버 구석구석을 보여 줬다.", group(N, "newbie", "laugh", "laugh"), {"sfx": ["laugh"]}),
   ("res", "여기, 진짜 좋은 곳이었구나.", close(N, "newbie", "laugh", side=0.3), {"speaker": "신입"}),
   ("narr", "불이 하나씩 꺼지고, 모두가 마지막으로 손을 흔들었다.", wide(N, [{"who": "hero", "at": [-1.4, 3], "face_to": 10, "pose": "wave", "face": "laugh"}, {"who": "friend", "at": [0, 4], "face_to": 0, "pose": "wave", "face": "laugh"}, {"who": "newbie", "at": [1.4, 3], "face_to": -10, "pose": "wave", "face": "laugh"}]), {"sfx": ["powerdown", "chime"], "no_cut": True}),
   ("narr", "이 마지막 날, 운다? 안 운다?", close(N, "hero", "neutral")),
   ("narr", CTA("운다", "안 운다"), close(N, "hero", "laugh", side=0.3)),
])

print(len(E), "편:", ", ".join(e["clip_tag"] for e in E))
