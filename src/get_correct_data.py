import json
import random

input_file = "../data/raw/GSM8K/nine_steps.jsonl"
output_file = "../data/generated/CorrectMWP/GSM8K/nine_steps.jsonl"

# 读取 jsonl 文件
data = []
with open(input_file, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            data.append(json.loads(line))

sampled_data = random.sample(data, 35)

# 处理后写入新的 jsonl 文件
with open(output_file, "w", encoding="utf-8") as f:
    for item in sampled_data:
        new_item = {
            "question": item.get("question", ""),
            "original_solution": item.get("answer", ""),
            "original_answer": "",
            "number_root_errors": 0,
            "transformed_solution": "",
            "transformed_answer": "",
            "wrong_steps": [],
            "root_errors": [],
            "error_chains": [],
            "description": "The solution is correct."
        }
        f.write(json.dumps(new_item, ensure_ascii=False) + "\n")

# print(f"原始条目数: {len(data)}")
# print(f"抽取条目数: {len(sampled_data)}")
# print(f"已保存到: {output_file}")