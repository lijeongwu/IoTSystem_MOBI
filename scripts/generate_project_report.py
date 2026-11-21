from __future__ import annotations

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
import html


REPORT_PATH = Path("MOBI_Project_Report.docx")


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def paragraph(text: str = "", style: str | None = None) -> str:
    style_xml = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    return f"<w:p>{style_xml}<w:r><w:t>{esc(text)}</w:t></w:r></w:p>"


def bullets(items: list[str]) -> str:
    return "".join(paragraph(f"- {item}", "ListParagraph") for item in items)


def numbered(items: list[str]) -> str:
    return "".join(paragraph(f"{index}. {item}", "ListParagraph") for index, item in enumerate(items, start=1))


def heading(text: str, level: int = 1) -> str:
    return paragraph(text, f"Heading{level}")


def document_xml(body: str) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:wpc="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas"
  xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"
  xmlns:o="urn:schemas-microsoft-com:office:office"
  xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
  xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"
  xmlns:v="urn:schemas-microsoft-com:vml"
  xmlns:wp14="http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing"
  xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
  xmlns:w10="urn:schemas-microsoft-com:office:word"
  xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
  xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml"
  xmlns:wpg="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup"
  xmlns:wpi="http://schemas.microsoft.com/office/word/2010/wordprocessingInk"
  xmlns:wne="http://schemas.microsoft.com/office/word/2006/wordml"
  xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape"
  mc:Ignorable="w14 wp14">
  <w:body>
    {body}
    <w:sectPr>
      <w:pgSz w:w="11906" w:h="16838"/>
      <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="708" w:footer="708" w:gutter="0"/>
    </w:sectPr>
  </w:body>
</w:document>
"""


def styles_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:qFormat/>
    <w:rPr>
      <w:rFonts w:ascii="Malgun Gothic" w:eastAsia="Malgun Gothic" w:hAnsi="Malgun Gothic"/>
      <w:sz w:val="21"/>
    </w:rPr>
    <w:pPr>
      <w:spacing w:after="120" w:line="276" w:lineRule="auto"/>
    </w:pPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Title">
    <w:name w:val="Title"/>
    <w:qFormat/>
    <w:rPr>
      <w:rFonts w:ascii="Malgun Gothic" w:eastAsia="Malgun Gothic" w:hAnsi="Malgun Gothic"/>
      <w:b/>
      <w:sz w:val="36"/>
    </w:rPr>
    <w:pPr><w:spacing w:after="240"/></w:pPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:qFormat/>
    <w:rPr>
      <w:rFonts w:ascii="Malgun Gothic" w:eastAsia="Malgun Gothic" w:hAnsi="Malgun Gothic"/>
      <w:b/>
      <w:sz w:val="30"/>
    </w:rPr>
    <w:pPr><w:spacing w:before="360" w:after="160"/></w:pPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:qFormat/>
    <w:rPr>
      <w:rFonts w:ascii="Malgun Gothic" w:eastAsia="Malgun Gothic" w:hAnsi="Malgun Gothic"/>
      <w:b/>
      <w:sz w:val="25"/>
    </w:rPr>
    <w:pPr><w:spacing w:before="220" w:after="120"/></w:pPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="ListParagraph">
    <w:name w:val="List Paragraph"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr><w:ind w:left="360"/></w:pPr>
  </w:style>
</w:styles>
"""


CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>
"""

ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>
"""

DOC_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>
"""

CORE_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
  xmlns:dc="http://purl.org/dc/elements/1.1/"
  xmlns:dcterms="http://purl.org/dc/terms/"
  xmlns:dcmitype="http://purl.org/dc/dcmitype/"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>MOBI 프로젝트 보고서</dc:title>
  <dc:creator>Codex</dc:creator>
  <cp:lastModifiedBy>Codex</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">2026-06-17T00:00:00Z</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">2026-06-17T00:00:00Z</dcterms:modified>
</cp:coreProperties>
"""

APP_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"
  xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>Codex</Application>
</Properties>
"""


def build_body() -> str:
    parts: list[str] = []
    parts.append(paragraph("MOBI 라즈베리파이 기반 탁상형 AI 반려로봇 프로젝트 보고서", "Title"))
    parts.append(paragraph("작성일: 2026년 6월 17일"))
    parts.append(paragraph("저장소 경로: /home/team6/IoTSystem_MOBI"))
    parts.append(paragraph("현재 브랜치: mobi-live-audio-interactions"))

    parts.append(heading("1. 프로젝트 개요"))
    parts.append(paragraph(
        "MOBI는 라즈베리파이 기반의 탁상형 AI 반려로봇으로, 카메라, 터치 센서, 자이로 센서, 서보모터, 디스플레이, 음성 대화 기능을 결합해 사용자와 상호작용하는 것을 목표로 한다."
    ))
    parts.append(paragraph(
        "현재 구현은 Pi Camera 3와 Picamera2, MediaPipe 기반 얼굴과 손 인식, pygame 표정 화면, MPU6050 흔들림 감지, TTP224 터치 입력, SG-90 꼬리 서보, Gemini Live API 음성 대화를 중심으로 구성되어 있다."
    ))

    parts.append(heading("2. 개발 환경"))
    parts.append(bullets([
        "운영체제: Raspberry Pi OS Bookworm 환경을 기준으로 테스트",
        "Python: 3.11 가상환경 사용, Picamera2 접근을 위해 시스템 사이트 패키지 연동 필요",
        "카메라: Pi Camera 3, Picamera2",
        "영상 인식: MediaPipe Face Detection 및 MediaPipe Hands",
        "화면: pygame 기반 800 x 480 표정 디스플레이",
        "음성: USB 마이크, 블루투스 또는 USB 스피커, Gemini Live API",
        "주요 실행 명령: python run_mobi.py --live --log-level DEBUG",
    ]))

    parts.append(heading("3. 하드웨어 구성"))
    parts.append(bullets([
        "Pi Camera 3: 얼굴 추적, 손바닥, 가위바위보, 손가락 총 모양 인식",
        "MPU6050: 몸체 흔들림 감지 후 DIZZY 표정 및 효과음 재생",
        "TTP224 터치센서: OUT3은 머리 터치, OUT4는 등 또는 이마 터치로 사용",
        "SG-90 서보모터: GPIO18, 중심각 90도, 평상시 좌우 45도 흔들림",
        "디스플레이: pygame 창 또는 전체 화면으로 MOBI 얼굴 표시",
        "마이크와 스피커: 자동 장치 검색 후 Live API 입력 및 로컬 음성 파일 재생",
    ]))

    parts.append(heading("4. 소프트웨어 구조"))
    parts.append(bullets([
        "run_mobi.py: 프로그램 시작점",
        "mobi/main.py: 전체 상태 머신, 센서 입력, Live 이벤트, 상호작용 실행",
        "mobi/config.py: 핀, 모델명, 오디오 파일 경로, 프롬프트, 동작 시간 설정",
        "mobi/camera/camera_face_tracker.py: Picamera2와 MediaPipe 기반 얼굴 및 손 제스처 인식",
        "mobi/display/mobi_face.py: 표정 렌더링과 오버레이 표시",
        "mobi/core/behavior_manager.py: 표정 상태와 임시 반응 관리",
        "mobi/core/rps_game.py: 가위바위보 게임 상태와 승패 판정",
        "mobi/audio_live.py: Gemini Live 연결, 마이크 입력, 스피커 출력, 로컬 파일 재생",
        "mobi/sensors/touch_reader.py: TTP224 터치센서 GPIO 입력 처리",
        "mobi/sensors/mpu6050_reader.py: MPU6050 흔들림 감지",
        "mobi/actuators/tail_servo.py: 꼬리 서보 중심 복귀, 흔들림, 죽은척 처짐 제어",
    ]))

    parts.append(heading("5. 주요 표정 상태"))
    parts.append(bullets([
        "SLEEPY: 초기 대기 및 수면 상태",
        "IDLE: 깨어 있으나 얼굴을 보지 못하는 기본 상태",
        "LOOK: 얼굴을 인식해 눈동자가 사용자를 따라가는 상태",
        "HAPPY: 머리 또는 등 터치, 가위바위보 승리 등 긍정 반응",
        "SAD: 가위바위보 패배 반응",
        "DIZZY: 몸체 흔들림 감지 반응",
        "FEAR: 손가락 총 모양이 카메라에 감지되었을 때 공포 반응",
        "DEAD: 총 모양 이후 빵 또는 탕 음성이 인식되었을 때 죽은척 반응",
        "SPEAKING: Gemini Live 또는 로컬 오디오 출력 중 말하는 상태",
        "SURPRISED, LISTENING, THINKING, ANNOYED, HURT, ERROR: 확장용 또는 보조 반응",
    ]))

    parts.append(heading("6. 동작 흐름"))
    parts.append(numbered([
        "프로그램 시작 시 MOBI는 SLEEPY 표정이며 꼬리는 중심각 90도에서 정지한다.",
        "카메라에 손바닥을 2~3회 흔들거나, OUT4 터치센서를 2초 이상 누르거나, 스페이스바를 누르면 깨어난다.",
        "깨어나면 Gemini Live API 연결을 시작하고 로컬 음성 파일 wake_intro.wav로 '오랜만이야 주인'을 재생한다.",
        "얼굴이 감지되면 LOOK 상태로 눈동자가 얼굴 방향을 바라보고, 얼굴이 없어도 자동 수면으로 들어가지는 않는다.",
        "Live 입력과 로컬 상호작용이 10초 이상 없으면 Live 연결을 종료하고 SLEEPY 상태로 돌아간다.",
        "깨어 있는 동안 꼬리는 중심각 90도 기준 좌우 45도로 계속 흔들린다.",
        "스페이스바는 깨어 있을 때 수면, 수면 중일 때 기상으로만 동작하도록 토글된다.",
    ]))

    parts.append(heading("7. 음성 대화 및 프롬프트"))
    parts.append(paragraph(
        "Gemini Live API는 기본 모델 gemini-3.1-flash-live-preview와 Puck 음성을 사용하도록 설정되어 있다. 시스템 프롬프트는 MOBI가 사용자를 반드시 '주인'이라고 부르고, 짧고 귀여운 반말로 답하며, TTS에 어색한 괄호와 영어 병기를 피하도록 구성되어 있다."
    ))
    parts.append(bullets([
        "Live 입력 중 MOBI가 말하는 동안에는 마이크 입력을 보내지 않는다.",
        "로컬 오디오 파일을 재생하는 동안에도 마이크가 음소거되어 자기 목소리 피드백을 줄인다.",
        "로컬 오디오 재생 시간은 무음 수면 시간 계산에서 활동 시간으로 처리된다.",
        "재밌는 이야기를 요청하면 라면의 복수와 시험 보는 치킨 중 하나를 고르게 하는 프롬프트가 포함되어 있다.",
        "노래 요청 시 세 가지 자기소개 노래 선택지를 안내하고, 선택된 로컬 MP3 파일을 재생한다.",
    ]))

    parts.append(heading("8. 카메라 상호작용"))
    parts.append(bullets([
        "손바닥 PAPER: 수면 상태에서 2.5초 안에 3회 감지되면 MOBI를 깨운다.",
        "ROCK, PAPER, SCISSORS: 가위바위보 게임 중 사용자 손동작으로 샘플링된다.",
        "GUN: 검지와 엄지를 편 손가락 총 모양으로 분류되며, 가위바위보 중에는 SCISSORS로 취급되어 충돌을 줄인다.",
        "총 맞기: GUN 감지 후 약 5초 안에 '빵' 또는 '탕' 계열 음성이 들어오면 DEAD 표정, 효과음, 꼬리 처짐이 실행된다.",
        "가위바위보 중에는 얼굴보다 손 인식을 우선하여 게임 판정 안정성을 높인다.",
    ]))

    parts.append(heading("9. 가위바위보 기능"))
    parts.append(paragraph(
        "사용자가 Live 음성 입력으로 '가위바위보'라고 말하면 LLM 응답을 억제하고 로컬 게임 코드가 실행된다. 시작 후 MOBI는 rps_countdown.wav 파일로 '가위, 바위, 보'를 말하고, 화면에는 3, 2, 1 오버레이가 표시된다."
    ))
    parts.append(bullets([
        "사용자 손동작은 3초 동안 샘플링되며, 유효 샘플이 6개 이상이고 가장 많은 제스처 비율이 65퍼센트 이상일 때 판정한다.",
        "MOBI 선택은 ROCK, PAPER, SCISSORS 중 랜덤으로 결정된다.",
        "승리 시 HAPPY 표정과 rps_win.wav, 패배 시 SAD 표정과 rps_lose.wav가 재생된다.",
        "무승부 또는 미인식 시 rps_again.wav를 재생하고 다시 시도한다.",
        "화면 결과는 ROCK WIN, PAPER LOSE 같은 영어 오버레이로 표시된다.",
    ]))

    parts.append(heading("10. 터치센서 기능"))
    parts.append(bullets([
        "OUT3, GPIO22: 머리 터치로 사용하며 HAPPY 표정을 표시한다.",
        "OUT4, GPIO23: 등 또는 이마 터치로 사용하며 HAPPY 표정을 표시한다.",
        "OUT4는 수면 상태에서 2초 이상 유지하면 기상 트리거로도 사용된다.",
        "귀 터치용 left_ear_pin, right_ear_pin은 현재 기본값 None으로 비활성화되어 있다.",
        "TTP224 특성상 구리선 확장 시 감도가 과해질 수 있어 배선 길이, 접지, 커패시터 보정, 센서 위치 조정이 필요하다.",
    ]))

    parts.append(heading("11. 흔들림 및 꼬리 반응"))
    parts.append(bullets([
        "MPU6050의 가속도 크기가 1.65g 이상이면 흔들림으로 판단한다.",
        "흔들림 감지 시 DIZZY 표정이 약 2초 유지되고 dizzy_uaa.wav가 재생된다.",
        "MPU6050 I2C 통신 오류가 발생해도 프로그램이 종료되지 않고 해당 프레임의 흔들림만 무시한다.",
        "깨어 있는 평상시 꼬리는 90도를 중심으로 좌우 45도 흔들린다.",
        "DEAD 상태에서는 꼬리를 dead_angle인 30도로 내려 죽은척 동작을 표현한다.",
        "종료 시 close 동작에서 꼬리는 90도로 복귀한 뒤 detach된다.",
    ]))

    parts.append(heading("12. 로컬 오디오 파일"))
    parts.append(bullets([
        "assets/audio/wake_intro.wav: 기상 인사",
        "assets/audio/rps_countdown.wav: 가위바위보 카운트 음성",
        "assets/audio/rps_win.wav: 가위바위보 승리 음성",
        "assets/audio/rps_again.wav: 무승부 또는 미인식 재시도 음성",
        "assets/audio/rps_lose.wav: 가위바위보 패배 음성",
        "assets/audio/dizzy_uaa.wav: 흔들림과 총 맞기 효과음",
        "assets/audio/songs/*.mp3: 세 가지 자기소개 노래 파일",
    ]))

    parts.append(heading("13. 테스트 방법"))
    parts.append(numbered([
        "마이크 확인: arecord -l 로 캡처 장치를 확인하고, arecord -D plughw:2,0 -f S16_LE -r 16000 -c 1 -d 2 /tmp/mobi_mic_check.wav 로 녹음한다.",
        "스피커 확인: wpctl status 또는 pactl list sinks short 로 블루투스 또는 USB 스피커를 확인하고, pw-play --target 장치번호 파일명으로 재생한다.",
        "표정 단독 테스트: python run_mobi.py --mock --log-level DEBUG 로 실행 후 숫자키 1~0과 f 키를 눌러 표정을 확인한다.",
        "전체 실행: python run_mobi.py --live --log-level DEBUG 로 실행한다.",
        "기상 테스트: 수면 상태에서 스페이스바, 손바닥 흔들기, OUT4 2초 터치를 각각 확인한다.",
        "터치 테스트: OUT3 또는 OUT4를 터치했을 때 HAPPY 표정으로 바뀌는지 확인한다.",
        "흔들림 테스트: 본체를 흔들어 DIZZY 표정과 으아아 효과음이 나오는지 확인한다.",
        "가위바위보 테스트: 깨어 있는 상태에서 '가위바위보'라고 말한 뒤 손동작을 유지한다.",
        "총 맞기 테스트: 카메라에 손가락 총 모양을 보여 FEAR 표정을 만든 뒤 5초 안에 '빵' 또는 '탕'이라고 말한다.",
        "노래 테스트: '노래 틀어줘'라고 말한 뒤 일 번, 이 번, 삼 번 중 하나를 말하고, s 키로 중지되는지 확인한다.",
    ]))

    parts.append(heading("14. 현재 확인된 이슈와 주의점"))
    parts.append(bullets([
        "README 일부 내용은 초기 MVP 설명이 남아 있어 현재 구현 상태와 차이가 있다.",
        "GitHub 원격 push는 HTTPS 인증 문제로 로컬 브랜치까지만 준비된 상태다.",
        "Gemini Live API는 네트워크와 모델 응답 지연에 영향을 받으며, 로컬 오디오를 함께 쓰는 방식으로 일부 반응 속도를 개선했다.",
        "손가락 총 모양은 손의 방향, 카메라 각도, 엄지와 검지 사이 각도에 민감해 추가 튜닝 여지가 있다.",
        "TTP224에 구리선을 길게 연결하면 터치가 상시 감지될 수 있어 하드웨어 감도 조정이 필요하다.",
        "MP3 재생은 PipeWire의 pw-play가 해당 코덱을 처리할 수 있어야 한다.",
    ]))

    parts.append(heading("15. 향후 개선 방향"))
    parts.append(bullets([
        "wake word 전용 경량 인식 로직을 추가해 Live API 호출 시간을 더 줄인다.",
        "손가락 총 모양 인식 조건을 테스트 데이터 기반으로 보정한다.",
        "터치 센서 감도 안정화를 위해 전극 구조, 커패시터, 접지 구성을 정리한다.",
        "README를 현재 기능 기준으로 갱신한다.",
        "GitHub 인증을 해결한 뒤 현재 브랜치를 원격 저장소에 push한다.",
        "실제 전시 환경에서 마이크와 스피커 자동 선택, 소음 환경, 배터리 또는 전원 안정성을 반복 검증한다.",
    ]))

    parts.append(heading("16. 결론"))
    parts.append(paragraph(
        "현재 MOBI는 단순 표정 디스플레이를 넘어 카메라, 터치, 흔들림, 꼬리, 음성 대화, 로컬 사운드가 연결된 반려로봇 형태로 발전했다. 특히 수면과 기상, 얼굴 추적, 가위바위보, 총 맞기, 노래 선택, 이야기 응답 같은 사용자 상호작용이 하나의 실행 루프 안에 통합되어 있다."
    ))
    parts.append(paragraph(
        "남은 과제는 하드웨어 감도와 음성 반응 속도 안정화, 원격 저장소 반영, 현장 테스트 반복이다. 그러나 현재 구조는 기능 확장과 시연을 위한 기반을 충분히 갖춘 상태다."
    ))
    return "\n".join(parts)


def main() -> None:
    body = build_body()
    with ZipFile(REPORT_PATH, "w", ZIP_DEFLATED) as docx:
        docx.writestr("[Content_Types].xml", CONTENT_TYPES)
        docx.writestr("_rels/.rels", ROOT_RELS)
        docx.writestr("word/_rels/document.xml.rels", DOC_RELS)
        docx.writestr("word/document.xml", document_xml(body))
        docx.writestr("word/styles.xml", styles_xml())
        docx.writestr("docProps/core.xml", CORE_XML)
        docx.writestr("docProps/app.xml", APP_XML)
    print(REPORT_PATH.resolve())


if __name__ == "__main__":
    main()
