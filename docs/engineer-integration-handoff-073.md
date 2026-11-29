# MarketSys engineer integration handoff

Prepared November 29, 2026. Released controller 0.7.3, nodes 0.7.2; source baseline e2c2f12. This is a source-verified reference, not a new flash or a live hardware acceptance test. Uncommitted LEDTEST/startup changes on Lin are excluded. Sources: [controller](../firmware/radio_central/radio_central.ino), [binary decoder](../libraries/MarketSysBench/src/HostDestination.h), [routing](../libraries/MarketSysBench/src/PenFlow.h), [command parser](../libraries/MarketSysBench/src/BenchAddress.h), all at e2c2f12.

## Connection and preparation

Connect the computer to DAPLink USB. Its UART TX goes to RAK PA3, RX to PA2, with common ground and the established 3.3 V supply arrangement. Use the assigned COM port (the engineer previously used COM7), 115200 baud, 8 data bits, no parity, 1 stop bit, no hardware flow control. Only one application may hold the serial port.

Start in the AT console. Send ASCII commands terminated with CR LF (hex 0D 0A). Wait for startup and recovery to finish before arming binary input. Check ATC+PEN=? and ATC+FLOW=?. Radio READY=1 and STORAGE=OK alone do not mean startup is complete: RECOVERY must be 0, startup must permit operation, and flow must be idle.

The engineer is taking Node1 and Node2, not Node3. Inspect ATC+ROSTER=?. If Node3 remains configured, it will generate missing-node recovery traffic/faults. When the controller is idle and startup permits writes, ATC+ROSTER=3:0 excludes Node3; ATC+ROSTER=3:1 adds it back later. This handoff has not changed the roster. Keep Nodes1 and2 powered and awake during integration.

For a deliberate new test auction, ATC+AUCTION=CLEAR saves a new auction and OFF intent, clears routing roles and attempts OFF on configured nodes. This is destructive to the previous routing state. Wait for its reconciliation to finish. Then choose a NEW nonzero application session ID and arm it. Internal AUCTION numbers and application SESSION_IDs are separate values.

## Binary application command

The released receiver implements exactly one binary request: HEAD_DESTINATION (type 10 hex). Send 16 raw bytes. Hex below is a printable representation, not text to transmit. Do not append CR/LF to binary frames.

| Offset | Bytes | Field |
|---|---|---|
| 0..1 | AA 55 | Synchronization |
| 2 | 02 | Version |
| 3 | 10 | HEAD_DESTINATION |
| 4..7 | uint32 little endian | Session ID, nonzero, new for each auction |
| 8..11 | uint32 little endian | Transaction ID, nonzero, progressive per head |
| 12 | uint8 | Configured destination 1..50 in this build |
| 13 | 00 | Reserved alpha designation; zero required |
| 14..15 | uint16 little endian | CRC |

Before the first binary frame, send ASCII ATC+HOST=101 followed by CR/LF. Its exact bytes are:

    41 54 43 2B 48 4F 53 54 3D 31 30 31 0D 0A

Wait for MS_HOST=READY, not merely OK. The firmware switches the UART into raw mode after approximately 250 ms. From then on AT commands are not interpreted. Restart the controller to return to the AT console. Do not send HOST before every binary event. Same-session rearming after restart is allowed only while the saved auction/session remains valid; a new auction requires a new session ID. A different session cannot replace a bound session in the same auction.

## Exact valid sequence and light expectations

Assume a clean auction, configured Nodes1/2, no FULL/FAULT destination and session101 armed. Wait for MS_FLOW=DONE before sending the next new head.

| Transaction | Destination | Exact 16-byte frame | Expected final indications |
|---|---|---|---|
| 1 | 1 | AA 55 02 10 65 00 00 00 01 00 00 00 01 00 D8 28 | Node1 solid green; Node2 OFF |
| 2 | 2 | AA 55 02 10 65 00 00 00 02 00 00 00 02 00 6B B3 | Node1 solid blue LAST; Node2 solid green ACTIVE |
| 3 | 2 | AA 55 02 10 65 00 00 00 03 00 00 00 02 00 CB F6 | Node1 OFF; Node2 flashing green HOLD_OPEN |
| 4 | 1 | AA 55 02 10 65 00 00 00 04 00 00 00 01 00 D9 6B | Node1 solid green ACTIVE; Node2 solid blue LAST |

A new head to the same ACTIVE destination causes HOLD_OPEN and clears the previous LAST to OFF. A different destination becomes ACTIVE; previous ACTIVE/HOLD_OPEN becomes LAST, and older LAST clears. Indications persist until changed. Radio ACKs confirm firmware state, not optical illumination. [Routing source](../libraries/MarketSysBench/src/PenFlow.h)

## Retries and negative examples

After transaction4 above:

- Repeat transaction4/pen1 exactly: DUPLICATE; no second advancement. The completion result is not replayed by this build; DUPLICATE is an identity diagnostic.
- Send transaction4/pen2: CONFLICT. Bytes: AA 55 02 10 65 00 00 00 04 00 00 00 02 00 8A 3E.
- Resend transaction2/pen2: STALE, because the saved most recent transaction is4.
- Corrupt the first valid example by replacing its final 28 with29: BAD_FRAME; unchanged routing. This is an intentionally invalid CRC.

IDs range1..4294967295. Preserve session and transaction progression across application restarts. Retry an uncertain event with the same identity and destination; never assign a new transaction merely for a serial retry. Only the most recent accepted transaction is retained for duplicate comparison; older IDs return STALE. Increasing IDs can skip numbers, but the application must send in order. Counter wrap requires a separately managed new auction/session, not silent reuse. [Controller handleHost and hostCommand](../firmware/radio_central/radio_central.ino)

## Replies and completion

Replies are ASCII diagnostic lines, NOT binary reply frames. Read continuously; startup, radio and recovery messages can be interleaved. Parse complete lines and match session/transaction/pen where provided.

    MS_HOST=ACCEPTED;SESSION=101;TRANSACTION=1;PEN=1
    MS_FLOW=DONE;ACTIVE=1;LAST=0

ACCEPTED means intent and event identity were saved. DONE means the routing steps completed with node confirmation. MS_FLOW=PAUSED indicates incomplete delivery; stop sending new heads and investigate. FLOW lines do not include the application transaction ID, so keep one event outstanding. An immediate rejection does not produce DONE for a new accepted event.

Other MS_HOST results: SESSION (session mismatch/invalid binding), DESTINATION_OR_ID (zero transaction, nonzero alpha or out-of-range destination), DESTINATION (unconfigured/unavailable destination or inconsistent flow baseline), BUSY_OR_STORAGE (busy/startup/storage/sleep/pending-flow rejection), DUPLICATE, CONFLICT, STALE, BAD_FRAME. BUSY_OR_STORAGE is a combined error; it does not identify which condition caused rejection. Binary polling, manual state, FULL, clear/reset, sleep/wake and binary acknowledgement frames are NOT implemented as application packet types.

## Complete custom AT console commands in released controller

These are ASCII console operations available before HOST raw mode. Tokens are nonzero decimal uint32; use a fresh token for each distinct bench radio operation. Node addresses are1..50. Write commands can return AT_ERROR when busy, startup blocked or storage/flow conditions prevent them. Retry only after checking status; a returned OK can mean queued rather than radio-completed.

| Command example | Function |
|---|---|
| ATC+PEN=? | Controller radio, startup, last link and storage/auction status |
| ATC+PEN=1001:1:ACTIVE | Node1 solid green; use OFF, ACTIVE, LAST, HOLD_OPEN, FULL or FAULT |
| ATC+PEN=1002:2:LAST | Node2 solid blue |
| ATC+PEN=1003:1:HOLD_OPEN | Node1 flashing green |
| ATC+PEN=1004:2:FULL | Node2 solid red |
| ATC+PEN=1005:2:FAULT | Node2 flashing red |
| ATC+PEN=1006:1:OFF | Node1 OFF |
| ATC+POLL=1007:1 | Live read-only Node1 state and VDD_MV supply estimate |
| ATC+POLL_LAST=1 | Cached Node1 commanded/confirmed state, age and fault |
| ATC+POLL_ALL=1008 | Live scan of ALL50 addresses, not just the roster; may take substantial time |
| ATC+POLL_ALL_LAST=? | Cached records for all50 addresses |
| ATC+DEST=1 | Bench new-head event; no application session/transaction deduplication |
| ATC+DEST=? | Routing flow status |
| ATC+FLOW=? | Routing flow status |
| ATC+FLOW=RETRY | Resume a failed, paused routing operation |
| ATC+AUCTION=? | Controller/auction status |
| ATC+AUCTION=CLEAR | Save new auction and clear routing/desired indications, then reconcile nodes |
| ATC+FAULTS=? | Controller fault records for configured nodes |
| ATC+ROSTER=? | List configured nodes |
| ATC+ROSTER=2:1 | Include Node2 in persisted roster |
| ATC+ROSTER=3:0 | Exclude Node3; does not itself clear its light or erase existing intent |
| ATC+POWER=1009:1:SLEEP | Enable resident sleep; intended and actual node state must be OFF |
| ATC+POWER=1010:1:WAKE | Repeated wake delivery, bounded to five minutes |
| ATC+HOST=101 | Bind session and enter binary receive mode |
| ATC+DROP=? | Fault-injection setting/status |
| ATC+DROP=1 | Bench only: ignore first successful ACK of next transaction |
| ATC+DROP=0 | Disable pending ACK-drop injection |

Sleep uses a120-second cycle with a5-second receive window; sleep enable is volatile across node restart. Do not use sleep while developing continuous head delivery. Manual PEN commands change saved routing records; use them in a separate bench exercise rather than interleaving with a binary-flow sequence. There is no registered standalone custom AT reboot command in this release; reboot is used internally during failed-OFF new-auction recovery. LEDTEST is uncommitted work, not included here. [Released controller registrations and handlers](../firmware/radio_central/radio_central.ino), [protocol](../libraries/MarketSysBench/src/BenchProtocol.h)

## CRC procedure

CRC-16/CCITT-FALSE (IBM-3740): polynomial1021 hex, initialFFFF, no input/output reflection, final XOR0000. Process exactly12 raw bytes at offsets2..13 (VERSION through ALPHA); exclude AA55 and the CRC. For each byte: XOR(byte shifted left8) into CRC; repeat8 times: if old bit15 was1, left-shift and XOR1021, otherwise left-shift; retain16bits. Append low byte then high byte. ASCII123456789 check is29B1. Vectors above were independently regenerated using Python binascii.crc_hqx with initial65535.

COBOL: covered substring is FRAME(3:12). Obtain byte values with validated ORD mapping, ordinarily ORD(character)-1. Store CRC low/high explicitly with CHAR(value+1), after validating the compiler's byte mapping. Do not transmit decimal DISPLAY fields or the printable hex characters. See [detailed COBOL calculation](interface-protocol-specification.md#3-exact-crc-definition) and [COBOL reference](../examples/cobol/crc16_reference.cob). The old specification's opening implementation-status language is stale; this handoff and released receiver source define current implementation scope.
