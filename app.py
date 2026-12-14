import json
import os
import csv
import io
from datetime import datetime
import streamlit as st
from openai import OpenAI

# ---------------------------------------------------------
# 0. 기본 설정 및 데이터 저장/불러오기 함수
# ---------------------------------------------------------
st.set_page_config(
    page_title="AI 칭찬 뱃지 & 글쓰기 분석기",
    page_icon="🏅",
    layout="centered"
)

DATA_FILE = "student_records.json"


def get_secret(key: str, default: str = "") -> str:
    """secrets.toml이 없어도 오류 없이 기본값을 반환하는 안전 함수"""
    try:
        return st.secrets.get(key, default)
    except Exception:
        return default


def load_records() -> list:
    """저장된 학생 글 목록 불러오기"""
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return st.session_state.get("records_backup", [])
    return st.session_state.get("records_backup", [])


def save_records(records: list) -> None:
    """학생 글 목록을 JSON 파일과 세션에 저장"""
    st.session_state["records_backup"] = records
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def records_to_csv_bytes(records: list) -> bytes:
    """엑셀에서 한글이 깨지지 않도록 UTF-8-SIG CSV로 변환"""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "제출일시", "학생이름", "글종류", "칭호",
        "상상력", "표현력", "진심도", "학생글", "AI칭찬", "글쓰기꿀팁"
    ])
    for r in records:
        writer.writerow([
            r.get("timestamp", ""),
            r.get("student_name", ""),
            r.get("writing_type", ""),
            r.get("badge_title", ""),
            r.get("imagination", ""),
            r.get("expression", ""),
            r.get("sincerity", ""),
            r.get("content", ""),
            r.get("praise", ""),
            r.get("tip", ""),
        ])
    return output.getvalue().encode("utf-8-sig")


def show_slow_balloons() -> None:
    """기존 st.balloons()보다 천천히 부드럽게 올라가는 풍선 애니메이션"""
    st.markdown(
        """
        <style>
        @keyframes floatSlowUp {
            0% {
                transform: translateY(110vh) translateX(0px) rotate(0deg);
                opacity: 0.95;
            }
            50% {
                transform: translateY(50vh) translateX(18px) rotate(6deg);
                opacity: 0.95;
            }
            100% {
                transform: translateY(-25vh) translateX(-14px) rotate(-6deg);
                opacity: 0;
            }
        }
        .slow-balloon-container {
            position: fixed;
            inset: 0;
            pointer-events: none;
            z-index: 9999;
            overflow: hidden;
        }
        .slow-balloon {
            position: absolute;
            bottom: -10vh;
            font-size: 2.6rem;
            animation-name: floatSlowUp;
            animation-timing-function: ease-in-out;
            animation-fill-mode: forwards;
        }
        </style>
        <div class="slow-balloon-container">
            <div class="slow-balloon" style="left: 8%; animation-duration: 7.5s; animation-delay: 0.0s;">🎈</div>
            <div class="slow-balloon" style="left: 18%; animation-duration: 8.8s; animation-delay: 0.4s;">🎉</div>
            <div class="slow-balloon" style="left: 30%; animation-duration: 7.2s; animation-delay: 0.2s;">🎈</div>
            <div class="slow-balloon" style="left: 43%; animation-duration: 9.2s; animation-delay: 0.6s;">🏅</div>
            <div class="slow-balloon" style="left: 55%; animation-duration: 8.0s; animation-delay: 0.1s;">🎈</div>
            <div class="slow-balloon" style="left: 68%; animation-duration: 8.6s; animation-delay: 0.5s;">⭐</div>
            <div class="slow-balloon" style="left: 80%; animation-duration: 7.8s; animation-delay: 0.3s;">🎈</div>
            <div class="slow-balloon" style="left: 90%; animation-duration: 9.4s; animation-delay: 0.7s;">🎊</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------
# 1. 커스텀 스타일 (배너 및 카드 디자인)
# ---------------------------------------------------------
st.markdown(
    """
    <style>
    .hero-banner {
        background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 55%, #EC4899 100%);
        padding: 26px 28px;
        border-radius: 18px;
        color: white;
        margin-bottom: 18px;
        box-shadow: 0 8px 20px rgba(79, 70, 229, 0.22);
    }
    .hero-banner h1 {
        margin: 0 0 8px 0;
        font-size: 1.9rem;
        color: white;
    }
    .hero-banner p {
        margin: 0;
        font-size: 1.02rem;
        opacity: 0.95;
    }
    .step-card {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 14px 12px;
        text-align: center;
        height: 100%;
    }
    .step-title {
        font-weight: 700;
        font-size: 0.95rem;
        color: #1E293B;
        margin-bottom: 4px;
    }
    .step-desc {
        font-size: 0.84rem;
        color: #475569;
        margin: 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# 2. 사이드바: API 키 설정 및 앱 소개
# ---------------------------------------------------------
with st.sidebar:
    st.header("🔑 API 설정")
    default_key = get_secret("OPENAI_API_KEY", "")
    api_key = st.text_input(
        "OpenAI API 키를 입력하세요",
        value=default_key,
        type="password",
        placeholder="sk-..."
    )
    st.caption("입력한 키는 글 분석에만 사용되며 외부에 저장되지 않습니다.")

    st.divider()
    st.markdown("### 📘 앱 소개")
    st.write(
        "다양한 글쓰기 활동에서 학생들에게 맞춤형 칭찬 뱃지와 "
        "성장 피드백을 제공하는 AI 선생님 앱입니다."
    )

# ---------------------------------------------------------
# 3. 상단 히어로 배너
# ---------------------------------------------------------
st.markdown(
    """
    <div class="hero-banner">
        <h1>🏅 우리 반 AI 칭찬 뱃지 분석기</h1>
        <p>작품 감상문이나 일기를 적어주면 AI 선생님이 <b>글쓰기 능력치</b>와 <b>오늘의 칭찬 뱃지</b>를 선물해 줘요!</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# 4. 탭 구성: [학생 글쓰기] / [교사 관리 모드]
# ---------------------------------------------------------
tab_student, tab_teacher = st.tabs(["✏️ 학생 글쓰기", "🔐 교사 관리 모드"])

# =========================================================
# TAB 1: 학생 글쓰기 화면
# =========================================================
with tab_student:
    # 3단계 사용 안내 카드
    s1, s2, s3 = st.columns(3)
    with s1:
        st.markdown(
            '<div class="step-card"><div class="step-title">1️⃣ 글 작성하기</div>'
            '<p class="step-desc">이름과 글 종류를 고르고<br>내 생각을 자유롭게 적어요.</p></div>',
            unsafe_allow_html=True,
        )
    with s2:
        st.markdown(
            '<div class="step-card"><div class="step-title">2️⃣ AI 선생님 분석</div>'
            '<p class="step-desc">상상력·표현력·진심도를<br>꼼꼼하게 읽어줘요.</p></div>',
            unsafe_allow_html=True,
        )
    with s3:
        st.markdown(
            '<div class="step-card"><div class="step-title">3️⃣ 뱃지 & 고쳐쓰기</div>'
            '<p class="step-desc">칭찬 뱃지를 받고 꿀팁으로<br>글을 더 멋지게 다듬어요.</p></div>',
            unsafe_allow_html=True,
        )

    st.write("")

    # 세션 상태 초기화
    if "student_text" not in st.session_state:
        st.session_state.student_text = ""
    if "selected_type" not in st.session_state:
        st.session_state.selected_type = "작품 감상문 (국어 6단원)"

    # 학생 이름 & 글 종류 선택
    col_name, col_type = st.columns([1, 1.5])
    with col_name:
        student_name = st.text_input("👤 이름(또는 별명)", placeholder="예: 5학년 2반 김민준")
    with col_type:
        writing_options = [
            "작품 감상문 (국어 6단원)",
            "오늘의 일기",
            "독후감",
            "체험학습 소감문",
        ]
        writing_type = st.selectbox(
            "📝 어떤 글인가요?",
            writing_options,
            index=writing_options.index(st.session_state.selected_type),
        )
        st.session_state.selected_type = writing_type

    # 교수님/학생 테스트용 예시 글 버튼 3종
    st.caption("👇 테스트해 보고 싶다면 아래 예시 글 버튼을 눌러보세요!")
    ex1, ex2, ex3 = st.columns(3)
    with ex1:
        if st.button("📖 작품 감상문 예시", use_container_width=True):
            st.session_state.selected_type = "작품 감상문 (국어 6단원)"
            st.session_state.student_text = (
                "이야기 속 주인공이 처음에는 친구에게 솔직하게 말하지 못해 혼자 고민하는 모습이 "
                "내 모습과 닮아서 공감이 많이 되었다. 특히 비 오는 날 우산을 함께 쓰며 먼저 사과하는 "
                "장면이 가장 인상 깊었다. 나도 친구와 오해가 생겼을 때 피하기만 하지 말고 "
                "용기를 내어 내 마음을 먼저 전해야겠다고 다짐했다."
            )
            st.rerun()
    with ex2:
        if st.button("📓 학급 일기 예시", use_container_width=True):
            st.session_state.selected_type = "오늘의 일기"
            st.session_state.student_text = (
                "오늘 점심시간에 친구들과 피구를 했다. 내가 마지막까지 남아서 공을 피했는데 "
                "심장이 쿵쾅거려서 터질 것 같았다. 아쉽게 마지막 공에 맞아서 졌지만, "
                "친구들이 끝까지 잘 버텼다고 박수를 쳐줘서 기분이 정말 좋았다. "
                "다음에는 공을 받는 연습도 해서 꼭 이겨보고 싶다."
            )
            st.rerun()
    with ex3:
        if st.button("📚 독후감 예시", use_container_width=True):
            st.session_state.selected_type = "독후감"
            st.session_state.student_text = (
                "어린 만세꾼을 읽고 나와 비슷한 나이의 아이들이 나라를 지키기 위해 "
                "얼마나 큰 용기를 냈는지 알게 되었다. 무서웠을 텐데도 태극기를 꼭 쥐고 "
                "거리에 나섰다는 부분에서 가슴이 뭉클했다. 지금 우리가 편하게 학교에 다닐 수 "
                "있는 것에 감사한 마음이 들었다."
            )
            st.rerun()

    # 글 입력창
    user_text = st.text_area(
        "✍️ 여기에 글을 적어보세요:",
        value=st.session_state.student_text,
        height=190,
        placeholder="작품을 읽고 인상 깊었던 장면과 나의 경험, 느낀 점을 자유롭게 적어보세요.",
    )
    st.session_state.student_text = user_text

    # 분석 실행 버튼
    if st.button("✨ 칭찬 뱃지 받기!", type="primary", use_container_width=True):
        if not api_key:
            st.warning("👈 왼쪽 사이드바에 OpenAI API 키를 먼저 입력해 주세요.")
            st.stop()
        if len(user_text.strip()) < 10:
            st.warning("글이 조금 짧아요! 10글자 이상 적어주면 더 정확하게 칭찬해 줄 수 있어요.")
            st.stop()

        try:
            client = OpenAI(api_key=api_key)

            system_prompt = """
            너는 따뜻하고 다정한 초등학교 5학년 담임 선생님이야.
            학생이 작성한 글을 읽고, 반드시 아래의 JSON 형식으로만 응답해 줘.
            점수는 초등학생의 자신감을 높여주기 위해 75~100 사이의 정수로 부여해 줘.
            특히 '작품 감상문'인 경우 인물·사건에 대한 공감, 자신의 경험과의 연결을 칭찬해 줘.

            {
                "badge_emoji": "글 내용에 어울리는 이모지 1개 (예: 🌟, 🔥, 🎨, 💛, 📖)",
                "badge_title": "학생에게 줄 멋진 칭호 (예: 마음을 읽는 섬세한 독자, 생생한 감정 표현가)",
                "imagination": 88,
                "expression": 90,
                "sincerity": 95,
                "praise": "글에서 좋았던 구체적인 문장이나 마음을 콕 집어 칭찬하는 따뜻한 말 (3~4문장)",
                "tip": "고쳐쓰기나 다음 글쓰기에서 시도해 보면 좋을 아주 가벼운 팁 1가지 (1~2문장)"
            }
            """

            with st.spinner("AI 선생님이 글을 꼼꼼히 읽고 칭찬 뱃지를 만들고 있어요... 🏅"):
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": f"[글의 종류: {writing_type}]\n{user_text}"},
                    ],
                    temperature=0.7,
                )

            result = json.loads(response.choices[0].message.content)

            def clamp_score(val):
                try:
                    return max(0, min(100, int(val)))
                except (ValueError, TypeError):
                    return 85

            imagination = clamp_score(result.get("imagination", 85))
            expression = clamp_score(result.get("expression", 85))
            sincerity = clamp_score(result.get("sincerity", 90))
            badge_emoji = result.get("badge_emoji", "🏅")
            badge_title = result.get("badge_title", "멋진 꼬마 작가")
            praise = result.get("praise", "정성껏 글을 써주어서 정말 멋져요!")
            tip = result.get("tip", "다음에는 그때 느낀 마음을 비유로 표현해 보면 더 생생해질 거예요!")

            # 학생 글 기록 자동 저장 (교사 관리 모드용)
            display_name = student_name.strip() if student_name.strip() else "익명 학생"
            records = load_records()
            new_record = {
                "id": datetime.now().strftime("%Y%m%d%H%M%S%f"),
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "student_name": display_name,
                "writing_type": writing_type,
                "content": user_text.strip(),
                "badge_emoji": badge_emoji,
                "badge_title": badge_title,
                "imagination": imagination,
                "expression": expression,
                "sincerity": sincerity,
                "praise": praise,
                "tip": tip,
            }
            records.insert(0, new_record)
            save_records(records)

            # 천천히 올라가는 풍선 효과
            show_slow_balloons()

            # 결과 카드 출력
            with st.container(border=True):
                st.subheader(f"{badge_emoji} {display_name} 학생의 오늘의 칭호: {badge_title}")
                st.divider()

                c1, c2, c3 = st.columns(3)
                with c1:
                    st.metric("💡 상상력", f"{imagination}점")
                    st.progress(imagination / 100)
                with c2:
                    st.metric("✍️ 표현력", f"{expression}점")
                    st.progress(expression / 100)
                with c3:
                    st.metric("💛 진심도", f"{sincerity}점")
                    st.progress(sincerity / 100)

                st.divider()
                st.markdown("#### 💌 선생님의 칭찬 한마디")
                st.success(praise)

                st.markdown("#### 🌱 고쳐쓰기 & 다음 글쓰기 꿀팁")
                st.info(tip)

                st.caption("✅ 작성한 글과 뱃지 기록이 선생님 관리함에 안전하게 저장되었습니다.")

        except Exception as e:
            st.error("분석 중 문제가 발생했어요. API 키가 올바른지 확인한 뒤 다시 시도해 주세요.")
            st.caption(f"(참고용 오류 내용: {e})")

# =========================================================
# TAB 2: 교사 관리 모드 (비밀번호 보호)
# =========================================================
with tab_teacher:
    # 교사용 비밀번호 설정 (Streamlit Secrets의 TEACHER_PASSWORD 우선, 없으면 기본값 teacher1234)
    TEACHER_PASSWORD = get_secret("TEACHER_PASSWORD", "teacher1234")

    if "teacher_logged_in" not in st.session_state:
        st.session_state.teacher_logged_in = False

    if not st.session_state.teacher_logged_in:
        st.subheader("🔐 교사 전용 관리 모드")
        st.write("학생들이 제출한 글과 AI 피드백 기록을 확인하고 엑셀(CSV)로 내려받을 수 있습니다.")

        with st.form("teacher_login_form"):
            pw_input = st.text_input("교사용 비밀번호를 입력하세요", type="password", placeholder="비밀번호를 입력하세요")
            submitted = st.form_submit_button("로그인", type="primary")
            if submitted:
                if pw_input == TEACHER_PASSWORD:
                    st.session_state.teacher_logged_in = True
                    st.rerun()
                else:
                    st.error("비밀번호가 올바르지 않습니다. 다시 확인해 주세요.")
    else:
        head_col1, head_col2 = st.columns([3, 1])
        with head_col1:
            st.subheader("📋 학생 글 관리 대시보드")
        with head_col2:
            if st.button("🔓 로그아웃", use_container_width=True):
                st.session_state.teacher_logged_in = False
                st.rerun()

        records = load_records()

        if not records:
            st.info("아직 제출된 학생 글이 없습니다. '학생 글쓰기' 탭에서 글을 작성해 분석하면 이곳에 자동으로 쌓입니다.")
        else:
            # 학급 전체 요약 지표
            avg_img = round(sum(r["imagination"] for r in records) / len(records), 1)
            avg_exp = round(sum(r["expression"] for r in records) / len(records), 1)
            avg_sin = round(sum(r["sincerity"] for r in records) / len(records), 1)

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("📝 총 제출 편수", f"{len(records)}편")
            m2.metric("💡 평균 상상력", f"{avg_img}점")
            m3.metric("✍️ 평균 표현력", f"{avg_exp}점")
            m4.metric("💛 평균 진심도", f"{avg_sin}점")

            st.divider()

            # 필터 및 다운로드 영역
            f_col1, f_col2, f_col3 = st.columns([1.2, 1.2, 1])
            with f_col1:
                all_types = ["전체"] + sorted(list({r.get("writing_type", "기타") for r in records}))
                filter_type = st.selectbox("글 종류 필터", all_types)
            with f_col2:
                search_name = st.text_input("학생 이름 검색", placeholder="이름 입력...")
            with f_col3:
                st.write("")
                st.write("")
                csv_bytes = records_to_csv_bytes(records)
                st.download_button(
                    label="📥 엑셀(CSV) 저장",
                    data=csv_bytes,
                    file_name=f"학생글_관리기록_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

            # 필터 적용
            filtered = [
                r for r in records
                if (filter_type == "전체" or r.get("writing_type") == filter_type)
                and (search_name.strip() == "" or search_name.strip() in r.get("student_name", ""))
            ]

            st.caption(f"검색 결과: 총 {len(filtered)}건")

            # 개별 학생 글 카드 목록 (열어보기 & 개별 삭제)
            for r in filtered:
                title_label = (
                    f"{r.get('badge_emoji', '🏅')} [{r.get('writing_type', '')}] "
                    f"{r.get('student_name', '익명')} — {r.get('badge_title', '')} "
                    f"({r.get('timestamp', '')})"
                )
                with st.expander(title_label):
                    st.markdown("**📄 학생 작성 글**")
                    st.write(r.get("content", ""))

                    sc1, sc2, sc3 = st.columns(3)
                    sc1.caption(f"💡 상상력: **{r.get('imagination', 0)}점**")
                    sc2.caption(f"✍️ 표현력: **{r.get('expression', 0)}점**")
                    sc3.caption(f"💛 진심도: **{r.get('sincerity', 0)}점**")

                    st.markdown("**💌 AI 칭찬 한마디**")
                    st.success(r.get("praise", ""))
                    st.markdown("**🌱 글쓰기 꿀팁**")
                    st.info(r.get("tip", ""))

                    if st.button("🗑️ 이 기록 삭제", key=f"del_{r['id']}"):
                        updated = [item for item in records if item.get("id") != r.get("id")]
                        save_records(updated)
                        st.rerun()

            st.divider()
            # 전체 초기화 안전장치
            with st.expander("⚠️ 전체 기록 초기화"):
                confirm_clear = st.checkbox("모든 학생의 제출 기록을 삭제하는 것에 동의합니다.")
                if st.button("전체 삭제 실행", type="secondary", disabled=not confirm_clear):
                    save_records([])
                    st.success("모든 기록이 초기화되었습니다.")
                    st.rerun()
