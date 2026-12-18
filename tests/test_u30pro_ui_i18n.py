"""The touch UI's English table (devices/u30pro/native/tools/ui/i18n.h): runs everywhere, no compiler needed.

Every TR("...") format in the UI sources has a translation, each translation keeps the printf conversions of its
Chinese key in the same order (snprintf gets the same arguments in both languages), and English text uses only
characters the text fonts carry (ASCII and the · … ‹ ° the Chinese strings already use).
"""
import re
import os
import subprocess
import tempfile
from pathlib import Path
import unittest

from helpers import TOP

UI = TOP / 'devices/u30pro/native/tools'
PAIR = re.compile(r'\{\s*"((?:[^"\\]|\\.)*)"\s*,\s*"((?:[^"\\]|\\.)*)"\s*\}')
CONV = re.compile(r'%[-+ #0]*\d*(?:\.\d+)?(?:hh|h|ll|l|z)?[diouxXeEfgGcs%]')


def table():
    text = (UI / 'ui/i18n.h').read_text(encoding='utf-8')
    body = text[text.index('tr_table[] = {'):]
    return PAIR.findall(body[:body.index('\n};')])


class TouchUiTranslations(unittest.TestCase):
    def test_keys_unique_and_formats_match(self):
        pairs = table()
        self.assertGreater(len(pairs), 200)
        keys = [k for k, _ in pairs]
        self.assertEqual(len(keys), len(set(keys)), 'duplicate Chinese key')
        for zh, en in pairs:
            self.assertTrue(en, zh)
            self.assertEqual(CONV.findall(zh), CONV.findall(en), zh)

    def test_english_uses_font_characters(self):
        for zh, en in table():
            self.assertTrue(all(' ' <= ch <= '~' or ch in '·…‹°' for ch in en), en)

    def test_every_tr_format_is_translated(self):
        keys = {k for k, _ in table()}
        sources = [UI / 'u30pro_ui.c', *sorted((UI / 'ui').glob('*.h'))]
        for path in sources:
            for literal in re.findall(r'\bTR\("((?:[^"\\]|\\.)*)"\)', path.read_text(encoding='utf-8')):
                if re.search('[一-鿿]', literal):
                    self.assertIn(literal, keys, f'{path.name}: {literal}')

    def test_language_shared_with_luci(self):
        text = (UI / 'ui/i18n.h').read_text(encoding='utf-8')
        self.assertIn('{ "en", "zh_cn" }', text)
        self.assertIn('luci.main.lang', (UI / 'ui/bus.h').read_text(encoding='utf-8'))
        self.assertIn("uci set luci.main.lang='zh_cn'", (TOP / 'tools/u30pro-package.py').read_text(encoding='utf-8'))
        for init in (TOP / 'devices/u30pro/overlay/etc/init.d/u30pro-panel',
                     TOP / 'devices/u30pro/native/ui/native-control/overlay/etc/init.d/u30pro-panel'):
            self.assertIn('procd_add_reload_trigger u30pro_native_control luci', init.read_text(encoding='utf-8'))



@unittest.skipUnless(os.name == 'posix', 'native C UI requires POSIX')
class RenderLanguages(unittest.TestCase):
    def test_real_renderer_and_language_action_preserve_user_text(self):
        source = r"""
#define UI_HOST
#define main screen_main
#include "u30pro_ui.c"
#undef main
#include <assert.h>
int main(void) {
 ui_init_canvases();D.feed_ok=1;g_ms=vclock=10000;last_act=g_ms;
 assert(lang_from_code("zh_cn")==LANG_ZH && lang_from_code("zh-Hans")==LANG_ZH);
 assert(lang_from_code("en")==LANG_EN);
 ui_lang=LANG_EN;assert(!strcmp(TR("系统"),"System"));
 UI_VERBATIM(assert(!strcmp(TR("系统"),"系统")));
 assert(!tr_verbatim);
 for(int lang=0;lang<NLANG;lang++) {
  ui_lang=lang;char b[96];fmt_duration(3661,b,sizeof b);assert(b[0]);
  tr_date(b,sizeof b,11,15,"周二");assert(strstr(b,lang==LANG_EN?"Dec":"月"));
  for(int pg=0;pg<4;pg++){page=pg;fn_sub=-1;compose();}
  for(int sub=0;sub<NFN_BUILTIN;sub++){page=PG_FUNC;fn_sub=sub;compose();}
 }
 ui_lang=LANG_ZH;do_action(H_LANG);assert(ui_lang==LANG_EN);
 do_action(H_LANG);assert(ui_lang==LANG_ZH);
 return 0;
}
"""
        with tempfile.TemporaryDirectory(prefix='screen-language-') as directory:
            root=Path(directory);c=root/'test.c';exe=root/'test';c.write_text(source)
            subprocess.run(['cc','-std=gnu11','-O1','-I'+str(UI),str(c),'-lm','-o',str(exe)],check=True)
            subprocess.run([str(exe)],check=True,capture_output=True)

if __name__ == '__main__':
    unittest.main()
