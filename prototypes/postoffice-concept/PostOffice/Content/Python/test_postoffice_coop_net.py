# PROTOTYPE - NOT FOR PRODUCTION
"""Run with Unreal's Python interpreter, outside the editor. Uses only loopback."""

import time
import unittest
from unittest.mock import Mock

import postoffice_coop_net as net


LOOPBACK = "127.0.0.1"
CODE = "0123456789abcdef" * 2


class LinkTests(unittest.TestCase):
    """Exercise the real TCP path with a controllable liveness clock."""

    def setUp(self):
        self.now = 10.0
        self.host = self.link(True, 0)
        self.to_host = []
        self.to_guest = []

    def link(self, host, port, code=CODE):
        endpoint = net.Link(host, LOOPBACK, port, code, clock=lambda: self.now)
        self.addCleanup(endpoint.close)
        return endpoint

    def pump(self, until):
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            self.to_host.extend(self.host.poll())
            self.to_guest.extend(self.guest.poll())
            if until():
                return
            time.sleep(0.001)
        self.fail((self.host.status, self.guest.status))

    def connect(self):
        self.guest = self.link(False, self.host.port)
        self.pump(lambda: self.host.connected and self.guest.connected)

    def test_private_address_and_code_required_before_binding(self):
        for address in ("0.0.0.0", "8.8.8.8", "localhost", "::1", "224.0.0.1"):
            with self.subTest(address=address), self.assertRaises(ValueError):
                net.Link(True, address, 0, CODE)
        for code in ("", "1234", "x" * 32):
            with self.subTest(code=code), self.assertRaises(ValueError):
                net.Link(True, LOOPBACK, 0, code)

    def test_wrong_code_cannot_send_then_valid_guest_can_join(self):
        self.guest = self.link(False, self.host.port, "a" * 32)
        self.pump(lambda: self.host.status == net.BAD_CODE)
        self.assertFalse(self.guest.send({"type": "sell"}))
        self.assertEqual(self.host.generation, 0)
        self.assertEqual(self.to_host, [])
        self.guest.close()
        self.connect()
        self.assertEqual(self.host.generation, 1)

    def test_ordered_duplex_messages_including_fragmented_state(self):
        self.connect()
        commands = [{"type": "action", "index": i} for i in range(50)]
        state = {"type": "state", "label": "Gişe 2", "payload": "x" * 150000}
        for message in commands:
            self.assertTrue(self.guest.send(message))
        self.assertTrue(self.host.send(state))
        self.pump(lambda: len(self.to_host) == len(commands) and self.to_guest)
        self.assertEqual(self.to_host, commands)
        self.assertEqual(self.to_guest, [state])
        self.assertEqual(self.guest.tx_bytes["action"], self.host.rx_bytes["action"])
        self.assertEqual(self.host.tx_bytes["state"], self.guest.rx_bytes["state"])

    def test_graceful_departure_allows_new_guest(self):
        self.connect()
        self.guest.close()
        self.pump(lambda: not self.host.connected)
        self.assertFalse(self.host.send({"type": "state"}))
        self.connect()
        self.assertEqual(self.host.generation, 2)

    def test_extra_guest_cannot_evict_connected_player(self):
        self.connect()
        other = self.link(False, self.host.port)
        other.poll()
        self.pump(lambda: not other.poll() and other.status == "Bağlantı kesildi")
        self.assertTrue(self.host.connected and self.guest.connected)
        self.assertEqual(other.generation, 0)

    def test_aborted_pending_accept_does_not_disrupt_live_connection(self):
        self.connect()
        self.host._listener = Mock(wraps=self.host._listener)
        self.host._listener.accept.side_effect = ConnectionAbortedError()
        self.host.poll()
        self.assertTrue(self.host.connected)

    def test_idle_heartbeat_is_hidden_and_keeps_both_peers_alive(self):
        self.connect()
        for _ in range(int(2 * net.TIMEOUT / net.HEARTBEAT)):
            self.now += net.HEARTBEAT
            self.pump(lambda: self.host._last_rx == self.guest._last_rx == self.now)
        self.assertEqual(self.to_host + self.to_guest, [])
        self.assertEqual((self.host.generation, self.guest.generation), (1, 1))

    def test_bad_frame_length_drops_guest_before_allocating_payload(self):
        self.connect()
        self.guest._peer.sendall(net.HEADER.pack(net.VERSION, 2**32 - 1))
        self.pump(lambda: not self.host.connected)
        self.assertEqual(self.to_host, [])

    def test_timeout_reconnect_does_not_replay_pending_actions(self):
        self.connect()
        peer = self.guest._peer
        self.guest._peer = Mock(wraps=peer)
        self.guest._peer.send.side_effect = BlockingIOError()
        self.assertTrue(self.guest.send({"type": "take"}))
        self.now += net.TIMEOUT + 1
        self.guest.poll()
        self.assertFalse(self.guest.connected)
        self.pump(lambda: not self.host.connected)
        self.now += net.RETRY + 1
        self.pump(lambda: self.host.connected and self.guest.connected)
        self.assertEqual((self.host.generation, self.guest.generation), (2, 2))
        self.assertTrue(self.guest.send({"type": "pose"}))
        self.pump(lambda: self.to_host)
        self.assertEqual(self.to_host, [{"type": "pose"}])

    def test_backpressure_drops_stalled_connection_without_blocking(self):
        self.connect()
        self.guest._peer = Mock(wraps=self.guest._peer)
        self.guest._peer.send.side_effect = BlockingIOError()
        block = {"type": "state", "s": "x" * (net.MAX_PAYLOAD // 2)}
        for _ in range(2 * net.MAX_PENDING // net.MAX_PAYLOAD + 1):
            if not self.guest.send(block):
                break
        self.assertFalse(self.guest.connected)
        self.assertEqual(len(self.guest._out), 0)

    def test_replayed_signed_record_is_rejected(self):
        self.connect()
        peer = self.guest._peer
        self.guest._peer = Mock(wraps=peer)
        self.guest._peer.send.side_effect = BlockingIOError()
        self.assertTrue(self.guest.send({"type": "take"}))
        frame = bytes(self.guest._out)
        peer.sendall(frame * 2)
        self.pump(lambda: not self.host.connected)
        self.assertLessEqual(len(self.to_host), 1)

    def test_invalid_local_payloads_do_not_break_connection(self):
        self.connect()
        for message in ([1], {"x": float("nan")}, {"s": "x" * net.MAX_PAYLOAD}):
            self.assertFalse(self.guest.send(message))
        self.assertTrue(self.guest.send({"type": "valid"}))
        self.pump(lambda: self.to_host)
        self.assertEqual(self.to_host, [{"type": "valid"}])


if __name__ == "__main__":
    unittest.main()
