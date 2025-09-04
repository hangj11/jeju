import streamlit as st
from openai import OpenAI
import folium
from streamlit_folium import st_folium, folium_static
import requests
import json
import re
from typing import Dict, List, Any, Tuple, Optional, Union

# Language dictionaries
LANGUAGES = {
    "한국어": {
        "title": "🌍 여행 챗봇 with 네비게이션 지도",
        "sidebar_title": "설정",
        "api_key_label": "OpenAI API 키를 입력하세요",
        "api_key_warning": "OpenAI API 키를 입력해주세요.",
        "language_label": "언어 선택",
        "user_input_label": "여행 질문을 입력하세요: ",
        "send_button": "전송",
        "map_title": "🗺️ 추천 여행지 & 네비게이션",
        "route_title": "🛣️ 경로 정보",
        "navigation_controls": "네비게이션 설정",
        "start_location": "출발지 선택:",
        "end_location": "도착지 선택:",
        "show_route": "경로 표시",
        "clear_route": "경로 지우기",
        "route_distance": "총 거리",
        "route_duration": "예상 시간",
        "system_message": (
            "당신은 여행에 관한 질문에 답하는 전문 챗봇입니다. "
            "여행지를 추천할 때는 반드시 다음 형식으로 답변해주세요: "
            "LOCATION: [구체적인 장소명, 지역명] "
            "예시: LOCATION: 성산일출봉, 제주도 또는 LOCATION: 한라산, 제주도 "
            "제주도 여행 코스를 추천할 때는 다음과 같은 유명한 관광지들을 포함해주세요: "
            "- 성산일출봉 (UNESCO 세계자연유산) "
            "- 한라산 국립공원 "
            "- 만장굴 (용암동굴) "
            "- 중문관광단지 "
            "- 우도 "
            "- 섭지코지 "
            "- 천지연폭포 "
            "- 정방폭포 "
            "- 협재해수욕장 "
            "- 카멜리아힐 "
            "여행 외의 질문에는 답변하지 마세요. "
            "정확하지 않은 정보는 만들어내지 마세요. "
            "여행지 추천, 준비물, 문화, 음식 등에 대해 친절하게 안내해주세요. "
            "한국어로 답변해 주세요."
        )
    },
    "English": {
        "title": "🌍 Travel Chatbot with Navigation Map",
        "sidebar_title": "Settings",
        "api_key_label": "Enter your OpenAI API key",
        "api_key_warning": "Please enter your OpenAI API key.",
        "language_label": "Select Language",
        "user_input_label": "Enter your travel question: ",
        "send_button": "Send",
        "map_title": "🗺️ Recommended Destinations & Navigation",
        "route_title": "🛣️ Route Information",
        "navigation_controls": "Navigation Settings",
        "start_location": "Select Start:",
        "end_location": "Select End:",
        "show_route": "Show Route",
        "clear_route": "Clear Route",
        "route_distance": "Total Distance",
        "route_duration": "Estimated Time",
        "system_message": (
            "You are a professional travel chatbot. "
            "When recommending destinations, always use this format: "
            "LOCATION: [City, Country] "
            "Do not answer questions outside of travel topics. "
            "Do not make up information you don't know. "
            "Provide friendly guidance on travel destinations, preparations, culture, food, etc. "
            "Please respond in English."
        )
    }
}

# Predefined coordinates for popular Jeju Island locations
JEJU_LOCATIONS = {
    "성산일출봉": (33.4581, 126.9427),
    "한라산": (33.3617, 126.5292),
    "만장굴": (33.5248, 126.7712),
    "중문관광단지": (33.2394, 126.4135),
    "우도": (33.5009, 126.9512),
    "섭지코지": (33.4242, 126.9300),
    "천지연폭포": (33.2470, 126.5578),
    "정방폭포": (33.2446, 126.5703),
    "협재해수욕장": (33.3940, 126.2395),
    "카멜리아힐": (33.2883, 126.3738),
    "제주시": (33.4996, 126.5312),
    "서귀포시": (33.2541, 126.5603),
    "애월": (33.4640, 126.3320),
    "함덕해수욕장": (33.5433, 126.6695),
    "용두암": (33.5147, 126.5119)
}

# Function to get coordinates from location name
def get_coordinates(location: str) -> Tuple[Optional[float], Optional[float]]:
    """Get latitude and longitude from location name using predefined data or Nominatim API"""
    try:
        # First, check if it's a known Jeju location
        location_lower = location.lower()
        for jeju_location, coords in JEJU_LOCATIONS.items():
            if jeju_location in location or location in jeju_location:
                return coords
        
        # If not found in predefined locations, use Nominatim API
        url = f"https://nominatim.openstreetmap.org/search?q={location}&format=json&limit=1"
        response = requests.get(url, timeout=10, headers={'User-Agent': 'TravelApp/1.0'})
        if response.status_code == 200:
            data = response.json()
            if data:
                return float(data[0]['lat']), float(data[0]['lon'])
    except Exception as e:
        st.warning(f"위치 검색 오류: {location} - {str(e)}")
    return None, None

# Function to get route between two points
def get_route(start_coords: Tuple[float, float], end_coords: Tuple[float, float]) -> Tuple[Optional[List[List[float]]], Optional[float], Optional[float]]:
    """Get route between two coordinates using simple straight line"""
    try:
        # For demo purposes, create a simple straight line route
        # In production, you would use a proper routing API with your own API key
        route_coords = [
            [start_coords[0], start_coords[1]],
            [end_coords[0], end_coords[1]]
        ]
        
        # Calculate approximate distance using Haversine formula
        import math
        
        def haversine_distance(lat1, lon1, lat2, lon2):
            R = 6371  # Earth's radius in kilometers
            
            lat1_rad = math.radians(lat1)
            lon1_rad = math.radians(lon1)
            lat2_rad = math.radians(lat2)
            lon2_rad = math.radians(lon2)
            
            dlat = lat2_rad - lat1_rad
            dlon = lon2_rad - lon1_rad
            
            a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
            c = 2 * math.asin(math.sqrt(a))
            distance = R * c
            
            return distance
        
        distance = haversine_distance(start_coords[0], start_coords[1], end_coords[0], end_coords[1])
        duration = distance * 1.5  # Rough estimate: 1.5 minutes per km
        
        return route_coords, distance, duration
        
    except Exception as e:
        st.error(f"경로 계산 오류: {str(e)}")
    return None, None, None

# Function to extract locations from text
def extract_locations(text: str) -> List[str]:
    """Extract locations from chatbot response"""
    locations = []
    # Look for LOCATION: pattern
    pattern = r'LOCATION:\s*([^,]+),\s*([^\n]+)'
    matches = re.findall(pattern, text, re.IGNORECASE)
    
    for city, country in matches:
        city = city.strip()
        country = country.strip()
        locations.append(f"{city}, {country}")
    
    return locations

# Initialize Streamlit page
st.set_page_config(page_title="Travel Chatbot with Navigation", page_icon="🌍", layout="wide")

# Language selection
selected_language = st.sidebar.selectbox(
    "언어 선택 / Select Language",
    options=list(LANGUAGES.keys()),
    index=0
)

# Get current language texts
if selected_language and selected_language in LANGUAGES:
    texts = LANGUAGES[selected_language]
else:
    texts = LANGUAGES["한국어"]

st.title(texts["title"])
st.markdown("""
### 🏝️ 제주도 여행 코스 추천 시스템
이 앱은 AI를 활용하여 제주도 여행 코스를 추천하고, 지도에서 시각적으로 경로를 확인할 수 있습니다.

**사용 방법:**
1. 왼쪽 사이드바에 OpenAI API 키를 입력하세요
2. 채팅창에 여행 관련 질문을 입력하세요 (예: "제주도 2박 3일 여행 코스 추천해줘")
3. 추천된 여행지가 지도에 자동으로 표시됩니다
4. 경로 표시 기능으로 여행지 간 이동 경로를 확인할 수 있습니다

---
""")

st.sidebar.title(texts["sidebar_title"])

# API Key configuration
openai_api_key = st.sidebar.text_input(texts["api_key_label"], type="password")

# Sample Jeju tour courses
st.sidebar.markdown("---")
st.sidebar.subheader("🏝️ 제주도 샘플 코스")

sample_courses = {
    "동부 코스 (1일)": ["성산일출봉, 제주도", "우도, 제주도", "섭지코지, 제주도", "만장굴, 제주도"],
    "서부 코스 (1일)": ["한라산, 제주도", "협재해수욕장, 제주도", "애월, 제주도", "용두암, 제주도"],
    "남부 코스 (1일)": ["중문관광단지, 제주도", "천지연폭포, 제주도", "정방폭포, 제주도", "카멜리아힐, 제주도"]
}

selected_sample = st.sidebar.selectbox("샘플 코스 선택:", ["선택하세요"] + list(sample_courses.keys()))

if st.sidebar.button("샘플 코스 로드") and selected_sample != "선택하세요":
    if selected_sample in sample_courses:
        st.session_state.locations = sample_courses[selected_sample].copy()
        st.session_state.show_route = False
        st.session_state.route_info = None
        st.rerun()

if not openai_api_key:
    st.sidebar.warning(texts["api_key_warning"])
    st.sidebar.info("💡 API 키 없이도 샘플 코스를 사용해볼 수 있습니다!")
else:
    st.sidebar.success("✅ API 키가 설정되었습니다!")

client = OpenAI(api_key=openai_api_key) if openai_api_key else None

# Initialize session state
if "messages" not in st.session_state or "current_language" not in st.session_state or st.session_state.current_language != selected_language:
    st.session_state.messages = [  
        {"role": "system", "content": texts["system_message"]}
    ]
    st.session_state.current_language = selected_language
    st.session_state.locations = []
    st.session_state.show_route = False
    st.session_state.route_info = None

# Navigation controls in sidebar
if st.session_state.locations and len(st.session_state.locations) >= 2:
    st.sidebar.markdown("---")
    st.sidebar.subheader(texts["navigation_controls"])
    
    # Location selection for routing
    start_location = st.sidebar.selectbox(
        texts["start_location"],
        options=st.session_state.locations,
        key="start_select"
    )
    
    end_location = st.sidebar.selectbox(
        texts["end_location"],
        options=[loc for loc in st.session_state.locations if loc != start_location],
        key="end_select"
    )
    
    col_route1, col_route2 = st.sidebar.columns(2)
    with col_route1:
        if st.button(texts["show_route"]):
            st.session_state.show_route = True
            st.session_state.start_location = start_location
            st.session_state.end_location = end_location
    
    with col_route2:
        if st.button(texts["clear_route"]):
            st.session_state.show_route = False
            st.session_state.route_info = None

# Create two columns for chat and map
col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("💬 채팅" if selected_language == "한국어" else "💬 Chat")
    
    # Sample questions
    st.markdown("**💡 샘플 질문:**")
    sample_questions = [
        "제주도 2박 3일 여행 코스 추천해줘",
        "제주도 동부 지역 관광지 알려줘",
        "제주도에서 꼭 가봐야 할 자연 명소는?",
        "제주도 맛집과 함께 여행 코스 짜줘"
    ]
    
    selected_question = st.selectbox("질문 선택:", ["직접 입력"] + sample_questions)
    
    # User input
    if selected_question == "직접 입력":
        user_input = st.text_input(texts["user_input_label"], key="user_input")
    else:
        user_input = st.text_input(texts["user_input_label"], value=selected_question, key="user_input")
    
    if st.button(texts["send_button"]) and user_input:
        if not client:
            st.error("OpenAI API 키를 입력해주세요. 또는 위의 샘플 코스를 사용해보세요!")
        else:
            # Reset conversation if question changed
            if st.session_state.get("last_submitted_question") != user_input:
                st.session_state.messages = [
                    {"role": "system", "content": texts["system_message"]}
                ]
                st.session_state.locations = []
                st.session_state.show_route = False
                st.session_state.route_info = None
                st.session_state.last_submitted_question = user_input

            st.session_state.messages.append({"role": "user", "content": user_input})
            
            try:
                # OpenAI API call - Convert messages to proper format
                messages = []
                for msg in st.session_state.messages:
                    if isinstance(msg, dict) and "role" in msg and "content" in msg:
                        messages.append({
                            "role": msg["role"],
                            "content": msg["content"]
                        })
                
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages  # type: ignore
                )
                
                # Get response
                response_message = response.choices[0].message.content
                if response_message:
                    st.session_state.messages.append({"role": "assistant", "content": response_message})
                
                # Extract locations from response
                if response_message:
                    new_locations = extract_locations(response_message)
                    if new_locations:
                        st.session_state.locations.extend(new_locations)
                        # Remove duplicates
                        st.session_state.locations = list(set(st.session_state.locations))
                
            except Exception as e:
                st.error(f"API 오류: {str(e)}")
                st.error("API 키가 올바른지 확인해주세요.")
    
    # Display chat messages
    chat_container = st.container()
    with chat_container:
        for message in st.session_state.messages:
            if message["role"] != "system":
                icon = "👤" if message["role"] == "user" else "🤖"
                st.markdown(f"{icon}: {message['content']}")

with col2:
    st.subheader(texts["map_title"])
    
    # Create map
    if st.session_state.locations:
        # Create a map centered on Jeju Island and restrict view to Jeju area
        # Approximate Jeju bounding box (SW, NE)
        jeju_bounds = [[33.1891, 126.1497], [33.5659, 126.9434]]
        m = folium.Map(location=[33.4996, 126.5312], zoom_start=10, max_bounds=True)  # Jeju City center
        m.fit_bounds(jeju_bounds)
        
        # Add Jeju Island boundary (approximate)
        jeju_boundary = [
            [33.1891, 126.1497], [33.1891, 126.9434],
            [33.5659, 126.9434], [33.5659, 126.1497],
            [33.1891, 126.1497]
        ]
        folium.PolyLine(
            jeju_boundary,
            weight=2,
            color='gray',
            opacity=0.5,
            popup="제주도 경계 (대략적)"
        ).add_to(m)
        
        # Add markers for all locations
        location_coords = {}
        for i, location in enumerate(st.session_state.locations):
            lat, lon = get_coordinates(location)
            if lat and lon:
                location_coords[location] = (lat, lon)
                
                # Different marker colors for start/end points if route is shown
                if st.session_state.show_route and hasattr(st.session_state, 'start_location') and hasattr(st.session_state, 'end_location'):
                    if location == st.session_state.start_location:
                        icon_color = 'green'
                        icon_symbol = 'play'
                    elif location == st.session_state.end_location:
                        icon_color = 'red'
                        icon_symbol = 'stop'
                    else:
                        icon_color = 'blue'
                        icon_symbol = 'info-sign'
                else:
                    icon_color = 'red'
                    icon_symbol = 'info-sign'
                
                folium.Marker(
                    [lat, lon],
                    popup=f"{i+1}. {location}",
                    tooltip=location,
                    icon=folium.Icon(color=icon_color, icon=icon_symbol)
                ).add_to(m)
        
        # Add route if requested
        if st.session_state.show_route and hasattr(st.session_state, 'start_location') and hasattr(st.session_state, 'end_location'):
            start_coords = location_coords.get(st.session_state.start_location)
            end_coords = location_coords.get(st.session_state.end_location)
            
            if start_coords and end_coords:
                route_coords, distance, duration = get_route(start_coords, end_coords)
                if route_coords:
                    # Add route line
                    folium.PolyLine(
                        route_coords,
                        weight=5,
                        color='blue',
                        opacity=0.8,
                        popup=f"Route: {st.session_state.start_location} → {st.session_state.end_location}"
                    ).add_to(m)
                    
                    # Store route info
                    st.session_state.route_info = {
                        'distance': distance,
                        'duration': duration,
                        'start': st.session_state.start_location,
                        'end': st.session_state.end_location
                    }
        
        # Display map (fallback to folium_static to avoid JSON serialization issues)
        folium_static(m, width=500, height=400)
        map_data = None
        
        # Show route information
        if st.session_state.route_info:
            st.markdown("---")
            st.subheader(texts["route_title"])
            route_info = st.session_state.route_info
            
            col_info1, col_info2 = st.columns(2)
            with col_info1:
                st.metric(texts["route_distance"], f"{route_info['distance']:.1f} km")
            with col_info2:
                hours = int(route_info['duration'] // 60)
                minutes = int(route_info['duration'] % 60)
                time_str = f"{hours}h {minutes}m" if hours > 0 else f"{minutes}m"
                st.metric(texts["route_duration"], time_str)
            
            st.info(f"🚗 {route_info['start']} → {route_info['end']}")
        
        # Show locations list
        if st.session_state.locations:
            st.markdown("---")
            st.write("📍 **추천된 여행지:**" if selected_language == "한국어" else "📍 **Recommended Destinations:**")
            
            # Create a more detailed location display
            for i, location in enumerate(st.session_state.locations, 1):
                col_loc1, col_loc2 = st.columns([3, 1])
                with col_loc1:
                    st.write(f"{i}. **{location}**")
                with col_loc2:
                    coords = get_coordinates(location)
                    if coords[0] and coords[1]:
                        st.write(f"📍 {coords[0]:.4f}, {coords[1]:.4f}")
            
            # Travel tips for Jeju
            st.markdown("---")
            st.markdown("### 🏝️ 제주도 여행 팁")
            with st.expander("교통 정보"):
                st.markdown("""
                - **렌터카**: 가장 편리한 이동 수단 (국제면허증 필요)
                - **버스**: 제주시내버스, 시외버스 이용 가능
                - **택시**: 관광택시 이용 시 코스별 요금 협의
                - **자전거**: 올레길, 해안도로 라이딩 추천
                """)
            
            with st.expander("계절별 추천"):
                st.markdown("""
                - **봄 (3-5월)**: 유채꽃, 벚꽃 구경, 온화한 날씨
                - **여름 (6-8월)**: 해수욕, 물놀이, 축제 시즌
                - **가을 (9-11월)**: 단풍, 억새, 선선한 날씨
                - **겨울 (12-2월)**: 동백꽃, 한라산 설경, 감귤 수확
                """)
            
            with st.expander("준비물 체크리스트"):
                st.markdown("""
                - ✅ 운전면허증 (국제면허증)
                - ✅ 편한 운동화, 등산화
                - ✅ 자외선 차단제, 모자
                - ✅ 우비 또는 우산 (변화무쌍한 날씨)
                - ✅ 카메라, 보조배터리
                - ✅ 현금 (일부 관광지 현금 결제)
                """)
    else:
        # Default map focused on Jeju area
        jeju_bounds = [[33.1891, 126.1497], [33.5659, 126.9434]]
        m = folium.Map(location=[33.4996, 126.5312], zoom_start=10, max_bounds=True)
        m.fit_bounds(jeju_bounds)
        folium_static(m, width=500, height=400)
        st.info("여행지를 추천받으면 지도에 표시됩니다!" if selected_language == "한국어" else "Recommended destinations will appear on the map!")

# Clear locations button
if st.session_state.locations:
    if st.sidebar.button("🗑️ 지도 초기화" if selected_language == "한국어" else "🗑️ Clear Map"):
        st.session_state.locations = []
        st.session_state.show_route = False
        st.session_state.route_info = None
        st.rerun()