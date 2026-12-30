# PROTOTYPE - NOT FOR PRODUCTION
"""Single-guest private IPv4 link, driven entirely by the Unreal game tick.

Only use on a trusted network. HMAC authenticates both ends and the ordered
records, but does not encrypt them. The host still validates every game action.
A new connection gets new nonces and empty queues. Never retry game actions
across generations. Resync from a fresh host snapshot instead.
"""

from collections import Counter
import errno
import hmac
import ipaddress
import json
import logging
import math
import os
import select
import socket
import struct
import time


PORT = 47651
HEARTBEAT = 1.0
TIMEOUT = 8.0
RETRY = 1.5
MAX_PAYLOAD = 256 * 1024
MAX_PENDING = 1024 * 1024
READ_BYTES = 65536
MAX_PER_TICK = 32
VERSION = b"P1"
HEADER = struct.Struct("!2sI")
MAC_SIZE = 32
NONCE_SIZE = 16
BAD_CODE = "Oturum kodu uyuşmuyor"
PRIVATE = tuple(map(ipaddress.IPv4Network, (
    "127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10",
)))


def _private(address):
    ip = ipaddress.IPv4Address(address)
    return any(ip in network for network in PRIVATE)


def _mac(key, data):
    return hmac.digest(key, VERSION + data, "sha256")


def _number(value):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("non-finite number")
    return value


def _track(counter, message, size):
    kind = message.get("type", message.get("kind"))
    if not isinstance(kind, str) or len(kind) > 32 or (kind not in counter and len(counter) >= 64):
        kind = "other"
    counter[kind] += size


class Link:
    """One host or guest endpoint. Call poll once per tick, close on shutdown."""

    def __init__(self, host, address, port, code, *, clock=time.monotonic):
        if not isinstance(address, str) or not _private(address):
            raise ValueError("Özel ağ veya yerel IPv4 adresi gerekli")
        if type(port) is not int or not (0 if host else 1) <= port <= 65535:
            raise ValueError("Geçersiz bağlantı noktası")
        if not isinstance(code, str) or len(code) != 32 or len(bytes.fromhex(code)) != 16:
            raise ValueError("Geçersiz oturum kodu")
        self.host, self.address, self.port = host, address, port
        self._key = bytes.fromhex(code)
        self._clock = clock
        self._next_log = self._retry = 0.0
        self._listener = self._peer = None
        self._phase = "idle"
        self._in, self._out = bytearray(), bytearray()
        self.generation = 0
        self.tx_bytes, self.rx_bytes = Counter(), Counter()
        self.status = "Misafir bekleniyor" if host else "Bağlanıyor"
        if host:
            listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            try:
                if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                    listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                listener.bind((address, port))
                listener.setblocking(False)
                listener.listen(2)
            except OSError:
                listener.close()
                raise
            self._listener = listener
            self.port = listener.getsockname()[1]

    @property
    def connected(self):
        """True only after the peer proves possession of the session code."""
        return self._phase == "ready"

    def close(self):
        """Release this endpoint and disable future automatic reconnects."""
        if self._listener is not None:
            self._listener.close()
            self._listener = None
        self._drop("Kapalı")
        self._phase = "closed"

    def _drop(self, reason):
        if self._peer is not None:
            self._peer.close()
            self._peer = None
        self._in.clear()
        self._out.clear()
        self._phase = "idle"
        self.status = reason
        now = self._clock()
        self._retry = now + RETRY
        if reason != "Kapalı" and now >= self._next_log:
            logging.getLogger(__name__).info("Co-op: %s", reason)
            self._next_log = now + 5.0

    def _start(self, peer, now):
        self._peer = peer
        peer.setblocking(False)
        peer.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self._last_rx = self._last_tx = now
        self.status = "Bağlanıyor"
        if self.host:
            self._nonce = os.urandom(NONCE_SIZE)
            self._queue(self._nonce)
            self._phase = "response"
        else:
            self._phase = "connecting"
            error = peer.connect_ex((self.address, self.port))
            if error not in (0, errno.EINPROGRESS, errno.EWOULDBLOCK, errno.EALREADY):
                raise ConnectionError(error)

    def _progress(self, now):
        if self.host:
            try:
                peer, (address, _) = self._listener.accept()
            except (BlockingIOError, ConnectionAbortedError, ConnectionResetError):
                # An aborted connection in the listen backlog is unrelated
                # to the game already in progress.
                return
            if self._peer is not None or not _private(address):
                peer.close()
            else:
                self._start(peer, now)
        elif self._peer is None and now >= self._retry:
            self._start(socket.socket(socket.AF_INET, socket.SOCK_STREAM), now)
        if self._phase == "connecting":
            _, writable, failed = select.select([], [self._peer], [self._peer], 0)
            if failed or (writable and self._peer.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)):
                raise ConnectionError()
            if writable:
                self._phase = "challenge"

    def _queue(self, body):
        if len(self._out) + HEADER.size + len(body) > MAX_PENDING:
            raise BufferError()
        self._out.extend(HEADER.pack(VERSION, len(body)))
        self._out.extend(body)
        self._last_tx = self._clock()

    def _flush(self):
        if self._out:
            try:
                sent = self._peer.send(self._out)
            except BlockingIOError:
                return
            if not sent:
                raise ConnectionError()
            del self._out[:sent]

    def _handshake(self, body):
        if self._phase == "challenge" and len(body) == NONCE_SIZE:
            guest = os.urandom(NONCE_SIZE)
            self._context = body + guest
            self._queue(guest + _mac(self._key, b"guest" + self._context))
            self._phase = "welcome"
            return
        if self._phase == "response" and len(body) == NONCE_SIZE + MAC_SIZE:
            self._context = self._nonce + body[:NONCE_SIZE]
            if not hmac.compare_digest(body[NONCE_SIZE:], _mac(self._key, b"guest" + self._context)):
                raise PermissionError()
            self._queue(_mac(self._key, b"host" + self._context))
        elif self._phase == "welcome" and len(body) == MAC_SIZE:
            if not hmac.compare_digest(body, _mac(self._key, b"host" + self._context)):
                raise PermissionError()
        else:
            raise ValueError()
        # Different keys per direction. Sequence numbers are implicit on TCP.
        outgoing = _mac(self._key, b"to guest" + self._context)
        incoming = _mac(self._key, b"to host" + self._context)
        self._tx, self._rx = (outgoing, incoming) if self.host else (incoming, outgoing)
        self._sent = self._received = 0
        self._phase = "ready"
        self.status = "Bağlı"
        self.generation += 1

    def _record(self, payload):
        tag = _mac(self._tx, self._sent.to_bytes(8, "big") + payload)
        self._queue(tag + payload)
        self._sent += 1
        self._flush()

    def send(self, message):
        """Queue one dictionary if authenticated. False means it was not queued."""
        if not self.connected or not isinstance(message, dict):
            return False
        try:
            data = json.dumps(message, separators=(",", ":"), allow_nan=False).encode("ascii")
            if len(data) > MAX_PAYLOAD:
                return False
            self._record(data)
            _track(self.tx_bytes, message, len(data) + HEADER.size + MAC_SIZE)
            return True
        except (TypeError, ValueError, RecursionError):
            return False
        except (OSError, BufferError):
            self._drop("Bağlantı kesildi")
            return False

    def _receive(self, body):
        if not self.connected:
            self._handshake(body)
            return None
        tag, data = body[:MAC_SIZE], body[MAC_SIZE:]
        if not hmac.compare_digest(tag, _mac(self._rx, self._received.to_bytes(8, "big") + data)):
            raise ValueError()
        self._received += 1
        if not data:
            return None  # Authenticated heartbeat.
        message = json.loads(data.decode("utf8"), parse_float=_number, parse_constant=_number)
        if not isinstance(message, dict):
            raise ValueError()
        _track(self.rx_bytes, message, HEADER.size + len(body))
        return message

    def poll(self):
        """Advance connection, read bounded data and return ordered authenticated messages."""
        if self._phase == "closed":
            return []
        messages = []
        now = self._clock()
        try:
            self._progress(now)
            if self._peer is None:
                return []
            if now - self._last_rx >= TIMEOUT:
                self._drop("Bağlantı zaman aşımı")
                return []
            if self._phase == "connecting":
                return []
            try:
                chunk = self._peer.recv(READ_BYTES)
                if not chunk:
                    raise ConnectionError()
                self._in.extend(chunk)
            except BlockingIOError:
                pass
            if len(self._in) > MAX_PENDING:
                raise BufferError()
            for _ in range(MAX_PER_TICK):
                if len(self._in) < HEADER.size:
                    break
                version, size = HEADER.unpack_from(self._in)
                if version != VERSION or size > MAX_PAYLOAD + MAC_SIZE:
                    raise ValueError()
                end = HEADER.size + size
                if len(self._in) < end:
                    break
                body = bytes(self._in[HEADER.size:end])
                del self._in[:end]
                message = self._receive(body)
                self._last_rx = now
                if message is not None:
                    messages.append(message)
            if self.connected and now - self._last_tx >= HEARTBEAT:
                self._record(b"")
            self._flush()
            return messages
        except PermissionError:
            self._drop(BAD_CODE)
        except (ValueError, RecursionError, BufferError):
            self._drop("Geçersiz ağ iletisi")
        except OSError:
            self._drop(BAD_CODE if self._phase == "welcome" else "Bağlantı kesildi")
        return []
