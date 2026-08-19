import json
from collections import Counter

send_counts = Counter()

with open("./traces/my_experiment.jsonl") as f:
    for line in f:
        event = json.loads(line)
        agent = event.get("agent", "")
        if event.get("kind") == "send" and agent.startswith("buyer"):
            send_counts[agent] += 1

# 統計每個 buyer 發送次數的分布
dist = Counter(send_counts.values())
print("每個 buyer 發送次數 → 有幾個 buyer 是這個次數:")
for count, num_buyers in sorted(dist.items()):
    print(f"  發送 {count} 次的 buyer,有 {num_buyers} 個")

total_buyers = len(send_counts)
print(f"\n總共統計到 {total_buyers} 個有發送過訊息的 buyer(理論上應該有 50 個)")
