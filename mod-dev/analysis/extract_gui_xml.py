"""只读提取指定 GUI 组件 XML（不写回游戏 pak）。"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import pak_reader  # noqa: E402

PAK = Path(r'D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Content\Paks\pakchunk1-Windows.pak')
OODLE = Path(r'D:\Desktop\Output\.data\oodle-data-shared.dll')
pak_reader.OUT = ROOT / 'build'
pak_reader.OODLE = OODLE.resolve()

WANT = [
    'PCM/Content/Gui/Components/_TitleOption.xml',
    'PCM/Content/Gui/Components/_DropdownOption.xml',
    'PCM/Content/Gui/Components/_DescriptionOption.xml',
    'PCM/Content/Gui/Components/_PageDialboxContainer.xml',
    'PCM/Content/Gui/Components/_Popup.xml',
    'PCM/Content/Gui/Components/_BtnClose.xml',
    'PCM/Content/Gui/Components/ho_option.xml',
    'PCM/Content/Gui/Components/DBCheck_Dialbox.xml',
    'PCM/Content/Gui/Components/inrace_menu_options_popup.xml',
    'PCM/Content/Gui/Components/PopupScoutingFilter.xml',
    'PCM/Content/Gui/Components/_Button1.xml',
]

info, files = pak_reader.inspect(PAK, extra=tuple(WANT))
got = {f['path']: f for f in files if f['path'] in WANT}
for p in WANT:
    f = got.get(p)
    dest = ROOT / 'build/assets' / p
    print(p, 'OK' if (f and dest.exists()) else f'MISSING method={f and f.get("method")} err={f and f.get("extract_error")}',
          dest.stat().st_size if dest.exists() else '')
