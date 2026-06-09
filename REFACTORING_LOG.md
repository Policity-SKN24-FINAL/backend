# Policity Backend 리팩토링 작업 로그

## 작업 개요

Django 백엔드 코드를 새 ERD에 맞게 전면 리팩토링 + 더미 데이터 SQL 작성

---

## 코드 변경 사항

### 1. `apps/cards/models.py`
- `DataKeyword` 모델 완전 삭제
- `RawData.keyword` FK → `category` FK (CATEGORIES 테이블)로 교체, `file_path` 필드 제거
- `RawArticle` 추가 (OneToOne → RawData, 필드: `press`, `published_at`)
- `RawPolicy` 추가 (OneToOne → RawData, 필드: `department`, `apply_period`, `policy_law`)
- `InfoCard.keyword` FK → `category` FK로 교체, `embedded_intro` 제거, `debate_topic` 추가

### 2. `apps/cards/serializers.py` (신규 파일)
- views.py에 섞여 있던 시리얼라이저를 분리
- `InfoCardListSerializer` — 목록용 (card_id, category_name, type, card_title, intro)
- `InfoCardDetailSerializer` — 상세용 (전체 필드 + sources 연계)

### 3. `apps/cards/views.py`
- 시리얼라이저 클래스 삭제 (serializers.py로 이전)
- 템플릿 뷰 3개 삭제 (`card_list_page`, `card_detail_page`, `card_map_page`)
- `select_related("keyword__category")` → `select_related("category")`
- `filter(keyword__category_id=...)` → `filter(category_id=...)`

### 4. `apps/cards/urls.py`
- 전체 재작성, 모든 패턴에 `name=` 추가
- `/`, `<int:card_id>/`, `bulk/`, `bookmarks/<user_id>/`, `bookmarks/<user_id>/cards/<card_id>/`

### 5. `apps/chatbots/models.py`
- `ChatSummary.state` → `is_memory` 필드명 변경

### 6. `apps/chatbots/views.py`
- 중복 함수 `_resolve_service_user` 제거 (JWT 토큰 파싱 버전 삭제, email 기준 버전 유지)
- 잘못 위치한 `CustomTokenView` 클래스 삭제
- 중복 import 제거
- `print("llm_resp", llm_resp)` 디버그 출력 제거
- `state=1/0` → `is_memory=0/1` 수정

### 7. `apps/chatbots/urls.py`
- 주석 처리된 구 코드 전체 삭제, 깔끔하게 2개 패턴만 유지

### 8. `apps/users/urls.py`
- 모든 URL 패턴에 `name=` 추가

### 9. `config/urls.py`
- 전체 재작성: 모든 앱 경로에 `api/` 접두사 통일
- `chatbot_test` 뷰, `accounts/` auth URL, 구 `cards/` 경로 제거
- JWT 토큰 엔드포인트 `api/token/`, `api/token/refresh/`로 정리

### 10. `requirements.txt`
- 55개 → 20개 핵심 패키지로 축소
- 제거: boto3, FastAPI, pydantic, SQLAlchemy 등 실제로 안 쓰이는 패키지들

### 11. 파일 삭제
- `apps/chatbots/views copy.py` — 구 CRUD 시리얼라이저+뷰 백업본
- `apps/chatbots/views copy2.py` — views.py 임시 백업본

### 12. `seed.sql` (신규 파일)
- 전체 테이블 더미 데이터 (CATEGORIES 6개, REGIONS 30개, USERS 30개 등)
- 노란봉투법 정책 카드 (card_id=31), 뉴스 카드 (card_id=32) 포함
- MySQL Workbench 문법 적용 (`SET FOREIGN_KEY_CHECKS`, `SET SQL_SAFE_UPDATES`)

---

## 시행착오 및 해결

### pip-sync 에러
- **원인**: pip-tools 버전이 `DirectUrl` 속성을 인식 못 함
- **해결**: `pip uninstall -y` 로 수동 제거

### makemigrations non-nullable 에러
- **원인**: `InfoCard.category` 필드 추가 시 기존 행에 기본값 필요
- **해결**: 인터랙티브 프롬프트에서 `1` 입력 후 임시값 `1` 지정

### migrate 실패 — Table already exists
- **원인**: MySQL DDL은 트랜잭션 롤백이 안 됨 → 마이그레이션이 중간에 실패해도 이미 생성된 테이블은 남음. `django_migrations`에는 기록 안 됨 → 재실행 시 충돌
- **해결**: `python manage.py migrate --fake cards 0001_initial` 로 기존 테이블을 "이미 적용됨"으로 표시 후 `migrate` 재실행

### users 앱 migrations 폴더 없음
- **원인**: `makemigrations` 를 users 앱에 대해 한 번도 실행하지 않음
- **해결**: `python manage.py makemigrations users`

### seed.sql 실행 시 Table not found
- **원인**: STEP 1(DB 초기화) 실행 후 `migrate` 없이 바로 INSERT 시도
- **해결**: 반드시 STEP 1 → `migrate` → STEP 3(INSERT) 순서로 실행

---

## DB 초기화 & 시딩 순서 (정상 절차)

```
1. MySQL Workbench에서 seed.sql 전체 실행  ← DB 초기화
2. 터미널: python manage.py migrate        ← 테이블 생성
3. MySQL Workbench에서 seed.sql의          ← 더미 데이터 INSERT
   "STEP 3" 이후 블록만 선택 후 실행
```
