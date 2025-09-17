import re
import statistics
import random
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple


#This is where I am reading the colours table from
HTML_FILE = Path("python_class_question.html")


def read_colors_from_html(html_path: Path) -> List[str]:
    #I am grabbing the HTML and pulling out the colours cell from each row
    content = html_path.read_text(encoding="utf-8")
    rows = re.findall(r"<tr>\s*<td>[^<]+</td>\s*<td>(.*?)</td>\s*</tr>", content, flags=re.I | re.S)
    if not rows:
        #If I do not find any rows, I will return an empty list so the rest of the code stays alright
        return []
    colors: List[str] = []
    for row in rows:
        #I am splitting on commas like the table uses, and removing those extra spaces
        parts = [p.strip() for p in row.split(",")]
        colors.extend([p for p in parts if p])
    return colors


def normalize_color(color: str) -> str:
    #I am uppercasing everything and fixing obvious typos from the table
    normalized = color.strip().upper()
    corrections = {
        "BLEW": "BLUE",
        "ARSH": "ASH",
    }
    return corrections.get(normalized, normalized)


def normalize_colors(colors: List[str]) -> List[str]:
    #I am running the normalizer over the whole list
    return [normalize_color(c) for c in colors]


def color_frequencies(colors: List[str]) -> Counter:
    #I am counting how many times each color shows up
    return Counter(colors)


def mean_color(freq: Counter) -> List[str]:
    #I am checking for mean color or average color
    if not freq:
        return []
    total = sum(freq.values())
    unique_count = len(freq)
    desired_frequency = total / unique_count
    closest_distance = None
    closest_colors: List[str] = []
    for color, count in freq.items():
        distance = abs(count - desired_frequency)
        if closest_distance is None or distance < closest_distance:
            closest_distance = distance
            closest_colors = [color]
        elif distance == closest_distance:
            closest_colors.append(color)
    return sorted(closest_colors)


def mode_color(freq: Counter) -> List[str]:
    #I am checking for most frequent color or colors
    if not freq:
        return []
    max_count = max(freq.values())
    return sorted([c for c, n in freq.items() if n == max_count])


def median_color(colors: List[str]) -> List[str]:
    #To get a median on categories, I expand the list in alphabetical order and pick the middle value or values
    if not colors:
        return []
    freq = color_frequencies(colors)
    sorted_by_color = sorted(freq.items(), key=lambda x: x[0])
    expanded: List[str] = []
    for color, count in sorted_by_color:
        expanded.extend([color] * count)
    n = len(expanded)
    mid = n // 2
    if n % 2 == 1:
        return [expanded[mid]]
    return sorted({expanded[mid - 1], expanded[mid]})


def variance_of_colors(freq: Counter) -> float:
    #The variance of the counts says how spread out the color frequencies are
    if not freq:
        return 0.0
    counts = list(freq.values())
    mean_val = statistics.mean(counts)
    return statistics.pvariance(counts, mu=mean_val)


def probability_of_red(freq: Counter) -> float:
    #If I pick a random shirt, how likely will it be RED?
    total = sum(freq.values())
    if total == 0:
        return 0.0
    return freq.get("RED", 0) / total


def save_to_postgres(freq: Counter) -> Tuple[bool, str]:
    #write to Postgres or write a CSV file next to the script as a fallback if Postgress is unavailable
    try:
        #I am importing psycopg2 which is the Postgres driver. The pyright ignore note tells the type checker not to warn if the module is not installed.
        import psycopg2    # pyright: ignore[reportMissingModuleSource]
        import os

        conn = psycopg2.connect(
            dbname=os.getenv("PGDATABASE", "bincom"),
            user=os.getenv("PGUSER", "postgres"),
            password=os.getenv("PGPASSWORD", ""),
            host=os.getenv("PGHOST", "localhost"),
            port=int(os.getenv("PGPORT", "5432")),
        )
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS color_frequencies (
                color TEXT PRIMARY KEY,
                frequency INTEGER NOT NULL
            )
            """
        )
        for color, count in freq.items():
            cur.execute(
                """
                INSERT INTO color_frequencies(color, frequency) VALUES (%s, %s)
                ON CONFLICT (color) DO UPDATE SET frequency = EXCLUDED.frequency
                """,
                (color, count),
            )
        conn.commit()
        cur.close()
        conn.close()
        return True, "Saved to PostgreSQL"
    except Exception as exc:
        #This is a fallback so you the reader can still see saved results without setting up a database
        try:
            fallback_path = Path("color_frequencies.csv")
            with fallback_path.open("w", encoding="utf-8") as f:
                f.write("color,frequency\n")
                for color, count in sorted(freq.items()):
                    f.write(f"{color},{count}\n")
            return False, f"PostgreSQL unavailable. Saved CSV at {fallback_path.resolve()} ({exc})"
        except Exception as exc2:
            return False, f"Failed to save to PostgreSQL and CSV: {exc2} (original: {exc})"


def recursive_binary_search(sorted_numbers: List[int], target: int) -> int:
    #I am using recursion binary search
    def _search(left: int, right: int) -> int:
        if left > right:
            return -1
        mid = (left + right) // 2
        if sorted_numbers[mid] == target:
            return mid
        if sorted_numbers[mid] < target:
            return _search(mid + 1, right)
        return _search(left, mid - 1)

    return _search(0, len(sorted_numbers) - 1)


def generate_random_4bit_and_to_base10() -> Tuple[str, int]:
    #I am making four random bits and parsing them as base two
    bits = "".join(str(random.randint(0, 1)) for _ in range(4))
    return bits, int(bits, 2)


def sum_first_fifty_fibonacci() -> int:
    #I am iterating through the sequence and keeping a running sum
    a, b = 0, 1
    total = 0
    for _ in range(50):
        total += a
        a, b = b, a + b
    return total


def main() -> None:
    #I am parsing the HTML and computing the shirt color statistics
    colors_raw = read_colors_from_html(HTML_FILE)
    colors = normalize_colors(colors_raw)
    freq = color_frequencies(colors)

    mean_colors = mean_color(freq)
    mode_colors = mode_color(freq)
    median_colors = median_color(colors)
    variance_val = variance_of_colors(freq)
    prob_red = probability_of_red(freq)

    saved, save_msg = save_to_postgres(freq)

    bits, base10 = generate_random_4bit_and_to_base10()
    fib_sum = sum_first_fifty_fibonacci()

    print("Colours parsed:", len(colors))
    print("Unique colours:", len(freq))
    print("Frequencies:")
    for c, n in sorted(freq.items()):
        print(f"  {c}: {n}")
    print("Mean colour(s):", ", ".join(mean_colors) or "N/A")
    print("Mode colour(s):", ", ".join(mode_colors) or "N/A")
    print("Median colour(s):", ", ".join(median_colors) or "N/A")
    print("Variance of counts:", round(variance_val, 6))
    print("P(RED):", round(prob_red, 6))
    print("Persistence:", save_msg)

    #This is the recursive binary search algorithm
    numbers_example = sorted([3, 8, 2, 5, 9, 1, 7])
    idx = recursive_binary_search(numbers_example, 5)
    print("Binary search in", numbers_example, "for 5 -> index", idx)

    #Optional interactive search (You can skip if you dont want to do it)
    try:
        raw_list = input("Enter a list of numbers (comma-separated) for recursive search [press Enter to skip]: ").strip()
        if raw_list:
            nums = sorted(int(x) for x in raw_list.split(",") if x.strip())
            target_str = input("Enter a target number: ").strip()
            target = int(target_str)
            pos = recursive_binary_search(nums, target)
            print("Your sorted list:", nums)
            print(f"Target {target} found at index:", pos)
    except Exception:
        #If input is not available (for example, running non-interactively), I will just move on
        pass

    print("Random 4-bit:", bits, "=> base10:", base10)
    print("Sum of first 50 Fibonacci numbers:", fib_sum)


if __name__ == "__main__":
    main()

 #Thank you for staying till the end --- Pascal Ezeke
