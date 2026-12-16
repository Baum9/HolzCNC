from itertools import accumulate
from bisect import bisect_right
from typing import Protocol
from .gcode import Move, Point


class MachineDriver(Protocol):
    def get_position(self) -> Point: ...
    def get_status(self) -> str: ...
    def get_capabilities(self) -> tuple[str, ...]: ...
    def connect(self) -> None: ...
    def disconnect(self) -> None: ...


class SimulatorDriver:
    def __init__(self, moves: list[Move]):
        self.moves = moves
        self.ends = list(accumulate(m.seconds for m in moves))
        self.total = self.ends[-1] if self.ends else 0.
        self.stops = [i for i,m in enumerate(moves) if m.stop]
        self.connected = False
        self.reset()

    def connect(self):
        self.connected = True

    def disconnect(self):
        self.running = self.connected = False

    def get_capabilities(self):
        return ("X", "Y", "Z")

    def get_status(self):
        if not self.connected:
            return "Getrennt"
        if self.stopped:
            return 'Programmstopp'
        if self.manual:
            return "Handbetrieb"
        if not self.moves:
            return "Kein Programm"
        if self.index == len(self.moves):
            return "Fertig"
        return "Läuft" if self.running else "Pausiert" if self.elapsed else "Bereit"

    def get_position(self):
        return self.position

    def reset(self):
        self.stopped = False
        self.manual = False
        self.index = 0
        self.elapsed = self.local = 0.
        self.position = self.moves[0].start if self.moves else (0., 0., 0.)
        self.running = False

    def jog(self, axis, distance):
        if not self.connected or self.running or self.elapsed or self.stopped:
            raise RuntimeError("Vor Handbetrieb zurücksetzen")
        if axis not in self.get_capabilities() or abs(distance) not in (0.1, 1, 10):
            raise ValueError("Ungültiger Schritt")
        values = list(self.position)
        i = "XYZ".index(axis)
        values[i] = round(values[i] + distance, 3)
        self.position = tuple(values)
        self.manual = self.position != (self.moves[0].start if self.moves else (0., 0., 0.))

    def toggle(self):
        if self.moves and self.connected and not self.manual:
            if self.index == len(self.moves):
                self.reset()
            if self.stopped:
                self.stopped = False
                self.index += 1
                if self.index == len(self.moves):
                    return
            self.running = not self.running

    def seek(self, seconds):
        if self.manual:
            raise RuntimeError("Handbetrieb zuerst zurücksetzen")
        self.running = self.stopped = False
        self._position_at(seconds)

    def _position_at(self, seconds):
        if not self.moves:
            return
        self.elapsed = min(self.total, max(0., seconds))
        self.index = bisect_right(self.ends, self.elapsed)
        if self.index == len(self.moves):
            self.position = self.moves[-1].end
            self.running = False
            self.local = 0.
            return
        move = self.moves[self.index]
        self.local = self.elapsed - (self.ends[self.index-1] if self.index else 0.)
        fraction = min(1., self.local / move.seconds)
        self.position = tuple(a + (b-a)*fraction for a,b in zip(move.start,move.end))

    def advance(self, seconds):
        if self.running and seconds > 0:
            target = self.elapsed + seconds
            k = bisect_right(self.stops,self.index-1)
            if k<len(self.stops) and self.ends[self.stops[k]]<=target:
                self.index = self.stops[k]
                self.elapsed = self.ends[self.index]
                self.local = 0.
                self.position = self.moves[self.index].end
                self.running = False
                self.stopped = True
                return
            self._position_at(target)
