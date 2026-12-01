"""pytest uchun umumiy sozlama.

`telegram_userbot/` papkasini import yo'liga qo'shadi, shuning uchun
testlar ichida `from app.domain... import ...` deb yozish kifoya.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
