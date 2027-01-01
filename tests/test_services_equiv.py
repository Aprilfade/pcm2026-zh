'''Offline bytecode and mock execution checks for shared VM services.'''
import struct
import unittest
from pathlib import Path
from unittest.mock import Mock

from supermod import services, vm_asm as vm
from supermod.core import ChkImage

CHK = Path(__file__).resolve().parents[1] / 'build' / 'pcm_cxe_chk.bin'


def _int(value):
    return lambda a: a.imm(value)


def _instructions(a):
    return [ins for _, ins in vm.decode_linear(a.finish(0))]


def _call(ext, argc):
    return struct.pack('<BIH', 0x0F, ext, argc)


class ServicesTests(unittest.TestCase):
    def test_public_emitters(self):
        for name in ('news_row', 'news_tag', 'sentinel_find', 'sentinel_skip_current',
                     'sentinel_write', 'db_sync', 'budget_set'):
            with self.subTest(name=name):
                self.assertIn(name, dir(services))
                self.assertTrue(callable(getattr(services, name)))

    def test_db_sync_consumes_result(self):
        a = vm.Asm()
        services.db_sync(a)
        self.assertEqual(_instructions(a), [
            struct.pack('<BII', 0x02, vm.GLOB_DB, 4), _call(vm.EXT_DB_SYNC, 1), b'\x01',
        ])


@unittest.skipUnless(CHK.is_file(), 'needs local pcm_cxe_chk.bin')
class ServicesEquivTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_challenge_vm import MockVM

        cls.machine = MockVM
        cls.info = ChkImage(CHK.read_bytes()).info
        strings = {}
        for sid in range(cls.info.str_count):
            text = cls.info.get_string(sid)
            if text:
                strings.setdefault(text, sid)
            if len(strings) == 3:
                break
        cls.key, cls.row, cls.const = strings.values()

    def _run(self, a, *, rows=(), env=None):
        # MockVM stops on a tail jump. Synthetic rows use one-based keys.
        stop = 0x7FFFFFFF
        a.jmp(stop)
        db = {name: {'idcol': None, 'rows': []} for name in (
            'DYN_news', 'DYN_news_tag', 'GAM_procyclist_data', 'DYN_team')}
        db['GAM_procyclist_data']['rows'] = list(rows)
        db['DYN_team']['rows'] = [{}]
        m = self.machine(bytes(vm.CODE_BASE) + a.finish(0), 0, db, self.info)
        m.env.update({self.info.get_string(k): str(v) for k, v in (env or {}).items()})
        m._ext = Mock(wraps=m._ext)
        m.run(max_steps=256, stop_at=stop)
        self.assertEqual(m.stack, [])
        return m

    def test_news_row_shape_and_values(self):
        a = vm.Asm()
        services.news_row(a, self.info, self.key, _int(101), _int(202))
        ins = _instructions(a)
        self.assertIn(_call(205, 3), ins)
        self.assertIn(_call(1234, 0), ins)
        columns = []
        for i, op in enumerate(ins):
            if op == _call(vm.EXT_JOIN, 2):
                operand = ins[i - 1]
                value, = struct.unpack_from('<I', operand, 1)
                if operand[0] == 0x02:
                    self.assertEqual(operand[6], 0)
                    kind, value = self.info.global_slot(value)
                    self.assertEqual(kind, 2)
                else:
                    self.assertEqual(operand[0], 0x04)
                columns.append(value)
        self.assertEqual(columns, [0x170B, 0x170C, 0x1703, 0x1705])
        m = self._run(a)
        self.assertEqual(m.db['DYN_news']['rows'], [{
            'gene_strID_formatedObject': 101, 'gene_strID_formated_string': 202,
            'fkIDnews_type': 6, 'gene_i_date': m.year * 10000 + m.month * 100 + 1,
        }])

    def test_news_tag_scratch_storage(self):
        for sid in (None, self.row):
            with self.subTest(tag_sid=sid):
                a = vm.Asm()
                services.news_tag(a, self.info, _int(7), self.const,
                                  lambda x: x.string(self.key), bit=3, tag_sid=sid)
                ins = _instructions(a)
                frame = [op[0] for op in ins if op[0] in (0x17, 0x02) and op[6] == 1
                         and struct.unpack_from('<I', op, 1)[0] == 1]
                self.assertEqual(frame, [0x17] + [0x02] * 4 if sid is None else [])
                m = self._run(a)
                self.assertEqual(m.env, {} if sid is None else {self.info.get_string(sid): '1'})
                calls = [c.args[0] for c in m._ext.call_args_list]
                self.assertEqual(calls.count(vm.EXT_GET_ENV), 0 if sid is None else 4)
                self.assertEqual(m.db['DYN_news_tag']['rows'], [{
                    'fkIDnews': 7, 'name': self.info.get_string(self.const),
                    'value': self.info.get_string(self.key), 'bit': 3,
                }])

    def test_sentinel_find_normalizes_miss(self):
        for hit in (False, True):
            with self.subTest(hit=hit):
                a = vm.Asm()
                services.sentinel_find(a, self.info, self.key, self.const, self.row)
                # SZ_FIND is 236; 241 is SZ_GET in this build.
                self.assertIn(_call(236, 3), _instructions(a))
                rows = [{'CONSTANT': self.info.get_string(self.const)}] if hit else []
                m = self._run(a, rows=rows, env={self.key: 8, self.row: 9})
                self.assertEqual(m.env, {self.info.get_string(s): str(int(hit))
                                         for s in (self.key, self.row)})

    def test_sentinel_skip_only_current_year(self):
        for row, year, skipped in ((0, 2026, False), (1, 2025, False), (1, 2026, True)):
            with self.subTest(row=row, year=year):
                a = vm.Asm()
                services.sentinel_skip_current(a, self.info, self.row, _int(2026), 'done')
                services.db_sync(a)  # Observable fall-through marker.
                a.label('done')
                m = self._run(a, rows=[{'value': year}], env={self.row: row})
                self.assertEqual(m.synced, int(not skipped))

    def test_sentinel_write_creates_only_on_miss(self):
        for row in (0, 2):
            with self.subTest(row=row):
                a = vm.Asm()
                services.sentinel_write(a, self.info, self.const, _int(2026), self.row)
                rows = [{}, {'CONSTANT': 'existing', 'value': 2025}] if row else [{}]
                m = self._run(a, rows=rows, env={self.row: row})
                calls = [c.args[0] for c in m._ext.call_args_list]
                self.assertEqual(calls.count(vm.EXT_DB_ADD_ROW), int(row == 0))
                self.assertEqual(m.env[self.info.get_string(self.row)], '2')
                name = 'existing' if row else self.info.get_string(self.const)
                self.assertEqual(m.db['GAM_procyclist_data']['rows'],
                                 [{}, {'CONSTANT': name, 'value': 2026}])

    def test_budget_write_before_callback_and_sync(self):
        a = vm.Asm()
        services.budget_set(a, self.info, _int(1), _int(500),
                            before_sync=lambda x: vm.env_set_int(x, self.key, _int(42)))
        m = self._run(a)
        calls = [c.args for c in m._ext.call_args_list]
        self.assertEqual([ext for ext, args in calls], [
            vm.EXT_JOIN, vm.EXT_JOIN_I_SET, vm.EXT_ITOA, vm.EXT_SET_ENV, vm.EXT_DB_SYNC,
        ])
        self.assertEqual(calls[0][1][1], 0x2C36)
        self.assertEqual(m.db['DYN_team']['rows'], [{'value_i_budget': 500}])
        self.assertEqual(m.env, {self.info.get_string(self.key): '42'})
