import sys
sys.path.insert(0, args.ws)
from app import add, mul
assert add(2, 3) == 5, add(2, 3)
assert mul(2, 3) == 6
print("TESTS_OK")