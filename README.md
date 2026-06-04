# 테스트 시나리오 3 — α-스코어 폐기량 절감 시뮬레이터

1,000개 가상 사용자 냉장고를 30일간 시뮬레이션하여 **α-스코어 추천**이
**무작위 소비** 대비 식재료 폐기량을 얼마나 줄이는지 정량 비교한다.
DB·서버 없이 순수 Python 인메모리로 동작한다.

## 결과 (seed=42, 1,000명 × 30일)

| 지표 | 무작위 | α-스코어 | 절감 |
|---|---|---|---|
| 1인 평균 폐기량 | 9,163 g | 7,891 g | **13.9%** |
| 폐기 감소 사용자 | — | — | 979 / 1,000 (97.9%) |
| 조리 횟수(평균) | 13.1끼 | 15.5끼 | — |
| 절약액(추정) | — | — | 11.4% |

paired t ≫ 30 (통계적으로 매우 유의), 재현 가능(seed 고정).

## 모델 가정 (실제 소비 패턴 반영)

- 초기 냉장고 lot 20~35개(같은 재료 여러 lot 허용 = full fridge)
- **장보기는 주 1회**(7일마다) 6~12개 품목 보충
- 약 25%는 임박 상태로 시작
- 두 전략이 달라지는 지점:
  1. **레시피 선택**: α는 α-스코어로 임박 재료 우선 / 무작위는 만들 수 있는 것 중 균등 무작위(유통기한 완전 무시)
  2. **차감**: α는 FIFO(임박분 먼저) / 무작위는 신선분 먼저(임박분 방치)
  - 무작위는 순수 랜덤 — craving·외식 스킵 같은 행동 가정 없는 깨끗한 대조군

## 구조

```
simulate/
  run.py          # 메인 실행 (tqdm 진행바, results.json 저장, --show 차트 팝업)
  models.py       # VirtualInventoryItem / UserState / fixtures 로더
  data_gen.py     # 가상 인벤토리 + 주간 장보기 계획 생성
  strategies.py   # α-스코어 / 무작위 전략 + 비트셋
  engine.py       # 1일 엔진 (만료→추천→차감→보충)
  metrics.py      # 폐기량·카테고리·임팩트 집계
  visualize.py    # matplotlib 차트 4종
  build_demo.py   # 듀얼스크린 HTML 데모 생성
  fixtures/
    gen_fixtures.py        # 프론트 mock → JSON 생성기
    ingredient_master.json # 식재료 마스터 스냅샷
    recipes.json           # 레시피 + recipe_ingredient 스냅샷
    EXPORT.sql             # 실제 Supabase 추출 쿼리
```

## 실행

```bash
pip install matplotlib tqdm koreanize-matplotlib   # 한글 차트용
python fixtures/gen_fixtures.py     # (최초 1회) fixtures 생성
python run.py                       # 시뮬레이션 + results.json
python run.py --show                # 차트 팝업까지
python visualize.py                 # PNG 4종 저장
python build_demo.py                # scenario3_demo.html (발표 듀얼스크린)
```

## 핵심: α-스코어 공식 (백엔드 로직 재사용)

```
score(recipe) = Σ  risk_factor × quantity / (남은일수² + 1)
```

임박(남은일수↓)·위험(risk↑)·다량(quantity↑) 재료를 쓰는 레시피일수록 높은 점수.
`strategies._calc_score` / `is_cookable`(비트셋)는 백엔드 `recipe_service`와 동일 수식이다.
**실제 백엔드 레포가 같은 환경에 있으면** `strategies.py` 상단의 import 한 줄로 교체해
코드 중복 없이 동일 함수를 직접 사용할 수 있다.

## 공정 비교 보장

- 동일 사용자 시드로 만든 **동일 초기 인벤토리**에 두 전략을 `deepcopy`로 각각 적용
- **장보기 이벤트도 사전 생성하여 공유** (`build_restock_plan`)
- 환경 rng와 정책 rng를 분리 — 무작위 전략의 내부 추첨이 환경을 바꾸지 않음

## 절감률을 좌우하는 레버 (민감도 분석 결과)

- 가장 큰 영향: **냉장고 적재량 / 주간 보충량**, 그리고 무앱 사용자의 **외식 스킵 비율**
- 영향 작음: FIFO 차감 순서, 초기 임박 비율 (재료 종류가 적을 때)
- 파라미터는 `data_gen.py`의 `INIT_LOTS`, `RESTOCK_ITEMS`, `strategies.pick_random`의 skip 확률로 조정

## 실제 데이터로 교체

`fixtures/EXPORT.sql`로 Supabase에서 `recipes.json` / `ingredient_master.json`을
같은 스키마로 추출해 덮어쓰면 `gen_fixtures.py` 없이 그대로 동작한다.

## 주의

- 폐기량은 g로 통일(개·단·팩은 근사 g 환산, 파싱 불가 시 100g — 계획서 규칙)
- 임팩트(가격·CO₂·물)는 추정치이며 절대값보다 상대 비교용
