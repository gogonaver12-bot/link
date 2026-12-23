You are a strict YouTube Shorts editor. Score each script 1-10 on: hook_stakes (first line makes viewer feel something is at stake), curiosity (would you keep watching after 2 s), pace (no slow line), payoff (clear answer at the end), accuracy_risk (10 = no doubtful claim). Reply JSON only: {"scores":{"A":{"hook_stakes":0,"curiosity":0,"pace":0,"payoff":0,"accuracy_risk":0,"note":"..."},...},"best":"A"}

{
 "A": {
  "hook_formula": "숫자 충격 + 걸린 것",
  "title": "로블록스에서 50만 골드 털린 이유",
  "lines": [
   {
    "say": "50만 골드를 10초 만에 뺏긴 이유?",
    "cap": "50만 골드 뺏긴 이유"
   },
   {
    "say": "로블록스 마을 상점 앞에 가만히 서 있는 유저가 있었음.",
    "cap": "상점 앞 서있는 유저"
   },
   {
    "say": "닉네임과 의상까지 진짜 마을 상인 NPC랑 똑같이 맞췄음.",
    "cap": "NPC와 똑같은 외형"
   },
   {
    "say": "유저들은 NPC인 줄 알고 물건을 사려고 거래를 걸었음.",
    "cap": "NPC로 착각한 거래"
   },
   {
    "say": "이 가짜 상인은 희귀 아이템 대신 잡템만 넘겨줬음.",
    "cap": "희귀템 대신 잡템"
   },
   {
    "say": "무려 50명의 플레이어가 아무것도 모르고 골드를 바쳤음.",
    "cap": "50명 플레이어 피해"
   },
   {
    "say": "로블록스는 2021년부터 디스플레이 네임을 무료 변경할 수 있음.",
    "cap": "디스플레이 네임 기능"
   },
   {
    "say": "이 이름 변경 기능 때문에 완벽한 NPC 위장이 가능했던 거임.",
    "cap": "완벽한 위장의 비밀"
   },
   {
    "say": "결국 유저들은 골드만 날리고 쓰레기 아이템만 남게 되었음.",
    "cap": "골드 잃고 잡템 남음"
   }
  ],
  "facts": [
   {
    "claim": "로블록스는 2021년부터 디스플레이 네임(Display Name) 기능을 도입하여 7일마다 무료로 표시 이름을 변경할 수 있게 했다.",
    "source": "Roblox Developer Hub - Display Names Rollout Announcement (2021)"
   }
  ]
 },
 "B": {
  "hook_formula": "롤플레이",
  "title": "너는 지금 가짜 NPC에게 속았다",
  "lines": [
   {
    "say": "너는 10만 골드를 가진 로블록스 초보다.",
    "cap": "10만 골드 가진 초보"
   },
   {
    "say": "전설 무기를 사기 위해 광장의 상인 NPC에게 다가감.",
    "cap": "상인 NPC에게 이동"
   },
   {
    "say": "상인이 대화창 대신 뜬금없이 개인 거래창을 띄움.",
    "cap": "갑자기 뜬 거래창"
   },
   {
    "say": "너는 별생각 없이 10만 골드를 올리고 수락을 누름.",
    "cap": "10만 골드 거래 수락"
   },
   {
    "say": "하지만 네 가방에 들어온 건 쓸모없는 돌멩이였음.",
    "cap": "받은 건 돌멩이 하나"
   },
   {
    "say": "놀라서 상인을 공격해 보니 물리 데미지가 들어감.",
    "cap": "NPC에게 데미지가?"
   },
   {
    "say": "알고 보니 그 녀석은 NPC가 아니라 위장한 유저였음.",
    "cap": "NPC 아닌 위장 유저"
   },
   {
    "say": "로블록스 R15 아바타는 15개 부위 신체 비율 조작이 됨.",
    "cap": "R15 아바타 스케일"
   },
   {
    "say": "체구 비율을 NPC와 똑같이 맞춰서 너를 완벽히 속인 거임.",
    "cap": "신체 비율 조작의 결과"
   }
  ],
  "facts": [
   {
    "claim": "로블록스 R15 아바타 관절 구조는 15개의 림(Part)으로 구성되어 체형 스케일(Height, Width, Body Type)을 세밀하게 조정할 수 있다.",
    "source": "Roblox Creator Documentation - Avatar R15 Character Structure"
   }
  ]
 },
 "C": {
  "hook_formula": "만약에 + 보상 + 대가 반전",
  "title": "공짜 10만 골드의 치명적 대가",
  "lines": [
   {
    "say": "10만 골드를 공짜로 준다는 상인이 있다면?",
    "cap": "10만 골드 공짜 상인?"
   },
   {
    "say": "마을 광장에서 상인이 무료 나눔 이벤트를 연다고 함.",
    "cap": "무료 나눔 이벤트"
   },
   {
    "say": "당장 달려가서 거래창에 내 기본 아이템을 올림.",
    "cap": "달려가서 거래 신청"
   },
   {
    "say": "상인은 거래를 수락했고 10만 골드가 들어왔음.",
    "cap": "10만 골드 입금 완료"
   },
   {
    "say": "기뻐서 소리 질렀지만 3초 뒤 서버에서 튕겨버림.",
    "cap": "3초 뒤 서버 팅김"
   },
   {
    "say": "다시 접속해 보니 내 모든 아이템이 전부 사라졌음.",
    "cap": "보유 아이템 전부 삭제"
   },
   {
    "say": "그 상인은 복사 버그 아이템을 무단 유포하는 봇이었음.",
    "cap": "복사 버그 유포 봇"
   },
   {
    "say": "로블록스 보안 시스템은 버그 아이템 거래를 자동 회수함.",
    "cap": "보안 시스템 자동 회수"
   },
   {
    "say": "결국 공짜 골드를 탐내다 내 진짜 계정 자산까지 압류당함.",
    "cap": "계정 자산 전체 압류"
   }
  ],
  "facts": [
   {
    "claim": "로블록스는 복사 버그(Duplication Glitch)로 생성된 비정상 자산을 거래할 경우 필터링 시스템을 통해 해당 아이템 및 관련 거래 자산을 자동 회수 처리한다.",
    "source": "Roblox Terms of Use - Economy & Trading Safety Guidelines"
   }
  ]
 }
}
