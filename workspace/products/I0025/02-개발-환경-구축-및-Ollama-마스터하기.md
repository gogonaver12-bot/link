## 2. 개발 환경 구축 및 Ollama 마스터하기

사내 AI 인프라 구축의 첫걸음은 로컬 머신에서 오픈소스 LLM을 안정적으로 구동하는 것이다. 상용 API를 대체하기 위해 우리가 선택한 도구는 **Ollama**다. Ollama는 복잡한 C++ 라이브러리(llama.cpp 등) 설정 없이, 단 몇 줄의 명령어만으로 최신 오픈소스 모델을 로컬에 배포하고 관리할 수 있게 해주는 경량화된 런타임이다.

이번 장에서는 OS별 설치부터 모델 다운로드, API 검증, 그리고 하드웨어 최적화까지 실무에서 바로 쓸 수 있는 내용만 압축해서 다룬다.

---

### 1. OS별 Ollama 설치 및 실행하기

Ollama는 macOS, Linux, Windows 환경을 모두 지원한다. 운영체제에 맞춰 아래 방식을 따른다.

*   **macOS**: 공식 웹사이트(ollama.com)에서 `.zip` 파일을 다운로드하거나, Homebrew를 선호한다면 아래 명령어를 입력한다.
    ```bash
    brew install --cask ollama
    ```
*   **Linux (Ubuntu/Debian 기준)**: 원격 서버나 데스크탑 환경 모두 아래의 공식 설치 스크립트를 실행하는 것이 가장 빠르고 확실하다.
    ```bash
    curl -fsSL https://ollama.com/install.sh | sh
    ```
*   **Windows**: 공식 홈페이지에서 인스톨러(`OllamaSetup.exe`)를 다운로드하여 실행한다. Windows의 경우 내부적으로 WSL 2(Windows Subsystem for Linux) 환경을 활용하므로 사전에 WSL 2가 활성화되어 있어야 한다.

**실행 확인:**
설치가 완료되면 백그라운드에서 데몬이 실행된다. 터미널(또는 CMD)을 열고 아래 명령어로 정상 작동 여부를 확인하자.
```bash
ollama --version
```
정상적으로 버전 정보가 출력되면 준비는 끝났다.

---

### 2. CLI를 활용한 오픈소스 LLM 다운로드 및 테스트

Ollama는 Docker와 유사한 사용자 경험을 제공한다. `ollama run` 명령어를 입력하면, 로컬에 모델이 없을 경우 자동으로 다운로드(Pull)를 시작한 뒤 대화형 인터페이스(REPL)로 진입한다.

실무에서 가장 범용적으로 쓰이는 두 가지 모델을 받아보자.

1.  **Llama 3 (8B)**: 뛰어난 한국어 성능과 범용성을 가진 메타의 오픈소스 모델.
    ```bash
    ollama run llama3
    ```
2.  **Gemma 2 (9B)**: 구글의 고성능 오픈소스 모델.
    ```bash
    ollama run gemma2
    ```

다운로드가 완료되면 터미널 창에 커서가 바뀌고 바로 프롬프트를 입력할 수 있다. 
"안녕, 너는 누구니?"라고 입력해 응답 속도와 정확도를 눈으로 직접 확인해 보자. 대화형 인터페이스를 종료하려면 `/bye`를 입력하면 된다.

---

### 3. Ollama 기본 REST API 엔드포인트 이해하기

우리가 만들 미들웨어는 결국 이 Ollama 서버와 통신해야 한다. Ollama는 기본적으로 `http://localhost:11434` 주소로 REST API를 제공한다. 

프록시 서버 개발에 반드시 알아야 할 핵심 엔드포인트 3가지를 정리했다.

#### ① 모델 목록 조회 (GET `/api/tags`)
현재 로컬에 다운로드되어 있는 모델 리스트를 반환한다.
*   **Request:** `GET http://localhost:11434/api/tags`
*   **Response 예시:**
    ```json
    {
      "models": [
        {
          "name": "llama3:latest",
          "model": "llama3:latest",
          "size": 4921565716,
          "digest": "365c0bd3c000..."
        }
      ]
    }
    ```

#### ② 단일 응답 생성 (POST `/api/generate`)
프롬프트를 보내고 텍스트 완성본을 받아온다.
*   **Request:** `POST http://localhost:11434/api/generate`
    ```json
    {
      "model": "llama3",
      "prompt": "파이썬이 뭐야?",
      "stream": false
    }
    ```

#### ③ 실시간 스트리밍 응답 (POST `/api/chat` 또는 `/api/generate`)
실무 서비스에서 LLM 응답을 타이핑 효과처럼 보여줄 때 필수적인 기능이다. `"stream": true`로 설정하면 청크(Chunk) 단위로 데이터가 밀려온다.
*   **복붙해서 쓸 수 있는 테스트용 cURL 명령어:**
    ```bash
    curl http://localhost:11434/api/generate -d '{
      "model": "llama3",
      "prompt": "한국의 수도는 어디야?",
      "stream": false
    }'
    ```

---

### 4. 하드웨어 스펙(GPU/RAM)에 따른 모델 구동 최적화 팁

로컬 LLM 도입 시 가장 중요한 것은 **속도(Token per Second)**다. CPU로만 돌리면 상용 API 수준의 응답 속도를 절대 낼 수 없다. 원활한 구동을 위한 하드웨어 가이드라인과 최적화 팁이다.

#### 하드웨어 스펙 가이드체크리스트
*   **GPU (VRAM):** NVIDIA GPU(CUDA 지원) 또는 Apple Silicon(M1/M2/M3/M4) 환경이 필수적이다.
    *   **8B 모델 (Llama 3, Gemma 2 등):** 최소 VRAM 6GB 이상 권장 (Mac의 경우 통합 메모리 16GB 이상).
    *   **70B 이상 대형 모델:** 멀티 GPU 환경(A100, RTX 3090/4090 SLI 등) 또는 서버급 인프라 필요.
*   **RAM:** GPU VRAM이 부족할 경우 시스템 RAM을 나누어 쓰지만(Offloading), 속도가 현저히 느려진다. 원활한 테스트를 위해 시스템 메모리는 최소 16GB 이상을 확보하자.

#### 실전 성능 최적화 팁

1.  **환경 변수를 통한 동시 요청 제한 (Ollama 설정)**
    로컬 서버는 상용 클라우드처럼 무한정 동시 요청을 처리하지 못한다. 동시 요청이 몰리면 큐(Queue)에 쌓이면서 타임아웃이 발생할 수 있다. 리눅스 환경에서는 서비스 파일을 수정해 동시 로드 모델 수(`OLLAMA_NUM_PARALLEL`)를 제어할 수 있다.
    ```bash
    # /etc/systemd/system/ollama.service 에 환경 변수 추가
    Environment="OLLAMA_NUM_PARALLEL=2"
    Environment="OLLAMA_MAX_LOADED_MODELS=1"
    ```

2.  **GPU 가속 강제 확인**
    서버 부팅 시 Ollama가 정상적으로 GPU를 인식하고 있는지 로그를 확인해야 한다.
    ```bash
    journalctl -u ollama -e
    ```
    로그 내에 `llm_load_tensors: using CUDA for backend` 또는 Apple Silicon의 경우 `metal` 관련 문구가 출력되는지 반드시 확인하자. CPU로만 돌고 있다면 응답 속도가 10배 이상 느려진다.

---

이제 로컬 머신에 Ollama가 설치되었고, API 통신 규격도 파악했다. 다음 장에서는 이 로컬 서버를 활용해 OpenAI API 스펙과 100% 호환되는 파이썬 라우팅 미들웨어를 직접 구현해 본다.
