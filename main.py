import argparse
import time
import csv
from bisect import bisect_right
from pathlib import Path

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    search_mode = parser.add_mutually_exclusive_group()
    search_mode.add_argument(
        "--web",
        action="store_true",
        help="브라우저에서 전쟁과 평화를 검색합니다.",
    )
    search_mode.add_argument(
        "--interactive-search",
        action="store_true",
        help="문자열을 검색하고 결과 위치를 확인합니다.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="웹 검색 서버 포트 (기본값: 8000)",
    )
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="웹 검색 서버 바인딩 주소 (기본값: 0.0.0.0)",
    )
    args = parser.parse_args()


# 1. 단순 탐색 알고리즘
def naive_search(text, pattern):
    n = len(text)
    m = len(pattern)
    comparisons = 0
    positions = []

    for i in range(n - m + 1):
        j = 0

        while j < m:
            comparisons += 1

            if text[i + j] != pattern[j]:
                break

            j += 1

        if j == m:
            positions.append(i)

    return positions, comparisons


# 2. KMP 알고리즘
def compute_lps(pattern):
    m = len(pattern)
    lps = [0] * m
    length = 0
    i = 1

    while i < m:
        if pattern[i] == pattern[length]:
            length += 1
            lps[i] = length
            i += 1

        elif length != 0:
            length = lps[length - 1]

        else:
            lps[i] = 0
            i += 1

    return lps


def kmp_search(text, pattern):
    n = len(text)
    m = len(pattern)
    lps = compute_lps(pattern)

    i = 0
    j = 0
    comparisons = 0
    positions = []

    while i < n:
        comparisons += 1

        if text[i] == pattern[j]:
            i += 1
            j += 1

            if j == m:
                positions.append(i - j)
                j = lps[j - 1]

        elif j != 0:
            j = lps[j - 1]

        else:
            i += 1

    return positions, comparisons


# 3. 보이어-무어 알고리즘
# Good Suffix 전처리
def compute_good_suffix(pattern):
    m = len(pattern)
    shift = [0] * (m + 1)
    border = [0] * (m + 1)

    i = m
    j = m + 1
    border[i] = j

    while i > 0:
        while j <= m and pattern[i - 1] != pattern[j - 1]:
            if shift[j] == 0:
                shift[j] = j - i

            j = border[j]

        i -= 1
        j -= 1
        border[i] = j

    j = border[0]

    for i in range(m + 1):
        if shift[i] == 0:
            shift[i] = j

        if i == j:
            j = border[j]

    return shift


def boyer_moore_search(text, pattern):
    n = len(text)
    m = len(pattern)

    # Bad Character 전처리
    bad_char = {}

    for i in range(m):
        bad_char[pattern[i]] = i

    good_suffix = compute_good_suffix(pattern)

    comparisons = 0
    positions = []
    s = 0

    while s <= n - m:
        j = m - 1

        while j >= 0:
            comparisons += 1

            if pattern[j] != text[s + j]:
                break

            j -= 1

        if j < 0:
            positions.append(s)
            s += good_suffix[0]

        else:
            bad_shift = j - bad_char.get(text[s + j], -1)
            good_shift = good_suffix[j + 1]

            s += max(1, bad_shift, good_shift)

    return positions, comparisons


def interactive_search(text, algorithms):
    line_starts = [0]
    line_starts.extend(
        index + 1
        for index, character in enumerate(text)
        if character == "\n"
    )
    lines = text.splitlines()
    algorithm_names = list(algorithms)
    page_size = 20

    while True:
        pattern = input(
            "\n찾을 문자열을 입력하세요 (종료: q): "
        )

        if pattern.lower() == "q":
            break

        if not pattern:
            print("빈 문자열은 검색할 수 없습니다.")
            continue

        print("\n검색 알고리즘:")

        for index, name in enumerate(algorithm_names, start=1):
            print(f"{index}. {name}")

        choice = input("사용할 알고리즘 번호: ").strip()

        if not choice.isdigit() or not 1 <= int(choice) <= len(algorithm_names):
            print("올바른 알고리즘 번호를 입력하세요.")
            continue

        algorithm_name = algorithm_names[int(choice) - 1]
        positions, _ = algorithms[algorithm_name](text, pattern)
        print(f"\n검색 결과: {len(positions):,}개")

        if not positions:
            continue

        page_start = 0

        while True:
            page_end = min(page_start + page_size, len(positions))

            for match_index in range(page_start, page_end):
                position = positions[match_index]
                line_index = bisect_right(line_starts, position) - 1
                line_number = line_index + 1
                column_number = position - line_starts[line_index] + 1
                print(
                    f"{match_index + 1}. "
                    f"{line_number}번째 줄, {column_number}번째 열"
                )

            print(
                "\n이동할 결과 번호를 입력하세요 "
                "(다음: n, 이전: p, 새 검색: q): "
            )
            selection = input("> ").strip().lower()

            if selection == "n":
                if page_end < len(positions):
                    page_start = page_end
                else:
                    print("마지막 페이지입니다.")
                continue

            if selection == "p":
                if page_start > 0:
                    page_start = max(0, page_start - page_size)
                else:
                    print("첫 페이지입니다.")
                continue

            if selection == "q":
                break

            if not selection.isdigit():
                print("결과 번호, n, p 또는 q를 입력하세요.")
                continue

            match_number = int(selection)

            if not 1 <= match_number <= len(positions):
                print(f"1부터 {len(positions)} 사이의 번호를 입력하세요.")
                continue

            position = positions[match_number - 1]
            line_index = bisect_right(line_starts, position) - 1
            line_number = line_index + 1
            column_number = position - line_starts[line_index] + 1
            line = lines[line_index]
            expanded_line = line.expandtabs(4)
            expanded_prefix = line[:column_number - 1].expandtabs(4)

            print(
                f"\n{line_number}번째 줄, "
                f"{column_number}번째 열:"
            )
            print(expanded_line)
            print(" " * len(expanded_prefix) + "^")
            break


if __name__ == "__main__":
    # 4. 전쟁과 평화 텍스트 파일 읽기
    file_path = Path(__file__).resolve().parent / "war_and_peace.txt"

    with open(file_path, "r", encoding="utf-8-sig") as file:
        text = file.read()

    print("Text length:", len(text), "characters")
    print("File size:", file_path.stat().st_size, "bytes")


    # 5. 실험 조건 설정
    patterns = {
        "Existing": "battle",
        "Non-existing": "zxqvjk"
    }

    algorithms = {
        "Naive": naive_search,
        "KMP": kmp_search,
        "Boyer-Moore": boyer_moore_search
    }

    if args.interactive_search:
        interactive_search(text, algorithms)
        raise SystemExit(0)

    if args.web:
        from web_app import serve_web_app

        serve_web_app(text, algorithms, host=args.host, port=args.port)
        raise SystemExit(0)

    repeat = 3
    results = []
    trials = []


    # 6. 알고리즘 성능 측정
    for case, pattern in patterns.items():

        # 탐색 결과 검증용 기준값
        expected = []
        start = 0

        while True:
            index = text.find(pattern, start)

            if index == -1:
                break

            expected.append(index)
            start = index + 1

        if case == "Existing" and not expected:
            raise ValueError("Existing pattern was not found.")

        if case == "Non-existing" and expected:
            raise ValueError("Non-existing pattern was found.")

        print("\nPattern:", pattern)
        print("Case:", case)

        for name, search_function in algorithms.items():
            times = []
            counts = []

            for trial in range(repeat):

                start_time = time.perf_counter()

                positions, comparisons = search_function(
                    text, pattern
                )

                end_time = time.perf_counter()

                elapsed = (end_time - start_time) * 1000

                # 탐색 결과 정확성 검증
                assert positions == expected, \
                    f"Incorrect search result: {name}"

                times.append(elapsed)
                counts.append(comparisons)

                trials.append([
                    case,
                    pattern,
                    name,
                    trial + 1,
                    elapsed,
                    comparisons,
                    len(positions)
                ])

                print(
                    f"{name} | Trial {trial + 1} | "
                    f"Time: {elapsed:.3f} ms | "
                    f"Comparisons: {comparisons:,}"
                )

            avg_time = sum(times) / repeat
            avg_comparisons = sum(counts) / repeat

            results.append([
                case,
                pattern,
                name,
                avg_time,
                avg_comparisons,
                len(positions)
            ])

            print(
                f"{name} Average: "
                f"{avg_time:.3f} ms, "
                f"{avg_comparisons:,.0f} comparisons"
            )


    # 7. 개별 실험 결과 CSV 저장
    with open("trials.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        writer.writerow([
            "Case",
            "Pattern",
            "Algorithm",
            "Trial",
            "Time(ms)",
            "Comparisons",
            "Matches"
        ])

        writer.writerows(trials)


    # 8. 평균 실험 결과 CSV 저장
    with open("results.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        writer.writerow([
            "Case",
            "Pattern",
            "Algorithm",
            "Average Time(ms)",
            "Average Comparisons",
            "Matches"
        ])

        writer.writerows(results)


    # 9. 비교 그래프 생성
    import matplotlib.pyplot as plt

    names = list(algorithms.keys())
    x = list(range(len(names)))
    width = 0.35

    existing_times = [
        row[3] for row in results
        if row[0] == "Existing"
    ]

    non_existing_times = [
        row[3] for row in results
        if row[0] == "Non-existing"
    ]

    existing_counts = [
        row[4] for row in results
        if row[0] == "Existing"
    ]

    non_existing_counts = [
        row[4] for row in results
        if row[0] == "Non-existing"
    ]


    # 실행 시간 비교 그래프
    plt.figure(figsize=(9, 6))

    plt.bar(
        [i - width / 2 for i in x],
        existing_times,
        width,
        label="Existing"
    )

    plt.bar(
        [i + width / 2 for i in x],
        non_existing_times,
        width,
        label="Non-existing"
    )

    plt.xticks(x, names)
    plt.ylabel("Average Execution Time (ms)")
    plt.title("String Search Execution Time")
    plt.legend()
    plt.tight_layout()
    plt.savefig("execution_time.png", dpi=300)
    plt.close()


    # 문자 대조 횟수 비교 그래프
    plt.figure(figsize=(9, 6))

    plt.bar(
        [i - width / 2 for i in x],
        existing_counts,
        width,
        label="Existing"
    )

    plt.bar(
        [i + width / 2 for i in x],
        non_existing_counts,
        width,
        label="Non-existing"
    )

    plt.xticks(x, names)
    plt.ylabel("Total Character Comparisons")
    plt.title("String Search Character Comparisons")
    plt.ticklabel_format(style="plain", axis="y")
    plt.legend()
    plt.tight_layout()
    plt.savefig("comparisons.png", dpi=300)
    plt.close()

    print("\nExperiment completed.")
    print("Results saved to trials.csv and results.csv.")
    print("Graphs saved to execution_time.png and comparisons.png.")