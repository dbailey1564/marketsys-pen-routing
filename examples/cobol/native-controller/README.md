# Native Micro Focus COBOL controller integration

Prepared December 3, 2026. Targets native Micro Focus Visual COBOL on Windows, with controller firmware0.7.3. This is full source for the subprogram, a shared copybook and a demonstration caller. It is not a .NET SerialPort example and does not invoke Python.

## Files and compilation

- MSCONTROLLER.cbl: retained serial connection, operation dispatch, AT lifecycle, binary destination framing, CRC and response parsing.
- marketsys-api.cpy: shared parameter layout. Use the same copybook in caller and callee.
- MSDEMO.cbl: interactive caller that opens a selected port, deliberately initializes a new auction and sends entered destinations.
- protocol-vectors.json: independent reference frames and algorithm validation results.

Create a native console project in the engineer's Micro Focus IDE, set source format FREE, add both .cbl files, designate MSDEMO as the main program, add this folder to the copybook path, and link the Windows SDK kernel32.lib import library. Build all modules for the same native architecture. The WINAPI call convention74 uses Windows API linkage; keep pointer-sized HANDLE fields and 32-bit DWORD fields as declared. Use native COMP-5 storage without decimal truncation (NOTRUNC if needed for the project's directives). Do not configure this as a managed .NET/JVM project. Exact IDE property names depend on the installed Visual COBOL version.

There is no Micro Focus compiler available on the authoring machine. This source has not been compiled or hardware-tested here. Run SELFTEST in the engineer's native build before any hardware operation, then validate OPEN/STATUS and the integration sequence with the controller. The independent validation checks the frame/CRC model, not native compiler ABI behavior. Do not treat a supplied source file as a verified executable.

## Connection ownership

The subprogram opens one selected port, e.g. COM7, at115200baud,8N1,no flow control, with RTS/DTR control disabled. It uses CreateFileA, GetCommState, BuildCommDCBA, SetCommState, SetCommTimeouts, ReadFile, WriteFile and CloseHandle. Nonblocking read timeouts allow a bounded response loop. The controller must initially be in AT mode.

Use this OPEN operation instead of the application's existing serial OPEN. Close its previous handle first. The subprogram cannot open a port held by PuTTY, Python, PowerShell or the application's other handle. It retains the handle in working storage across CALLs. Do not CANCEL/unload the module, call concurrently or open it from multiple threads. CLOSE releases the computer port; it does not change controller mode or turn lights OFF.

## Calling convention and fields

Copy marketsys-api.cpy into the caller's working storage. INITIALIZE MS-API once, not on every call if preserving inputs. Set fields below, then:

    CALL "MSCONTROLLER" USING MS-API END-CALL

- MS-OPERATION PICX(12): operation from the table below.
- MS-PORT PICX(20): COM7, COM12, etc.; used by OPEN. No UNC prefix required.
- MS-SESSION unsigned32-bit COMP-5: nonzero application auction/session ID. The application allocates and persists it; this library does not invent business identifiers. Use a new session for each new auction. It is separate from the controller's internal auction number.
- MS-TRANSACTION unsigned32-bit COMP-5: progressive nonzero ID for each new head within the session. The caller owns allocation/persistence and never increments it merely for a retry.
- MS-PEN unsigned16-bit COMP-5: numeric destination1..50. Must be configured. Alpha designation is reserved and transmitted as00.
- MS-STATE PICX(12): manual AT SET_STATE operation only: OFF,ACTIVE,LAST,HOLD_OPEN,FULL,FAULT.
- MS-WAIT-MS unsigned32-bit COMP-5: wait bound for clear/delivery; zero selects300000ms. Set a practical finite bound, normally300000. It does not specify LED hold time.
- MS-RESULT: return code below. MS-WIN-ERROR: Windows error code when an API fails.
- MS-AUCTION: last saved internal controller auction observed by this subprogram's new-auction operation; not a guaranteed fresh status number after arbitrary restarts.
- MS-MODE: A=AT verified, B=binary verified by READY, U=unknown/unverified. This is local knowledge, not a remote query. CLOSE changes local knowledge toU.
- MS-MESSAGE: human-readable result. MS-RESPONSE: most recent complete diagnostic lines, up to4096bytes; older lines are discarded on overflow.
- MS-FRAME: exact16raw bytes last built. BUILD and SEND fill it. Do not display it as if it were printable text or append record markers.

## Operations

| Operation | Behavior |
|---|---|
| SELFTEST | Offline CRC check29B1 and two complete frame checks. Overwrites session/transaction/pen inputs with test values; set real values afterward. Does not open hardware. |
| BUILD | Validate IDs/destination and produce the frame+CRC without hardware. |
| OPEN | Open selected port; local modeU. No reset, clear or arming. |
| STATUS | ATC+PEN=?; require CENTRAL READY and storageOK. Raw startup/recovery details stay in MS-RESPONSE. |
| NEW_AUCTION | Explicit ATC+AUCTION=CLEAR; wait for matching saved auction and reconciliation with zero unconfirmed nodes. Nodes receive OFF; prior routing is cleared. Does not arm. |
| INIT | NEW_AUCTION followed by ARM. Does not automatically reboot. If clearing succeeded but ARM failed, returns14: retry ARM only after resolving the reason, not another INIT. |
| REBOOT | ATZ in AT mode; wait for a CENTRAL READY startup banner. This does not prove startup assessment/recovery is finished. |
| ARM | ATC+HOST=<session>; wait for MS_HOST=READY, not just OK. Does not clear an auction. |
| SEND | Build and write HEAD_DESTINATION; wait for matching MS_HOST identity and MS_FLOW=DONE or PAUSED. One event outstanding. |
| SET_STATE | AT-only manual indication request with an internally generated radio token. Waits for matching radio ACK. Does not have a timed automatic OFF. |
| POLL | AT-only read-only node poll. MS-RESPONSE contains VDD_MV in millivolts if supported. |
| CLOSE | Release the handle. Does not reset mode on the actual controller. |

The controller's single radio operation can be busy during periodic maintenance. AT_ERROR is returned to the caller as6 rather than automatically resending business commands. Wait for idle and retry only an explicitly rejected operation. For INIT, inspect whether clear was already saved: code14 means do not repeat the clear. Timeouts/partial writes are uncertain, not proof of rejection. The routine never automatically repeats an accepted/uncertain AUCTION=CLEAR or assigns a replacement session.

## Startup and new auction sequence

1. CLOSE any existing application/terminal handle to COM7. Physically reset the controller if it is currently in raw binary mode.
2. SELFTEST, then set the real MS-SESSION and port.
3. OPEN; optionally STATUS. If AT console is silent, check wiring/port/mode before proceeding.
4. Optionally REBOOT while still in AT mode. Wait for startup/recovery as shown in STATUS; REBOOT does not create a new auction by itself in this client (firmware may classify startup as a new auction).
5. INIT deliberately clears routing/indications, then arms the session. A node failing OFF/reboot recovery prevents success. The controller owns its bounded reboot attempt on failed new-auction OFF; the client does not claim the node is reset merely from a reboot ACK.
6. Require result0 and modeB. Use transaction1 for the first new head of this new session; then SEND each new head in order, waiting for completion.

The sample caller asks for confirmation once before destructive INIT. The reusable subprogram performs the caller's INIT request without an interactive prompt, so the penning application owns its operator workflow.

## Destination flow and raw frame

16bytes: AA55 |02|10|SESSIONu32LE|TRANSACTIONu32LE|PENu8|00|CRCu16LE.
CRC-16/CCITT-FALSE / IBM-3740: initialFFFF, polynomial1021, no reflection, no finalXOR. Cover offsets2..13 (12bytes), excluding sync and CRC. Serialize IDs first, then calculate CRC. The arithmetic XOR routine avoids compiler-specific bitwise intrinsics; ORD/CHAR byte mapping is validated before frame construction.

Session3501, transaction3, pen2:

    AA 55 02 10 AD 0D 00 00 03 00 00 00 02 00 9D 74

The application sends destinations, not light states, in binary. Different destination becomes ACTIVE (solid green), previous ACTIVE/HOLD_OPEN becomes LAST (solid blue), older LAST goes OFF. Repeating the active destination as a NEW head makes HOLD_OPEN (flashing green) and clears LAST. Do not increment transaction to retry the same head. Indications persist until changed.

FULL/FAULT/OFF/manual indications are available in AT SET_STATE, not as invented binary message types. Destinations already FULL or FAULT are rejected by routing. The installed binary interface exposes HEAD_DESTINATION only. It has no binary polling, voltage, auction clear, restart, direct state or recovery-retry packets. REBOOT,NEW_AUCTION,STATUS,POLL,SET_STATE return3 when this subprogram knows raw mode is active. There is no software escape implemented by this library because the installed firmware has none. Physical/programming reset is needed to restore AT mode. Sending ATZ bytes while raw is active is not a valid reboot procedure.

## Results and delivery semantics

| Code | Meaning |
|---|---|
|0| Requested operation succeeded; SEND requires ACCEPTED plus DONE. |
|1| Invalid input/operation, port not open, already open, byte-mapping check failed. |
|2| Windows API failure; inspect MS-WIN-ERROR (e.g.5access denied). |
|3| Wrong/local unknown binary-session state or an AT operation requested in binary mode. |
|4| CENTRAL/storage precondition failed or storage failure reported. |
|5| Timeout; outcome may be uncertain. Preserve transaction/frame and inspect response. |
|6| Explicit AT command rejection; inspect controller state/reason. |
|7| Partial serial write; outcome uncertain. |
|8| Clear completion did not match observed saved clear. |
|9| New-auction reconciliation had unconfirmed nodes; binary not armed. |
|10| Binary host rejection: SESSION,CONFLICT,STALE,DESTINATION,etc. |
|11| DUPLICATE. No new advancement; prior flow completion is not replayed. |
|12| Flow PAUSED after an accepted event; stop new heads. |
|13| Manual state/live poll failed or rejected. |
|14| INIT clear succeeded but ARM failed; retry ARM only after investigation. |
|15| Offline CRC/frame self-test failed. |

Windows write success is not host acceptance, and host acceptance is not delivery completion. The library matches host session/transaction; flow DONE has no transaction field, so serialize calls and do not let another application inject events. Radio ACKs prove firmware state, not optical LED operation. The full application must persist session, next transaction, and any outstanding exact frame across application restarts. The demonstration caller does not implement that durable business queue and stops on uncertain results.

## Validation and remaining work

Independent frame tests compare an arithmetic model of the COBOL serialization/CRC against Python struct and binascii.crc_hqx, including published vectors and uint32 edge values. Static checks inspect Windows structure size assumptions and message-prefix lengths. Native SELFTEST is supplied but has NOT been run in Micro Focus. Next required checks: compile/link with the engineer's actual bitness/directives; run SELFTEST; verify COM7 OPEN/STATUS; test CLEAR/OFF/READY; run two-node destination sequence; test duplicate,conflict,missing node and interrupted serial read. No device or firmware was changed while preparing these sources.

## Primary references

- Windows serial configuration: https://learn.microsoft.com/en-us/windows/win32/devio/configuring-a-communications-resource
- DCB structure: https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-dcb
- Read/write APIs: https://learn.microsoft.com/en-us/windows/win32/devio/read-and-write-operations
- Nonblocking timeouts: https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-commtimeouts
- Micro Focus WINAPI convention example: https://www.microfocus.com/documentation/reuze/60d/djjaco.htm
- Micro Focus/Windows static linkage discussion: https://community.rocketsoftware.com/rocket-visual-cobol-28/call-convention-74-is-cc74-3604
- Implemented controller host interface: https://github.com/dbailey1564/marketsys-pen-routing/blob/e2c2f12/firmware/radio_central/radio_central.ino
- CRC/frame decoder: https://github.com/dbailey1564/marketsys-pen-routing/blob/e2c2f12/libraries/MarketSysBench/src/HostDestination.h
- Routing transitions: https://github.com/dbailey1564/marketsys-pen-routing/blob/e2c2f12/libraries/MarketSysBench/src/PenFlow.h
