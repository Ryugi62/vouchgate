"""pytest가 어느 위치에서 불려도 저장소 루트(domain/)를 import 경로에 넣는다."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
