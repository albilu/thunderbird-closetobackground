import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "native"))
from recovery import TrayRecovery


class RecoveryTests(unittest.TestCase):
    def test_startup_without_a_tray_never_defers_restoration(self):
        policy = TrayRecovery()
        self.assertFalse(policy.recovering(False, False, 0))
        self.assertFalse(policy.recovering(False, True, 1))

    def test_lock_signal_can_follow_tray_loss_and_unlock_gets_a_fresh_grace(self):
        policy = TrayRecovery()
        policy.recovering(True, False, 0)
        self.assertTrue(policy.recovering(False, False, 1))
        self.assertTrue(policy.recovering(False, True, 1.3))
        self.assertTrue(policy.recovering(False, True, 3600))
        self.assertTrue(policy.recovering(False, False, 3601))
        self.assertTrue(policy.recovering(False, False, 3603.9))
        self.assertFalse(policy.recovering(False, False, 3604))
        self.assertFalse(policy.recovering(False, True, 3605))

    def test_reconnection_cancels_the_deadline_and_later_loss_is_independent(self):
        policy = TrayRecovery()
        policy.recovering(True, False, 0)
        self.assertTrue(policy.recovering(False, False, 1))
        self.assertFalse(policy.recovering(True, False, 2))
        self.assertFalse(policy.recovering(True, False, 30))
        self.assertTrue(policy.recovering(False, False, 31))
        self.assertFalse(policy.recovering(False, False, 34))

    def test_a_desktop_connection_failure_cancels_recovery_even_while_locked(self):
        policy = TrayRecovery()
        policy.recovering(True, False, 0)
        self.assertTrue(policy.recovering(False, True, 1))
        policy.reset()
        self.assertFalse(policy.recovering(False, True, 2))


if __name__ == "__main__":
    unittest.main()
