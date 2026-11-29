
# SPDX-License-Identifier: Apache-2.0

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, RisingEdge, Timer


# ============================================================
# 1. CRC REFERENCE MODEL
# ============================================================

def crc16_reference(data, polynomial, initial_value):

    crc = initial_value

    for byte in data:

        # Process input MSB first
        for bit in range(7, -1, -1):

            feedback = ((crc >> 15) & 1) ^ ((byte >> bit) & 1)

            # Shift CRC left
            crc = (crc << 1) & 0xFFFF

            # Apply polynomial feedback
            if feedback:
                crc ^= polynomial

    return crc


# ============================================================
# 2. HARDWARE CONTROL HELPERS
# ============================================================

async def reset_dut(dut):

    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0

    await ClockCycles(dut.clk, 2)

    dut.rst_n.value = 1

    await ClockCycles(dut.clk, 1)


async def initialize_crc(dut, mode):

    # INIT = bit 1
    # POLY_SEL = bit 3

    dut.ui_in.value = 0
    dut.uio_in.value = (mode << 3) | 0x02

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Release INIT
    dut.uio_in.value = 0


async def send_byte(dut, byte, mode):

    # DATA_VALID = bit 0
    # POLY_SEL = bit 3

    dut.ui_in.value = byte
    dut.uio_in.value = (mode << 3) | 0x01

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Deassert DATA_VALID
    dut.uio_in.value = 0


async def read_crc(dut):

    # READ_HIGH = 1: Upper byte
    dut.uio_in.value = 0x04

    await Timer(1, unit="ns")

    high_byte = int(dut.uo_out.value)

    # READ_HIGH = 0: Lower byte
    dut.uio_in.value = 0x00

    await Timer(1, unit="ns")

    low_byte = int(dut.uo_out.value)

    return (high_byte << 8) | low_byte


# ============================================================
# 3. MAIN VERIFICATION TEST
# ============================================================

@cocotb.test()
async def test_crc16_accelerator(dut):

    dut._log.info("Starting CRC-16 accelerator verification")

    # 10 MHz clock = 100 ns period
    clock = Clock(dut.clk, 100, unit="ns")
    cocotb.start_soon(clock.start())

    await reset_dut(dut)

    dut._log.info("Reset verification")

    reset_crc = await read_crc(dut)

    assert reset_crc == 0xFFFF, (
        f"Reset failed: expected FFFF, got {reset_crc:04X}"
    )

    # --------------------------------------------------------
    # TEST 1: CRC-16/CCITT-FALSE
    # --------------------------------------------------------

    dut._log.info("TEST 1: CRC-16/CCITT-FALSE")

    mode = 0
    polynomial = 0x1021
    initial_value = 0xFFFF

    test_data = b"123456789"

    await initialize_crc(dut, mode)

    expected = crc16_reference(
        test_data,
        polynomial,
        initial_value
    )

    for byte in test_data:
        await send_byte(dut, byte, mode)

    actual = await read_crc(dut)

    dut._log.info(
        f"CCITT-FALSE: Expected={expected:04X}, Actual={actual:04X}"
    )

    assert actual == expected, (
        f"CCITT-FALSE mismatch: expected {expected:04X}, "
        f"got {actual:04X}"
    )

    assert actual == 0x29B1, (
        f"Known-answer test failed: expected 29B1, got {actual:04X}"
    )

    # --------------------------------------------------------
    # TEST 2: DATA_VALID DISABLED
    # --------------------------------------------------------

    dut._log.info("TEST 2: DATA_VALID disabled")

    previous_crc = actual

    dut.ui_in.value = 0xAA
    dut.uio_in.value = 0x00

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    actual = await read_crc(dut)

    assert actual == previous_crc, (
        "CRC changed even though DATA_VALID was disabled"
    )

    # --------------------------------------------------------
    # TEST 3: CRC-16/BUYPASS
    # --------------------------------------------------------

    dut._log.info("TEST 3: CRC-16/BUYPASS")

    mode = 1
    polynomial = 0x8005
    initial_value = 0x0000

    await initialize_crc(dut, mode)

    expected = crc16_reference(
        test_data,
        polynomial,
        initial_value
    )

    for byte in test_data:
        await send_byte(dut, byte, mode)

    actual = await read_crc(dut)

    dut._log.info(
        f"BUYPASS: Expected={expected:04X}, Actual={actual:04X}"
    )

    assert actual == expected, (
        f"BUYPASS mismatch: expected {expected:04X}, "
        f"got {actual:04X}"
    )

    assert actual == 0xFEE8, (
        f"Known-answer test failed: expected FEE8, got {actual:04X}"
    )

    # --------------------------------------------------------
    # TEST 4: MULTIPLE BYTE PATTERN
    # --------------------------------------------------------

    dut._log.info("TEST 4: Multiple byte pattern")

    mode = 0
    polynomial = 0x1021
    initial_value = 0xFFFF

    extra_data = bytes([0x00, 0xFF, 0xA5, 0x5A, 0x12, 0x34])

    await initialize_crc(dut, mode)

    expected = crc16_reference(
        extra_data,
        polynomial,
        initial_value
    )

    for byte in extra_data:
        await send_byte(dut, byte, mode)

    actual = await read_crc(dut)

    assert actual == expected, (
        f"Multiple-byte test failed: expected {expected:04X}, "
        f"got {actual:04X}"
    )

    # --------------------------------------------------------
    # TEST 5: REINITIALIZATION
    # --------------------------------------------------------

    dut._log.info("TEST 5: Reinitialization")

    await initialize_crc(dut, 0)

    actual = await read_crc(dut)

    assert actual == 0xFFFF, (
        f"Initialization failed: expected FFFF, got {actual:04X}"
    )

    dut._log.info("ALL CRC FUNCTIONAL TESTS PASSED")
