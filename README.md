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

검색어 위쪽 입력란에 넣고 Naive, KMP, Boyer-Moore 중 하나를 선택합니다.
결과를 누르면 전문에서 해당 위치로 이동해 검색어를 선택 표시합니다.
검색 결과는 50개씩 표시되며, `--port` 옵션으로 포트를 변경할 수 있습니다
(예: `python main.py --web --port 8080`). 서버 종료는 `Ctrl+C`입니다.

본문은 Project Gutenberg eBook #2600에서 제공한 원문이며, 원문 파일 끝에
포함된 Project Gutenberg License를 유지합니다. 브라우저에서도 라이선스
안내와 원문 TXT 다운로드 링크를 제공합니다.