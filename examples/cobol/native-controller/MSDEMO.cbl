$set sourceformat"free"
identification division.
program-id. "MSDEMO".
data division.
working-storage section.
copy "marketsys-api.cpy".
01 requested-session pic 9(9) comp-5.
01 input-text pic x(20).
01 requested-pen pic 9(4) comp-5.
01 done-flag pic 9 value 0.
procedure division.
    initialize ms-api
    move 300000 to ms-wait-ms
    move "SELFTEST" to ms-operation
    perform invoke-controller
    if ms-result not = 0 stop run end-if

    display "DAPLink port (e.g. COM7): " with no advancing
    accept ms-port
    display "NEW auction session ID (1..4294967295): " with no advancing
    accept input-text
    if function test-numval(function trim(input-text)) not = 0
      display "Session must be numeric." stop run
    end-if
    if function numval(input-text) < 1 or > 4294967295
      display "Session is outside uint32 range." stop run
    end-if
    compute requested-session = function numval(input-text)
    move requested-session to ms-session
    move "OPEN" to ms-operation
    perform invoke-controller
    if ms-result not = 0 stop run end-if

    display "This demo CLEARS the current auction and requests all roster nodes OFF."
    display "Enter YES to proceed: " with no advancing
    accept input-text
    if input-text not = "YES"
      move "CLOSE" to ms-operation perform invoke-controller stop run
    end-if
    move "INIT" to ms-operation
    perform invoke-controller
    if ms-result not = 0
      move "CLOSE" to ms-operation perform invoke-controller stop run
    end-if

    move 1 to ms-transaction
    perform until done-flag = 1
      display "Next head destination (1..50; 0 exits): " with no advancing
      accept input-text
      evaluate true
        when function test-numval(function trim(input-text)) not = 0
          display "Enter a number."
        when function numval(input-text) = 0
          move 1 to done-flag
        when function numval(input-text) < 1 or > 50
          display "Destination must be 1..50."
        when other
          compute ms-pen = function numval(input-text)
          move "SEND" to ms-operation
          perform invoke-controller
          if ms-result = 0
            if ms-transaction = 4294967295
              display "Counter exhausted; end auction before any new event."
              move 1 to done-flag
            else
              add 1 to ms-transaction
            end-if
          else
            display "Stopped. Preserve this session/transaction for investigation."
            display "SESSION=" ms-session " TRANSACTION=" ms-transaction
            move 1 to done-flag
          end-if
      end-evaluate
    end-perform
    move "CLOSE" to ms-operation
    perform invoke-controller
    stop run.
invoke-controller.
    call "MSCONTROLLER" using ms-api end-call
    display "RESULT=" ms-result " WINERR=" ms-win-error
      " MODE=" ms-mode " AUCTION=" ms-auction
    display function trim(ms-message)
    if ms-response not = spaces
      display function trim(ms-response trailing)
    end-if.
end program "MSDEMO".
