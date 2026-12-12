# algorithm333333

## 전쟁과 평화 브라우저 검색

벤치마크와 보고서 그래프를 생성하려면 의존성을 설치하고 실행합니다.

```bash
python -m pip install -r requirements.txt
python main.py
```

브라우저에서 전문을 읽고 검색하려면 웹 서버를 실행합니다.

```bash
python main.py --web
```

Codespaces나 컨테이너에서는 서버가 기본적으로 모든 네트워크 인터페이스에 바인딩됩니다.
특정 주소만 허용하려면 `--host` 옵션을 사용할 수 있습니다.

검색어 위쪽 입력란에 넣고 Naive, KMP, Boyer-Moore 중 하나를 선택합니다.
결과를 누르면 전문에서 해당 위치로 이동해 검색어를 선택 표시합니다.
검색 결과는 50개씩 표시되며, `--port` 옵션으로 포트를 변경할 수 있습니다
(예: `python main.py --web --port 8080`). 서버 종료는 `Ctrl+C`입니다.

본문은 Project Gutenberg eBook #2600에서 제공한 원문이며, 원문 파일 끝에
포함된 Project Gutenberg License를 유지합니다. 브라우저에서도 라이선스
안내와 원문 TXT 다운로드 링크를 제공합니다.

## 추가 문자열 탐색 실험

`extended_experiment.py`는 기존 Naive Search, KMP, Boyer-Moore 방식과 본문 문자
대조 횟수 계산 기준을 유지하면서 실험 2~6을 실행합니다. 패턴 길이, 반복 문자열,
변경 문자 위치, 본문 크기, Boyer-Moore 내부 규칙별 차이를 측정하고, 각 탐색
결과를 `str.find()` 기반으로 검증합니다. 실행 시간은 패턴 전처리를 포함하고
`time.perf_counter()`로 측정합니다. 파일 읽기, 검증, 그래프 작성은 측정에서
제외되며 각 조건은 세 번 반복합니다.

의존성을 설치한 뒤 전체 실험을 실행합니다.

```bash
python -m pip install -r requirements.txt
python extended_experiment.py
```

개별 실험도 실행할 수 있습니다.

```bash
python extended_experiment.py --experiment 2
python extended_experiment.py --experiment 3
python extended_experiment.py --experiment 4
python extended_experiment.py --experiment 5
python extended_experiment.py --experiment 6
```

진행 중인 실험 번호와 조건 진행률이 터미널에 표시됩니다. 결과는
`extended_results/run_날짜_시간_번호/` 아래에 저장됩니다. 각 실행이 고유 폴더를
사용하므로 이전 결과 파일을 덮어쓰지 않습니다. CSV의 `*_trials.csv` 파일은
개별 반복 결과이고 `*_summary.csv` 파일은 평균, 표준편차, 최솟값, 최댓값을
기록합니다. 실험 2의 요약에는 패턴별 값과 길이별 5개 패턴 평균이 함께 있으며,
실제 사용한 패턴 및 원문 등장 횟수는 CSV에 남습니다. 실험 6의 movement CSV는
이동 거리별 횟수·비율과 두 규칙의 이동량 비교를 별도로 기록합니다.

PNG 그래프는 300dpi이며 실행 시간 그래프에는 표준편차 오차 막대가 표시됩니다.
실험 2는 패턴 길이별 선 그래프, 실험 3과 6은 그룹 막대 그래프, 실험 4와 5는
조건별 선 그래프를 만듭니다. 실험 4는 원문과 `battle` 반복 인공 텍스트를 각각
저장하고, 실험 5는 존재/비존재 패턴 결과를 나눠 저장합니다. 실험 6은 규칙별
시간·대조 횟수, 이동 거리 비율, 불일치 시 각 규칙이 더 큰 이동을 제안한 비율을
별도 그래프로 저장합니다.
