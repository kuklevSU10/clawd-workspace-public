import json, numpy as np

with open(r"C:\Users\kuklev.d.s\clawd\tools\avr_names.json", encoding="utf-8") as f:
    avr_names = json.load(f)
with open(r"C:\Users\kuklev.d.s\clawd\tools\vor_positions.json", encoding="utf-8") as f:
    vor_positions = json.load(f)

avr_embs = np.load(r"C:\Users\kuklev.d.s\clawd\tools\avr_embs.npz")["embs"]
avr_norm = avr_embs / (np.linalg.norm(avr_embs, axis=1, keepdims=True) + 1e-9)
vor_embs = np.load(r"C:\Users\kuklev.d.s\clawd\tools\vor_embs.npz")["embs"]
vor_norm = vor_embs / (np.linalg.norm(vor_embs, axis=1, keepdims=True) + 1e-9)

scores = vor_norm @ avr_norm.T
best_scores = scores.max(axis=1)

price_positions = [p for p in vor_positions if not p.get("is_header")]
n = len(price_positions)

print("=== Распределение совпадений ===")
for t in [0.30, 0.40, 0.50, 0.60, 0.70, 0.80]:
    matched = int((best_scores >= t).sum())
    print(f"  threshold={t:.2f}: {matched}/{n} = {100*matched/n:.0f}%")

print()
print("=== Топ-5 совпадений для первых 5 позиций ВОР ===")
for i in range(5):
    pos = price_positions[i]
    top5_idx = np.argsort(scores[i])[-5:][::-1]
    print(f"ВОР: {pos['name'][:50]}")
    for j in top5_idx:
        sc = float(scores[i, j])
        print(f"  {sc:.2f} -> {avr_names[j][:55]}")
    print()
