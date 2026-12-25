"""Надёжный сбор измерений с двух сетевых серверов в CSV-файлы."""

import argparse
import csv
import math
import queue
import random
import signal
import socket
import struct
import sys
import threading
import time


PRIMARY_HOST = "95.163.237.76"
BACKUP_HOST = "84.237.21.36"
HOSTS = (PRIMARY_HOST, BACKUP_HOST)

SECRET = b"isu_pt"
GRANTED_RESPONSE = b"granted"
GET_COMMAND = b"get"

CONNECTIONS_PER_SERVER = 4

CONNECT_TIMEOUT = 1.5
IO_TIMEOUT = 1.5
SHUTDOWN_GRACE = 0.7
HARD_SHUTDOWN_TIMEOUT = CONNECT_TIMEOUT + 1.0

BACKOFF_INITIAL = 0.05
BACKOFF_MAX = 2.0

QUEUE_MAXSIZE = 4096
WRITE_BATCH_SIZE = 256


class ServerSpec:
    def __init__(self, name, port, filename, header, struct_format):
        self.name = name
        self.port = port
        self.filename = filename
        self.header = header
        self._unpacker = struct.Struct(struct_format)
        self.packet_size = self._unpacker.size + 1

    def unpack(self, packet):
        return self._unpacker.unpack(packet[:-1])


SERVER_SPECS = (
    ServerSpec(
        name="server1",
        port=5123,
        filename="temp_pressure.csv",
        header=("timestamp_us", "temperature", "pressure"),
        struct_format=">Qfh",
    ),
    ServerSpec(
        name="server2",
        port=5124,
        filename="accel.csv",
        header=("timestamp_us", "x", "y", "z"),
        struct_format=">Qiii",
    ),
)


class ProtocolError(Exception):
    pass


def checksum_ok(packet):
    return (sum(packet[:-1]) & 0xFF) == packet[-1]


def values_plausible(spec, row):
    if spec.name == "server1":
        _, temperature, pressure = row
        return (
            math.isfinite(temperature)
            and -50.0 <= temperature <= 150.0
            and 300 <= pressure <= 2000
        )
    return all(abs(value) <= 10_000 for value in row[1:])


def recv_exact(sock, count):
    """Прочитать ровно count байт, несмотря на дробление потока TCP."""
    data = bytearray()
    while len(data) < count:
        chunk = sock.recv(count - len(data))
        if not chunk:
            raise ConnectionError("соединение закрыто до получения полного ответа")
        data.extend(chunk)
    return bytes(data)


class Stats:
    def __init__(self):
        self._lock = threading.Lock()
        self.received = 0
        self.valid = 0
        self.saved = 0

    def record_packet(self, is_valid):
        with self._lock:
            self.received += 1
            if is_valid:
                self.valid += 1

    def add_saved(self, count):
        if count:
            with self._lock:
                self.saved += count

    def snapshot(self):
        with self._lock:
            return self.received, self.valid, self.saved


class SocketRegistry:
    """Хранит открытые сокеты, чтобы принудительно разбудить потоки при остановке."""

    def __init__(self):
        self._lock = threading.Lock()
        self._sockets = set()
        self._closed = False

    def register(self, sock):
        with self._lock:
            if self._closed:
                return False
            self._sockets.add(sock)
            return True

    def discard(self, sock):
        with self._lock:
            self._sockets.discard(sock)

    def close_all(self):
        with self._lock:
            self._closed = True
            sockets = list(self._sockets)
        for sock in sockets:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                sock.close()
            except OSError:
                pass


class ConnectionWorker(threading.Thread):
    def __init__(self, collector, index):
        super().__init__(
            name=f"{collector.spec.name}-worker-{index}",
            daemon=True,
        )
        self._collector = collector
        self._spec = collector.spec
        self._queue = collector.queue
        self._stats = collector.stats
        self._sockets = collector.sockets
        self._stop_event = collector.stop_event

    def run(self):
        try:
            self._run()
        except Exception as exc:  # не даём неожиданной ошибке уронить весь процесс
            print(f"[{self.name}] ошибка потока: {exc}", file=sys.stderr, flush=True)

    def _run(self):
        preferred = 0
        backoff = BACKOFF_INITIAL

        while not self._stop_event.is_set():
            session_started = False
            session_valid = 0
            session_host = preferred

            # Сначала пробуем предпочтительный адрес, при неудаче - запасной.
            for offset in range(len(HOSTS)):
                if self._stop_event.is_set():
                    return

                host_index = (preferred + offset) % len(HOSTS)
                try:
                    sock = self._open_socket(HOSTS[host_index])
                except OSError:
                    continue

                try:
                    if self._stop_event.is_set():
                        return
                    self._handshake(sock)

                    session_started = True
                    session_host = host_index
                    preferred = host_index

                    while not self._stop_event.is_set():
                        sock.sendall(GET_COMMAND)
                        packet = recv_exact(sock, self._spec.packet_size)

                        if not checksum_ok(packet):
                            self._stats.record_packet(False)
                            # Пересоздаём соединение: так мы заодно защищаемся
                            # от рассинхронизации, если размер ответа не совпал
                            # с форматом сервера.
                            break

                        self._stats.record_packet(True)
                        row = self._spec.unpack(packet)
                        if not values_plausible(self._spec, row):
                            continue
                        self._queue.put(row)
                        session_valid += 1

                except (OSError, ProtocolError, struct.error):
                    pass
                finally:
                    self._close_socket(sock)
                break

            if self._stop_event.is_set():
                return

            if session_started:
                if session_valid:
                    backoff = BACKOFF_INITIAL
                else:
                    # Соединение устанавливалось, но данных не дало - пробуем другой адрес.
                    preferred = (session_host + 1) % len(HOSTS)
            else:
                preferred = (preferred + 1) % len(HOSTS)

            delay = backoff * random.uniform(0.8, 1.2)
            if self._stop_event.wait(delay):
                return
            if session_valid == 0:
                backoff = min(backoff * 2.0, BACKOFF_MAX)

    def _open_socket(self, host):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if not self._sockets.register(sock):
            sock.close()
            raise ConnectionAbortedError("сбор уже завершается")

        try:
            sock.settimeout(CONNECT_TIMEOUT)
            sock.connect((host, self._spec.port))
            try:
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except OSError:
                pass
            sock.settimeout(IO_TIMEOUT)
            return sock
        except BaseException:
            self._close_socket(sock)
            raise

    def _handshake(self, sock):
        sock.sendall(SECRET)
        response = recv_exact(sock, len(GRANTED_RESPONSE))
        if response != GRANTED_RESPONSE:
            raise ProtocolError("сервер не подтвердил доступ")

    def _close_socket(self, sock):
        self._sockets.discard(sock)
        try:
            sock.close()
        except OSError:
            pass


class CSVWriter(threading.Thread):
    def __init__(self, collector, file_obj, csv_writer):
        super().__init__(name=f"{collector.spec.name}-writer")
        self._name = collector.spec.name
        self._queue = collector.queue
        self._stats = collector.stats
        self._file = file_obj
        self._csv_writer = csv_writer
        self._seen = set()
        self._failed = False

    def run(self):
        try:
            end_of_stream = False
            while not end_of_stream:
                item = self._queue.get()
                if item is None:
                    break

                batch = [item]
                while len(batch) < WRITE_BATCH_SIZE:
                    try:
                        next_item = self._queue.get_nowait()
                    except queue.Empty:
                        break
                    if next_item is None:
                        end_of_stream = True
                        break
                    batch.append(next_item)

                self._process_batch(batch)
        except Exception as exc:
            print(f"[{self._name}] ошибка потока записи: {exc}", file=sys.stderr, flush=True)
        finally:
            try:
                self._file.close()
            except OSError as exc:
                print(f"[{self._name}] ошибка закрытия файла: {exc}", file=sys.stderr, flush=True)

    def _process_batch(self, batch):
        if self._failed:
            return

        written = 0
        try:
            for row in batch:
                key = self._dedup_key(row)
                if key in self._seen:
                    continue
                self._csv_writer.writerow(row)
                self._seen.add(key)
                written += 1

            if written:
                self._file.flush()
                self._stats.add_saved(written)
        except Exception as exc:
            # Если диск недоступен, продолжаем вычитывать очередь, чтобы
            # сетевые потоки не заблокировались, но больше не пишем.
            self._failed = True
            print(f"[{self._name}] ошибка записи CSV: {exc}", file=sys.stderr, flush=True)

    @staticmethod
    def _dedup_key(row):
        # Одинаковые числовые значения с разным знаком нуля и любые NaN
        # должны считаться одним и тем же значением.
        return tuple(
            ("nan",)
            if isinstance(value, float) and math.isnan(value)
            else (0.0 if isinstance(value, float) and value == 0.0 else value)
            for value in row
        )


class ServerCollector:
    def __init__(self, spec, stop_event):
        self.spec = spec
        self.stop_event = stop_event
        self.stats = Stats()
        self.queue = queue.Queue(maxsize=QUEUE_MAXSIZE)
        self.sockets = SocketRegistry()
        self.workers = []
        self.writer = None
        self._started = False

    def start(self):
        file_obj = open(self.spec.filename, "w", newline="", encoding="utf-8")
        try:
            csv_writer = csv.writer(file_obj, lineterminator="\n")
            csv_writer.writerow(self.spec.header)
            file_obj.flush()
        except BaseException:
            file_obj.close()
            raise

        self.writer = CSVWriter(self, file_obj, csv_writer)
        self.workers = [
            ConnectionWorker(self, index)
            for index in range(CONNECTIONS_PER_SERVER)
        ]
        self._started = True
        self.writer.start()
        for worker in self.workers:
            worker.start()

    def close_active_sockets(self):
        self.sockets.close_all()

    def finish(self):
        if not self._started:
            return
        self.queue.put(None)
        self.writer.join()


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Сбор измерений с двух серверов в CSV-файлы."
    )
    parser.add_argument(
        "--duration",
        type=float,
        default=60.0,
        help="продолжительность сбора в секундах (по умолчанию: 60)",
    )
    args = parser.parse_args(argv)
    if not math.isfinite(args.duration) or args.duration <= 0:
        parser.error("--duration должен быть положительным числом")
    return args


def run_collection(duration):
    stop_event = threading.Event()

    def handle_signal(signum, frame):
        stop_event.set()

    previous_handlers = {}
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            previous_handlers[sig] = signal.signal(sig, handle_signal)
        except (ValueError, OSError):
            pass

    collectors = [ServerCollector(spec, stop_event) for spec in SERVER_SPECS]
    started = []

    try:
        started_at = time.monotonic()
        for collector in collectors:
            collector.start()
            started.append(collector)

        remaining = duration - (time.monotonic() - started_at)
        if remaining > 0:
            stop_event.wait(remaining)
    finally:
        stop_event.set()

        workers = [worker for collector in started for worker in collector.workers]

        # Даём уже отправленным запросам короткое время завершиться.
        grace_deadline = time.monotonic() + SHUTDOWN_GRACE
        for worker in workers:
            worker.join(max(0.0, grace_deadline - time.monotonic()))

        # Если какой-то поток всё ещё ждёт сеть - закрываем сокеты принудительно.
        if any(worker.is_alive() for worker in workers):
            for collector in started:
                collector.close_active_sockets()
            hard_deadline = time.monotonic() + HARD_SHUTDOWN_TIMEOUT
            for worker in workers:
                worker.join(max(0.0, hard_deadline - time.monotonic()))

        if any(worker.is_alive() for worker in workers):
            print(
                "[main] предупреждение: часть сетевых потоков не завершилась вовремя",
                file=sys.stderr,
                flush=True,
            )

        # Все полученные записи уже в очередях; писатели дописывают их и закрывают файлы.
        for collector in started:
            collector.finish()

        for collector in started:
            received, valid, saved = collector.stats.snapshot()
            print(
                f"{collector.spec.name}: received={received}, "
                f"valid={valid}, saved={saved}"
            )
        sys.stdout.flush()

        for sig, handler in previous_handlers.items():
            try:
                signal.signal(sig, handler)
            except (ValueError, OSError):
                pass


def main(argv=None):
    args = parse_args(argv)
    try:
        run_collection(args.duration)
    except Exception as exc:
        print(f"Ошибка: {exc}", file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
