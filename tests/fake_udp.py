"""The UDP sockets of the transport, replaced by a script the test writes."""

from __future__ import annotations

from custom_components.aircore.device import _Datagrams


class FakeUdp:
    """Stands in for the UDP sockets: notes what is sent and answers what the test says.

    Every send is answered with the replies lined up in `replies`, up to the next None,
    which stands for the network going quiet until the next send, or with `always` once
    they run out. A send error is reported the way the event loop reports it: to the
    protocol, at once.
    """

    def __init__(self) -> None:
        self.replies: list[tuple[bytes, tuple[str, int]] | None] = []
        self.always: tuple[bytes, tuple[str, int]] | None = None
        self.send_error: OSError | None = None
        self.sent: list[tuple[bytes, tuple[str, int]]] = []
        self.options: list[tuple[int, ...]] = []
        self.closed = 0

    async def open(self, *options: int) -> tuple[FakeTransport, _Datagrams]:
        self.options.append(options)
        datagrams = _Datagrams()
        return FakeTransport(self, datagrams), datagrams


class FakeTransport:
    def __init__(self, network: FakeUdp, datagrams: _Datagrams) -> None:
        self._network = network
        self._datagrams = datagrams

    def sendto(self, data: bytes, addr: tuple[str, int]) -> None:
        self._network.sent.append((data, addr))
        if self._network.send_error is not None:
            self._datagrams.error_received(self._network.send_error)
            return
        if not self._network.replies and self._network.always is not None:
            self._datagrams.datagram_received(*self._network.always)
        while self._network.replies:
            reply = self._network.replies.pop(0)
            if reply is None:
                break
            self._datagrams.datagram_received(*reply)

    def close(self) -> None:
        self._network.closed += 1
