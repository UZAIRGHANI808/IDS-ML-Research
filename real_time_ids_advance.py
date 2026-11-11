"""Experimental connection summaries. No payload content or IPs are persisted."""
from datetime import datetime, timezone
from pathlib import Path
import time
import joblib
import pandas as pd
from scapy.all import sniff, IP, IPv6, TCP, UDP, ICMP
from events import initialize_db, save_event

BASE = Path(__file__).resolve().parent
IDLE_SECONDS = 10
MAX_SECONDS = 60
MAX_FLOWS = 10000

class FlowTracker:
    def __init__(self, model, emit):
        self.model, self.emit, self.flows = model, emit, {}

    def finish(self, key):
        flow = self.flows.pop(key)
        features = {'duration': round(max(0, flow['last'] - flow['start']), 3), 'protocol_type': flow['protocol'], 'src_bytes': flow['src_bytes'], 'dst_bytes': flow['dst_bytes']}
        prediction = 'attack' if self.model.predict(pd.DataFrame([features]))[0] else 'normal'
        self.emit(datetime.fromtimestamp(flow['last'], timezone.utc).isoformat(timespec='seconds'), flow['protocol'], features['duration'], flow['src_bytes'], flow['dst_bytes'], prediction)

    def expire(self, now, all_flows=False):
        for key, flow in list(self.flows.items()):
            if all_flows or now - flow['last'] >= IDLE_SECONDS or now - flow['start'] >= MAX_SECONDS:
                self.finish(key)

    def packet(self, packet):
        network = packet.getlayer(IP) or packet.getlayer(IPv6)
        if network is None:
            return
        if TCP in packet:
            transport, protocol = packet[TCP], 'tcp'
        elif UDP in packet:
            transport, protocol = packet[UDP], 'udp'
        elif ICMP in packet:
            transport, protocol = packet[ICMP], 'icmp'
        else:
            return
        src = (network.src, getattr(transport, 'sport', 0))
        dst = (network.dst, getattr(transport, 'dport', 0))
        key = (protocol, tuple(sorted((src, dst))))
        now = float(packet.time)
        if key not in self.flows:
            if len(self.flows) >= MAX_FLOWS:
                self.finish(min(self.flows, key=lambda k: self.flows[k]['last']))
            self.flows[key] = {'start': now, 'last': now, 'source': src, 'protocol': protocol, 'src_bytes': 0, 'dst_bytes': 0}
        flow = self.flows[key]
        flow['last'] = now
        flow['src_bytes' if src == flow['source'] else 'dst_bytes'] += len(bytes(transport.payload))
        if protocol == 'tcp' and int(transport.flags) & 4:
            self.finish(key)

def main():
    model = joblib.load(BASE / 'live_model.pkl')
    initialize_db()
    tracker = FlowTracker(model, save_event)
    print('Experimental live capture started. Press Ctrl+C to stop.', flush=True)
    try:
        while True:
            sniff(prn=tracker.packet, store=False, timeout=5)
            tracker.expire(time.time())
    except KeyboardInterrupt:
        tracker.expire(time.time(), all_flows=True)
        print('Capture stopped.', flush=True)

if __name__ == '__main__':
    main()
