"""Testes do modelo lunar do Moony (sem abrir a interface Tkinter)."""
import math
import sys
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

# main.py importa tkinter no topo; stub mínimo para testar só a lógica.
tk = types.ModuleType("tkinter")
tk.Canvas = object
for sub in ("messagebox", "simpledialog", "ttk"):
    mod = types.ModuleType(f"tkinter.{sub}")
    setattr(tk, sub, mod)
    sys.modules[f"tkinter.{sub}"] = mod
sys.modules["tkinter"] = tk
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import main  # noqa: E402


class LunarModelTests(unittest.TestCase):
    def test_epoch_is_new_moon(self):
        self.assertAlmostEqual(main.lunar_age(main.NEW_MOON_EPOCH), 0.0, places=9)
        self.assertEqual(main.phase_name(main.phase_fraction(main.NEW_MOON_EPOCH)), "Lua Nova")

    def test_full_moon_half_cycle_later(self):
        moment = main.NEW_MOON_EPOCH + timedelta(days=main.SYNODIC_MONTH / 2)
        self.assertAlmostEqual(main.phase_fraction(moment), 0.5, places=9)
        self.assertEqual(main.phase_name(0.5), "Lua Cheia")
        self.assertAlmostEqual(main.illumination(0.5), 1.0, places=12)

    def test_illumination_bounds(self):
        self.assertAlmostEqual(main.illumination(0.0), 0.0, places=12)
        self.assertAlmostEqual(main.illumination(0.25), 0.5, places=12)
        for i in range(101):
            value = main.illumination(i / 100)
            self.assertGreaterEqual(value, 0.0)
            self.assertLessEqual(value, 1.0)

    def test_phase_name_windows(self):
        self.assertEqual(main.phase_name(0.024), "Lua Nova")
        self.assertEqual(main.phase_name(0.25), "Quarto Crescente")
        self.assertEqual(main.phase_name(0.75), "Quarto Minguante")
        self.assertEqual(main.phase_name(0.9), "Lua Minguante")
        self.assertEqual(main.phase_name(0.99), "Lua Nova")

    def test_age_wraps_and_accepts_naive_datetime(self):
        moment = main.NEW_MOON_EPOCH + timedelta(days=main.SYNODIC_MONTH * 10 + 3)
        self.assertAlmostEqual(main.lunar_age(moment), 3.0, places=6)
        naive = datetime(2026, 12, 19, 12, 0)
        self.assertGreaterEqual(main.lunar_age(naive), 0.0)
        self.assertLess(main.lunar_age(naive), main.SYNODIC_MONTH)

    def test_next_events_are_future_sorted_and_named(self):
        moment = datetime(2026, 12, 19, tzinfo=timezone.utc)
        events = main.next_lunar_events(moment, amount=4)
        self.assertEqual(len(events), 4)
        self.assertTrue(all(when > moment for when, _ in events))
        self.assertEqual([w for w, _ in events], sorted(w for w, _ in events))
        valid = {name for _, name in main.KEY_PHASES}
        self.assertTrue(all(name in valid for _, name in events))
        # Quartos consecutivos distam ~1/4 do mês sinódico.
        gap = (events[1][0] - events[0][0]).total_seconds() / 86400
        self.assertAlmostEqual(gap, main.SYNODIC_MONTH / 4, delta=0.01)


if __name__ == "__main__":
    unittest.main()
