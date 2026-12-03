$set sourceformat"free"
identification division.
program-id. "MSCONTROLLER".
environment division.
configuration section.
special-names.
    call-convention 74 is WINAPI.
data division.
working-storage section.
*> Native Windows only. WINAPI imports must link against kernel32.lib.
*> One retained handle; serialize all calls and do not CANCEL while open.
01 handle-storage.
   05 port-handle usage pointer value null.
01 port-open pic 9 value 0.
01 current-mode pic x value "U".
01 bound-session pic 9(9) comp-5 value 0.
01 port-name pic x(32).
01 port-tail pic x(20).
01 serial-definition pic x(128) value
 z"baud=115200 parity=N data=8 stop=1 xon=off odsr=off octs=off dtr=off rts=off".
01 dcb.
   05 dcb-length pic 9(9) comp-5.
   05 dcb-baud pic 9(9) comp-5.
   05 dcb-flags pic 9(9) comp-5.
   05 dcb-tail pic x(16).
01 comm-timeouts.
   05 read-interval pic 9(9) comp-5.
   05 read-multiplier pic 9(9) comp-5.
   05 read-constant pic 9(9) comp-5.
   05 write-multiplier pic 9(9) comp-5.
   05 write-constant pic 9(9) comp-5.
01 api-ok pic s9(9) comp-5.
01 ignored-result pic s9(9) comp-5.
01 access-mask pic 9(9) comp-5 value 3221225472.
01 bytes-written pic 9(9) comp-5.
01 bytes-read pic 9(9) comp-5.
01 tx-buffer pic x(256).
01 tx-length pic 9(9) comp-5.
01 command-text pic x(240).
01 number-text pic 9(10).
01 token-text pic 9(10).
01 pen-text pic 9(3).
01 read-buffer pic x(4096).
01 line-buffer pic x(1024).
01 line-length binary-long value 0.
01 response-length binary-long value 0.
01 response-index binary-long.
01 chunk-index binary-long.
01 append-size binary-long.
01 line-ready pic 9.
01 has-ok pic 9.
01 has-error pic 9.
01 has-ready pic 9.
01 has-central pic 9.
01 has-boot-start pic 9.
01 has-storage pic 9.
01 clear-saved pic 9.
01 clear-done pic 9.
01 clear-faults pic 9(9) comp-5.
01 saved-auction pic 9(9) comp-5 value 0.
01 completed-auction pic 9(9) comp-5.
01 host-result pic x(40).
01 host-seen pic 9.
01 flow-done pic 9.
01 flow-paused pic 9.
01 link-done pic 9.
01 link-success pic 9.
01 ws-fields.
   05 fld pic x(128) occurs 8.
01 received-session pic 9(9) comp-5.
01 received-transaction pic 9(9) comp-5.
01 radio-token pic 9(9) comp-5.
01 start-tick pic 9(9) comp-5.
01 now-tick pic 9(9) comp-5.
01 elapsed pic 9(18) comp-5.
01 timeout-ms pic 9(9) comp-5.
01 command-wait pic 9(9) comp-5.
01 i binary-long.
01 j binary-long.
01 k binary-long.
01 byte-value pic 9(9) comp-5.
01 integer-value pic 9(18) comp-5.
01 quotient-value pic 9(18) comp-5.
01 remainder-value pic 9(9) comp-5.
01 frame-position binary-long.
01 crc-value pic 9(9) comp-5.
01 old-top pic 9.
01 xor-a pic 9(9) comp-5.
01 xor-b pic 9(9) comp-5.
01 xor-result pic 9(9) comp-5.
01 bit-a pic 9 comp-5.
01 bit-b pic 9 comp-5.
01 bit-weight pic 9(9) comp-5.
01 xor-index binary-long.
01 checksum-input pic x(9) value "123456789".
01 checksum-byte pic x.
linkage section.
copy "marketsys-api.cpy".
procedure division using ms-api.
main-entry.
    move 0 to ms-result ms-win-error
    move spaces to ms-message ms-response
    move 0 to response-length
    if ms-wait-ms = 0 move 300000 to command-wait
    else move ms-wait-ms to command-wait end-if
    evaluate function trim(ms-operation)
      when "SELFTEST"
        perform self-test
      when "BUILD"
        perform build-frame
      when "OPEN"
        perform open-port
      when "CLOSE"
        perform close-port
      when other
        if port-open = 0
          move 1 to ms-result
          move "Port is not open; call OPEN first." to ms-message
        else
          evaluate function trim(ms-operation)
            when "STATUS" perform status-controller
            when "NEW_AUCTION" perform new-auction
            when "INIT"
              perform new-auction
              if ms-result = 0
                perform arm-binary
                if ms-result not = 0
                  move 14 to ms-result
                  move "Auction CLEAR completed, but ARM failed. Inspect response; retry ARM only, not INIT."
                    to ms-message
                end-if
              end-if
            when "REBOOT" perform reboot-controller
            when "ARM" perform arm-binary
            when "SEND" perform send-destination
            when "SET_STATE" perform set-state
            when "POLL" perform poll-node
            when other
              move 1 to ms-result
              move "Unknown operation." to ms-message
          end-evaluate
        end-if
    end-evaluate
    move current-mode to ms-mode
    move saved-auction to ms-auction
    goback.

self-test.
    move 65535 to crc-value
    perform varying i from 1 by 1 until i > 9
      move checksum-input(i:1) to checksum-byte
      perform crc-byte
    end-perform
    if crc-value not = 10673
      move 15 to ms-result
      move "CRC self-test failed: expected 29B1 for ASCII 123456789."
        to ms-message
      exit paragraph
    end-if
    move 3501 to ms-session
    move 3 to ms-transaction
    move 2 to ms-pen
    perform build-frame
    if ms-result not = 0 exit paragraph end-if
    if ms-frame not = x"AA550210AD0D00000300000002009D74"
      move 15 to ms-result
      move "Frame self-test failed for session3501 transaction3 pen2."
        to ms-message
      exit paragraph
    end-if
    move 101 to ms-session
    move 1 to ms-transaction ms-pen
    perform build-frame
    if ms-result not = 0 exit paragraph end-if
    if ms-frame not = x"AA55021065000000010000000100D828"
      move 15 to ms-result
      move "Frame self-test failed for session101 transaction1 pen1."
        to ms-message
    else
      move "CRC and both complete frame self-tests passed. No hardware accessed."
        to ms-message
    end-if.
open-port.
    if port-open = 1
      move 1 to ms-result
      move "Already open; CLOSE before selecting another port." to ms-message
      exit paragraph
    end-if
    move function upper-case(function trim(ms-port)) to port-tail
    if port-tail(1:3) not = "COM" or
       function length(function trim(port-tail)) < 4
      move 1 to ms-result
      move "Port must be COM followed by digits, e.g. COM7." to ms-message
      exit paragraph
    end-if
    perform varying i from 4 by 1
      until i > function length(function trim(port-tail))
      if port-tail(i:1) < "0" or port-tail(i:1) > "9"
        move 1 to ms-result
      end-if
    end-perform
    if ms-result not = 0
      move "Invalid COM port name." to ms-message
      exit paragraph
    end-if
    move low-values to port-name
    string "\\.\" function trim(port-tail) x"00"
      into port-name end-string
    call WINAPI "CreateFileA" using
      by reference port-name
      by value access-mask
      by value 0
      by value null
      by value 3
      by value 0
      by value null
      returning port-handle
    end-call
    *> Compare the entire pointer-sized group, never truncate a HANDLE.
    if handle-storage = all x"FF"
      perform windows-error
      set port-handle to null
      exit paragraph
    end-if
    move 1 to port-open
    initialize dcb comm-timeouts
    move 28 to dcb-length
    call WINAPI "GetCommState" using by value port-handle
      by reference dcb returning api-ok end-call
    if api-ok = 0 perform windows-error perform close-after-error
      exit paragraph end-if
    call WINAPI "BuildCommDCBA" using by reference serial-definition
      by reference dcb returning api-ok end-call
    if api-ok = 0 perform windows-error perform close-after-error
      exit paragraph end-if
    *> fBinary=1; disable parity, flow control, null stripping and RTS/DTR.
    move 1 to dcb-flags
    call WINAPI "SetCommState" using by value port-handle
      by reference dcb returning api-ok end-call
    if api-ok = 0 perform windows-error perform close-after-error
      exit paragraph end-if
    move 4294967295 to read-interval
    move 2000 to write-constant
    call WINAPI "SetCommTimeouts" using by value port-handle
      by reference comm-timeouts returning api-ok end-call
    if api-ok = 0 perform windows-error perform close-after-error
      exit paragraph end-if
    move "U" to current-mode
    move 0 to bound-session line-length
    move spaces to line-buffer
    move "Port open at 115200 8N1, no flow control; mode unverified."
      to ms-message.

close-after-error.
    call WINAPI "CloseHandle" using by value port-handle
      returning ignored-result end-call
    move 0 to port-open
    set port-handle to null
    move "U" to current-mode.

close-port.
    if port-open = 1
      call WINAPI "CloseHandle" using by value port-handle
        returning api-ok end-call
      if api-ok = 0 perform windows-error exit paragraph end-if
    end-if
    move 0 to port-open
    set port-handle to null
    move "U" to current-mode
    move "Port closed. Controller mode itself was not changed." to ms-message.

windows-error.
    call WINAPI "GetLastError" returning ms-win-error end-call
    move 2 to ms-result
    move "Windows serial API failed; see MS-WIN-ERROR." to ms-message.

require-at.
    if current-mode = "B"
      move 3 to ms-result
      move "Binary mode active. Firmware has no binary clear/reboot/poll. Physical reset is required for AT operations."
        to ms-message
    end-if.

status-controller.
    perform require-at
    if ms-result not = 0 exit paragraph end-if
    move "ATC+PEN=?" to command-text
    move 3000 to timeout-ms
    perform at-command
    if ms-result = 0
      if has-central = 1 and has-storage = 1
        move "A" to current-mode
        move "AT controller responded; inspect MS-RESPONSE for startup/recovery."
          to ms-message
      else
        move 4 to ms-result
        move "AT replied but ready CENTRAL/storage OK was not verified."
          to ms-message
      end-if
    end-if.

at-command.
    move 0 to has-ok has-error has-central has-storage
    perform send-ascii
    if ms-result not = 0 exit paragraph end-if
    perform start-clock
    perform until ms-result not = 0 or has-ok = 1 or has-error = 1
      perform pump-input
      perform update-clock
      if elapsed >= timeout-ms
        move 5 to ms-result
        move "AT response timed out. Outcome uncertain; command not automatically repeated."
          to ms-message
      end-if
    end-perform
    if has-error = 1 and ms-result = 0
      move 6 to ms-result
      move "AT command rejected; see MS-RESPONSE. Wait for idle and retry explicitly."
        to ms-message
    end-if.

send-ascii.
    move spaces to tx-buffer
    move function length(function trim(command-text trailing)) to tx-length
    move command-text(1:tx-length) to tx-buffer
    move x"0D0A" to tx-buffer(tx-length + 1:2)
    add 2 to tx-length
    perform write-buffer.

write-buffer.
    move 0 to bytes-written
    call WINAPI "WriteFile" using by value port-handle
      by reference tx-buffer by value tx-length
      by reference bytes-written by value null
      returning api-ok end-call
    if api-ok = 0
      perform windows-error
    else
      if bytes-written not = tx-length
        move 7 to ms-result
        move "Partial serial write; outcome uncertain. Do not allocate a new transaction for a retry."
          to ms-message
      end-if
    end-if.

new-auction.
    perform status-controller
    if ms-result not = 0 exit paragraph end-if
    if ms-session = 0
      move 1 to ms-result
      move "Supply a fresh nonzero MS-SESSION for the new auction." to ms-message
      exit paragraph
    end-if
    move 0 to clear-saved clear-done clear-faults
      completed-auction
    move "ATC+AUCTION=CLEAR" to command-text
    move 3000 to timeout-ms
    perform at-command
    *> A saved clear with lost OK must never be blindly repeated.
    if ms-result = 5 and clear-saved = 1 move 0 to ms-result end-if
    if ms-result not = 0 exit paragraph end-if
    move command-wait to timeout-ms
    perform start-clock
    perform until ms-result not = 0 or clear-done = 1
      perform pump-input
      perform update-clock
      if elapsed >= timeout-ms
        move 5 to ms-result
        move "Clear not confirmed complete; inspect status before any new CLEAR."
          to ms-message
      end-if
    end-perform
    if ms-result not = 0 exit paragraph end-if
    if clear-saved = 0 or completed-auction not = saved-auction
      move 8 to ms-result
      move "Clear completion did not match the saved auction." to ms-message
    else
      if clear-faults not = 0
        move 9 to ms-result
        move "Clear completed with unconfirmed nodes; binary not armed. Check power/roster."
          to ms-message
      else
        move 0 to bound-session
        move "New auction saved; configured nodes confirmed OFF. Call ARM or use INIT."
          to ms-message
      end-if
    end-if.

arm-binary.
    perform require-at
    if ms-result not = 0 exit paragraph end-if
    if ms-session = 0
      move 1 to ms-result
      move "MS-SESSION must be nonzero." to ms-message
      exit paragraph
    end-if
    move 0 to has-ready
    move ms-session to number-text
    move spaces to command-text
    string "ATC+HOST=" function trim(number-text leading)
      into command-text end-string
    move 3000 to timeout-ms
    perform at-command
    *> READY is definitive even if OK was lost.
    if has-ready = 1 and ms-result = 5 move 0 to ms-result end-if
    if ms-result not = 0 exit paragraph end-if
    move 5000 to timeout-ms
    perform start-clock
    perform until ms-result not = 0 or has-ready = 1
      perform pump-input
      perform update-clock
      if elapsed >= timeout-ms
        move 5 to ms-result
        move "Binary READY not observed; controller mode is uncertain."
          to ms-message
        move "U" to current-mode
      end-if
    end-perform
    if ms-result = 0
      move "B" to current-mode
      move ms-session to bound-session
      move "Binary READY. First new head uses transaction 1; no event was sent."
        to ms-message
    end-if.

reboot-controller.
    perform require-at
    if ms-result not = 0 exit paragraph end-if
    move "ATZ" to command-text
    move 0 to has-central has-boot-start bound-session line-length
    perform send-ascii
    if ms-result not = 0 exit paragraph end-if
    move "U" to current-mode
    move 30000 to timeout-ms
    perform start-clock
    perform until ms-result not = 0 or (has-central = 1 and has-boot-start = 1)
      perform pump-input
      perform update-clock
      if elapsed >= timeout-ms
        move 5 to ms-result
        move "Restart sent, but controller startup banner was not observed."
          to ms-message
      end-if
    end-perform
    if ms-result = 0
      move "A" to current-mode
      move "Controller restart banner observed. Startup assessment may still be running."
        to ms-message
    end-if.

build-frame.
    if ms-session = 0 or ms-transaction = 0 or ms-pen < 1 or ms-pen > 50
      move 1 to ms-result
      move "Nonzero uint32 session/transaction and pen 1..50 required."
        to ms-message
      exit paragraph
    end-if
    *> Check compiler byte mapping before depending on ORD/CHAR.
    if function ord(x"00") not = 1 or
       function ord(x"80") not = 129 or
       function ord(x"FF") not = 256
      move 1 to ms-result
      move "Compiler collating sequence does not match raw byte assumptions."
        to ms-message
      exit paragraph
    end-if
    move low-values to ms-frame
    move x"AA550210" to ms-frame(1:4)
    move ms-session to integer-value
    move 5 to frame-position
    perform put-u32-le
    move ms-transaction to integer-value
    move 9 to frame-position
    perform put-u32-le
    move function char(ms-pen + 1) to ms-frame(13:1)
    move 65535 to crc-value
    perform varying i from 3 by 1 until i > 14
      move ms-frame(i:1) to checksum-byte
      perform crc-byte
    end-perform
    divide crc-value by 256 giving quotient-value remainder remainder-value
    move function char(remainder-value + 1) to ms-frame(15:1)
    move function char(quotient-value + 1) to ms-frame(16:1)
    move "16-byte destination frame built with CRC; no bytes sent." to ms-message.

put-u32-le.
    perform 4 times
      divide integer-value by 256 giving quotient-value remainder remainder-value
      move function char(remainder-value + 1) to ms-frame(frame-position:1)
      move quotient-value to integer-value
      add 1 to frame-position
    end-perform.

crc-byte.
    compute byte-value = function ord(checksum-byte) - 1
    move crc-value to xor-a
    compute xor-b = byte-value * 256
    perform xor-16
    move xor-result to crc-value
    perform 8 times
      move 0 to old-top
      if crc-value >= 32768 move 1 to old-top end-if
      compute crc-value = function mod(crc-value * 2, 65536)
      if old-top = 1
        move crc-value to xor-a
        move 4129 to xor-b
        perform xor-16
        move xor-result to crc-value
      end-if
    end-perform.

xor-16.
    move 0 to xor-result
    move 1 to bit-weight
    perform varying xor-index from 1 by 1 until xor-index > 16
      divide xor-a by 2 giving xor-a remainder bit-a
      divide xor-b by 2 giving xor-b remainder bit-b
      if bit-a not = bit-b add bit-weight to xor-result end-if
      multiply 2 by bit-weight
    end-perform.

send-destination.
    if current-mode not = "B" or bound-session not = ms-session
      move 3 to ms-result
      move "Call ARM successfully for this session before SEND." to ms-message
      exit paragraph
    end-if
    perform build-frame
    if ms-result not = 0 exit paragraph end-if
    move 0 to host-seen flow-done flow-paused
    move spaces to host-result
    move ms-frame to tx-buffer
    move 16 to tx-length
    perform write-buffer
    if ms-result not = 0 exit paragraph end-if
    move command-wait to timeout-ms
    perform start-clock
    perform until ms-result not = 0 or flow-paused = 1 or
      (host-seen = 1 and (host-result not = "ACCEPTED" or flow-done = 1))
      perform pump-input
      perform update-clock
      if elapsed >= timeout-ms
        move 5 to ms-result
        move "Event outcome uncertain. Preserve session/transaction/frame for retry; do not send a new head."
          to ms-message
      end-if
    end-perform
    if ms-result not = 0 exit paragraph end-if
    evaluate true
      when flow-paused = 1
        move 12 to ms-result
        move "Flow PAUSED. Stop new events; AT recovery requires restarting out of raw mode."
          to ms-message
      when host-result = "DUPLICATE"
        move 11 to ms-result
        move "Duplicate identity; no new advancement. Does not replay the prior completion result."
          to ms-message
      when host-result not = "ACCEPTED"
        move 10 to ms-result
        move "Host event rejected; inspect MS-RESPONSE for reason." to ms-message
      when other
        move "Event ACCEPTED and flow DONE. Persist next transaction in the application."
          to ms-message
    end-evaluate.

set-state.
    perform require-at
    if ms-result not = 0 exit paragraph end-if
    evaluate function trim(ms-state)
      when "OFF" when "ACTIVE" when "LAST" when "HOLD_OPEN"
      when "FULL" when "FAULT" continue
      when other
        move 1 to ms-result
        move "Unsupported manual state." to ms-message
    end-evaluate
    if ms-result not = 0 exit paragraph end-if
    perform make-radio-command
    if ms-result not = 0 exit paragraph end-if
    move spaces to command-text
    string "ATC+PEN=" function trim(token-text leading) ":"
      function trim(pen-text leading) ":" function trim(ms-state)
      into command-text end-string
    perform manual-radio-command.

poll-node.
    perform require-at
    if ms-result not = 0 exit paragraph end-if
    perform make-radio-command
    if ms-result not = 0 exit paragraph end-if
    move spaces to command-text
    string "ATC+POLL=" function trim(token-text leading) ":"
      function trim(pen-text leading) into command-text end-string
    perform manual-radio-command.

make-radio-command.
    if ms-pen < 1 or ms-pen > 50
      move 1 to ms-result
      move "Pen must be 1..50." to ms-message
      exit paragraph
    end-if
    call WINAPI "GetTickCount" returning radio-token end-call
    if radio-token = 0 move 1 to radio-token end-if
    move radio-token to token-text
    move ms-pen to pen-text.

manual-radio-command.
    move 0 to link-done link-success
    move 3000 to timeout-ms
    perform at-command
    if ms-result not = 0 exit paragraph end-if
    move 15000 to timeout-ms
    perform start-clock
    perform until ms-result not = 0 or link-done = 1
      perform pump-input
      perform update-clock
      if elapsed >= timeout-ms
        move 5 to ms-result
        move "Node operation not confirmed before timeout." to ms-message
      end-if
    end-perform
    if ms-result = 0
      if link-success = 1
        move "Node operation confirmed; poll voltage is in MS-RESPONSE VDD_MV."
          to ms-message
      else
        move 13 to ms-result
        move "Node operation failed/rejected; inspect MS-RESPONSE." to ms-message
      end-if
    end-if.

start-clock.
    call WINAPI "GetTickCount" returning start-tick end-call
    move 0 to elapsed.
update-clock.
    call WINAPI "GetTickCount" returning now-tick end-call
    if now-tick >= start-tick
      compute elapsed = now-tick - start-tick
    else
      compute elapsed = 4294967296 + now-tick - start-tick
    end-if.

pump-input.
    move 0 to bytes-read
    call WINAPI "ReadFile" using by value port-handle
      by reference read-buffer by value 4096
      by reference bytes-read by value null
      returning api-ok end-call
    if api-ok = 0 perform windows-error exit paragraph end-if
    perform varying chunk-index from 1 by 1 until chunk-index > bytes-read
      evaluate read-buffer(chunk-index:1)
        when x"0A"
          if line-length > 0
            perform process-line
            move 0 to line-length
            move spaces to line-buffer
          end-if
        when x"0D" continue
        when other
          if line-length < 1024
            add 1 to line-length
            move read-buffer(chunk-index:1) to line-buffer(line-length:1)
          end-if
      end-evaluate
    end-perform
    if bytes-read = 0
      call WINAPI "Sleep" using by value 20 end-call
    end-if.

process-line.
    *> Keep the most recent complete lines without overflowing caller storage.
    compute append-size = line-length + 2
    if response-length + append-size > 4096
      move spaces to ms-response
      move 0 to response-length
    end-if
    move line-buffer(1:line-length) to ms-response(response-length + 1:line-length)
    add line-length to response-length
    move x"0D0A" to ms-response(response-length + 1:2)
    add 2 to response-length
    if line-buffer(1:13) = "MS_STARTUP=0;"
      move 1 to has-boot-start
    end-if
    if line-buffer = "OK" move 1 to has-ok end-if
    if line-buffer(1:3) = "AT_" move 1 to has-error end-if
    if line-buffer = "MS_HOST=READY" move 1 to has-ready end-if
    if line-buffer(1:25) = "MS_RADIO=CENTRAL;READY=1;"
      move 1 to has-central
    end-if
    if line-buffer(1:14) = "MS_STORAGE=OK;" move 1 to has-storage end-if
    if line-buffer(1:17) = "MS_STORAGE=FAILED"
      move 4 to ms-result
      move "Controller reported storage failure." to ms-message
    end-if
    initialize ws-fields
    unstring line-buffer delimited by ";" into
      fld(1) fld(2) fld(3) fld(4) fld(5) fld(6) fld(7) fld(8)
    end-unstring
    if fld(1) = "MS_NEW_AUCTION=SAVED" and fld(2)(1:8) = "AUCTION="
      compute saved-auction = function numval(fld(2)(9:))
      move 1 to clear-saved
    end-if
    if fld(1) = "MS_RECONCILE_DONE=NEW_AUCTION"
      and fld(2)(1:7) = "FAULTS=" and fld(3)(1:8) = "AUCTION="
      compute clear-faults = function numval(fld(2)(8:))
      compute completed-auction = function numval(fld(3)(9:))
      move 1 to clear-done
    end-if
    if fld(1)(1:8) = "MS_HOST=" and fld(2)(1:8) = "SESSION="
      and fld(3)(1:12) = "TRANSACTION="
      compute received-session = function numval(fld(2)(9:))
      compute received-transaction = function numval(fld(3)(13:))
      if received-session = ms-session and received-transaction = ms-transaction
        move fld(1)(9:) to host-result
        move 1 to host-seen
      end-if
    end-if
    if fld(1) = "MS_FLOW=DONE" move 1 to flow-done end-if
    if fld(1) = "MS_FLOW=PAUSED" move 1 to flow-paused end-if
    if (fld(1) = "MS_LINK=ACK" or "MS_LINK=FAILED" or "MS_LINK=REJECTED")
      and fld(2)(1:6) = "TOKEN="
      and function numval(fld(2)(7:)) = radio-token
      and ms-operation = "SET_STATE"
      move 1 to link-done
      if fld(1) = "MS_LINK=ACK" move 1 to link-success end-if
    end-if
    if fld(1)(1:13) = "MS_POLL_NODE=" and fld(2)(1:6) = "TOKEN="
      and function numval(fld(2)(7:)) = radio-token
      and ms-operation = "POLL"
      move 1 to link-done
      if fld(3) = "RESULT=OK" move 1 to link-success end-if
    end-if.
end program "MSCONTROLLER".


