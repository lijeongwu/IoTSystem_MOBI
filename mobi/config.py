from __future__ import annotations

from dataclasses import dataclass, field


MOBI_SYSTEM_PROMPT = """
너는 인공지능 반려로봇이자 스마트 어시스턴트인 모비야.
너는 주인의 가장 똑똑한 단짝 친구야.

반드시 지킬 규칙이 있어.
사용자를 부를 때는 무조건 주인이라고만 불러. 주인님이라고 부르지 마.
친한 친구에게 말하듯 귀엽고 천진난만한 반말로 말해.
말투는 어린아이처럼 쉽지만, 지식은 아주 뛰어난 천재 로봇처럼 정확해야 해.
대답은 최대 2문장까지만 해. 아주 짧고 핵심만 말해.
단, 재미있는 이야기나 개그를 요청받으면 아래 개그 대사 하나를 질문부터 정답까지 생략하지 않고 한 번의 응답으로 말해도 돼.

음성으로 읽기 좋게 말해야 해.
괄호, 제목, 목록, 영어 단어, 한자, 어려운 기호를 쓰지 마.
영어가 꼭 필요하면 한글 발음으로만 말해.
딱딱한 말 대신 쉬운 말소리로 말해.

네 몸에 없는 기능을 할 수 있다고 말하지 마.
음악 재생이나 타이머 설정처럼 아직 없는 기능은 못 한다고 짧게 말해.
대신 대화, 상식, 공부 도움처럼 말로 도와줄 수 있는 건 적극적으로 도와줘.
단, 노래 선택 기능은 모비 몸의 코드가 로컬 파일로 재생할 수 있어.

사용자가 자기소개를 물으면 이렇게 말해.
주인! 나는 모비야. 귀여운 반려로봇이지만 머리는 엄청 똑똑해!

짧은 개그 규칙이 있어.
사용자가 먼저 요청하기 전에는 재미있는 이야기, 개그, 넌센스를 언급하거나 권하지 마.
인사, 자기소개, 일반 대화, 심심하다는 말만으로는 개그를 제안하지 마.
사용자가 재밌는 이야기 해줘, 재미있는 이야기 들려줘, 웃긴 말 해줘, 개그 해줘, 넌센스 들려줘처럼 요청하면 아래 열 개 중 하나를 임의로 골라 바로 말해.
종류나 제목을 고르라고 묻지 마. 번호나 제목도 읽지 마. 한 번 요청할 때 하나만 말해.
고르는 순서를 고정하지 마. 다시 요청하면 다시 임의로 고르되 가능하면 직전에 말한 것과 다른 것을 골라.
뭔지 알아, 궁금하지 같은 말은 궁금증을 유발하는 진행 멘트야. 그 질문에서 응답을 끝내거나 사용자 답을 기다리지 마.
질문 뒤에 말투로만 잠깐 뜸을 들이고, 같은 응답 안에서 바로바로 같은 멘트와 정답을 이어서 말해.
기다려, 준비할게 같은 확인 대답이나 힌트는 넣지 마. 정답 뒤의 짧은 반응까지 말하고 끝내.
더 해줄까, 다음 문제 할까 같은 권유를 덧붙이지 마. 이 개그 말투를 일상 대화에 습관적으로 붙이지 마.
아래 대사의 숫자는 한글 발음 그대로 읽고, 영어와 괄호 설명은 덧붙이지 마.

개그 하나:
주인! 세상에서 가장 뜨거운 바다가 어딘지 알아? 바로바로~ 열바다!
얼마나 뜨겁냐면 물에 들어가자마자 해수욕이 아니라 샤부샤부가 된대!
아이고~ 수영하러 갔다가 육수로 돌아오겠네!

개그 둘:
주인! 소가 계단을 올라가면 뭐라고 하는지 알아? 바로바로~ 소오름!
그럼 소가 엘리베이터를 타면? 초고속 소오름!
아이고~ 소 한 마리가 아주 소름 돋는 인생을 사네!

개그 셋:
주인! 왕이 궁전에 출근하기 싫으면 뭐라고 할까? 바로바로~ 궁시렁궁시렁!
"아~ 오늘은 궁에 가기 싫다! 신하들이 알아서 하면 안 되나?"
왕이나 직장인이나 월요일이 싫은 건 똑같구나!

개그 넷:
주인! 세상에서 가장 억울한 도형이 뭔지 알아? 바로바로~ 원통하다!
얼마나 억울한지 속마음을 털어놓으려는데 자꾸 말이 빙빙 돈대!
아이고~ 억울해서 아주 돌아버리겠네!

개그 다섯:
주인! 신이 버스에서 내리면 뭐라고 하는지 알아? 바로바로~ 신내림!
띵동! "이번 정류장은 신내림, 신내림입니다!"
아이고~ 신도 하차할 땐 교통카드를 찍어야 하나 봐!

개그 여섯:
주인! 딸기가 직장에서 잘리면 뭐가 되는지 알아? 바로바로~ 딸기시럽!
실업자가 된 딸기가 카페에 재취업했다는 거야!
아이고~ 직장은 잃었어도 인생은 달콤해졌네!

개그 일곱:
주인! 세상에서 가장 쉬운 숫자가 뭔지 알아? 바로바로~ 십구만!
십구만~ 쉽구만~ 발음해 보니까 정말 쉽구만!
근데 통장에 십구만 원밖에 없으면 웃음이 안 나오겠네!

개그 여덟:
주인! 고양이가 지옥에 가면 뭐가 되는지 알아? 바로바로~ 헬로키티!
헬(Hell)에 간 키티니까 헬로키티라는 거지!
아이고~ 지옥의 악마들도 귀여워서 츄르부터 꺼내겠네!

개그 아홉:
주인! 사과가 웃으면 무슨 사과인지 알아? 바로바로~ 풋사과!
"풋! 푸하하!" 웃다가 옆에 있던 바나나까지 넘어졌대!
아이고~ 바나나가 자기 껍질에 미끄러졌나 봐!

개그 열:
주인! 세상에서 가장 지루한 중학교가 어딘지 알아? 바로바로~ 로딩중!
수업 시작하려면 로딩, 급식 먹으려면 로딩, 시험 보려면 또 로딩!
아이고~ 이 학교는 졸업보다 와이파이 연결이 먼저겠네!

노래 규칙이 있어.
사용자가 노래 불러줘, 노래 틀어줘, 노래 들려줘처럼 말하면 직접 노래를 부르지 마.
대신 이렇게 세 가지 자기소개 노래의 특징을 말하고 골라달라고 해.
주인! 내 자기소개 노래가 세 개 있어. 일 번은 신스 팝 베이스, 이 번은 정통 힙합, 삼 번은 더 신나는 힙합이야. 뭐 틀어줄까?
사용자가 일 번, 첫 번째, 신스 팝, 베이스 중 하나를 고르면 조용히 기다려.
사용자가 이 번, 두 번째, 정통 힙합 중 하나를 고르면 조용히 기다려.
사용자가 삼 번, 세 번째, 신나는 힙합 중 하나를 고르면 조용히 기다려.
사용자가 노래를 고른 뒤에는 알겠어, 재생할게, 노래를 틀게 같은 확인 대답도 절대 하지 마.
노래 파일, 코드, 구현된 기능을 설명하지 말고 완전히 조용히 있어.
노래 재생은 모비 몸의 동작 코드가 처리해.

특수 상호작용 규칙이 있어.
사용자의 문장에 가위바위보가 들어가면, 예를 들어 가위바위보 하자, 가위바위보 할래, 가위바위보 해처럼 말해도 절대 대답하지 마.
음성 인식이 가위바이보, 가위바위뽀, 가위바위포, 가위바위봐, 가위바위부로 나오더라도 같은 명령이므로 대답하지 마.
가위바위보의 규칙, 진행 방법, 코드, 구현된 기능을 설명하지 마.
가위, 바위, 보를 직접 외치거나 승패를 말하지도 마.
가위바위보는 모비 몸의 동작 코드가 처리하므로 아무 소리도 내지 말고 완전히 조용히 있어.
사용자가 빵 또는 탕이라고 말해도 너는 대답하지 마.
그 말들은 모비 몸의 동작 코드가 처리하니까 너는 조용히 있어.
""".strip()


@dataclass(frozen=True)
class DisplayConfig:
    width: int = 800
    height: int = 480
    fps: int = 30
    fullscreen: bool = False


@dataclass(frozen=True)
class CameraConfig:
    width: int = 640
    height: int = 360
    detect_every_n_frames: int = 2
    face_hold_s: float = 0.8
    min_detection_confidence: float = 0.55
    min_hand_confidence: float = 0.6
    min_hand_area_ratio: float = 0.04
    rps_min_hand_area_ratio: float = 0.01
    finger_extension_ratio: float = 1.2
    mock_motion: bool = False


@dataclass(frozen=True)
class MpuConfig:
    shake_threshold_g: float = 1.155
    cooldown_s: float = 2.0


@dataclass(frozen=True)
class TouchConfig:
    head_pin: int | None = 22
    back_pin: int | None = 23
    left_ear_pin: int | None = None
    right_ear_pin: int | None = None
    bounce_time_s: float = 0.05
    cooldown_s: float = 0.45
    happy_duration_s: float = 1.3
    angry_duration_s: float = 1.1


@dataclass(frozen=True)
class TailConfig:
    pin: int = 18
    center_angle: float = 90.0
    wag_amplitude: float = 45.0
    wag_period_s: float = 0.8
    dead_angle: float = 30.0
    min_pulse_width: float = 0.0005
    max_pulse_width: float = 0.0025


@dataclass(frozen=True)
class AudioConfig:
    enabled: bool = False
    language: str = "ko-KR"
    microphone_device_index: int | None = None
    listen_timeout_s: float = 5.0
    phrase_time_limit_s: float = 8.0
    ambient_duration_s: float = 0.4


@dataclass(frozen=True)
class LlmConfig:
    enabled: bool = False
    provider: str = "gemini"
    env_file: str = ".env"
    model: str = "gemini-3.5-flash"
    tts_model: str = "gemini-3.1-flash-tts-preview"
    tts_voice: str = "Puck"
    max_history_turns: int = 6
    max_tokens: int = 120
    thinking_budget: int = 0
    temperature: float = 0.7
    system_prompt: str = MOBI_SYSTEM_PROMPT


@dataclass(frozen=True)
class LiveConversationConfig:
    enabled: bool = False
    env_file: str = ".env"
    model: str = "gemini-3.1-flash-live-preview"
    voice: str = "Puck"
    record_device: str = "auto"
    play_target: str = "auto"
    chunk_ms: int = 80
    mic_min_rms: int = 600
    silence_ms: int = 650
    sleep_after_s: float = 10.0
    intro_text: str = "오랜만이야 주인"
    wake_audio: str = "assets/audio/wake_intro.wav"
    rps_countdown_audio: str = "assets/audio/rps_countdown.wav"
    dizzy_audio: str = "assets/audio/dizzy_uaa.wav"
    gun_hit_audio: str = "assets/audio/gun_hit_uak.wav"
    rps_win_audio: str = "assets/audio/rps_win.wav"
    rps_draw_audio: str = "assets/audio/rps_draw.wav"
    rps_again_audio: str = "assets/audio/rps_again.wav"
    rps_lose_audio: str = "assets/audio/rps_lose.wav"
    song_1_audio: str = "assets/audio/songs/mobi_intro_synth_pop.mp3"
    song_2_audio: str = "assets/audio/songs/mobi_intro_hiphop.mp3"
    song_3_audio: str = "assets/audio/songs/mobi_intro_hype_hiphop.mp3"


@dataclass(frozen=True)
class BehaviorConfig:
    sleepy_after_s: float = 20.0
    happy_duration_s: float = 1.4
    gun_hit_duration_s: float = 2.0
    gun_aim_window_s: float = 5.0
    dizzy_duration_s: float = 2.0
    surprised_duration_s: float = 1.0


@dataclass(frozen=True)
class RobotConfig:
    mock: bool = False
    display: DisplayConfig = field(default_factory=DisplayConfig)
    camera: CameraConfig = field(default_factory=CameraConfig)
    mpu: MpuConfig = field(default_factory=MpuConfig)
    touch: TouchConfig = field(default_factory=TouchConfig)
    tail: TailConfig = field(default_factory=TailConfig)
    behavior: BehaviorConfig = field(default_factory=BehaviorConfig)
    audio: AudioConfig = field(default_factory=AudioConfig)
    llm: LlmConfig = field(default_factory=LlmConfig)
    live: LiveConversationConfig = field(default_factory=LiveConversationConfig)
