"""커뮤니티의 자주 묻는 질문과 공식 안내 페이지 연결 정보."""

FAQ_CATEGORIES = {
    "support": "상담 기관",
    "clinics": "소아 진료",
    "development": "발달 체크",
}

FAQ_ITEMS = [
    {
        "category": "support",
        "question": "가까운 육아종합지원센터는 어디에서 찾나요?",
        "answer": "상담 기관 화면에서 전국 육아종합지원센터 찾기를 열어 거주 지역의 센터와 연락처를 확인하세요.",
        "keywords": ("센터", "지역", "연락처", "지원"),
        "route": "community:care_support",
        "link_title": "상담 기관 안내",
    },
    {
        "category": "support",
        "question": "양육 상담은 어떻게 신청하나요?",
        "answer": "해당 지역 센터의 홈페이지나 전화로 상담 대상과 신청 방법, 운영 시간과 예약 여부를 확인하세요.",
        "keywords": ("양육", "부모 상담", "양육 상담", "신청", "예약"),
        "route": "community:care_support",
        "link_title": "상담 기관 안내",
    },
    {
        "category": "clinics",
        "question": "야간이나 휴일에 진료하는 소아 병원은 어디에서 찾나요?",
        "answer": "소아 진료 화면의 달빛어린이병원, E-Gen, 아이안심톡 링크로 기관을 찾고 방문 전에 운영 시간과 접수 마감을 확인하세요.",
        "keywords": ("병원", "야간", "휴일", "병의원", "응급", "열", "발열", "기침", "구토"),
        "route": "community:care_clinics",
        "link_title": "소아 진료 안내",
    },
    {
        "category": "development",
        "question": "발달 체크에서 무엇을 확인할 수 있나요?",
        "answer": "아기의 월령대와 관찰 영역을 선택하면 검진 때 확인할 항목을 볼 수 있습니다.",
        "keywords": ("발달", "월령", "관찰"),
        "route": "community:care_development",
        "link_title": "발달 체크 열기",
    },
    {
        "category": "development",
        "question": "영유아 건강검진 안내는 어디에서 보나요?",
        "answer": "발달 체크 화면에서 국민건강보험공단의 영유아 건강검진 안내 링크를 열 수 있습니다.",
        "keywords": ("검진", "건강검진", "국민건강보험공단"),
        "route": "community:care_development",
        "link_title": "발달 체크와 검진 안내",
    },
]
