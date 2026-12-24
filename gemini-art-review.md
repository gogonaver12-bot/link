<!-- model: gemini-3.5-flash -->
1. 보스/전투 화면 (pc-13, 16, 20) | 타격 및 보스 공격 시 화면 전체가 순백색으로 블라인드(화이트아웃)되어 전투 상황 파악 불가능 | `UnrealBloomPass`의 `threshold`를 0.25에서 0.85로 상향, `strength`를 1.5에서 0.35로 하향 조율하고 `renderer.toneMapping = THREE.ACESFilmicToneMapping`, `toneMappingExposure = 1.0`을 지정해 Emissive 휘도 상한선 클램핑 | 난이도: 중

2. 전투 화면 전반 (pc-02, 05, mobile-05) | 캐릭터 및 스켈레톤·적 몬스터가 어두운 바닥 텍스처와 구분이 안 되어 가독성 저하 | 적/플레이어 렌더 메쉬에 `Inverted Hull Outline` Shader(Outline Width: 0.035, 색상: `#121118`)를 적용하고, 몬스터 발밑에 동적 림라이트(PointLight `#ff3333`, distance 2.0)와 타겟 링 렌더링 추가 | 난이도: 중

3. 보스전 장판 예고 (pc-08, 13) | 공격 바닥 예고(붉은 마법진)선이 얇은 실선이라 7m 보스 몸체에 가려지고 위험 범위 인지 불가능 | `THREE.DecalGeometry` 기반 Custom Shader로 변경하여 위험 영역 내부를 투명도 30% 붉은색(`#ff0033`) 면으로 채우고, 100% 불투명 테두리에 UV Fill-up 애니메이션(차오르는 시간 0.8초) 적용 | 난이도: 중

4. 전투 이펙트 & 타격감 (pc-05, 16) | 검 휘두르기 이펙트가 무채색의 거대한 덩어리로 플레이어 캡처 영역 전체를 시각적으로 오염시킴 | 평타 궤적 메쉬를 Alpha Cut-off 적용된 Alpha Map 텍스처(주황 `#ffaa22` → 붉은색 `#ff1100` 그라데이션)로 변경하고, 타격 순간 `camera.position` 0.05초 화면 흔들림(Screen Shake) 및 피격 몬스터 메쉬 0.08초 순간 백색 Flash(Emissive Color `#ffffff`) 구현 | 난이도: 상

5. 성능 & 그림자 연산 (전체 화면 - FPS 2~4 붕괴) | 다수의 동적 점광원 및 그림자 연산 과다로 스팀 최저 스펙 미달(4 FPS) 및 액션 플레이 불가능 | 맵 내 모든 횃불/장판의 `PointLight.castShadow = true`를 전부 제거(False)하고, 플레이어/보스 추적 전용 `DirectionalLight` 1개만 `PCFSoftShadowMap`(Shadow Map Size: 2048x2048)으로 제한 렌더링 | 난이도: 상

6. 조명 & 씬 색감 분위기 (pc-01, 02, 08) | 시안색 횃불(#00ffff), 주황색 횃불(#ff9900), 보라색 바닥 룬이 통일성 없이 섞여 촌스러운 색감 노출 | 시각적 컬러 팔레트 정리: Base AmbientLight를 딥 블루(`#141829`, intensity 0.4), Main DirectionalLight를 웜 골드(`#ffebad`, intensity 1.2, 45도 사각)로 고정하고, 횃불 등 모든 환경 광원은 웜 오렌지(`#ff6600`) 단일 톤으로 통일 | 난이도: 하

7. UI / HUD 레이아웃 (pc-02, 08, mobile-05) | '망자의 회랑', '잿돌 수호자' 텍스트 및 모바일 가상 패드가 시야 중앙의 플레이어와 보스를 완전히 가림 | 화면 중앙 텍스트는 룸 진입 1초 후 상단 HUD 밑(Y-offset -15%)으로 페이드 트랜지션 이동시키고, 모바일 가상 버튼 패널은 `opacity: 0.3` 적용 및 조작 시에만 `opacity: 0.7`로 가변 투명도 처리 | 난이도: 하

8. 셀셰이딩 퀄리티 (pc-01, 02, 08) | 3D 모델의 툰 음영 경계가 지저분하게 뭉개져 애니메이션 액션 특유의 날카로운 그래픽 느낌 부재 | Custom `ShaderMaterial`에 3-Band Ramp Texture(하이라이트 1.0, 중간 톤 0.6, 그림자 0.25)를 공급하고, NdotL 연산부에 `smoothstep(0.42, 0.45, dotNL)`을 적용하여 애니메이션풍 고대비 하드 툰 셰이딩 형성 | 난이도: 상

9. 보스 체급 연출 & 카메라 (pc-08, 13) | 7m 설정의 보스가 하향 쿼터뷰 카메라 각도로 인해 바닥 타일과 평평하게 겹쳐 웅장함 부재 | 보스 방 진입 시 카메라 Field of View를 `FOV 45°`에서 `35°`로 조이고 LookAt Target Y축을 +1.8m 두상 쪽으로 올려 앙마감 연출, 보스 후방에 강한 림 라이트(`DirectionalLight` 후방 배치, `#ffaa44`, intensity 2.8) 추가 | 난이도: 중

10. 바닥 마법진 이펙트 레이어 (pc-01, 02, 05) | 보라색 룬 마법진이 바닥 위에 평면 2D 선 형태로 부유해 보이며 배경 재질감을 과도하게 덮음 | 마법진 Plane Mesh의 Material 옵션에 `depthWrite: false`, `blending: THREE.AdditiveBlending`을 설정하고, Alpha 텍스처에 Sine 파형 스크롤 펄스(Opacity 0.2 ~ 0.6 주기적 변화)를 부여해 마그마 기운이 바닥재에 스며드는 연출로 수정 | 난이도: 중