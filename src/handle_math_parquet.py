import pandas as pd
import json
from collections import defaultdict
import re

num_to_word = {
    5: "five",
    6: "six",
    7: "seven",
    8: "eight",
    9: "nine",
}

def count_sentence_periods(text: str) -> int:
    abbreviations = ['e.g.', 'i.e.', 'etc.', 'vs.', 'Mr.', 'Mrs.', 'Dr.']
    for abbr in abbreviations:
        text = text.replace(abbr, abbr.replace('.', ''))
    text = re.sub(r'\.{3,}', '', text)
    text = re.sub(r'(?<=\d)\.(?=\d)', '', text)
    return text.count('.')

def find_boxed_contents(text: str):
    results = []
    target = r"\boxed{"
    start = 0

    while True:
        idx = text.find(target, start)
        if idx == -1:
            break

        i = idx + len(target)
        brace_level = 1
        content = []

        while i < len(text):
            ch = text[i]
            if ch == "{":
                brace_level += 1
                content.append(ch)
            elif ch == "}":
                brace_level -= 1
                if brace_level == 0:
                    results.append("".join(content).strip())
                    break
                content.append(ch)
            else:
                content.append(ch)
            i += 1

        start = idx + len(target)

    return results


def has_consecutive_newlines(solution: str) -> bool:
    return ("\n\n" in solution) or ("\n\n\n" in solution) or ("\n\n\n\n" in solution) or ("\n\n\n\n\n" in solution) or ("\\\\") in solution


df = pd.read_parquet("../data/raw/MATH.parquet")

df_subset = df[["problem", "solution"]]

grouped_data = defaultdict(list)

for _, row in df_subset.iterrows():
    problem = row["problem"]
    solution = row["solution"]

    dot_count = count_sentence_periods(solution)

    if (dot_count in num_to_word):
        boxed_list = find_boxed_contents(solution)
        if len(boxed_list) != 1 or has_consecutive_newlines(solution):
            continue
        final_answer = boxed_list[0]
        new_solution = solution.replace(".", ".\n").rstrip()
        new_solution += f"\n#### {final_answer}"
        grouped_data[dot_count].append({
            "question": problem,
            "answer": new_solution
        })

for dot_count, items in grouped_data.items():
    filename = f"../data/raw/MATH/{num_to_word[dot_count]}_steps.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2, ensure_ascii=False)