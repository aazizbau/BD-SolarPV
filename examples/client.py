from pathlib import Path

from bdsolar import simulate

result = simulate(Path(__file__).with_name("dhaka.json"), offline=True)
print(result.summary)
result.export("outputs/client")
