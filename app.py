import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="경제활동 데이터 조회", layout="wide")

st.title('지역별/연도별 경제활동 데이터 조회')

# --- 사이드바 스타일링 (어두운 배경, 밝은 폰트) ---
st.markdown(
    """
    <style>
    /* 사이드바 전체 스타일 */
    [data-testid="stSidebar"] {
        background-color: #2c3e50; /* 어두운 군청색 */
    }
    /* 사이드바 내부의 헤더("검색 필터") 스타일 */
    [data-testid="stSidebar"] h2 {
        color: white;
    }
    /* 사이드바 내부의 위젯 라벨("연도 선택", "지역 선택" 등) 스타일 */
    [data-testid="stSidebar"] label {
        color: #f1c40f; /* 밝은 노란색으로 강조 */
    }
    /* 체크박스 텍스트의 폰트 색상을 다른 라벨과 동일하게 설정 */
    [data-testid="stSidebar"] .stCheckbox p {
        color: #f1c40f; /* 밝은 노란색으로 강조 */
    }
    /* 라디오 버튼 옵션의 폰트 색상 */
    [data-testid="stRadio"] p {
        color: white;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- 데이터 로딩 및 전처리 ---
@st.cache_data
def load_data():
    """CSV 파일을 로드하고 기본 전처리를 수행합니다."""
    df = pd.read_csv('경제활동_통합.csv', encoding='utf-8-sig')
    # 컬럼명 변경 ('지표' -> '지역')
    df = df.rename(columns={'지표': '지역'})
    # '계' 값을 '전국'으로 변경
    df['지역'] = df['지역'].replace('계', '전국')

    # 취업률과 실업률 열을 계산하여 추가합니다.
    # 취업률(%) = (취업자 수 / 경제활동인구 수) * 100
    # 실업률(%) = (실업자 수 / 경제활동인구 수) * 100
    df['취업률'] = (df['취업자 (천명)'] / df['경제활동인구 (천명)']) * 100
    df['실업률'] = (df['실업자 (천명)'] / df['경제활동인구 (천명)']) * 100
    df = df.round({'취업률': 2, '실업률': 2})

    # '연도' 열의 값에 '년'을 추가합니다. (예: 2021 -> 2021년)
    df['연도'] = df['연도'].astype(str) + '년'
    return df

# 데이터 로드
df = load_data()

# --- 사이드바 필터 ---
st.sidebar.header("🔍 검색 필터")

# 연도 선택 옵션 (내림차순 정렬)
year_options = sorted(df['연도'].unique(), reverse=True)
selected_years = st.sidebar.multiselect(
    '연도 선택',
    year_options,
    placeholder="연도를 선택하세요 (기본값: 전체)"
)

# '전국' 데이터 보기 체크박스
show_national = st.sidebar.checkbox('전국 데이터만 보기')

# 지역 다중 선택 ('전국' 제외)
region_options = sorted(df[df['지역'] != '전국']['지역'].unique())
selected_regions = st.sidebar.multiselect(
    '지역 선택',
    region_options,
    disabled=show_national,  # '전국' 체크박스 선택 시 비활성화
    placeholder="지역을 선택하세요 (기본값: 전체)"
)

# --- 사이드바 차트 설정 ---
st.sidebar.header("📊 차트 설정")
chart_type = st.sidebar.radio(
    "차트 종류 선택",
    ('막대그래프', '원형그래프'),
    captions = ["지역별 데이터 비교에 적합합니다.", "전체 대비 비중을 파악하는 데 적합합니다."]
)


# --- 데이터 필터링 ---
filtered_df = df.copy()
if selected_years:
    filtered_df = filtered_df[filtered_df['연도'].isin(selected_years)]

# 체크박스 선택 여부에 따라 지역 필터링을 다르게 적용
if show_national:
    filtered_df = filtered_df[filtered_df['지역'] == '전국']
else:
    # selected_regions 리스트에 값이 있으면 해당 지역들만 필터링합니다.
    if selected_regions:
        filtered_df = filtered_df[filtered_df['지역'].isin(selected_regions)]

# --- 결과 표시 ---
st.subheader('데이터 조회 결과')
st.dataframe(filtered_df)

# --- 차트 시각화 ---
st.divider()

# 차트 제목에 사용할 연도 부분 설정
title_year_part = ", ".join(selected_years) if selected_years else "연도별"

# 차트에 사용할 데이터 준비 (필터링된 데이터에서 '전국' 제외)
chart_df = filtered_df[filtered_df['지역'] != '전국'].copy()

# 1. 취업률 그래프 (1행)
st.subheader(f"📊 {title_year_part} 지역별 취업률")

# 차트를 그릴 데이터가 있는지 확인
if not chart_df.empty:
    if chart_type == '원형그래프':
        # Plotly를 사용하여 원형 그래프 생성
        fig_employment = px.pie(
            chart_df,
            names='지역',
            values='취업률',
            facet_col='연도',
            facet_col_wrap=4
        )
        fig_employment.update_traces(textposition='inside', textinfo='percent+label', textfont_size=12)
        st.plotly_chart(fig_employment, use_container_width=True)
    else: # '막대그래프' 선택 시
        # Plotly를 사용하여 그룹 막대 그래프 생성
        fig_employment = px.bar(
            chart_df,
            x='지역',
            y='취업률',
            color='연도',
            barmode='group',
            text_auto='.2f'  # 막대 위에 값 표시 (소수점 2자리)
        )
        # 막대 위에 표시되는 텍스트의 폰트 크기를 키웁니다.
        fig_employment.update_traces(textfont_size=12)
        st.plotly_chart(fig_employment, use_container_width=True)
else:
    st.info("차트를 표시할 데이터가 없습니다. (지역을 선택하거나 '전국 데이터만 보기'를 해제하세요.)")

# 2. 실업률 그래프 (2행)
st.subheader(f"📊 {title_year_part} 지역별 실업률")

if not chart_df.empty:
    if chart_type == '원형그래프':
        # Plotly를 사용하여 원형 그래프 생성
        fig_unemployment = px.pie(
            chart_df,
            names='지역',
            values='실업률',
            facet_col='연도',
            facet_col_wrap=4
        )
        fig_unemployment.update_traces(textposition='inside', textinfo='percent+label', textfont_size=12)
        st.plotly_chart(fig_unemployment, use_container_width=True)
    else: # '막대그래프' 선택 시
        # Plotly를 사용하여 그룹 막대 그래프 생성
        fig_unemployment = px.bar(
            chart_df,
            x='지역',
            y='실업률',
            color='연도',
            barmode='group',
            text_auto='.2f'  # 막대 위에 값 표시 (소수점 2자리)
        )
        # 막대 위에 표시되는 텍스트의 폰트 크기를 키웁니다.
        fig_unemployment.update_traces(textfont_size=12)
        st.plotly_chart(fig_unemployment, use_container_width=True)
else:
    # 첫 번째 차트에서 이미 안내 메시지를 표시했으므로 여기서는 생략
    pass
