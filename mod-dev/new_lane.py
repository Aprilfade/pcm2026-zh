"""从 base 母版复制出一份 lane 工作副本：py -3.12 mod-dev/new_lane.py W01"""
import shutil
import sys
from pathlib import Path

DEV = Path(__file__).resolve().parent
BASE = DEV / 'base'
LANES = DEV / 'lanes'


def main():
    if len(sys.argv) != 2 or not sys.argv[1].strip():
        raise SystemExit('用法: py -3.12 mod-dev/new_lane.py <Lane名，如 W01>')
    name = sys.argv[1].strip()
    dst = LANES / name
    if dst.exists():
        raise SystemExit(f'已存在: {dst}')
    LANES.mkdir(exist_ok=True)
    shutil.copytree(BASE, dst, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.pytest_cache'))
    print(f'已创建: {dst}')
    print(f'验证: cd "{dst}" && py -3.12 -m unittest tests.test_nego_mod tests.test_challenge_mod tests.test_supermod')


if __name__ == '__main__':
    main()
