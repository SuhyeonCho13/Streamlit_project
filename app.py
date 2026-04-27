import streamlit as st
import pandas as pd
import math
import urllib.parse

# --- 1. 페이지 설정 및 첫 화면 ---
st.set_page_config(page_title="JLPT 단어 학습", layout="wide")

def display_info():
    st.title("Streamlit 중간고사 대체 과제")
    st.header("정보융합학부 2025205145 조수현")
    st.write("JLPT 단어 학습 애플리케이션")
    st.divider()

# --- 2. 캐싱 기능 ---
@st.cache_data
def load_data(file_path):
    df = pd.read_csv(file_path)
    df = df.sort_values(by=['JLPT Level', 'Original']).reset_index(drop=True)
    return df

# --- 3. 로그인 기능 ---
def check_login():
    USER_DB = {
        "Suhyeon": "1234",
        "guest": "0000"
    }

    if "login" not in st.session_state:
        st.session_state.login = False

    if not st.session_state.login:
        st.subheader("로그인")
        with st.form("login_box"):
            user_id = st.text_input("아이디")
            user_pw = st.text_input("비밀번호", type="password")
            if st.form_submit_button("로그인"):
                if user_id in USER_DB and USER_DB[user_id] == user_pw:
                    st.session_state.login = True
                    st.session_state.user_id = user_id
                    if "my_wrong_words" not in st.session_state:
                        st.session_state.my_wrong_words = []
                    st.rerun()
                else:
                    st.error("아이디 또는 비밀번호가 올바르지 않습니다.")
        return False
    return True

def get_dic_link(word):
    encoded_word = urllib.parse.quote(word)
    return f"https://ja.dict.naver.com/#/search?query={encoded_word}"

# --- 메인 메뉴---
def main():
    display_info()
    
    if not check_login():
        return
    
    if "word_ratings" not in st.session_state:
        st.session_state.word_ratings = {}
    if "my_wrong_words" not in st.session_state:
        st.session_state.my_wrong_words = []

    df = load_data('jlpt_vocab_kor.csv')

    if "today_recommend" not in st.session_state:
        st.session_state.today_recommend = df.sample(3).to_dict('records')

    st.subheader(f"{st.session_state.user_id}님을 위한 오늘의 추천 단어!")
    
    cols = st.columns(3)
    for i, word in enumerate(st.session_state.today_recommend):
        with cols[i]:
            st.info(f"**{word['Original']}**\n\n{word['Korean']}")
            dic_url = get_dic_link(word['Original'])
            st.markdown(f"[사전 보기]({dic_url})")
    
    st.divider() 

    menu = st.sidebar.radio("메뉴 선택", ["📖 단어 공부", "🏷️ 난이도별 퀴즈", "📝 오답 복습"])

    # --- [탭 1] 단어 공부 ---
    if menu == "📖 단어 공부":
        st.subheader(f"📑 {st.session_state.user_id}님의 학습 공간")
        col1, col2, col3 = st.columns(3)
        level_filter = col1.selectbox("JLPT 레벨", sorted(df['JLPT Level'].unique()), index=4)
        rating_filter = col2.multiselect("보여줄 난이도 선택", ["🔴", "🟡", "🟢", "미분류"], default=["🔴", "🟡", "🟢", "미분류"])
        page_size = col3.selectbox("단어 수", [10, 50, 100])

        view_df = df[df['JLPT Level'] == level_filter].reset_index(drop=True)
        total_pages = math.ceil(len(view_df) / page_size)
        page = st.number_input(f"페이지 (1-{total_pages})", min_value=1, max_value=total_pages, step=1)
        
        start_idx = (page - 1) * page_size
        display_df = view_df.iloc[start_idx : start_idx + page_size]
        for _, row in display_df.iterrows():
            word_key = row['Original']
            current_rating = st.session_state.word_ratings.get(word_key, "미분류")
            
            if current_rating in rating_filter:
                with st.expander(f"{row['Original']} ({row['Furigana']}) | {current_rating}"):
                    st.write(f"**한국어 뜻:** {row['Korean']}")
                    st.write(f"**영어 뜻:** {row['English']}")
                    dic_url = get_dic_link(row['Original'])
                    b_col1, b_col2, b_col3, b_col4 = st.columns(4)
                    if b_col1.button("🔴 어려움", key=f"red_{word_key}"):
                        st.session_state.word_ratings[word_key] = "🔴"
                        st.rerun()
                    if b_col2.button("🟡 보통", key=f"yellow_{word_key}"):
                        st.session_state.word_ratings[word_key] = "🟡"
                        st.rerun()
                    if b_col3.button("🟢 쉬움", key=f"green_{word_key}"):
                        st.session_state.word_ratings[word_key] = "🟢"
                        st.rerun()
                    st.markdown(f"[🔍 네이버 사전에서 검색하기]({dic_url})")

    elif menu == "🏷️ 난이도별 퀴즈":
        st.subheader("🏷️ 난이도별 퀴즈")

        if "quiz_step" not in st.session_state: 
            st.session_state.quiz_step = "설정" # 설정, 진행, 결과 3단계
        if "answer_submitted" not in st.session_state: 
             st.session_state.answer_submitted = False
        if "quiz_feedback" not in st.session_state: 
            st.session_state.quiz_feedback = ""

        if st.session_state.quiz_step == "설정":
            col_q1, col_q2 = st.columns(2)
            q_level = col_q1.radio("레벨 선택", sorted(df['JLPT Level'].unique()), horizontal=True)
            q_max = col_q2.select_slider("도전 문항 수", options=[5, 10, 15, 20], value=5)
                
            if st.button("🚀 퀴즈 시작!"):
                st.session_state.quiz_step = "진행"
                st.session_state.quiz_score = 0
                st.session_state.quiz_count = 0
                st.session_state.q_max = q_max
                st.session_state.q_level = q_level
                st.session_state.current_q = df[df['JLPT Level'] == q_level].sample(1).iloc[0].to_dict()
                st.session_state.answer_submitted = False
                st.rerun()

        elif st.session_state.quiz_step == "진행":
            st.progress(st.session_state.quiz_count / st.session_state.q_max)
            st.write(f"문제: {st.session_state.quiz_count + 1} / {st.session_state.q_max}")

            q = st.session_state.current_q
            st.title(f"「 {q['Original']} 」")
                
            answer = st.text_input("한국어 뜻 입력:", key=f"q_{st.session_state.quiz_count}", disabled=st.session_state.answer_submitted)
                
            if st.session_state.answer_submitted:
                if st.session_state.is_correct_last:
                    st.success(st.session_state.quiz_feedback)
                else:
                    st.error(st.session_state.quiz_feedback)
                    st.info(f"'{q['Original']}'의 읽는 방법은 '{q['Furigana']}'입니다.")

            if not st.session_state.answer_submitted:
                if st.button("✅ 정답 제출"):
                    clean_ans = answer.replace(" ", "").strip()
                    clean_correct = q['Korean'].replace(" ", "").strip()
                        
                    if clean_ans != "" and clean_ans in clean_correct:
                        st.session_state.is_correct_last = True
                        st.session_state.quiz_feedback = f"정답입니다! 정확한 뜻은 {q['Korean']}입니다."
                        st.session_state.quiz_score += 1
                    else:
                        st.session_state.is_correct_last = False
                        st.session_state.quiz_feedback = f"오답입니다! 정답은 '{q['Korean']}'입니다."
                        if q not in st.session_state.my_wrong_words:
                            st.session_state.my_wrong_words.append(q)
                        
                    st.session_state.answer_submitted = True
                    st.rerun()

            else:
                if st.button("➡️ 다음 문제"):
                    st.session_state.quiz_count += 1
                    if st.session_state.quiz_count >= st.session_state.q_max:
                        st.session_state.quiz_step = "결과" # 결과 단계로 이동
                    else:
                        st.session_state.current_q = df[df['JLPT Level'] == st.session_state.q_level].sample(1).iloc[0].to_dict()
                        st.session_state.answer_submitted = False
                        st.session_state.quiz_feedback = ""
                    st.rerun()

        elif st.session_state.quiz_step == "결과":
            st.balloons()
            st.markdown("---")
            st.subheader("🎊 테스트가 종료되었습니다!")
                
            score = st.session_state.quiz_score
            total = st.session_state.q_max
            percent = int((score / total) * 100)
                
            col_res1, col_res2 = st.columns(2)
            col_res1.info(f"맞힌 개수 \n {score} / {total}")
            col_res2.info(f"정답률\n{percent}%")
                
            if percent == 100:
                st.write("🏆 완벽해요! 혹시 일본인 아닌가요?")
            elif percent >= 70:
                st.write("👍 멋져요! 앞으로도 열심히 해봐요!")
            else:
                st.write("✍️ 조금 더 노력하면 잘할 수 있어요! 화이팅!")
                    
            if st.button("다시 도전하기"):
                st.session_state.quiz_step = "설정" 
                st.rerun()

    # --- [탭 3] 오답 복습 ---
    elif menu == "📝 오답 복습":
        st.header("📝 오답 복습")
        wrongs = st.session_state.my_wrong_words
        
        if not wrongs:
            st.write("아직 틀린 단어가 없습니다. 퀴즈를 풀고 오답노트를 채워보세요!")
        else:
            for i, word in enumerate(wrongs):
                with st.expander(f"❌ {word['Original']} ({word['Furigana']})"):
                    st.write(f"정답: {word['Korean']}")
                    if st.button(f"삭제", key=f"del_{i}"):
                        st.session_state.my_wrong_words.pop(i)
                        st.rerun()
            
            if st.button("전체 초기화"):
                st.session_state.my_wrong_words = []
                st.rerun()

if __name__ == "__main__":
    main()