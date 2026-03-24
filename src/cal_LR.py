import json

num = 0
steps = ["five", "six", "seven", "eight", "nine"]

for num_steps in steps:
    with open(f"../data/generated/ErrorMWP/GSM8K/{num_steps}_steps.jsonl", "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            item = json.loads(line)   # 每一行转成一个 dict
            if "CO" in item["wrong_types"]:
                num += 1

print(num)