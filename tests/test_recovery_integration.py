import tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path
from api.index import build_state, recovery
from src.integrations.revenue_recovery import load_recovery_snapshot

class RecoveryIntegrationTests(unittest.TestCase):
    def test_control_plane_separates_recovery_value_from_revenue(self):
        state=build_state()
        self.assertIn('revenue_recovery',state)
        self.assertTrue(state['guardrails']['recovery_value_is_not_revenue'])
        self.assertEqual(state['revenue_recovery']['metrics']['verified_recovered_revenue'],0)
        self.assertEqual(state['verified_revenue']['gross_revenue'],0)

    def test_recovery_endpoint_is_read_only_snapshot(self):
        data=recovery()
        self.assertEqual(data['source'],'revenue-recovery')
        self.assertFalse(data['privacy']['customer_pii_included'])

    def test_missing_snapshot_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            data=load_recovery_snapshot(Path(td)/'missing.json')
            self.assertFalse(data['available'])
            self.assertEqual(data['metrics']['recoverable_value_identified'],0)

if __name__=='__main__':unittest.main()


class RevenueFeedStateTests(unittest.TestCase):
    def test_connected_feed_reports_net_of_refunds(self):
        from unittest.mock import patch
        from src.core.command_router import route_command
        feed = {'status': 'webhook_receipts_only', 'scope': 'productized_ai', 'gross_revenue': 98.0,
                'net_revenue': 0.0, 'refunds': 98.0, 'observed_at': '2026-11-28T00:00:00Z'}
        with patch('api.index.load_revenue_feed', return_value=feed):
            state = build_state()
        self.assertEqual(state['verified_revenue']['net_revenue'], 0.0)
        reply = route_command('status report', state).reply
        self.assertIn('$0.00 verified revenue', reply)
