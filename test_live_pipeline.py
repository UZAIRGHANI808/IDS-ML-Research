import unittest
from scapy.all import IP, TCP, Raw
from real_time_ids_advance import FlowTracker
import app

class RecordingModel:
    def predict(self, features):
        self.features = features.iloc[0].to_dict()
        return [1]

class PipelineTests(unittest.TestCase):
    def test_bidirectional_flow_and_expiration(self):
        model, emitted = RecordingModel(), []
        tracker = FlowTracker(model, lambda *args: emitted.append(args))
        first = IP(src='192.0.2.1', dst='192.0.2.2') / TCP(sport=1234, dport=80) / Raw(b'hello')
        second = IP(src='192.0.2.2', dst='192.0.2.1') / TCP(sport=80, dport=1234) / Raw(b'ok')
        first.time, second.time = 100, 103
        tracker.packet(first)
        tracker.packet(second)
        tracker.expire(114)
        self.assertEqual(model.features, {'duration': 3.0, 'protocol_type': 'tcp', 'src_bytes': 5, 'dst_bytes': 2})
        self.assertEqual(emitted[0][-1], 'attack')
        self.assertFalse(tracker.flows)

    def test_dashboard_renders(self):
        app.app.testing = True
        response = app.app.test_client().get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Live connection predictions', response.data)
        self.assertIn(b'Separate test dataset', response.data)

if __name__ == '__main__':
    unittest.main()
