"""Create a new MarketSys test auction, confirm OFF, then arm raw binary input.
Clears existing routing records/indications. Does not send head events or flash firmware.
The controller must initially be in AT console mode.
"""
import argparse
import json
from pathlib import Path
import re
import secrets
import sys
import time

ERROR = re.compile(rb'^AT_[A-Z_]*ERROR$|^AT_COMMAND_NOT_FOUND$')


class Console:
    def __init__(self, port):
        self.port = port
        self.buffer = bytearray()

    def line(self, deadline):
        while time.monotonic() < deadline:
            if b'\n' in self.buffer:
                raw, _, rest = self.buffer.partition(b'\n')
                self.buffer = bytearray(rest)
                line = bytes(raw).strip(b'\r\n')
                if line:
                    print(line.decode('ascii', errors='backslashreplace'), flush=True)
                    return line
            else:
                self.buffer.extend(self.port.read(self.port.in_waiting or 1))
        return None

    def send(self, text):
        print('TX:', text, flush=True)
        self.port.write((text + '\r\n').encode('ascii'))
        self.port.flush()

    def command(self, text, busy_seconds=0):
        """Retry only an explicit AT_ERROR rejection, never an ambiguous command."""
        busy_until = time.monotonic() + busy_seconds
        while True:
            self.send(text)
            lines = []
            deadline = time.monotonic() + 3
            while True:
                line = self.line(deadline)
                if line is None:
                    # CLEAR may have been durably accepted even if its OK was lost.
                    if text == 'ATC+AUCTION=CLEAR' and any(
                            x.startswith(b'MS_NEW_AUCTION=SAVED;') for x in lines):
                        return lines
                    raise RuntimeError('No terminal reply to ' + text +
                                       '. Outcome uncertain; command was NOT repeated.')
                lines.append(line)
                if line == b'OK':
                    return lines
                if ERROR.fullmatch(line):
                    if line == b'AT_ERROR' and time.monotonic() < busy_until:
                        time.sleep(0.5)
                        break
                    raise RuntimeError(text + ' rejected: ' + line.decode('ascii'))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--port', default='COM7')
    ap.add_argument('--session', type=int,
                    help='Explicit NEW nonzero session; otherwise generates a random uint32')
    ap.add_argument('--wait', type=float, default=300,
                    help='Seconds allowed for auction reconciliation (default 300)')
    ap.add_argument('--state-file', type=Path, default=Path('marketsys-test-session.json'),
                    help='Record of this setup, written in the current folder')
    args = ap.parse_args(argv)
    if args.session is not None and not 1 <= args.session <= 0xffffffff:
        ap.error('--session must be 1..4294967295')
    if not 10 <= args.wait <= 3600:
        ap.error('--wait must be 10..3600 seconds')
    session = args.session if args.session is not None else secrets.randbelow(0xffffffff) + 1
    try:
        import serial
    except ImportError:
        print('Install dependency: python -m pip install pyserial', file=sys.stderr)
        return 1
    print('NEW TEST AUCTION: existing routing will be cleared and configured nodes requested OFF.', flush=True)
    try:
        with serial.Serial(args.port, 115200, bytesize=serial.EIGHTBITS,
                           parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_ONE,
                           timeout=0.1, write_timeout=2,
                           xonxoff=False, rtscts=False, dsrdtr=False) as port:
            console = Console(port)
            port.write(b'\r\n')
            port.flush()
            console.command('AT')
            status = console.command('ATC+PEN=?')
            if not any(x.startswith(b'MS_RADIO=CENTRAL;READY=1;') for x in status):
                raise RuntimeError('Connected device is not a ready MarketSys controller.')
            if not any(x.startswith(b'MS_STORAGE=OK;') for x in status):
                raise RuntimeError('Controller storage is not confirmed OK.')
            lines = console.command('ATC+AUCTION=CLEAR', busy_seconds=120)
            # Exactly one accepted CLEAR. Never clear again merely to recover a lost reply.
            deadline = time.monotonic() + args.wait
            saved = re.compile(rb'MS_NEW_AUCTION=SAVED;AUCTION=(\d+)')
            done = re.compile(rb'MS_RECONCILE_DONE=NEW_AUCTION;FAULTS=(\d+);AUCTION=(\d+)')
            auction = None
            completion = None
            while True:
                for line in lines:
                    match = saved.fullmatch(line)
                    if match:
                        auction = int(match[1])
                    match = done.fullmatch(line)
                    if match:
                        completion = (int(match[1]), int(match[2]))
                    if line.startswith(b'MS_STORAGE=FAILED'):
                        raise RuntimeError('Storage failure during clear; binary input was not armed.')
                if completion is not None:
                    break
                line = console.line(deadline)
                if line is None:
                    raise RuntimeError('Auction clear not confirmed complete before timeout. '
                                       'It may still be running; do not blindly repeat this script.')
                lines = [line]
            faults, completed_auction = completion
            if auction is None or completed_auction != auction:
                raise RuntimeError('Auction clear completion does not match its saved auction.')
            if faults:
                raise RuntimeError(f'Auction {auction} cleared with {faults} unconfirmed node(s). '
                                   'Binary input was NOT armed. Check node power/roster.')
            print(f'CLEAR COMPLETE: auction {auction}; all configured nodes confirmed OFF.', flush=True)
            console.command(f'ATC+HOST={session}', busy_seconds=30)
            deadline = time.monotonic() + 5
            while True:
                line = console.line(deadline)
                if line == b'MS_HOST=READY':
                    break
                if line is None or ERROR.fullmatch(line):
                    raise RuntimeError('Binary READY not confirmed. No head event was sent.')
            print(f'BINARY READY: SESSION={session}; AUCTION={auction}; NEXT_TRANSACTION=1', flush=True)
            print('SESSION bytes (little endian): ' + session.to_bytes(4, 'little').hex(' ').upper())
        record = {'port': args.port, 'baud': 115200, 'auction': auction,
                  'session': session, 'next_transaction': 1,
                  'mode': 'binary_ready', 'head_events_sent': 0}
        try:
            args.state_file.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
            print('Session record:', args.state_file.resolve())
        except OSError as exc:
            print(f'WARNING: binary IS armed, but session record could not be saved: {exc}', file=sys.stderr)
        print('COM port released for COBOL. Use this session and transaction 1 for the first head. '
              'Send raw frames without CR/LF. Closing the port does not exit binary mode.')
        return 0
    except (serial.SerialException, OSError, RuntimeError) as exc:
        print('STOPPED: ' + str(exc), file=sys.stderr)
        print('If no AT reply: close other port users, check COM number, or restart the '
              'controller if it is already in binary mode. This script cannot issue an '
              'AT reset while raw mode is active.', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
