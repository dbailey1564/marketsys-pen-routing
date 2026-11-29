# MarketSys Python Command Reference

Lin operating guide and complete script appendix | November 29, 2026

Use radio_link.py for routine controller and LoRa node operations. The appendix documents all 34 Python scripts found in the repository scripts directory, including build, backup, hardware drawing and historical verification tools. This reference describes inspected source; generating it did not execute tests, change hardware or flash firmware.

## 1. Terminal setup

```bash
cd ~/Development/marketsys-pen-routing
PY=../Tools/marketsys-uart-venv/bin/python
```

Run commands below in this same terminal. PY is a temporary shell variable, not an installed command. This Python environment provides pySerial. If opening a new terminal, repeat the setup. Repository location: /home/dbailey1564/Development/marketsys-pen-routing.

## Connection requirements

For radio_link.py controller actions, DAPLink UART must be connected to the controller. The script selects exactly one /dev/serial/by-id/usb-ARM_DAPLink_CMSIS-DAP_*-if01 device and opens115200 baud with exclusive access. Close any other serial terminal first. node-status instead expects DAPLink UART directly on the specified node.

The tools send AT console commands. After ATC+HOST has switched the controller into raw binary mode, these AT operations are not interpreted. Restart by a suitable physical/programming method to restore the AT console; restart_radio.py itself relies on ATZ being interpreted.

## Read-only quick start

```bash
$PY scripts/radio_link.py central-status
$PY scripts/radio_link.py roster
$PY scripts/radio_link.py poll --node 1
$PY scripts/radio_link.py poll --node 2
$PY scripts/radio_link.py flow-status
```

poll gives a fresh node reply and VDD_MV supply estimate. poll_last gives cached data and age. A radio ACK is firmware confirmation, not an optical check. The saved controller roster was last verified in this chat as Node1 and Node2 only; this document does not assume both are currently powered.

Source evidence: scripts/radio_link.py, scripts/restart_radio.py and released controller e2c2f12. Appendix entries carry source fingerprints; the accompanying JSON manifest retains full hashes and argument declarations.


---

# 2. Complete radio_link command menu

General form: $PY scripts/radio_link.py ACTION [--node N] [--token T]. Node defaults to1 and accepts1..50. --token supplies an explicit nonzero uint32 radio token for applicable actions; ordinarily let the tool generate it. Tokens are bench radio identifiers, not application session/transaction IDs.

| Action / example suffix | Meaning and effect |

| central-status | Controller identity, radio, startup, storage and last link status. |

| node-status --node 1 | Direct UART node identity/status; not a LoRa poll. |

| roster / faults | Configured addresses / saved controller faults. |

| poll --node 1 | Live read-only state and VDD_MV; raises if not confirmed. |

| poll_last --node 1 | Cached intended/confirmed state, age and fault. |

| poll_all | Live scan of all 50 addresses, not just the roster. |

| poll_all_last | Cached records for all 50 addresses. |

| active --node 1 | Solid green. |

| last --node 1 | Solid blue. |

| hold_open --node 1 | Flashing green. |

| full --node 1 | Solid red. |

| fault --node 1 | Flashing red. |

| off --node 1 | Request all outputs OFF on this node. |

| destination --node 1 | One new head to Pen1; controller computes advancement. |

| flow-status / flow-retry | Read flow / resume a failed saved flow. |

| auction-clear | New auction, cleared routing and saved OFF intent; reconciles configured nodes. |

| sleep --node 1 | Enable resident sleep; intended and actual state must be OFF. |

| wake --node 1 | Repeated wake delivery with a five-minute bound. |

| led-test --node 1 | Uncommitted addition; not established as supported by installed release. |

Light changes persist until changed. Do not treat destination as a retry: every successful invocation is a new head. Manual light commands also affect saved controller records. Source: current scripts/radio_link.py and released controller handlers.


---

# 3. Common operations and completion

## Manual colors and controller-owned advancement

```bash
$PY scripts/radio_link.py active --node 1
$PY scripts/radio_link.py off --node 1
$PY scripts/radio_link.py destination --node 1
$PY scripts/radio_link.py destination --node 2
$PY scripts/radio_link.py destination --node 2
```

From a clean baseline, destination1 makes Node1 ACTIVE. Destination2 makes Node2 ACTIVE and Node1 LAST. Another destination2 makes Node2 HOLD_OPEN and turns Node1 OFF. Wait for each command to finish before sending the next. Do not mix a manual state exercise into an automatic-flow test without checking its baseline.

## Reading results and handling failures

The script prints TX commands and received controller diagnostics. PASS means its required firmware response was observed. A timeout, rejection, assertion or RuntimeError is a failed operation, not a successful state change. BUSY recovery may cause AT_ERROR and host retries for up to 90 seconds. Polls are read-only; cached state is not evidence of current reachability.

For an interrupted head advancement, query flow-status. If it is paused, resolve the unavailable node and use flow-retry; do not repeat destination to recover an uncertain result. auction-clear deliberately clears the saved auction/flow. A missing-node result may leave a saved unconfirmed fault even when other nodes succeeded.

## Restart and sleep

```bash
$PY scripts/restart_radio.py
$PY scripts/radio_link.py central-status
$PY scripts/radio_link.py sleep --node 1
$PY scripts/radio_link.py wake --node 1
```

restart_radio.py acts on the physically UART-connected device and captures only about7seconds. Controller startup assessment may still be running afterward. Current resident sleep uses a120second cycle and5second receive window; wake attempts are bounded to300seconds. Keep nodes awake for continuous application integration.

## What is not a saved Python command

The roster edits in this chat used a short one-off pySerial snippet. radio_link.py has a roster reader but no roster add/remove action. Binary HOST arming and session/transaction framing are covered by the separate engineer handoff. marketsys_serial_sender.py was supplied separately for Windows and was not found in this repository inventory.

Sources: radio_link.py, restart_radio.py; controller/routing protocol at e2c2f12. No scripts were executed to produce this guide.


---

# 4. Demo, builds and appendix scope

## Saved three-node demo

```bash
$PY scripts/flow_walkthrough.py plan
$PY scripts/flow_walkthrough.py status
$PY scripts/flow_walkthrough.py start
$PY scripts/flow_walkthrough.py next
$PY scripts/flow_walkthrough.py stop
$PY scripts/flow_walkthrough.py auto --interval 15 --passes 1
```

The saved plan is P1,P2,P3,P3,P2,P1,P3,P2,P2,P1,P1,P2,P3,then allOFF. It verifies all three nodes after every change. It needs adaptation before running with only Nodes1/2. auto defaults to4passes; interval is the hold after verification, so radio work adds to elapsed time. stop is a clear-and-verify operation, not a pause. Ctrl+C ends automation; it does not itself guarantee lights OFF.

## Build commands do not upload

```bash
$PY scripts/dev.py verify
$PY scripts/dev.py radio-central
$PY scripts/dev.py radio-node --node-id 1
$PY scripts/dev.py radio-node --node-id 2
$PY scripts/crc_reference.py
```

Building uses the current working tree. Lin contains uncommitted firmware and radio_link.py changes, including LEDTEST work. A successful build is not a frozen or flashed release. Historical prepare_release scripts are version-specific packaging tools, not a generic latest-release builder.

## Appendix interpretation

AppendixA covers all 34 repository .py files found under scripts/, excluding .git, build artifacts and __pycache__. External ../Tools, desktop launchers, other hardware directories and the standalone Windows sender are outside this inventory. Each entry gives operation, inputs/arguments, outputs and applicability. It explains the implementation rather than reproducing all source code.

Snapshot baseline: Git main cbf4b4b plus the inspected working copy. radio_link.py differs from committed main. Every entry records its SHA256 prefix; the accompanying MarketSys-Python-Source-Manifest.json supplies full hashes, imports, line counts and raw argparse declarations. Source links point to main and may differ from later edits; the fingerprint identifies what was documented.

Historical scripts often execute hardware operations immediately at top level and some do not use argparse. Do not invoke an old script with --help expecting guaranteed read-only behavior. Read its appendix entry and source first. In particular, recover_sleep_test.py writes flash from a fixed old backup.

Source basis: copied scripts from Lin, inspected through AST/text rather than imported or executed. Source hashes and documentation were generated locally; no active radio operation was performed.


---

# Appendix A  Script implementation details

## A01  analyze_first_upload.py

Historical offline analysis | 19 lines | SHA256 d55a6df19c38fa0a

Purpose and logic: Compares the original prototype flash backup and the first-upload snapshot. Groups differing bytes into contiguous address ranges in reserved regions and searches for the original 0.1.0 application version marker.

Inputs, outputs and effects: Reads fixed prototype-01 backup paths; prints JSON address-range reports without dumping flash contents. No serial or SWD operation.

Arguments and applicability: No command-line options. Requires the original dated backup/snapshot files; not a general current-firmware comparison tool.

Imported modules: json, pathlib.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/analyze_first_upload.py

## A02  backup_flash.py

SWD read-only backup | 88 lines | SHA256 d1013f9535861241

Purpose and logic: Creates a timestamped backup directory, verifies read protection is level0 without unlocking, records the silicon UID, reads the entire262144-byte flash twice and requires matching nonuniform contents. Computes SHA256 and writes a manifest.

Inputs, outputs and effects: Uses OpenOCD and tools/inspect-flash.cfg with the physically connected target. Writes two backup binaries, configuration, log and manifest beneath ../Backups/marketsys/<board>/. Marks backup binaries read-only.

Arguments and applicability: --board labels the backup; it does not select hardware. --expected-uid checks24hex digits and should be supplied when identity is known. No flash programming, reset or halt is requested by this script.

Imported modules: argparse, datetime, hashlib, json, os, pathlib, re, subprocess.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/backup_flash.py

## A03  check_addressing.py

Historical live controller test | 38 lines | SHA256 32fe884f4ed38fc0

Purpose and logic: Tests rejected address/state forms, then sends OFF to address50 and expects three failed attempts. Checks that invalid inputs did not create a transaction and that no false confirmation is reported.

Inputs, outputs and effects: Opens DAPLink UART; transmits real LoRa traffic and changes controller transaction state. Prints assertions/PASS.

Arguments and applicability: Written for controller0.4.2 and a bench with no Node50. Do not run as a general production roster check; current durable state handling differs.

Imported modules: pathlib, re, secrets, serial, time.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/check_addressing.py


---

# Appendix A  Script implementation details

## A04  check_boot_cancel.py

Historical direct-node test | 37 lines | SHA256 7f04159e1fc418c9

Purpose and logic: Restarts a directly connected node with ATZ, watches startup output, sends UART OFF to cancel the light test, then repeatedly queries GPIO/state to check the boot sequence does not resume.

Inputs, outputs and effects: Uses DAPLink UART connected directly to the selected node; restarts hardware and turns outputs OFF. Prints timing/PASS evidence.

Arguments and applicability: Requires --node N (1..50). Assertions target0.4.3 diagnostics, including the old10000ms cutoff; not a current0.7.2 compatibility check.

Imported modules: argparse, pathlib, re, serial, time.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/check_boot_cancel.py

## A05  check_retired_state.py

Historical live controller test | 39 lines | SHA256 37b1d6230fc489a0

Purpose and logic: Queries controller identity, submits the retired STANDBY state and compares link status before/after to ensure rejection did not start radio traffic.

Inputs, outputs and effects: DAPLink UART to controller. Sends an intentionally invalid command and prints PASS if transaction identity is unchanged.

Arguments and applicability: Explicitly requires controller0.4.0. Current use is source reference for parser regression intent, not a routine operator command.

Imported modules: pathlib, re, serial, time.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/check_retired_state.py

## A06  check_wake_timing.py

Offline timing model | 65 lines | SHA256 e49fc0e3dec90337

Purpose and logic: Evaluates beacon/window alignment on a finite phase grid and1ms coverage cases. Models loss/phase assumptions and checks room for repeated complete packets.

Inputs, outputs and effects: No serial, GPIO, radio or firmware interaction. Writes build/wake-timing-analysis.json with assumptions and results.

Arguments and applicability: No arguments. Results describe the mathematical model only; they do not measure hardware current, RF collisions or oscillator behavior.

Imported modules: json, pathlib.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/check_wake_timing.py


---

# Appendix A  Script implementation details

## A07  compare_bootloader.py

Offline bootloader comparison | 31 lines | SHA256 9906110ffc4a23a6

Purpose and logic: Parses packaged Intel HEX bootloader data, applies address records, selects the0x08000000..0x08005FFF region and compares those bytes against a private original backup.

Inputs, outputs and effects: Reads backup and pinned toolchain reference files; prints JSON counts and difference totals. Does not read a connected target.

Arguments and applicability: Optional positional backup path via sys.argv[1]; otherwise uses a fixed October20 prototype backup. Review the reference paths before reuse.

Imported modules: json, pathlib, sys.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/compare_bootloader.py

## A08  crc_reference.py

Current offline protocol reference | 39 lines | SHA256 bbd9c285860a17ba

Purpose and logic: Implements CRC with explicit arithmetic shifts/XOR, cross-checks with binascii.crc_hqx, prints known vectors and a complete sample frame, then traces per-byte and first-byte bit steps.

Inputs, outputs and effects: Standard-library-only calculation. Prints CRC numeric values, low/high wire bytes and intermediate registers; does not open serial or send frames.

Arguments and applicability: No arguments; test vectors are defined in the source. Useful for comparing the engineer's COBOL output with the exact CRC procedure.

Imported modules: binascii.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/crc_reference.py

## A09  dev.py

Build and toolchain management | 125 lines | SHA256 dc4a945da9dcc02b

Purpose and logic: Pins Arduino CLI/RUI3 versions from toolchain.json, validates the reference checkout, prepares the Linux toolchain and compiles selected firmware/reference sketches. Downloads are checksum checked during setup.

Inputs, outputs and effects: setup creates/installs tools under ../Tools and may download/clone dependencies. Compile tasks write build/<target>/ or build/radio-node-N/. It never uploads firmware.

Arguments and applicability: Tasks: setup, verify, build-check, sleep-test, indicator-test, radio-node, radio-central, reference-rx, reference-tx. radio-node requires --node-id N (1..50); other tasks reject --node-id. setup targets Linuxx86_64.

Imported modules: argparse, hashlib, io, json, pathlib, platform, subprocess, tarfile, urllib.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/dev.py


---

# Appendix A  Script implementation details

## A10  draw_node_wiring.py

Offline hardware drawing generator | 136 lines | SHA256 0a58dfa7e80f15a8

Purpose and logic: Builds a high-resolution wiring illustration with Pillow, including driver, LED, FET adapters, resistors, rails and programmer labels. Uses Windows fonts or Linux DejaVu fallback.

Inputs, outputs and effects: Overwrites docs/images/node-complete-wiring.png. Its current footer identifies the Node2 repaired assembly; other nodes may retain original red-channel wiring.

Arguments and applicability: No arguments. Requires Pillow and fonts. This diagram is assembly-specific; it is not automatic discovery of each node's physical wiring.

Imported modules: PIL, math, pathlib.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/draw_node_wiring.py

## A11  enter_controller_bootloader.py

Programming preparation | 20 lines | SHA256 f2b8bf367a74797f

Purpose and logic: Finds exactly one DAPLink UART, terminates partial console input and sends AT+BOOT to enter the existing RUI bootloader. Reads the brief response.

Inputs, outputs and effects: Changes the physically connected target's running mode; normal application operation stops. Does not transfer an image.

Arguments and applicability: No arguments. The filename is not a hardware identity guard: confirm the attached target before execution. Requires an accessible AT console.

Imported modules: pathlib, serial, time.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/enter_controller_bootloader.py

## A12  flow_walkthrough.py

Three-node controller-flow demo | 88 lines | SHA256 1d6f0ac875e1e506

Purpose and logic: Sends destination-only events through radio_link.py, then polls all three nodes against expected ACTIVE/LAST/HOLD_OPEN/OFF results. Saves progress before each step, marks failures and stops automatic advancement when verification fails.

Inputs, outputs and effects: Uses build/flow-walkthrough.json for progress. start/stop/all-OFF steps issue auction-clear; they change the auction and routing records. auto defaults to4passes with15second holds after verified steps.

Arguments and applicability: Actions: plan,start,next,stop,status,auto; --interval and --passes are positive integers. Current sequence includes Node3 and needs adaptation for the two-node roster. Docstring's deferred-interface sentence is historical; this tool still uses bench DEST, not binary frames.

Imported modules: argparse, json, pathlib, subprocess, time.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/flow_walkthrough.py


---

# Appendix A  Script implementation details

## A13  generate_librepcb_node.py

Offline schematic generator | 239 lines | SHA256 20a738155b181db7

Purpose and logic: Constructs native LibrePCB project metadata, symbol/component libraries, net connections and schematic instances using deterministic UUIDs. Writes a connection CSV and README.

Inputs, outputs and effects: Generates/overwrites hardware/librepcb/marketsys-node files. Source declares schematic models without assigned PCB footprints and writes an empty board list; this script alone does not generate the completed demo board/3D assembly.

Arguments and applicability: No arguments. Uses standard-library modules and a local NewStroke font resource when available. Preserve manual project edits before regeneration.

Imported modules: csv, json, math, pathlib, re, shutil, uuid.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/generate_librepcb_node.py

## A14  lost_ack_test.py

Historical live fault-injection test | 95 lines | SHA256 f5e6a98fba895765

Purpose and logic: Arms one-shot ACK suppression, sends ACTIVE, verifies a second-attempt duplicate ACK and later reuses the token to test expiration without extending the original timer. Finally disarms injection and requests OFF.

Inputs, outputs and effects: Changes live Node1 indications and controller fault-injection state via UART/LoRa. Prints timing and ACK assertions.

Arguments and applicability: Expects the original ten-second automatic cutoff; that behavior was removed. Do not use unchanged against the persistent-indication release.

Imported modules: pathlib, re, secrets, serial, time.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/lost_ack_test.py

## A15  node1_led.py

Legacy direct-node LED harness | 60 lines | SHA256 f6a8e19ca2ac606b

Purpose and logic: Uses ATC+LED to select blue/red/green/OFF or verify GPIO exclusivity, timeout and invalid-command handling. Identifies the old LED harness by LIMIT_MS=10000.

Inputs, outputs and effects: DAPLink UART must connect directly to the old Node1 harness. verify lights every color and finally requests OFF.

Arguments and applicability: Actions: status,off,blue,red,green,verify. This is not the current LoRa controller light-control interface; use radio_link.py for present nodes.

Imported modules: argparse, pathlib, serial, time.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/node1_led.py


---

# Appendix A  Script implementation details

## A16  node1_states.py

Legacy direct-node seven-state harness | 94 lines | SHA256 47a60f985530abec

Purpose and logic: Uses ATC+STATE to test seven original states, flashing phase/GPIO readback, timeout and invalid input. Parses firmware0.2.0 output and its500ms phase.

Inputs, outputs and effects: Direct Node1 UART; state/verify commands operate actual LEDs. verify ends with OFF in a finally block.

Arguments and applicability: Actions include status,verify,off,active,next,standby,hold_open,full,fault. NEXT/STANDBY and alternating green/blue HOLD_OPEN are historical and do not describe current indications.

Imported modules: argparse, pathlib, re, serial, time.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/node1_states.py

## A17  observe_boot_light_test.py

Historical direct-node startup verification | 64 lines | SHA256 7bc20d3bac86c535

Purpose and logic: Restarts a node, collects boot-step output, samples GPIOs during flashing, verifies state order and approximately2second steps, then checks final OFF.

Inputs, outputs and effects: Requires direct UART to the node. Writes build/nodeN-043-boot-summary.json with timing samples; does not prove optical illumination.

Arguments and applicability: --node N (1..50) required. Targets0.4.3 diagnostic formats,250ms boot flashing and the former10000ms normal cutoff.

Imported modules: argparse, json, pathlib, re, serial, time.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/observe_boot_light_test.py

## A18  observe_sleep_test.py

Historical timer-harness observation | 89 lines | SHA256 4dfd2259e286ec6a

Purpose and logic: Observes finite timer/simulated receive-window events and injects an AT query to check UART interruption. Compares host and firmware timing against bench tolerances.

Inputs, outputs and effects: Serial observation/query; writes build/sleep-test-summary.json. Requires the dedicated sleep-test harness already installed.

Arguments and applicability: No arguments. Validates scheduling and query response only, not current resident LoRa sleep, RF reception, current consumption or actual sleep depth.

Imported modules: json, pathlib, re, serial, time.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/observe_sleep_test.py


---

# Appendix A  Script implementation details

## A19  prepare_controller_radio.py

Live programming preparation | 25 lines | SHA256 b5a09e7515393ff5

Purpose and logic: Queries AT+LPM and AT+LPMLVL, sets AT+LPM=0 and confirms it, checking each response for OK.

Inputs, outputs and effects: Uses DAPLink UART; changes the attached target's RUI low-power setting. Does not compile or upload firmware.

Arguments and applicability: No arguments. Confirm the connected target first and use only when deliberately preparing programming; this is not a read-only status query.

Imported modules: pathlib, serial, time.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/prepare_controller_radio.py

## A20  prepare_release_050.py

Historical offline release packaging | 41 lines | SHA256 fb78c1d45257499e

Purpose and logic: Freezes the built 0.5.0 images for controller and three nodes. Validates nonempty images within196KiB, refuses conflicting existing frozen images and calculates image/source SHA256 values.

Inputs, outputs and effects: Writes build/releases/0.5.0/ binaries and manifest plus docs/firmware-release-050.json. Newly frozen images are made read-only. Never programs hardware.

Arguments and applicability: No arguments. Release number, source/build paths and expected identities are pinned in the script. Do not use to label a newer build as this historical version; prepared status is not hardware verification.

Imported modules: hashlib, json, pathlib.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/prepare_release_050.py

## A21  prepare_release_060.py

Historical offline release packaging | 41 lines | SHA256 540e9c4f697690b0

Purpose and logic: Freezes the built 0.6.0 images for controller and three nodes. Validates nonempty images within196KiB, refuses conflicting existing frozen images and calculates image/source SHA256 values.

Inputs, outputs and effects: Writes build/releases/0.6.0/ binaries and manifest plus docs/firmware-release-060.json. Newly frozen images are made read-only. Never programs hardware.

Arguments and applicability: No arguments. Release number, source/build paths and expected identities are pinned in the script. Do not use to label a newer build as this historical version; prepared status is not hardware verification.

Imported modules: hashlib, json, pathlib.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/prepare_release_060.py


---

# Appendix A  Script implementation details

## A22  prepare_release_061.py

Historical offline release packaging | 14 lines | SHA256 77cf9c206e8fdf2d

Purpose and logic: Freezes the built 0.6.1 images for controller only; nodes remain0.6.0. Validates nonempty images within196KiB, refuses conflicting existing frozen images and calculates image/source SHA256 values.

Inputs, outputs and effects: Writes build/releases/0.6.1/ binaries and manifest plus docs/firmware-release-061.json. Newly frozen images are made read-only. Never programs hardware.

Arguments and applicability: No arguments. Release number, source/build paths and expected identities are pinned in the script. Do not use to label a newer build as this historical version; prepared status is not hardware verification.

Imported modules: hashlib, json, pathlib.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/prepare_release_061.py

## A23  prepare_release_062.py

Historical offline release packaging | 14 lines | SHA256 fa15133690c378c8

Purpose and logic: Freezes the built 0.6.2 images for controller only; nodes remain0.6.0. Validates nonempty images within196KiB, refuses conflicting existing frozen images and calculates image/source SHA256 values.

Inputs, outputs and effects: Writes build/releases/0.6.2/ binaries and manifest plus docs/firmware-release-062.json. Newly frozen images are made read-only. Never programs hardware.

Arguments and applicability: No arguments. Release number, source/build paths and expected identities are pinned in the script. Do not use to label a newer build as this historical version; prepared status is not hardware verification.

Imported modules: hashlib, json, pathlib.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/prepare_release_062.py

## A24  prepare_release_070.py

Historical offline release packaging | 21 lines | SHA256 020f14b415d090a2

Purpose and logic: Freezes the built 0.7.0 images for controller and three nodes with radio wire version2. Validates nonempty images within196KiB, refuses conflicting existing frozen images and calculates image/source SHA256 values.

Inputs, outputs and effects: Writes build/releases/0.7.0/ binaries and manifest plus docs/firmware-release-070.json. Newly frozen images are made read-only. Never programs hardware.

Arguments and applicability: No arguments. Release number, source/build paths and expected identities are pinned in the script. Do not use to label a newer build as this historical version; prepared status is not hardware verification.

Imported modules: hashlib, json, pathlib.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/prepare_release_070.py


---

# Appendix A  Script implementation details

## A25  query_firmware.py

UART version diagnostic | 54 lines | SHA256 2c981763c3c09654

Purpose and logic: Opens the DAPLink serial device with Linux termios, applies115200 baud, 8N1/no flow control, acquires an advisory lock, sends AT and AT+VER=?, then restores terminal settings.

Inputs, outputs and effects: Prints initial output and raw response representations. Uses Linux standard-library fcntl/termios rather than pySerial.

Arguments and applicability: No arguments. AT+VER reports the RUI SDK version rather than reliably identifying the MarketSys application revision; use central-status/node-status for application firmware.

Imported modules: fcntl, os, pathlib, select, termios, time.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/query_firmware.py

## A26  radio_link.py

Primary operational command tool | 181 lines | SHA256 4202326508b8643c

Purpose and logic: Finds exactly one DAPLink UART, handshakes AT, verifies the CENTRAL or NODE role, then executes the selected action. Console AT_ERROR busy replies are retried up to90seconds. Radio actions wait for matching token/terminal results and raise on failed confirmation.

Inputs, outputs and effects: Uses pySerial,115200 baud and exclusive serial access. State/destination/clear/power actions affect hardware or saved routing; polls read state. --node defaults1; normal radio tokens are random nonzero uint32 unless overridden.

Arguments and applicability: The complete action menu is in the reference section. node-status expects direct UART to that node. led-test exists only in the uncommitted script/firmware work; installed support is not established by this source snapshot.

Imported modules: argparse, pathlib, re, secrets, serial, time.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/radio_link.py

## A27  recover_sleep_test.py

Historical FLASH-WRITING recovery | 51 lines | SHA256 85d29b57185ff413

Purpose and logic: Loads a specific known backup, verifies the expected failed application, creates extracted application/update-record binaries, halts the CPU and uses flash write_image erase to restore both regions. Resets and checks preserved regions afterward.

Inputs, outputs and effects: Writes the connected target's flash application and updater record through OpenOCD. Saves before/after snapshots and logs in a timestamped sleep-recovery directory.

Arguments and applicability: No arguments; backup hashes, image assumptions and paths are hard-coded for a prior incident. Not a general restore command and not suitable for current firmware without a new reviewed recovery plan.

Imported modules: datetime, hashlib, os, pathlib, subprocess.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/recover_sleep_test.py


---

# Appendix A  Script implementation details

## A28  restart_radio.py

Live attached-target restart | 20 lines | SHA256 13639166a4d88d46

Purpose and logic: Finds exactly one DAPLink UART, clears partial console input, sends ATZ and captures about7seconds of startup output.

Inputs, outputs and effects: Restarts whichever RAK is physically connected to DAPLink UART. Does not itself wait for complete controller startup assessment or change the roster.

Arguments and applicability: No arguments. Requires AT console mode; raw binary mode does not interpret ATZ as a console command. Query status afterward to establish readiness.

Imported modules: pathlib, serial, time.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/restart_radio.py

## A29  verify_addressed_upload.py

Parameterized SWD readback verification | 53 lines | SHA256 03e083f375a3f06c

Purpose and logic: Checks supplied image SHA256, reads full target flash and UID with OpenOCD, compares the application region against the supplied image and checks preserved bootloader regions against the supplied pre-upload backup.

Inputs, outputs and effects: Writes timestamped post-addressed-upload snapshot, OpenOCD config/log and verification.json beside the backup. Does not program the image or test restoration.

Arguments and applicability: Required: --backup DIRECTORY --image FILE --sha256 DIGEST --expected-uid UID. Identity/application/bootloader mismatches raise errors. Report notes settings changes separately.

Imported modules: argparse, datetime, hashlib, json, os, pathlib, re, subprocess.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/verify_addressed_upload.py

## A30  verify_controller_upload.py

Older controller readback verifier | 61 lines | SHA256 069a22f259b890c6

Purpose and logic: Reads controller flash/UID, compares the built radio-central image to a supplied/default digest and the application readback, and checks bootloader preservation against the original fixed controller backup.

Inputs, outputs and effects: OpenOCD readback; writes timestamped post-radio-central-upload records, snapshot and JSON report. No upload.

Arguments and applicability: --sha256 is optional, but its default is an older pinned image hash. Fixed original backup and UID make this target-specific; it is not automatically current0.7.3 verification.

Imported modules: argparse, datetime, hashlib, json, os, pathlib, re, subprocess.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/verify_controller_upload.py


---

# Appendix A  Script implementation details

## A31  verify_first_upload.py

Historical first-upload readback | 52 lines | SHA256 e6cca4be402f037c

Purpose and logic: Reads full flash after the initial build-check image upload, compares application bytes and checks bootloader/update-record exclusions plus the region above application allocation.

Inputs, outputs and effects: Reads the attached target through OpenOCD. Writes post-first-upload snapshot, configuration/log and verification.json.

Arguments and applicability: No arguments. Uses fixed original prototype backup and build/build-check image assumptions. Not a current controller/node release verifier.

Imported modules: datetime, hashlib, json, os, pathlib, subprocess.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/verify_first_upload.py

## A32  verify_node060_runtime.py

Historical direct-node runtime test | 29 lines | SHA256 51d1b622b57e008b

Purpose and logic: Takes positional node identity1,2or3, checks AT responsiveness, restarts via ATZ, observes all five boot-test states and final OFF, then requires the0.6.0 firmware identity and LIMIT_MS=0.

Inputs, outputs and effects: Direct DAPLink UART to node; reboot and boot lights occur. Prints PASS only for the exact expected sequence/version/state.

Arguments and applicability: Usage: $PY scripts/verify_node060_runtime.py 1. Uses sys.argv rather than argparse; no generic --help menu. Fails on a valid newer version because assertions pin0.6.0.

Imported modules: pathlib, re, serial, sys, time.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/verify_node060_runtime.py

## A33  verify_node1_upload.py

Older Node1 readback verifier | 59 lines | SHA256 dba60515487bb23a

Purpose and logic: Reads full Node1 flash and compares the selected built indicator-test or radio-node application and expected hash. Compares preserved bootloader regions to a fixed Node1 pre-upload backup.

Inputs, outputs and effects: Creates timestamped post-target-upload snapshot, OpenOCD config/log and verification.json. Reads hardware but does not upload.

Arguments and applicability: Options: --target indicator-test|radio-node, default indicator-test; --sha256 default is a historical hash. Node1-specific backup assumptions need review before reuse.

Imported modules: argparse, datetime, hashlib, json, os, pathlib, subprocess.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/verify_node1_upload.py


---

# Appendix A  Script implementation details

## A34  verify_sleep_test.py

Historical sleep-harness readback | 16 lines | SHA256 5e09066c37b83249

Purpose and logic: Requires the exact sleep_test binary checksum, builds an OpenOCD readback config, reads only the application-length region starting at flash offset24576 and compares all bytes.

Inputs, outputs and effects: Writes build/sleep-test/application-readback.bin, verify-readback.cfg and log. No halt/reset is requested by this script.

Arguments and applicability: No arguments. Verifies one pinned timer harness; does not validate the current node sleep implementation.

Imported modules: hashlib, pathlib, subprocess.

Source: https://github.com/dbailey1564/marketsys-pen-routing/blob/main/scripts/verify_sleep_test.py
