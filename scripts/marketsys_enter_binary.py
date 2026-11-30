"""Arm the MarketSys controller's raw binary receiver; sends no head events."""
import argparse
import sys
import time


def read_until(port, seconds, markers):
    data = bytearray()
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        data.extend(port.read(port.in_waiting or 1))
        if any(marker in data for marker in markers):
            break
    return bytes(data)


def show(data):
    if data:
        print(data.decode('ascii', errors='backslashreplace').strip(), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', default='COM7', help='DAPLink COM port (default COM7)')
    parser.add_argument('--session', type=int, default=3502,
                        help='Current auction session ID (default 3502)')
    parser.add_argument('--timeout', type=float, default=5,
                        help='Seconds to wait for binary READY (default 5)')
    args = parser.parse_args()
    if not 1 <= args.session <= 0xffffffff:
        parser.error('--session must be 1..4294967295')
    if not 1 <= args.timeout <= 60:
        parser.error('--timeout must be 1..60 seconds')
    try:
        import serial
    except ImportError:
        print('Install dependency: python -m pip install pyserial', file=sys.stderr)
        return 1
    try:
        with serial.Serial(args.port, 115200, bytesize=serial.EIGHTBITS,
                           parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_ONE,
                           timeout=0.1, write_timeout=2,
                           xonxoff=False, rtscts=False, dsrdtr=False) as port:
            print(f'Opened {args.port}: 115200 baud, 8N1, no flow control.', flush=True)
            # No buffer purge: preserve diagnostics already arriving from the controller.
            port.write(b'\r\nAT\r\n')
            port.flush()
            reply = read_until(port, 2, (b'\r\nOK\r\n', b'OK\r\n'))
            show(reply)
            if b'OK' not in reply.splitlines():
                print('No AT-console confirmation. The controller may already be in binary '
                      'mode, or serial wiring/settings may be wrong. No HOST request sent.',
                      file=sys.stderr)
                return 2
            command = f'ATC+HOST={args.session}\r\n'.encode('ascii')
            print(f'TX: ATC+HOST={args.session}', flush=True)
            port.write(command)
            port.flush()
            reply = read_until(port, args.timeout,
                               (b'MS_HOST=READY', b'AT_ERROR\r\n',
                                b'AT_PARAM_ERROR\r\n', b'AT_COMMAND_NOT_FOUND\r\n'))
            show(reply)
            if b'MS_HOST=READY' not in reply:
                print('Binary mode NOT confirmed. No event frame sent. Check startup/recovery, '
                      'busy state, and the saved auction/session binding. This script does '
                      'not clear an auction or choose a replacement session.', file=sys.stderr)
                return 3
            print(f'BINARY READY: session {args.session}. No head event was sent.', flush=True)
        print('COM port released for the COBOL application. Controller remains in binary '
              'mode until it restarts. Send raw bytes without CR/LF; use this session ID.')
        return 0
    except (serial.SerialException, OSError) as exc:
        print(f'Serial error: {exc}\nClose PuTTY, serial monitors, and other programs '
              'holding the port; confirm its COM number.', file=sys.stderr)
        return 4


if __name__ == '__main__':
    sys.exit(main())

