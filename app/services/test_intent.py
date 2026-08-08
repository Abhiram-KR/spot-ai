import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services.intent_engine import detect_intent

query = "Plan a trip to Munar of budget 10000rs on nov 12"

result = detect_intent(query)

print(result)