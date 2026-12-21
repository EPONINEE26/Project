# 하루안아 통합 DB 설계도

- 기본키(PK) → 외래키(FK), UK는 고유키
- 테이블 수: 31개 (번호 01~31)
- 화면 캡처를 읽어 옮긴 문서입니다. 글자가 작으므로 자료형과 길이는 원본 설계도와 대조하세요.

## 1. 담당과 연결 컬럼

| 담당 | 범위 | 테이블 번호 | 연결 컬럼 |
|---|---|---|---|
| 이소윤 | 회원·인증 / 아이·성장 / 일정·알림·문의 | 01, 02, 03, 04, 05, 06, 07, 08, 15 | member.member_id → child.member_id |
| 나은철 | 생활기록 / AI 예측 | 09, 10, 11, 13, 14 | child.child_id → sleep_log.child_id |
| 윤건희 | 앨범 / 알레르기 검사·반응 기록 | 19, 20, 21, 22, 23, 24, 25, 26, 27, 30, 31 | allergy_test.test_id → allergy_result.test_id |
| 이나경 | 육아 커뮤니티 · 아기 상태 기록 | 12, 28, 29 | member.member_id → community_post.member_id |
| 윤건희 × 이소윤 | 가족 초대·계정 연결 | 16, 17, 18 | family_group.group_id → invite_code.group_id |

## 2. 테이블 정의

### 담당: 이소윤

#### 01. member (회원)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| member_id | BIGINT | PK |  |
| email | VARCHAR(254) | UK |  |
| password | VARCHAR(128) |  |  |
| name | VARCHAR(50) |  |  |
| terms_agreed | BOOLEAN |  |  |
| privacy_agreed | BOOLEAN |  |  |
| ai_agreed | BOOLEAN |  |  |
| ai_agreed_at | DATETIME |  |  |
| notification_agreed | BOOLEAN |  |  |
| is_active | BOOLEAN |  |  |
| created_at | DATETIME |  |  |
| updated_at | DATETIME |  |  |

#### 02. social_account (간편가입)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| social_id | BIGINT | PK |  |
| member_id | BIGINT | FK | member.member_id |
| provider | VARCHAR(20) |  |  |
| provider_uid | VARCHAR(255) |  |  |
| linked_at | DATETIME |  |  |

#### 03. email_verification (이메일인증)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| verification_id | BIGINT | PK |  |
| email | VARCHAR(254) |  |  |
| code_hash | VARCHAR(255) |  |  |
| purpose | VARCHAR(30) |  |  |
| expires_at | DATETIME |  |  |
| used_at | DATETIME |  |  |
| created_at | DATETIME |  |  |

#### 04. child (아이프로필)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| child_id | BIGINT | PK |  |
| member_id | BIGINT | FK | member.member_id |
| name | VARCHAR(50) |  |  |
| birth_date | DATE |  |  |
| gender | VARCHAR(10) |  |  |
| photo | ImageField |  |  |
| created_at | DATETIME |  |  |
| updated_at | DATETIME |  |  |

#### 05. schedule_rule (일정기준)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| rule_id | BIGINT | PK |  |
| category | VARCHAR(20) |  |  |
| name | VARCHAR(100) |  |  |
| round_no | INT ≥ 0 |  |  |
| age_from | INT ≥ 0 |  |  |
| age_to | INT ≥ 0 |  |  |
| age_unit | VARCHAR(10) |  |  |
| previous_rule_id | BIGINT | FK | schedule_rule.rule_id |
| interval_value | INT ≥ 0 |  |  |
| interval_unit | VARCHAR(10) |  |  |

#### 06. child_schedule (완료기록)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| schedule_id | BIGINT | PK |  |
| child_id | BIGINT | FK | child.child_id |
| rule_id | BIGINT | FK | schedule_rule.rule_id |
| completed_date | DATE |  |  |
| created_at | DATETIME |  |  |
| updated_at | DATETIME |  |  |

#### 07. inquiry (1대1문의)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| inquiry_id | BIGINT | PK |  |
| member_id | BIGINT | FK | member.member_id |
| title | VARCHAR(200) |  |  |
| content | TEXT |  |  |
| answer | TEXT |  |  |
| answered_at | DATETIME |  |  |
| created_at | DATETIME |  |  |
| updated_at | DATETIME |  |  |

#### 08. growth_measurement (성장기록)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| growth_id | BIGINT | PK |  |
| child_id | BIGINT | FK | child.child_id |
| measured_date | DATE |  |  |
| height_cm | DEC(5,2) |  |  |
| weight_kg | DEC(5,2) |  |  |
| head_cm | DEC(5,2) |  |  |

#### 15. notification (알림)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| notification_id | BIGINT | PK |  |
| member_id | BIGINT | FK | member.member_id |
| schedule_id | BIGINT | FK | child_schedule.schedule_id |
| prediction_id | BIGINT | FK | prediction.prediction_id |
| inquiry_id | BIGINT | FK | inquiry.inquiry_id |
| kind | VARCHAR(20) |  |  |
| message | TEXT |  |  |
| read_at | DATETIME |  |  |
| created_at | DATETIME |  |  |

### 담당: 나은철

#### 09. sleep_log (수면)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| sleep_id | BIGINT | PK |  |
| child_id | BIGINT | FK | child.child_id |
| sleep_type | VARCHAR(1) (확인 필요) |  |  |
| start_time | DATETIME |  |  |
| end_time | DATETIME |  |  |
| memo | VARCHAR(200) |  |  |

#### 10. feeding_log (수유)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| feeding_id | BIGINT | PK |  |
| child_id | BIGINT | FK | child.child_id |
| feeding_type | VARCHAR(1) (확인 필요) |  |  |
| start_time | DATETIME |  |  |
| end_time | DATETIME |  |  |
| amount_ml | INT |  |  |
| memo | VARCHAR(200) |  |  |

#### 11. diaper_log (기저귀)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| diaper_id | BIGINT | PK |  |
| child_id | BIGINT | FK | child.child_id |
| checked_at | DATETIME |  |  |
| urine_yn | BOOLEAN |  |  |
| stool_yn | BOOLEAN |  |  |
| memo | VARCHAR(200) |  |  |

#### 13. prediction (AI예측)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| prediction_id | BIGINT | PK |  |
| child_id | BIGINT | FK | child.child_id |
| event_type | VARCHAR(1) (확인 필요) |  |  |
| predicted_at | DATETIME |  |  |
| sample_count | INT |  |  |
| model_version | VARCHAR(20) |  |  |
| status | VARCHAR(1) (확인 필요) |  |  |

#### 14. prediction_prob (예측확률)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| prob_id | BIGINT | PK |  |
| prediction_id | BIGINT | FK | prediction.prediction_id |
| slot_start | DATETIME |  |  |
| probability | DEC(5,4) |  |  |
| outside_yn | BOOLEAN |  |  |

### 담당: 윤건희

#### 19. photo (사진)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| photo_id | BIGINT | PK |  |
| child_id | BIGINT | FK | child.child_id |
| uploader_id | BIGINT | FK | member.member_id |
| image | ImageField |  |  |
| taken_at | DATETIME |  |  |
| uploaded_at | DATETIME |  |  |
| photo_group_id | BIGINT | FK | photo_group.pgroup_id |
| sharpness | FLOAT |  |  |
| face_score | FLOAT |  |  |
| feature_file | VARCHAR(200) |  |  |
| review_status | VARCHAR(10) |  |  |
| review_reason | VARCHAR(200) |  |  |
| deleted_by_id | BIGINT | FK | member.member_id |
| deleted_at | DATETIME |  |  |
| visibility | VARCHAR(10) |  |  |
| thumbnail | ImageField |  |  |

#### 20. photo_tag (사진태그)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| tag_id | BIGINT | PK |  |
| photo_id | BIGINT | FK | photo.photo_id |
| kind | VARCHAR(10) |  |  |
| name | VARCHAR(30) |  |  |
| is_auto | BOOLEAN |  |  |
| confidence | FLOAT |  |  |
| edited | BOOLEAN |  |  |
| created_at | DATETIME |  |  |

#### 21. allergen (알레르기원)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| allergen_id | BIGINT | PK |  |
| code | VARCHAR(20) | UK |  |
| name_ko | VARCHAR(30) |  |  |
| name_en | VARCHAR(50) |  |  |
| synonyms | TEXT |  |  |
| category | VARCHAR(20) |  |  |
| is_label_target | BOOLEAN |  |  |

#### 22. allergy_test (검사)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| test_id | BIGINT | PK |  |
| child_id | BIGINT | FK | child.child_id |
| test_date | DATE |  |  |
| source | VARCHAR(10) |  |  |
| masked_file | FileField |  |  |
| ocr_text | TEXT |  |  |
| status | VARCHAR(10) |  |  |
| created_at | DATETIME |  |  |

#### 23. allergy_result (검사결과)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| result_id | BIGINT | PK |  |
| test_id | BIGINT | FK | allergy_test.test_id |
| allergen_id | BIGINT | FK | allergen.allergen_id |
| value | DEC(7,2) |  |  |
| klass | SMALLINT |  |  |
| confidence | FLOAT |  |  |
| needs_check | BOOLEAN |  |  |
| edited | BOOLEAN |  |  |

#### 24. excluded_food (제외식품)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| ex_id | BIGINT | PK |  |
| child_id | BIGINT | FK | child.child_id |
| allergen_id | BIGINT | FK | allergen.allergen_id |
| reason | VARCHAR(10) |  |  |
| created_at | DATETIME |  |  |
| is_active | BOOLEAN |  |  |

#### 25. reaction (반응)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| reaction_id | BIGINT | PK |  |
| child_id | BIGINT | FK | child.child_id |
| allergen_id | BIGINT | FK | allergen.allergen_id |
| food_name | VARCHAR(50) |  |  |
| is_new_food | BOOLEAN |  |  |
| ate_at | DATETIME |  |  |
| occurred_at | DATETIME |  |  |
| photo | ImageField |  |  |
| memo | TEXT |  |  |
| created_at | DATETIME |  |  |

#### 26. reaction_symptom (반응증상)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| rs_id | BIGINT | PK |  |
| reaction_id | BIGINT | FK | reaction.reaction_id |
| symptom_id | BIGINT | FK | symptom.symptom_id |

#### 27. symptom (증상)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| symptom_id | BIGINT | PK |  |
| name | VARCHAR(30) |  |  |
| is_emergency | BOOLEAN |  |  |
| sort_order | SMALLINT |  |  |

#### 30. photo_group (사진묶음)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| pgroup_id | BIGINT | PK |  |
| child_id | BIGINT | FK | child.child_id |
| group_date | DATE |  |  |
| best_photo_id | BIGINT | FK | photo.photo_id |
| is_user_pick | BOOLEAN |  |  |
| best_reason | VARCHAR(200) |  |  |

#### 31. day_memo (하루메모)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| memo_id | BIGINT | PK |  |
| child_id | BIGINT | FK | child.child_id |
| written_by_id | BIGINT | FK | member.member_id |
| memo_date | DATE |  |  |
| content | VARCHAR(100) |  |  |

### 담당: 이나경

#### 12. baby_status (아기상태)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| status_id | BIGINT | PK |  |
| child_id | BIGINT | FK | child.child_id |
| temperature | DEC(4,1) |  |  |
| condition_note | VARCHAR(200) |  |  |
| recorded_at | DATETIME |  |  |

#### 28. community_post (게시글)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| post_id | BIGINT | PK |  |
| member_id | BIGINT | FK | member.member_id |
| category | VARCHAR(20) |  |  |
| title | VARCHAR(200) |  |  |
| content | TEXT |  |  |
| created_at | DATETIME |  |  |
| updated_at | DATETIME |  |  |

#### 29. community_comment (댓글)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| comment_id | BIGINT | PK |  |
| post_id | BIGINT | FK | community_post.post_id |
| member_id | BIGINT | FK | member.member_id |
| content | TEXT |  |  |
| created_at | DATETIME |  |  |

### 담당: 윤건희 × 이소윤

#### 16. family_group (가족그룹)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| group_id | BIGINT | PK |  |
| child_id | BIGINT | FK | child.child_id |
| owner_id | BIGINT | FK | member.member_id |
| name | VARCHAR(50) |  |  |
| created_at | DATETIME |  |  |

#### 17. family_member (가족참여자)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| fm_id | BIGINT | PK |  |
| group_id | BIGINT | FK | family_group.group_id |
| member_id | BIGINT | FK | member.member_id |
| relation | VARCHAR(20) |  |  |
| status | VARCHAR(10) |  |  |
| perm_album_view | BOOLEAN |  |  |
| perm_album_upload | BOOLEAN |  |  |
| perm_record_view | BOOLEAN |  |  |
| perm_allergy_view | BOOLEAN |  |  |
| joined_at | DATETIME |  |  |
| approved_at | DATETIME |  |  |
| last_seen_at | DATETIME |  |  |

#### 18. invite_code (초대코드)

| 컬럼 | 자료형 | 키 | 참조 |
|---|---|---|---|
| code_id | BIGINT | PK |  |
| group_id | BIGINT | FK | family_group.group_id |
| code_hash | VARCHAR(128) | UK |  |
| expires_at | DATETIME |  |  |
| is_active | BOOLEAN |  |  |
| created_at | DATETIME |  |  |

## 3. 관계 목록

참조 대상은 그림의 연결선과 컬럼 이름을 기준으로 적었습니다.

| 부모(PK) | 자식(FK) |
|---|---|
| member.member_id | social_account.member_id |
| member.member_id | child.member_id |
| schedule_rule.rule_id | schedule_rule.previous_rule_id |
| child.child_id | child_schedule.child_id |
| schedule_rule.rule_id | child_schedule.rule_id |
| member.member_id | inquiry.member_id |
| child.child_id | growth_measurement.child_id |
| child.child_id | sleep_log.child_id |
| child.child_id | feeding_log.child_id |
| child.child_id | diaper_log.child_id |
| child.child_id | baby_status.child_id |
| child.child_id | prediction.child_id |
| prediction.prediction_id | prediction_prob.prediction_id |
| member.member_id | notification.member_id |
| child_schedule.schedule_id | notification.schedule_id |
| prediction.prediction_id | notification.prediction_id |
| inquiry.inquiry_id | notification.inquiry_id |
| child.child_id | family_group.child_id |
| member.member_id | family_group.owner_id |
| family_group.group_id | family_member.group_id |
| member.member_id | family_member.member_id |
| family_group.group_id | invite_code.group_id |
| child.child_id | photo.child_id |
| member.member_id | photo.uploader_id |
| photo_group.pgroup_id | photo.photo_group_id |
| member.member_id | photo.deleted_by_id |
| photo.photo_id | photo_tag.photo_id |
| child.child_id | allergy_test.child_id |
| allergy_test.test_id | allergy_result.test_id |
| allergen.allergen_id | allergy_result.allergen_id |
| child.child_id | excluded_food.child_id |
| allergen.allergen_id | excluded_food.allergen_id |
| child.child_id | reaction.child_id |
| allergen.allergen_id | reaction.allergen_id |
| reaction.reaction_id | reaction_symptom.reaction_id |
| symptom.symptom_id | reaction_symptom.symptom_id |
| member.member_id | community_post.member_id |
| community_post.post_id | community_comment.post_id |
| member.member_id | community_comment.member_id |
| child.child_id | photo_group.child_id |
| photo.photo_id | photo_group.best_photo_id |
| child.child_id | day_memo.child_id |
| member.member_id | day_memo.written_by_id |

## 4. 관계도

```mermaid
erDiagram
    member ||--o{ social_account : "member_id"
    member ||--o{ child : "member_id"
    schedule_rule ||--o{ schedule_rule : "previous_rule_id"
    child ||--o{ child_schedule : "child_id"
    schedule_rule ||--o{ child_schedule : "rule_id"
    member ||--o{ inquiry : "member_id"
    child ||--o{ growth_measurement : "child_id"
    child ||--o{ sleep_log : "child_id"
    child ||--o{ feeding_log : "child_id"
    child ||--o{ diaper_log : "child_id"
    child ||--o{ baby_status : "child_id"
    child ||--o{ prediction : "child_id"
    prediction ||--o{ prediction_prob : "prediction_id"
    member ||--o{ notification : "member_id"
    child_schedule ||--o{ notification : "schedule_id"
    prediction ||--o{ notification : "prediction_id"
    inquiry ||--o{ notification : "inquiry_id"
    child ||--o{ family_group : "child_id"
    member ||--o{ family_group : "owner_id"
    family_group ||--o{ family_member : "group_id"
    member ||--o{ family_member : "member_id"
    family_group ||--o{ invite_code : "group_id"
    child ||--o{ photo : "child_id"
    member ||--o{ photo : "uploader_id"
    photo_group ||--o{ photo : "photo_group_id"
    member ||--o{ photo : "deleted_by_id"
    photo ||--o{ photo_tag : "photo_id"
    child ||--o{ allergy_test : "child_id"
    allergy_test ||--o{ allergy_result : "test_id"
    allergen ||--o{ allergy_result : "allergen_id"
    child ||--o{ excluded_food : "child_id"
    allergen ||--o{ excluded_food : "allergen_id"
    child ||--o{ reaction : "child_id"
    allergen ||--o{ reaction : "allergen_id"
    reaction ||--o{ reaction_symptom : "reaction_id"
    symptom ||--o{ reaction_symptom : "symptom_id"
    member ||--o{ community_post : "member_id"
    community_post ||--o{ community_comment : "post_id"
    member ||--o{ community_comment : "member_id"
    child ||--o{ photo_group : "child_id"
    photo ||--o{ photo_group : "best_photo_id"
    child ||--o{ day_memo : "child_id"
    member ||--o{ day_memo : "written_by_id"
    email_verification
```
